"""D28 hybrid: translate only when the e5 model is unsure."""
from kural.models import TRANSLATE_BELOW, HybridE5, _sha, english_training_texts
from kural.schema import load_jsonl
from kural.config import DATA_DIR


def _hybrid(conf=0.40, top2=0.45):
    h = HybridE5()
    h.conf_threshold, h.top2_threshold = conf, top2
    return h


def test_unsure_rule_uses_translate_line_and_top2():
    h = _hybrid()
    assert TRANSLATE_BELOW == 0.60
    assert h.is_unsure({"roads": 0.55, "water_supply": 0.30, "health": 0.15})      # top < 0.60
    assert not h.is_unsure({"roads": 0.70, "water_supply": 0.20, "health": 0.10})  # confident
    assert h.is_unsure({"roads": 0.50, "water_supply": 0.48})                      # 2nd >= 0.45


def test_committed_training_translations_cover_every_training_petition(monkeypatch):
    # A fresh laptop must not need Gemma to train: every training text is in the committed file.
    import kural.translate as tr
    monkeypatch.setattr(tr, "to_english", lambda *a, **k: (_ for _ in ()).throw(AssertionError("Gemma called")))
    texts = [r.text for r in load_jsonl(DATA_DIR / "generated" / "petitions.jsonl")]
    english = english_training_texts(texts)
    assert len(english) == len(texts) and all(english)


def test_missing_translation_falls_back_to_gemma(tmp_path, monkeypatch):
    import kural.translate as tr
    monkeypatch.setattr(tr, "to_english", lambda texts, langs, **k: [f"EN:{t}" for t in texts])
    f = tmp_path / "petitions_en.jsonl"
    f.write_text(f'{{"sha256": "{_sha("known")}", "english": "from file"}}\n', encoding="utf-8")
    assert english_training_texts(["known", "new one"], f) == ["from file", "EN:new one"]
