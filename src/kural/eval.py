"""Evaluation harness. Every number we publish comes from a run of this file (docs/EVAL.md).

    uv run python -m kural.eval --setup tfidf --split val
    uv run python -m kural.eval --setup tfidf --split test
"""
import argparse
import hashlib
import json
import random
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime
from pathlib import Path

import numpy as np
import sklearn
from sklearn.metrics import f1_score

from kural.config import DATA_DIR, DEPARTMENTS, LANGUAGES, REPO_ROOT
from kural.models import SETUPS
from kural.schema import Petition, load_jsonl

SEED = 42
VAL_FRACTION = 0.2
DEFAULT_TRAIN = DATA_DIR / "generated" / "petitions.jsonl"
TEST_FILE = DATA_DIR / "test_handwritten.jsonl"
RESULTS_DIR = REPO_ROOT / "results"


def _repo_relative(path) -> str:
    """Return path relative to the repo root when it is inside the repo, else just the file name."""
    p = Path(path).resolve()
    try:
        return str(p.relative_to(REPO_ROOT))
    except ValueError:
        return p.name


# ---------------------------------------------------------------- splitting

def split_val(records: list[Petition], seed: int = SEED, frac: float = VAL_FRACTION):
    """Seeded 80/20 split, stratified by department, keeping duplicate pairs together.

    A planted duplicate is a reworded copy of another petition. If the copy were in
    train and the original in val, the model would have seen the answer, so the val
    score would be too good. We therefore split GROUPS (an original plus all its
    copies), never single records.
    """
    ids = {r.id for r in records}
    parent = {r.id: r.id for r in records}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for r in records:
        if r.dup_of and r.dup_of in ids:  # a dup_of pointing nowhere is ignored
            parent[root(r.id)] = root(r.dup_of)

    groups = defaultdict(list)
    for r in records:
        groups[root(r.id)].append(r)

    # Stratify by the department of the group's first record.
    by_dept = defaultdict(list)
    for members in groups.values():
        by_dept[members[0].department].append(members)

    rng = random.Random(seed)
    train, val = [], []
    for dept in sorted(by_dept):
        dept_groups = by_dept[dept]
        rng.shuffle(dept_groups)
        target = frac * sum(len(g) for g in dept_groups)
        taken = 0
        for i, g in enumerate(dept_groups):
            # Fill val until it reaches ~20% of this department; always keep one group in train.
            if taken < target and i < len(dept_groups) - 1:
                val.extend(g)
                taken += len(g)
            else:
                train.extend(g)
    return train, val


# ---------------------------------------------------------------- metrics

def macro_f1(y_true, y_pred) -> float:
    # Averages over labels that appear in y_true or y_pred (sklearn default).
    return float(f1_score(y_true, y_pred, average="macro", zero_division=0))


def critical_recall(y_true, y_pred):
    """Share of true Critical petitions predicted Critical; None if there are none."""
    idx = [i for i, t in enumerate(y_true) if t == "Critical"]
    if not idx:
        return None
    return sum(y_pred[i] == "Critical" for i in idx) / len(idx)


def confusion(y_true, y_pred) -> list[list[int]]:
    pos = {d: i for i, d in enumerate(DEPARTMENTS)}
    m = [[0] * len(DEPARTMENTS) for _ in DEPARTMENTS]
    for t, p in zip(y_true, y_pred):
        m[pos[t]][pos[p]] += 1
    return m


def confusion_text(m) -> str:
    short = [d[:5] for d in DEPARTMENTS]
    lines = ["true \\ pred".ljust(14) + " ".join(s.rjust(6) for s in short)]
    for d, row in zip(DEPARTMENTS, m):
        lines.append(d.ljust(14) + " ".join(str(v).rjust(6) for v in row))
    return "\n".join(lines)


def evaluate(setup, train: list[Petition], test: list[Petition]) -> dict:
    """Fit on train, predict test, return every metric as a plain dict."""
    setup.fit([r.text for r in train], [r.department for r in train], [r.urgency for r in train])

    texts = [r.text for r in test]
    t0 = time.perf_counter()
    preds = setup.predict(texts)
    elapsed_ms = (time.perf_counter() - t0) * 1000

    true_d = [r.department for r in test]
    pred_d = [p["department"] for p in preds]
    true_u = [r.urgency for r in test]
    pred_u = [p["urgency"] for p in preds]

    per_style = {}
    for lang in LANGUAGES:
        idx = [i for i, r in enumerate(test) if r.language == lang]
        if not idx:
            continue
        td, pd_ = [true_d[i] for i in idx], [pred_d[i] for i in idx]
        tu, pu = [true_u[i] for i in idx], [pred_u[i] for i in idx]
        per_style[lang] = {
            "n": len(idx),
            "dept_macro_f1": macro_f1(td, pd_),
            "urgency_macro_f1": macro_f1(tu, pu),
            "critical_recall": critical_recall(tu, pu),
            "n_critical": sum(t == "Critical" for t in tu),
        }

    # Wrong department predictions, least confident first: material for the error analysis.
    wrong = []
    for i, r in enumerate(test):
        if pred_d[i] != true_d[i]:
            wrong.append({
                "id": r.id, "style": r.language, "true": true_d[i], "predicted": pred_d[i],
                "confidence": preds[i]["dept_proba"][pred_d[i]], "text": r.text[:80],
            })
    wrong.sort(key=lambda w: w["confidence"])

    m = confusion(true_d, pred_d)
    return {
        "n_train": len(train),
        "n_eval": len(test),
        "dept_macro_f1": macro_f1(true_d, pred_d),
        "urgency_macro_f1": macro_f1(true_u, pred_u),
        "critical_recall": critical_recall(true_u, pred_u),
        "per_style": per_style,
        "confusion_labels": DEPARTMENTS,
        "confusion_matrix": m,
        "lowest_confidence_wrong": wrong[:10],
        # Whole-batch predict time divided by n: a mean, not a true median, and it
        # includes no cleaning or summary step. TODO(verify) on the demo laptop.
        "predict_ms_per_petition_batch_mean": elapsed_ms / max(len(test), 1),
    }


def evaluate_duplicates(*args, **kwargs):
    raise NotImplementedError("needs embeddings; comes with M3")


# ---------------------------------------------------------------- provenance and output

def git_commit() -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO_ROOT,
                             capture_output=True, text=True, check=True)
        return out.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def sha256_of(path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write_results(metrics: dict, setup_name: str, split: str, train_path, seed: int,
                  out_dir=RESULTS_DIR) -> Path:
    """Save metrics plus provenance. These fields let docs/EVAL.md cite exactly one run."""
    now = datetime.now()
    record = {
        "setup": setup_name,
        "split": split,
        "timestamp": now.isoformat(timespec="seconds"),
        "git_commit": git_commit(),
        # Path relative to the repo, so the public results file holds no home-folder path.
        "generator_file": _repo_relative(train_path),
        "generator_sha256": sha256_of(train_path),
        "seed": seed,
        "sklearn_version": sklearn.__version__,
        **metrics,
    }
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{setup_name}_{split}_{now.strftime('%Y%m%d-%H%M')}.json"
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    return path


def fmt(x) -> str:
    return "n/a" if x is None else f"{x:.3f}"


def print_report(setup_name, split, m) -> None:
    print(f"setup={setup_name} split={split} n_train={m['n_train']} n_eval={m['n_eval']}")
    print(f"Dept macro-F1 overall: {fmt(m['dept_macro_f1'])}")
    for lang, s in m["per_style"].items():
        print(f"  {lang:9s} Dept F1 {fmt(s['dept_macro_f1'])}  n={s['n']}  "
              f"Critical recall {fmt(s['critical_recall'])} (n_critical={s['n_critical']})")
    print(f"Urgency macro-F1: {fmt(m['urgency_macro_f1'])}")
    print(f"Critical recall overall: {fmt(m['critical_recall'])}")
    print("\nDepartment confusion matrix (rows = true):")
    print(confusion_text(m["confusion_matrix"]))
    print("\n10 lowest-confidence wrong predictions:")
    for w in m["lowest_confidence_wrong"]:
        print(f"  {w['id']} [{w['style']}] true={w['true']} pred={w['predicted']} "
              f"conf={w['confidence']:.2f} | {w['text']}")
    print(f"\nPredict latency (batch time / n, a mean): "
          f"{m['predict_ms_per_petition_batch_mean']:.2f} ms per petition")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Kural evaluation harness")
    ap.add_argument("--setup", required=True, choices=sorted(SETUPS))
    ap.add_argument("--split", required=True, choices=["val", "test"])
    ap.add_argument("--train", default=str(DEFAULT_TRAIN), help="generated petitions JSONL")
    ap.add_argument("--out-dir", default=str(RESULTS_DIR))
    args = ap.parse_args(argv)

    if not Path(args.train).exists():
        print(f"Training file not found: {args.train}. Run the generator first.")
        return 2
    records = load_jsonl(args.train)

    if args.split == "val":
        train, evalset = split_val(records)
    else:
        # EVAL.md rule: run the test split ONCE per reported setup, never for tuning.
        if not TEST_FILE.exists():
            print(f"Test file not found: {TEST_FILE}. The humans write it (data/test_template.csv).")
            return 2
        train, evalset = records, load_jsonl(TEST_FILE)

    metrics = evaluate(SETUPS[args.setup](), train, evalset)
    print_report(args.setup, args.split, metrics)
    path = write_results(metrics, args.setup, args.split, args.train, SEED, args.out_dir)
    print(f"\nWrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
