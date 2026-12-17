"""Tests for translate.py: English passes through, the cache is used, one real Tamil sentence."""
import pytest

from kural import translate


@pytest.fixture(autouse=True)
def _tmp_cache(tmp_path, monkeypatch):
    monkeypatch.setattr(translate, "CACHE_ROOT", tmp_path)  # never touch the real cache
    monkeypatch.setenv("KURAL_SUMMARY_MODEL", "fake/stub-model")  # a fixed name for the cache key


def _no_model(prompt, max_tokens):
    raise AssertionError("the model must not be called")


def test_english_passes_through_untouched(monkeypatch):
    monkeypatch.setattr(translate, "_generate", _no_model)
    assert translate.to_english(["Road is broken."], ["en"]) == ["Road is broken."]


def test_cache_hit_does_not_call_model(monkeypatch):
    calls = []
    monkeypatch.setattr(translate, "_generate", lambda p, n: calls.append(p) or "No water since morning.")
    first = translate.to_english(["குடிநீர் வரவில்லை"], ["ta"])
    assert first == ["No water since morning."] and len(calls) == 1
    monkeypatch.setattr(translate, "_generate", _no_model)
    assert translate.to_english(["குடிநீர் வரவில்லை"], ["ta"]) == first  # served from disk


def test_phone_number_is_masked_before_the_model(monkeypatch):
    seen = []
    monkeypatch.setattr(translate, "_generate", lambda p, n: seen.append(p) or "ok")
    translate.to_english(["அழைக்கவும் 9876543210"], ["ta"])
    assert "9876543210" not in seen[0] and "[PHONE]" in seen[0]


@pytest.mark.slow
def test_real_gemma_translates_tamil_water_sentence(monkeypatch):
    monkeypatch.delenv("KURAL_SUMMARY_MODEL", raising=False)
    monkeypatch.setattr(translate.summary, "_model", None)
    monkeypatch.setattr(translate.summary, "_load_failed", False)
    out = translate.to_english(["எங்கள் தெருவில் மூன்று நாட்களாக குடிநீர் வரவில்லை."], ["ta"])[0]
    assert out.isascii() or sum(ord(c) > 127 for c in out) < 3
    assert "water" in out.lower()
