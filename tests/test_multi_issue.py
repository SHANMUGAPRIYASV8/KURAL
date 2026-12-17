"""Two-problem detection tests. Splitting and the decision rule are fast; the pipeline ones are slow."""
import json

import pytest

from kural.multi_issue import split_fragments, two_problem_departments

TWO_PROBLEMS_EN = ("There has been no drinking water in our street for three days and the tap is dry. "
                   "Also, garbage has not been collected from the bin near the temple for two weeks.")
TWO_PROBLEMS_TA = ("எங்கள் தெருவில் மூன்று நாட்களாக குடிநீர் வரவில்லை, குழாயில் தண்ணீர் இல்லை. "
                   "மேலும், கோவில் அருகே குப்பைத் தொட்டியில் இரண்டு வாரமாக குப்பை அள்ளவில்லை.")
LONG_SINGLE_EN = ("Respected sir, there has been no drinking water in our street for three days. "
                  "The tap is dry every morning and the tanker never comes. Children and old people "
                  "are suffering a lot without water. Please send a water tanker and fix the pipeline.")


def test_split_drops_short_fragments_and_handles_danda():
    assert split_fragments("Please help. The road near the school has a big pothole.") == [
        "The road near the school has a big pothole"]
    assert len(split_fragments("पानी तीन दिन से नहीं आ रहा है। सड़क पर बहुत गड्ढे हैं।")) == 2


def test_rule_needs_two_confident_different_departments():
    frags = [("water_supply", 0.9), ("sanitation", 0.8)]
    assert two_problem_departments("water_supply", frags, 0.7) == ("water_supply", "sanitation", 0.8)
    assert two_problem_departments("water_supply", frags, 0.85) is None   # second fragment too unsure
    assert two_problem_departments("water_supply", [("water_supply", 0.9), ("water_supply", 0.9)], 0.5) is None


def test_p_sent_loads_from_results_file(tmp_path, monkeypatch):
    from kural import pipeline
    monkeypatch.setattr(pipeline, "RESULTS_DIR", tmp_path)
    assert pipeline.two_problem_config_from_results() == (pipeline.P_SENT, False)
    (tmp_path / "needs_human_20260101-000000.json").write_text(
        json.dumps({"chosen": {"conf_threshold": 0.4, "top2_threshold": 0.45, "p_sent": 0.72,
                               "split_clauses": True}}))
    assert pipeline.two_problem_config_from_results() == (0.72, True)


@pytest.fixture(scope="module")
def kural(tmp_path_factory):
    from kural.pipeline import Kural
    d = tmp_path_factory.mktemp("kural_multi")
    # Summary model off: Kural() would otherwise switch it on for the whole test session and
    # change the summary tests in test_pipeline.py, which expect the plain fallback.
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("KURAL_SUMMARY_MODEL", "off")
        yield Kural(queue_file=d / "queue.jsonl", overrides_file=d / "overrides.jsonl")


@pytest.mark.slow
def test_two_problem_english_petition_is_flagged_with_both_departments(kural):
    r = kural.process(TWO_PROBLEMS_EN, ward="W03")
    assert r["needs_human"] is True
    assert r["needs_human_reason"].startswith("May contain two problems: ")
    assert {d["department"] for d in r["dept_top2"]} == {"water_supply", "sanitation"}
    assert r["dept_top2"][0]["department"] == r["department"]  # dept A = whole-petition prediction


@pytest.mark.slow
def test_long_single_problem_petition_is_not_flagged_as_two_problems(kural):
    r = kural.process(LONG_SINGLE_EN, ward="W03")
    assert "two problems" not in r["needs_human_reason"]
