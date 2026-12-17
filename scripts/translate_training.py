"""Write data/generated/petitions_en.jsonl: the English translation (Gemma 3 4B, D21) of every
generated training petition, keyed by the SHA-256 of the original text. The hybrid setup (D28)
trains its second department model on these, and committing the file means a fresh laptop does
not spend minutes translating. Uses the translation cache, so re-running is fast.

Run: uv run python scripts/translate_training.py"""
import json

from kural.config import DATA_DIR
from kural.models import TRAIN_TRANSLATIONS, _sha
from kural.schema import load_jsonl
from kural.clean import detect_language, mask_pii
from kural.translate import to_english

records = load_jsonl(DATA_DIR / "generated" / "petitions.jsonl")
texts = [r.text for r in records]
english = to_english(texts, [detect_language(mask_pii(t)) for t in texts])
out = DATA_DIR / "generated" / TRAIN_TRANSLATIONS
with open(out, "w", encoding="utf-8") as f:
    for t, e in zip(texts, english):
        f.write(json.dumps({"sha256": _sha(t), "english": e}, ensure_ascii=False) + "\n")
print(f"wrote {len(texts)} translations to {out}")
