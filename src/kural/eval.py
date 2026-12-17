"""Evaluation harness. Every number we publish comes from a run of this file (docs/EVAL.md).

    uv run python -m kural.eval --setup tfidf --split val
    uv run python -m kural.eval --setup tfidf --split test
    # development only, on the fake file (never reported):
    uv run python -m kural.eval --setup e5_rules --split test --test-file tests/fixtures/fake_test.jsonl --allow-small

TEST SPLIT RULE (D17): the test file is only ever READ and SCORED here. Nothing this module
writes (results JSON) is a training file, and the test petitions are never fitted on. Run it
once per reported setup; the duplicate threshold is read from the validation results, never tuned.
"""
import argparse
import hashlib
import json
import random
import subprocess
import sys
import time
from collections import defaultdict
from dataclasses import replace
from datetime import datetime
from pathlib import Path

import numpy as np
import sklearn
from sklearn.metrics import f1_score

from kural.clean import detect_language, mask_pii
from kural.config import DATA_DIR, DEPARTMENTS, LANGUAGES, REPO_ROOT
from kural.duplicates import (DUP_MODES, MAX_RESULTS, DuplicateFinder, LanguageCentering, _prf,
                              evaluate_duplicates as score_duplicates)
from kural.embed import device_name
from kural.models import SETUPS
from kural.schema import Petition, load_jsonl

SEED = 42
VAL_FRACTION = 0.2
DEFAULT_TRAIN = DATA_DIR / "generated" / "petitions.jsonl"
TEST_FILE = DATA_DIR / "test_handwritten.jsonl"
RESULTS_DIR = REPO_ROOT / "results"
PREFILLED_SHEET = DATA_DIR / "test_sheet_prefilled.csv"  # the 80 fixed rows the humans fill in
MIN_TEST_ROWS = 40
REQUIRED_STYLES = ["en", "ta", "hi", "ta_mixed"]  # D22; tanglish / te only if present
SOURCES = ["handwritten", "ai_edited", "ai_drafted"]  # D17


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


def classification_block(rows, preds) -> dict:
    """Department/urgency scores for `rows` (Petition list) given the matching `preds`:
    overall and per style (language label). Used for all rows and for the human-only rows."""
    true_d, pred_d = [r.department for r in rows], [p["department"] for p in preds]
    true_u, pred_u = [r.urgency for r in rows], [p["urgency"] for p in preds]
    per_style = {}
    for lang in LANGUAGES:
        idx = [i for i, r in enumerate(rows) if r.language == lang]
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
    return {
        "n": len(rows),
        "dept_macro_f1": macro_f1(true_d, pred_d) if rows else None,
        "urgency_macro_f1": macro_f1(true_u, pred_u) if rows else None,
        "critical_recall": critical_recall(true_u, pred_u),
        "per_style": per_style,
    }


def by_source_block(rows, preds) -> dict:
    """n and department macro-F1 for each source (handwritten / ai_edited / ai_drafted)."""
    out = {}
    for src in SOURCES:
        idx = [i for i, r in enumerate(rows) if r.source == src]
        if idx:
            out[src] = {"n": len(idx), "dept_macro_f1": macro_f1(
                [rows[i].department for i in idx], [preds[i]["department"] for i in idx])}
    return out


# ---------------------------------------------------------------- duplicates on the test set

def duplicate_groups(records) -> dict:
    """{root id: [member ids]} for the incident groups, following dup_of with union-find.

    Truth must be TRANSITIVE: if TA-01, HI-01 and TM-01 all point at EN-01, then TA-01 and HI-01
    are also duplicates of each other (same incident), so a 4-way group has 6 true pairs, not 3.
    A dup_of that points at a petition not in `records` (row not written yet) is ignored."""
    ids = {r.id for r in records}
    parent = {r.id: r.id for r in records}

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for r in records:
        if r.dup_of and r.dup_of in ids:
            parent[root(r.id)] = root(r.dup_of)
    groups = defaultdict(list)
    for r in records:
        groups[root(r.id)].append(r.id)
    return {k: v for k, v in groups.items() if len(v) > 1}


def true_duplicate_pairs(records) -> set:
    """Every unordered pair inside every incident group (transitive closure of dup_of)."""
    pairs = set()
    for members in duplicate_groups(records).values():
        for a in range(len(members)):
            for b in range(a + 1, len(members)):
                pairs.add(frozenset((members[a], members[b])))
    return pairs


def latest_dup_config() -> dict:
    """dup_mode and dup_threshold of the newest results/dup_config_*.json, else the newest
    results/e5_val_*.json (the production choice, the same file pipeline.py loads).
    READ ONLY: the test set never tunes anything."""
    # Same order as pipeline.dup_config_from_results: a results/dup_config_*.json (D27) first.
    files = sorted(RESULTS_DIR.glob("dup_config_*.json"), reverse=True)
    files += sorted(RESULTS_DIR.glob("e5_val_*.json"), reverse=True)
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        if d.get("dup_mode") in DUP_MODES and d.get("dup_threshold") is not None:
            return {"file": f.name, "dup_mode": d["dup_mode"], "dup_threshold": d["dup_threshold"]}
    raise FileNotFoundError("no results/e5_val_*.json with dup_mode and dup_threshold: run the val split first")


def score_pairs(returned: set, truth: set, lang_of: dict) -> dict:
    """Pair-level P/R/F1 plus recall for cross-language and same-language true pairs.
    Two pairs members count as 'cross' when their language labels differ (ta vs ta_mixed counts
    as cross: they are different test styles)."""
    tp, fp, fn = len(returned & truth), len(returned - truth), len(truth - returned)
    cross = {p for p in truth if len({lang_of[i] for i in p}) > 1}
    same = truth - cross

    def rec(group):
        return len(returned & group) / len(group) if group else None

    return {"tp": tp, "fp": fp, "fn": fn, **_prf(tp, fp, fn), "n_true_pairs": len(truth),
            "n_returned": len(returned), "n_cross": len(cross), "n_same": len(same),
            "recall_cross": rec(cross), "recall_same": rec(same)}


def evaluate_test_duplicates(setup, generated, test, preds, config=None) -> dict:
    """Search the test petitions against EACH OTHER (pool = the test petitions only) with the
    production mode and threshold chosen on validation. Nothing is tuned here.

    Centering choice: the language means are fitted on the GENERATED petitions' vectors (the
    only data we may fit on) and then applied to the test vectors, exactly like production,
    where the means come from the indexed past petitions and a new petition is centered with the
    mean of its detected language. Fitting on the 80 test rows would use test data, and with
    20 rows per language it would also subtract part of each language's topic mix. The language
    used for centering is detect_language() of the masked text, as the live pipeline does (so
    ta_mixed petitions are centered with the Tamil mean).
    The department filter uses the classifier's PREDICTED department for the query, as in production."""
    config = config or latest_dup_config()
    opts = DUP_MODES[config["dup_mode"]]
    gen_vectors = setup.embed([r.text for r in generated])
    centering = LanguageCentering().fit(gen_vectors, [r.language for r in generated])
    test_vectors = setup.embed([r.text for r in test])
    # A copy of each test petition whose language is the DETECTED one (what production would see).
    pool = [replace(r, language=detect_language(mask_pii(r.text))) for r in test]

    finder = DuplicateFinder(config["dup_threshold"], max_results=MAX_RESULTS, **opts)
    finder.index(pool, test_vectors, centering=centering if opts["center_languages"] else None)
    returned = set()
    for r, v, p in zip(pool, test_vectors, preds):
        for hit in finder.find(v, r.ward, exclude_id=r.id, language=r.language,
                               department=p["department"]):
            returned.add(frozenset((r.id, hit["id"])))

    lang_of = {r.id: r.language for r in test}  # the labelled style, for the cross/same split
    truth = true_duplicate_pairs(test)
    human_ids = {r.id for r in test if r.source == "handwritten"}
    human_truth = {p for p in truth if p <= human_ids}
    human_returned = {p for p in returned if p <= human_ids}  # pairs with both petitions human-written
    return {
        "dup_test_pool": f"{len(test)} test petitions only (searched against each other)",
        "dup_test_mode": config["dup_mode"], "dup_test_threshold": config["dup_threshold"],
        "dup_test_config_file": config["file"],
        "dup_test_n_groups": len(duplicate_groups(test)),
        "dup_test_all": score_pairs(returned, truth, lang_of),
        "dup_test_handwritten": score_pairs(human_returned, human_truth, lang_of),
    }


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
             dup_records=None, test_mode=False) -> dict:
    """Fit on train, predict test, return every metric as a plain dict.

    dup_records: the petitions for the duplicate evaluation (all generated petitions). Default:
    train + test, which is right for the val split.
    test_mode: the human-written test set: also score human-only rows and the sources, and search
    duplicates among the test petitions only (evaluate_test_duplicates) instead of the 5-fold CV."""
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
    extra = {}
    if test_mode:
        human_idx = [i for i, r in enumerate(test) if r.source == "handwritten"]
        extra["handwritten_only"] = classification_block([test[i] for i in human_idx],
                                                         [preds[i] for i in human_idx])
        extra["by_source"] = by_source_block(test, preds)
        dup = evaluate_test_duplicates(setup, dup_records, test, preds)
    else:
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
        **extra,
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
                  out_dir=RESULTS_DIR, extra=None) -> Path:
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
        **(extra or {}),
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


def print_test_blocks(m) -> None:
    """Test-split extras: human-only rows, the by-source table, and the test-set duplicates."""
    h = m["handwritten_only"]
    print(f"\nHUMAN-WRITTEN ROWS ONLY (source == handwritten, n={h['n']}; D17: the deck's 'hand-written' claim):")
    print(f"  Dept macro-F1 {fmt(h['dept_macro_f1'])}  Urgency macro-F1 {fmt(h['urgency_macro_f1'])}  "
          f"Critical recall {fmt(h['critical_recall'])}")
    for lang, s in h["per_style"].items():
        print(f"  {lang:9s} Dept F1 {fmt(s['dept_macro_f1'])}  n={s['n']}  "
              f"Critical recall {fmt(s['critical_recall'])} (n_critical={s['n_critical']})")
    print("\nBy source (how_written):")
    for src, s in m["by_source"].items():
        print(f"  {src:12s} n={s['n']:3d}  Dept F1 {fmt(s['dept_macro_f1'])}")
    print(f"\nDuplicates on the test set. Pool: {m['dup_test_pool']}. Mode {m['dup_test_mode']}, "
          f"threshold {m['dup_test_threshold']:.2f} read from {m['dup_test_config_file']} (fixed before this run; nothing is tuned here). "
          f"Truth is transitive: {m['dup_test_n_groups']} incident groups.")
    for label, key in [("all rows", "dup_test_all"), ("human-only (both petitions human)", "dup_test_handwritten")]:
        d = m[key]
        print(f"  [{label}] true pairs {d['n_true_pairs']} (cross {d['n_cross']} / same {d['n_same']}), "
              f"returned {d['n_returned']}: P {fmt(d['precision'])}  R {fmt(d['recall'])}  F1 {fmt(d['f1'])}  "
              f"(TP {d['tp']}, FP {d['fp']}, FN {d['fn']})  recall cross-language {fmt(d['recall_cross'])}  "
              f"same-language {fmt(d['recall_same'])}")


def print_report(setup_name, split, m) -> None:
    print(f"setup={setup_name} split={split} n_train={m['n_train']} n_eval={m['n_eval']}")
    print(f"ALL ROWS (n={m['n_eval']}):" if "dup_test_all" in m else "", end="\n" if "dup_test_all" in m else "")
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
    if "dup_test_all" in m:
        print_test_blocks(m)
    else:
        print_duplicates(m)
    print(f"\nEmbedding device: {m['embedding_device'] or 'none (TF-IDF, scikit-learn on CPU)'}")
    print(f"Predict latency, batch time / n (a mean): "
          f"{m['predict_ms_per_petition_batch_mean']:.2f} ms per petition")
    print(f"Predict latency, one petition at a time (n={m['predict_ms_single_n']}): "
          f"median {m['predict_ms_single_median']:.2f} ms, p95 {m['predict_ms_single_p95']:.2f} ms")


def check_test_set(test: list[Petition], prefilled=PREFILLED_SHEET) -> list[str]:
    """Problems that make a test run unreliable: fewer than MIN_TEST_ROWS rows, or a required
    style with no rows. Empty list = fine. Also prints which prefilled ids are not written yet."""
    problems = []
    if len(test) < MIN_TEST_ROWS:
        problems.append(f"only {len(test)} test rows (need at least {MIN_TEST_ROWS})")
    for style in REQUIRED_STYLES:
        if not any(r.language == style for r in test):
            problems.append(f"style {style} has 0 rows")
    if problems and Path(prefilled).exists():
        import csv
        with open(prefilled, encoding="utf-8-sig", newline="") as f:
            expected = [row["id"] for row in csv.DictReader(f)]
        have = {r.id for r in test}
        missing = [i for i in expected if i not in have]
        problems.append(f"{len(missing)} of {len(expected)} prefilled ids not in the test file: "
                        + ", ".join(missing[:100]))
    return problems


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Kural evaluation harness")
    ap.add_argument("--setup", required=True, choices=sorted(SETUPS))
    ap.add_argument("--split", required=True, choices=["val", "test"])
    ap.add_argument("--train", default=str(DEFAULT_TRAIN), help="generated petitions JSONL")
    ap.add_argument("--out-dir", default=str(RESULTS_DIR))
    ap.add_argument("--test-file", default=str(TEST_FILE),
                    help="test JSONL (default data/test_handwritten.jsonl); a non-default file is a dry run")
    ap.add_argument("--allow-small", action="store_true",
                    help="DRY RUNS ONLY: skip the 'fewer than 40 rows / empty style' guard")
    args = ap.parse_args(argv)

    if not Path(args.train).exists():
        print(f"Training file not found: {args.train}. Run the generator first.")
        return 2
    records = load_jsonl(args.train)

    if args.split == "val":
        train, evalset = split_val(records)
    else:
        # EVAL.md rule: run the test split ONCE per reported setup, never for tuning.
        test_path = Path(args.test_file)
        if not test_path.exists():
            print(f"Test file not found: {test_path}. The humans write it (data/test_template.csv).")
            return 2
        train, evalset = records, load_jsonl(test_path)
        problems = check_test_set(evalset)
        if problems and not args.allow_small:
            print("!" * 70)
            print("WARNING: THE TEST SET IS NOT READY. These numbers would not be reportable:")
            for p in problems:
                print("  - " + p)
            print("!" * 70)
            return 2
        if problems:
            print("DRY RUN (--allow-small): guard skipped; results are NOT reportable. Problems: "
                  + "; ".join(p[:120] for p in problems))

    # Near-miss pairs sit next to the generated file; the handwritten test set has none.
    near_file = Path(args.train).parent / "near_miss_pairs.txt"
    near_pairs = None
    if near_file.exists():
        near_pairs = [tuple(line.split()) for line in near_file.read_text().splitlines()
                      if line.strip()]

    # The duplicate evaluation always uses ALL generated petitions (it has its own 5 folds).
    metrics = evaluate(SETUPS[args.setup](), train, evalset, near_pairs, dup_records=records,
                       test_mode=args.split == "test")
    print_report(args.setup, args.split, metrics)
    split_label, extra = args.split, None
    if args.split == "test":
        extra = {"test_file": _repo_relative(args.test_file), "test_file_sha256": sha256_of(args.test_file)}
        if Path(args.test_file).resolve() != TEST_FILE.resolve():
            split_label = "testdryrun"  # never confused with a real test result
    path = write_results(metrics, args.setup, split_label, args.train, SEED, args.out_dir, extra)
    print(f"\nWrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
