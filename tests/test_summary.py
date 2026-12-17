"""Tests for summary.py: fallback, cleaning of model output, and one real-model check."""
import os

import pytest

from kural import summary



@pytest.fixture(autouse=True)
def _fresh_summary_state(monkeypatch):
    # summary.py remembers a failed model load for the whole process (so a demo never retries a
    # broken model on every petition). Tests that use a fake model must not leak that memory
    # into the real-model test, so every test starts with a clean state.
    monkeypatch.setattr(summary, "_model", None)
    monkeypatch.setattr(summary, "_load_failed", False)

def test_fallback_when_env_var_unset(monkeypatch):
    monkeypatch.delenv("KURAL_SUMMARY_MODEL", raising=False)
    s, method = summary.summarise("Respected Sir, the road is broken. Please fix.", "en", "roads", "High")
    assert (s, method) == ("the road is broken.", "first_sentence")
    s, method = summary.summarise("குழாய் உடைந்தது", "ta", "water_supply", "High", "Pipe burst")
    assert method == "template" and s.startswith("Water supply complaint")


def test_stub_model_output_is_cleaned_to_one_sentence(monkeypatch):
    monkeypatch.setenv("KURAL_SUMMARY_MODEL", "fake/stub-model")
    monkeypatch.setattr(summary, "_load", lambda: ("m", "t", "stub"))
    monkeypatch.setattr(summary, "_generate",
                        lambda prompt: '"Summary: Sewage overflows near the bus stand. Please act soon."\n')
    s, method = summary.summarise("anything", "ta", "sanitation", "High")
    assert s == "Sewage overflows near the bus stand."
    assert method == "llm:stub-model"


def test_long_output_is_cut_to_20_words(monkeypatch):
    monkeypatch.setenv("KURAL_SUMMARY_MODEL", "fake/stub")
    monkeypatch.setattr(summary, "_load", lambda: ("m", "t", "stub"))
    monkeypatch.setattr(summary, "_generate", lambda prompt: " ".join(["word"] * 40))
    s, _ = summary.summarise("x", "hi", "roads", "Normal")
    assert len(s.rstrip(".").split()) == summary.MAX_WORDS


def test_model_error_or_timeout_falls_back(monkeypatch):
    monkeypatch.setenv("KURAL_SUMMARY_MODEL", "fake/stub")
    monkeypatch.setattr(summary, "_load", lambda: ("m", "t", "stub"))
    monkeypatch.setattr(summary, "_generate", lambda prompt: None)  # None = too slow
    assert summary.summarise("The lamp is off.", "en", "electricity", "Normal")[1] == "first_sentence"

    def boom(prompt):
        raise RuntimeError("model crashed")
    monkeypatch.setattr(summary, "_generate", boom)
    assert summary.summarise("The lamp is off.", "en", "electricity", "Normal")[1] == "first_sentence"


def test_missing_model_folder_falls_back_cleanly(monkeypatch):
    """No model folder in the cache: no download, no crash, the first-sentence/template summary."""
    monkeypatch.setenv("KURAL_SUMMARY_MODEL", "fake/not-downloaded")
    monkeypatch.setattr(summary, "local_model_path", lambda name: None)
    monkeypatch.setattr(summary, "_model", None)
    monkeypatch.setattr(summary, "_load_failed", False)
    assert summary.warm_up() is False
    assert summary.summarise("The lamp is off.", "en", "electricity", "Normal") == ("The lamp is off.", "first_sentence")


def test_off_switch_and_default_not_enabled_without_model(monkeypatch):
    monkeypatch.setenv("KURAL_SUMMARY_MODEL", "off")
    assert summary.enable_default_model() is False  # an explicit "off" is never overridden
    monkeypatch.delenv("KURAL_SUMMARY_MODEL")
    monkeypatch.setattr(summary, "local_model_path", lambda name: None)
    assert summary.enable_default_model() is False  # model folder missing: stay off
    assert "KURAL_SUMMARY_MODEL" not in os.environ


@pytest.mark.slow
@pytest.mark.skipif(os.environ.get("KURAL_SUMMARY_MODEL", "off") == "off" or not os.environ.get("KURAL_SUMMARY_MODEL"),
                    reason="no real summary model selected (KURAL_SUMMARY_MODEL unset or off)")
def test_real_model_tamil_petition():
    text = "குழாய் தண்ணீரில் புழு வருகிறது, நாற்றமும் அடிக்கிறது, பேருந்து நிலையம் அருகே. இன்றே நடவடிக்கை எடுக்கவும்."
    s, method = summary.summarise(text, "ta", "water_supply", "Critical")
    assert method.startswith("llm:")
    assert s.isascii() and 0 < len(s.split()) <= summary.MAX_WORDS + 1
