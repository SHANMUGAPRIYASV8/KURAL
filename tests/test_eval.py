"""Tests for the eval harness, using the tiny hand-made fixture (no real data needed)."""
import json
from pathlib import Path

import numpy as np
import pytest

from kural.config import DEPARTMENTS, URGENCY
from kural.eval import evaluate, main, split_val
from kural.models import SETUPS, TfidfLR
from kural.schema import load_jsonl

MINI = Path(__file__).parent / "fixtures" / "mini.jsonl"


def test_split_keeps_dup_pairs_together():
    records = load_jsonl(MINI)
    train, val = split_val(records)
    assert train and val
    assert len(train) + len(val) == len(records)
    val_ids = {r.id for r in val}
    pairs = [r for r in records if r.dup_of]
    assert pairs  # the fixture really contains duplicate pairs
    for r in pairs:
        assert (r.id in val_ids) == (r.dup_of in val_ids)


def test_split_is_seeded():
    records = load_jsonl(MINI)
    a = [r.id for r in split_val(records)[1]]
    b = [r.id for r in split_val(records)[1]]
    assert a == b


def test_metrics_end_to_end():
    train, val = split_val(load_jsonl(MINI))
    m = evaluate(TfidfLR(), train, val)
    assert 0.0 <= m["dept_macro_f1"] <= 1.0
    assert 0.0 <= m["urgency_macro_f1"] <= 1.0
    for s in m["per_style"].values():
        assert 0.0 <= s["dept_macro_f1"] <= 1.0
    assert len(m["confusion_matrix"]) == 7 and len(m["confusion_matrix"][0]) == 7
    assert sum(map(sum, m["confusion_matrix"])) == len(val)


def test_metrics_include_duplicates_and_single_petition_latency():
    train, val = split_val(load_jsonl(MINI))
    m = evaluate(TfidfLR(), train, val, near_miss_pairs=[])
    for key in ["dup_eval", "dup_modes", "dup_threshold", "dup_threshold_same_ward", "dup_precision",
                "dup_recall", "dup_f1", "dup_recall_cross", "dup_recall_same",
                "near_miss_false_matches", "predict_ms_single_median",
                "predict_ms_single_p95", "predict_ms_per_petition_batch_mean", "embedding_device"]:
        assert key in m
    assert m["dup_eval"] == "5-fold by incident"
    assert set(m["dup_modes"]) == {"all_wards", "same_ward_only", "same_ward_centered",
                                   "same_ward_centered_dept"}
    assert m["dup_mode"] in m["dup_modes"] and m["dup_dept_source"] == "predicted"
    assert len(m["dup_modes"]["all_wards"]["folds"]) == 5
    assert 0.05 <= m["dup_threshold"] <= 0.99
    assert m["predict_ms_single_p95"] >= m["predict_ms_single_median"] > 0
    assert m["near_miss_false_matches"] == 0


def test_tfidf_embed_rows_are_unit_length():
    records = load_jsonl(MINI)
    setup = TfidfLR()
    setup.fit([r.text for r in records], [r.department for r in records],
              [r.urgency for r in records])
    v = setup.embed([r.text for r in records[:5]])
    assert v.shape[0] == 5 and v.dtype.name == "float32"
    assert np.allclose(np.linalg.norm(v, axis=1), 1.0, atol=1e-5)


def test_predict_probabilities_sum_to_one():
    records = load_jsonl(MINI)
    setup = SETUPS["tfidf"]()
    setup.fit([r.text for r in records], [r.department for r in records],
              [r.urgency for r in records])
    for p in setup.predict([records[0].text, "no water since morning"]):
        assert set(p["dept_proba"]) == set(DEPARTMENTS)
        assert set(p["urgency_proba"]) == set(URGENCY)
        assert sum(p["dept_proba"].values()) == pytest.approx(1.0)
        assert sum(p["urgency_proba"].values()) == pytest.approx(1.0)


def test_cli_writes_results_with_provenance(tmp_path):
    code = main(["--setup", "tfidf", "--split", "val", "--train", str(MINI),
                 "--out-dir", str(tmp_path)])
    assert code == 0
    files = list(tmp_path.glob("tfidf_val_*.json"))
    assert len(files) == 1
    data = json.loads(files[0].read_text(encoding="utf-8"))
    for key in ["git_commit", "generator_file", "generator_sha256", "seed", "setup",
                "n_train", "n_eval", "sklearn_version", "timestamp", "dept_macro_f1"]:
        assert key in data
    assert data["seed"] == 42 and len(data["generator_sha256"]) == 64


def test_missing_files_exit_2(tmp_path):
    assert main(["--setup", "tfidf", "--split", "val", "--train", str(tmp_path / "nope.jsonl")]) == 2


# ---------------------------------------------------------------- test split (fake file, dev only)

from kural.eval import (by_source_block, check_test_set, classification_block, duplicate_groups,
                        evaluate_test_duplicates, score_pairs, true_duplicate_pairs)

FAKE = Path(__file__).parent / "fixtures" / "fake_test.jsonl"


def test_transitive_groups_count_six_pairs_for_four_way_group():
    fake = load_jsonl(FAKE)
    groups = duplicate_groups(fake)
    sizes = sorted(len(g) for g in groups.values())
    assert sizes == [2, 4]  # the shared incident and the same-language pair
    # Direct dup_of pairs would give only 3 + 1 = 4; transitive truth gives 6 + 1 = 7.
    assert len(true_duplicate_pairs(fake)) == 7
    assert frozenset(("FAKE-TA-01", "FAKE-HI-01")) in true_duplicate_pairs(fake)


def test_missing_partner_row_is_ignored_in_groups():
    fake = [r for r in load_jsonl(FAKE) if r.id != "FAKE-EN-01"]
    # the 3 other members still form a group of 3 -> 3 pairs (through the missing root's id they stay unlinked)
    assert all(len(g) >= 2 for g in duplicate_groups(fake).values())


def test_score_pairs_cross_and_same_recall():
    lang = {"a": "en", "b": "ta", "c": "en", "d": "en"}
    truth = {frozenset(("a", "b")), frozenset(("c", "d"))}
    s = score_pairs({frozenset(("a", "b")), frozenset(("a", "c"))}, truth, lang)
    assert (s["tp"], s["fp"], s["fn"]) == (1, 1, 1)
    assert s["recall_cross"] == 1.0 and s["recall_same"] == 0.0 and s["n_true_pairs"] == 2


def test_human_only_slice_and_by_source():
    fake = load_jsonl(FAKE)
    preds = [{"department": r.department, "urgency": r.urgency} for r in fake]  # a perfect classifier
    human = [i for i, r in enumerate(fake) if r.source == "handwritten"]
    block = classification_block([fake[i] for i in human], [preds[i] for i in human])
    assert block["n"] == len(human) < len(fake) and block["dept_macro_f1"] == 1.0
    src = by_source_block(fake, preds)
    assert sum(s["n"] for s in src.values()) == len(fake) and set(src) == {"handwritten", "ai_edited", "ai_drafted"}


def test_guard_flags_small_or_missing_style_and_cli_exits_2(tmp_path):
    fake = load_jsonl(FAKE)
    problems = check_test_set(fake)
    assert any("only 16" in p for p in problems)
    no_hi = [r for r in fake if r.language != "hi"]
    assert any("style hi has 0 rows" in p for p in check_test_set(no_hi))
    code = main(["--setup", "tfidf", "--split", "test", "--train", str(MINI),
                 "--test-file", str(FAKE), "--out-dir", str(tmp_path)])
    assert code == 2 and not list(tmp_path.glob("*.json"))  # nothing written when the guard fires


def test_dup_threshold_is_read_not_tuned_on_test():
    fake = load_jsonl(FAKE)
    train = load_jsonl(MINI)
    setup = TfidfLR()
    setup.fit([r.text for r in train], [r.department for r in train], [r.urgency for r in train])
    preds = setup.predict([r.text for r in fake])
    cfg = {"file": "fixed.json", "dup_mode": "same_ward_only", "dup_threshold": 0.99}
    hi = evaluate_test_duplicates(setup, train, fake, preds, cfg)
    cfg_lo = {**cfg, "dup_threshold": 0.05}
    lo = evaluate_test_duplicates(setup, train, fake, preds, cfg_lo)
    assert hi["dup_test_threshold"] == 0.99 and lo["dup_test_threshold"] == 0.05  # used as given
    assert hi["dup_test_all"]["n_returned"] <= lo["dup_test_all"]["n_returned"]
    assert hi["dup_test_all"]["n_true_pairs"] == 7
