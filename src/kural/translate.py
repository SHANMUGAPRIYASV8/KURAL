"""Translate petitions to English with the local Gemma model (the "translate-first" ablation row).

The deck promised IndicTrans2, but that model is gated on Hugging Face (login + terms), so we
use the summary model we already have (D21, mlx-lm, read from the repo cache, no network) as the
translator and label the row honestly: "Translate-first (Gemma 3 4B as translator)".

NOTE: unlike IndicTrans2, Gemma can read Tanglish (Tamil in English letters). How well it does
is recorded in the eval report, not assumed here.
"""
import hashlib

from kural import summary
from kural.clean import mask_pii
from kural.config import CACHE_DIR

CACHE_ROOT = CACHE_DIR / "translations"   # one small .txt per (model, masked text); tests point elsewhere
MAX_TOKENS_CAP = 300                      # ASSUMPTION: petitions are short; longer output is cut
PROMPT = ("Translate this citizen petition into English. Output only the translation.\n\n"
          "Petition: {text}")


def _cache_path(model_name: str, masked: str):
    key = hashlib.sha256((model_name + "\n" + masked).encode("utf-8")).hexdigest()
    return CACHE_ROOT / f"{key}.txt"


def _generate(prompt: str, max_tokens: int) -> str:
    """Run Gemma greedily on one prompt. The model is loaded by the summary module's loader."""
    from mlx_lm import generate
    loaded = summary._load()
    if loaded is None:
        raise RuntimeError("Gemma model not available (is mlx-lm installed and the model cached?)")
    model, tokenizer, _ = loaded
    chat = tokenizer.apply_chat_template([{"role": "user", "content": prompt}],
                                         add_generation_prompt=True, tokenize=False)
    return generate(model, tokenizer, prompt=chat, max_tokens=max_tokens)  # default sampler = greedy


def _clean(raw: str) -> str:
    """Drop quotes and a leading 'Translation:' label the model sometimes adds."""
    text = " ".join(raw.split()).strip(" \"'`*“”")
    for label in ("Translation:", "English translation:", "English:"):
        if text.lower().startswith(label.lower()):
            text = text[len(label):].strip()
    return text


def to_english(texts: list[str], languages: list[str], use_cache: bool = True) -> list[str]:
    """English version of every text. "en" passes through untouched; every other language
    (ta, hi, ta_mixed, tanglish, te) is translated. PII is masked BEFORE the model sees it.
    use_cache=False ignores saved translations (latency tests need the real cost)."""
    summary.enable_default_model()  # selects Gemma unless KURAL_SUMMARY_MODEL is set explicitly
    model_name = summary._model_id() or summary.DEFAULT_MODEL
    out = []
    for text, lang in zip(texts, languages):
        if lang == "en":
            out.append(text)
            continue
        masked = mask_pii(text)
        path = _cache_path(model_name, masked)
        if use_cache and path.exists():
            out.append(path.read_text(encoding="utf-8"))
            continue
        # About 1.5 x the input length in tokens; characters/2 is a rough stand-in for that.
        # ASSUMPTION: crude estimate, but the cap keeps a runaway generation short.
        max_tokens = min(MAX_TOKENS_CAP, max(40, int(len(masked) / 2 * 1.5)))
        english = _clean(_generate(PROMPT.format(text=masked), max_tokens))
        if use_cache:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(english, encoding="utf-8")
        out.append(english)
    return out
