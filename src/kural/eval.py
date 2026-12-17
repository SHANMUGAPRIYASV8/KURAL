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
from kural.duplicates import evaluate_duplicates as score_duplicates
from kural.embed import device_name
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


N_LATENCY = 50  # single petitions timed one at a time


def single_latency_ms(setup, texts: list[str], n: int = N_LATENCY, seed: int = SEED) -> dict:
    """Time predict() on n petitions, ONE at a time (what a clerk's request does), after one
    warm-up call. Returns the median and 95th percentile in ms. The disk cache is switched
    off so an embedding setup pays its real cost. Covers predict() only: not cleaning,
    duplicate search or the summary. TODO(verify) end to end on the demo laptop."""
    sample = random.Random(seed).sample(texts, min(n, len(texts)))
    setup.predict(sample[:1])  # warm-up: first call loads weights / compiles kernels
    times = []
    for t in sample:
        t0 = time.perf_counter()
        setup.predict([t])
        times.append((time.perf_counter() - t0) * 1000)
    return {"median": float(np.median(times)), "p95": float(np.percentile(times, 95)),
            "n": len(times)}


def evaluate_duplicates(setup, records: list[Petition], near_miss_pairs=None) -> dict:
    """Embed ALL generated petitions with the (already fitted) setup and run the duplicate
    evaluation: 5-fold cross-validation, folds made of whole incidents, in four modes (all wards,
    same ward, + language centering, + same department). The threshold is tuned on 4 folds and scored on the 5th. Details and
    definitions are in kural.duplicates (cross_validate). This does not depend on the
    train/validation split: the department and urgency scores keep their own split."""
    texts = [r.text for r in records]
    vectors = setup.embed(texts)
    # The same-department mode filters queries by the classifier's PREDICTED department, as the
    # live pipeline must. CAVEAT: the setup was fitted on the train part of the validation split,
    # so about 80% of these petitions were seen in training and the predictions are somewhat
    # better than on new petitions; this makes the same-department mode look slightly better.
    predicted = {r.id: p["department"] for r, p in zip(records, setup.predict(texts))}
    return score_duplicates(records, vectors, near_miss_pairs, predicted_departments=predicted)


def evaluate(setup, train: list[Petition], test: list[Petition], near_miss_pairs=None,
             dup_records=None) -> dict:
    """Fit on train, predict test, return every metric as a plain dict.

    dup_records: the petitions for the duplicate evaluation (all generated petitions). Default:
    train + test, which is right for the val split."""
    setup.fit([r.text for r in train], [r.department for r in train], [r.urgency for r in train])

    texts = [r.text for r in test]
    # Timings must not hit the embedding cache, or they would measure a file read.
    setup.use_cache = False
    # Warm-up: with a warm disk cache fit() never loaded the model, so the first uncached
    # call would otherwise include the model load time.
    setup.predict(texts[:1])
    t0 = time.perf_counter()
    setup.predict(texts)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    latency = single_latency_ms(setup, texts)
    setup.use_cache = True
    preds = setup.predict(texts)  # the predictions we score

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
    dup = evaluate_duplicates(setup, dup_records if dup_records is not None else train + test,
                              near_miss_pairs)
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
        # True per-petition latency: predict() on single petitions, one at a time.
        "predict_ms_single_median": latency["median"],
        "predict_ms_single_p95": latency["p95"],
        "predict_ms_single_n": latency["n"],
        # "mps:0" / "cpu" for the sentence-transformers models; None for TF-IDF.
        "embedding_device": device_name(),
        **dup,
    }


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


def print_duplicates(m) -> None:
    """The duplicate block: per-fold thresholds, then mean and pooled numbers, for every mode."""
    print(f"\nDuplicate finder ({m['dup_eval']}: the threshold is tuned on 4 folds, scored on the 5th; "
          f"every held-out petition is a query against all petitions)")
    print(f"  chosen mode (best pooled F1, simplest within 0.02): {m['dup_mode']}, "
          f"threshold {fmt(m['dup_threshold'])} (tuned on all petitions; the live pipeline loads it)")
    print(f"  department filter uses: {m['dup_dept_source']}")
    labels = {"all_wards": "ALL WARDS, raw (same ward listed first)",
              "same_ward_only": "SAME WARD ONLY, raw",
              "same_ward_centered": "SAME WARD + language-centered",
              "same_ward_centered_dept": "SAME WARD + language-centered + same department"}
    print("  pooled summary:")
    print("    mode                      thr   P      R      F1     R-cross  R-same  near-miss false")
    for mode, r in m["dup_modes"].items():
        p = r["pooled"]
        print(f"    {mode:25s} {m['dup_thresholds'][mode]:.2f}  {p['precision']:.3f}  {p['recall']:.3f}  "
              f"{p['f1']:.3f}  {fmt(p['recall_cross']):7s}  {fmt(p['recall_same']):6s}  "
              f"{p['near_miss_false_matches']} of {p['n_near_miss']}")
    for mode, r in m["dup_modes"].items():
        p, mean = r["pooled"], r["mean"]
        print(f"  [{labels.get(mode, mode)}]")
        print("    fold  threshold  pairs(cross/same)  P      R      F1     TP  FP  FN  near-miss false")
        for f in r["folds"]:
            print(f"    {f['fold']}     {f['threshold']:.2f}       {f['n_pairs']:2d} ({f['n_cross']}/{f['n_same']})"
                  f"          {f['precision']:.3f}  {f['recall']:.3f}  {f['f1']:.3f}  "
                  f"{f['tp']:2d}  {f['fp']:2d}  {f['fn']:2d}  {f['near_miss_false_matches']} of {f['n_near_miss']}")
        print(f"    mean over folds: P {mean['precision']:.3f}  R {mean['recall']:.3f}  "
              f"F1 {mean['f1']:.3f}  (mean threshold {mean['threshold']:.2f})")
        print(f"    pooled counts:   P {p['precision']:.3f}  R {p['recall']:.3f}  F1 {p['f1']:.3f}  "
              f"(TP {p['tp']}, FP {p['fp']}, FN {p['fn']})")
        print(f"    recall cross-language {fmt(p['recall_cross'])} (of {p['n_cross']})  "
              f"same-language {fmt(p['recall_same'])} (of {p['n_same']})")
        print(f"    near-miss pairs wrongly returned: {p['near_miss_false_matches']} of "
              f"{p['n_near_miss']} (held-out folds, pooled)")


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
    print_duplicates(m)
    print(f"\nEmbedding device: {m['embedding_device'] or 'none (TF-IDF, scikit-learn on CPU)'}")
    print(f"Predict latency, batch time / n (a mean): "
          f"{m['predict_ms_per_petition_batch_mean']:.2f} ms per petition")
    print(f"Predict latency, one petition at a time (n={m['predict_ms_single_n']}): "
          f"median {m['predict_ms_single_median']:.2f} ms, p95 {m['predict_ms_single_p95']:.2f} ms")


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

    # Near-miss pairs sit next to the generated file; the handwritten test set has none.
    near_file = Path(args.train).parent / "near_miss_pairs.txt"
    near_pairs = None
    if near_file.exists():
        near_pairs = [tuple(line.split()) for line in near_file.read_text().splitlines()
                      if line.strip()]

    # The duplicate evaluation always uses ALL generated petitions (it has its own 5 folds).
    metrics = evaluate(SETUPS[args.setup](), train, evalset, near_pairs, dup_records=records)
    print_report(args.setup, args.split, metrics)
    path = write_results(metrics, args.setup, args.split, args.train, SEED, args.out_dir)
    print(f"\nWrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
