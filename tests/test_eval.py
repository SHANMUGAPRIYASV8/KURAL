"""Tests for the eval harness, using the tiny hand-made fixture (no real data needed)."""
import json
from pathlib import Path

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
