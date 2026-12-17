"""Pipeline tests. Summary and queue tests are fast; the ones that load e5 are marked slow."""
import json

import pytest

from kural.summary import summarise

CONTRACT_KEYS = {"id", "language", "department", "dept_confidence", "dept_top2", "urgency",
                 "urgency_reason", "summary", "duplicates", "needs_human", "needs_human_reason",
                 "masked_text", "latency_ms", "summary_method", "dept_source"}
RANK = {"Normal": 0, "High": 1, "Critical": 2}


# ---- summary (fast)

def test_summary_english_strips_salutation_and_takes_first_sentence():
    s, method = summarise("Respected Sir, the street light is off for a week. Please fix.", "en", "electricity", "High")
    assert method == "first_sentence"
    assert s == "the street light is off for a week."


def test_summary_english_cut_to_20_words():
    s, _ = summarise("Dear sir/madam, " + "word " * 40 + ".", "en", "roads", "Normal")
    assert len(s.rstrip(".").split()) <= 20


def test_summary_template_for_other_languages():
    s, method = summarise("தண்ணீர் இல்லை", "ta", "water_supply", "High", "Drinking water supply stopped: essential service out")
    assert method == "template"
    assert s == "Water supply complaint (High): Drinking water supply stopped: essential service out"


def test_needs_human_thresholds_come_from_results_file(tmp_path, monkeypatch):
    from kural import pipeline
    monkeypatch.setattr(pipeline, "RESULTS_DIR", tmp_path)
    assert pipeline.needs_human_thresholds() == (pipeline.CONF_THRESHOLD, pipeline.TOP2_THRESHOLD)
    (tmp_path / "needs_human_20260101-000000.json").write_text(
        json.dumps({"chosen": {"conf_threshold": 0.1, "top2_threshold": 0.9}}))
    (tmp_path / "needs_human_20260202-000000.json").write_text(  # the newest one wins
        json.dumps({"chosen": {"conf_threshold": 0.4, "top2_threshold": 0.45}}))
    assert pipeline.needs_human_thresholds() == (0.4, 0.45)
    (tmp_path / "needs_human_20260303-000000.json").write_text("not json")  # broken file is skipped
    assert pipeline.needs_human_thresholds() == (0.4, 0.45)


# ---- full pipeline (slow: loads e5)

@pytest.fixture(scope="module")
def kural(tmp_path_factory):
    from kural.pipeline import Kural
    d = tmp_path_factory.mktemp("kural")
    return Kural(queue_file=d / "queue.jsonl", overrides_file=d / "overrides.jsonl")


@pytest.mark.slow
def test_output_has_exactly_the_contract_keys_and_masks_phone(kural):
    r = kural.process("Respected sir, no water for 3 days in our street, call 98765 43210", ward="W05")
    assert set(r) == CONTRACT_KEYS
    assert "[PHONE]" in r["masked_text"] and "98765" not in r["masked_text"]
    assert r["latency_ms"] > 0
    assert len(r["dept_top2"]) == 2 and len(r["duplicates"]) <= 3


@pytest.mark.slow
def test_nothing_unmasked_is_written_to_disk(kural):
    kural.process("Broken road, call 98765 43210", ward="W05")
    assert "98765" not in kural.queue_file.read_text(encoding="utf-8")


@pytest.mark.slow
def test_urgency_never_lower_than_model(kural):
    text = "Live electric wire fallen on the road near the school"
    masked = text
    model_level = kural.setup.predict_with_vectors([masked], kural.setup.embed([masked]))[0]["model_urgency"]
    assert RANK[kural.process(text, ward="W01")["urgency"]] >= RANK[model_level]


@pytest.mark.slow
def test_planted_cross_language_pair_links(kural):
    """Take a planted cross-language pair from the generated data, send one side through the
    pipeline in its own ward, and expect the other side in the duplicates. Not faked: if the
    threshold is too high for the pair, this test fails and that is the finding."""
    from kural.config import DATA_DIR
    rows = {r["id"]: r for r in map(json.loads, open(DATA_DIR / "generated" / "petitions.jsonl", encoding="utf-8"))}
    pairs = [(r, rows[r["dup_of"]]) for r in rows.values()
             if r["dup_of"] and rows[r["dup_of"]]["language"] != r["language"]]
    hits = 0
    for r, original in pairs:
        # The query itself is already in the index (it is a past petition), so exclude it
        # by giving the same id; the original must come back.
        found = kural.process(r["text"], ward=r["ward"], id=r["id"])["duplicates"]
        hits += original["id"] in [d["id"] for d in found]
    # MEASURED (17 Dec, D20: same ward + language centering + same predicted department,
    # threshold from results/e5_val_*.json): 8 of 15 planted cross-language pairs link. Before
    # D20 (raw cosine) it was 5 of 15 at an untuned 0.85. Asserting 7 leaves one pair of slack
    # for run-to-run noise in the embeddings; the eval's own cross-language recall is the number
    # we quote (docs/EVAL.md).
    assert hits >= 7, f"only {hits} of {len(pairs)} cross-language pairs linked (measured: 8)"


@pytest.mark.slow
def test_override_is_logged_and_queue_sorted(kural):
    kural.process("Sewage mixing with drinking water in our street", ward="W02")
    kural.process("Minor request about a bench in the park", ward="W02")
    q = kural.queue()
    ranks = [RANK[x["final_urgency"]] for x in q]
    assert ranks == sorted(ranks, reverse=True)
    row = kural.override(q[0]["id"], "Test Clerk", department="health", note="check")
    assert row["original"]["department"] and row["final"]["department"] == "health"
    assert json.loads(kural.overrides_file.read_text(encoding="utf-8").splitlines()[-1])["clerk"] == "Test Clerk"
