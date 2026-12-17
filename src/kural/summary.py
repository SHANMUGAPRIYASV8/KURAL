"""One-line English summary of a petition (SPEC promise 3).

Only the fallback exists so far (decision D13): English petitions get their first sentence,
other languages get an English template built from our own outputs (department, urgency,
urgency reason). A local LLM (mlx-lm) is used when KURAL_SUMMARY_MODEL names a model; the pipeline turns
the D21 model on by default when it is in the cache (KURAL_SUMMARY_MODEL=off disables it).
"""
import os
import re
import time
from pathlib import Path

MAX_WORDS = 20

# Salutations at the start of a petition: "Respected Sir,", "Dear sir/madam,", "To the Commissioner,".
_SALUTATION = re.compile(
    r"^\s*(?:(?:respected|dear|hon'?ble|honourable)\s+(?:sir|madam|sir\s*/\s*madam|sir\s+or\s+madam"
    r"|sir\s*,?\s*madam)(?:\s+ji)?|sir\s*/\s*madam|sir|madam|to\s+the\s+[a-z ]{3,40})\s*[,:;.\-]*\s*",
    re.IGNORECASE,
)
# A sentence ends at . ? ! or the Hindi danda, followed by a space or the end.
_SENTENCE_END = re.compile(r"(?<=[.?!।])\s+")

_DEPT_NAME = {
    "water_supply": "Water supply", "roads": "Roads", "electricity": "Electricity",
    "sanitation": "Sanitation", "health": "Health", "police": "Police", "revenue": "Revenue",
}


# --- Local LLM summary (D13) -------------------------------------------------------------
# Used only when mlx-lm is installed AND the env var KURAL_SUMMARY_MODEL names a model
# (e.g. "mlx-community/gemma-3-4b-it-4bit"). Otherwise summarise() uses the fallback below,
# so tests and non-Apple machines work unchanged.
TIME_LIMIT_S = 5.0   # ASSUMPTION: generous cap; a slower call is dropped and the fallback is used
MAX_NEW_TOKENS = 40
_LANG_NAME = {"en": "English", "ta": "Tamil", "hi": "Hindi", "tanglish": "Tanglish (Tamil in English letters)",
              "te": "Telugu"}

_model = None            # (model, tokenizer, name), loaded once on first use
_load_failed = False


DEFAULT_MODEL = "mlx-community/gemma-3-4b-it-4bit"  # D21


def _model_id():
    """Model named by KURAL_SUMMARY_MODEL; "off" (or empty) means no model."""
    name = os.environ.get("KURAL_SUMMARY_MODEL", "").strip()
    return "" if name.lower() == "off" else name


def local_model_path(name: str):
    """Folder of an already-downloaded model inside the repo cache, or None.
    Loading from this folder never touches the network (the demo must work with Wi-Fi off)."""
    if os.path.isdir(name):
        return Path(name)
    import kural.config  # noqa: F401  makes sure HF_HOME points into the repo
    hub = Path(os.environ["HF_HOME"]) / "hub" / ("models--" + name.replace("/", "--")) / "snapshots"
    for snap in sorted(hub.glob("*")) if hub.is_dir() else []:
        if (snap / "config.json").exists():
            return snap
    return None


def enable_default_model() -> bool:
    """Turn the summary model on by default when it can work: KURAL_SUMMARY_MODEL is unset,
    mlx-lm imports, and the model folder exists in the repo cache. An explicit value
    (a model id, or "off") is never overridden. Returns True if a model is now selected."""
    if "KURAL_SUMMARY_MODEL" not in os.environ:
        try:
            import mlx_lm  # noqa: F401
        except Exception:
            return False
        if local_model_path(DEFAULT_MODEL) is not None:
            os.environ["KURAL_SUMMARY_MODEL"] = DEFAULT_MODEL
    return bool(_model_id())


def _load():
    """Load the model once. Returns (model, tokenizer, name) or None if it cannot be used."""
    global _model, _load_failed
    if _model is not None or _load_failed:
        return _model
    name = _model_id()
    if not name:
        return None
    try:
        path = local_model_path(name)  # local folder only: never download at demo time
        if path is None:
            raise FileNotFoundError(name)
        from mlx_lm import load
        model, tokenizer = load(str(path))
        _model = (model, tokenizer, name)
    except Exception:  # missing mlx-lm, no weights, not Apple Silicon...
        _load_failed = True
    return _model


def warm_up() -> bool:
    """Load the model and run one tiny generation so the first real petition is not slow."""
    if _load() is None:
        return False
    _llm_summary("Water pipe is leaking near the bus stand.", "en", "water_supply", "Normal")
    return True


def _build_prompt(text: str, language: str, department: str, urgency: str) -> str:
    return (
        f"The petition below is written in {_LANG_NAME.get(language, language)}. "
        f"It was filed with the {department.replace('_', ' ')} department.\n"
        "Write ONE English sentence of at most 20 words that states the problem and the place. "
        "Do not include names or numbers. Do not add facts that are not in the petition. "
        "Reply with the sentence only.\n\n"
        f"Petition: {text}"
    )


def _generate(prompt: str):
    """Run the model on one prompt (greedy decoding). Returns raw text, or None if too slow."""
    from mlx_lm import stream_generate
    model, tokenizer, _ = _model
    chat = tokenizer.apply_chat_template([{"role": "user", "content": prompt}],
                                         add_generation_prompt=True, tokenize=False)
    start = time.perf_counter()
    pieces = []
    for step in stream_generate(model, tokenizer, chat, max_tokens=MAX_NEW_TOKENS):
        pieces.append(step.text)
        if time.perf_counter() - start > TIME_LIMIT_S:
            return None
    return "".join(pieces)


def _clean(raw: str) -> str:
    """Make model output one tidy sentence: strip prefixes and quotes, keep the first sentence."""
    text = " ".join(raw.split()).strip(" \"'`*“”‘’")  # quotes first, so a prefix inside them is seen
    text = re.sub(r"^(?:summary|english summary|one[- ]line summary)\s*[:\-]\s*", "", text, flags=re.I)
    text = text.strip(" \"'`*“”‘’")
    text = _SENTENCE_END.split(text, maxsplit=1)[0].strip(" \"'`*“”‘’")
    words = text.split()
    if len(words) > MAX_WORDS:
        text = " ".join(words[:MAX_WORDS]) + "..."
    return text


def _llm_summary(text: str, language: str, department: str, urgency: str):
    """English one-line summary from the local model, or None (then the fallback is used)."""
    if not _model_id():
        return None
    try:
        loaded = _load()
        if loaded is None:
            return None
        raw = _generate(_build_prompt(text, language, department, urgency))
        if not raw:
            return None
        return _clean(raw) or None
    except Exception:
        return None


def _method_name() -> str:
    return "llm:" + _model_id().split("/")[-1]


def _first_sentence(text: str) -> str:
    text = " ".join(text.split())  # collapse newlines and repeated spaces
    # Strip salutations; twice, in case of "Respected Sir, To the Commissioner,".
    for _ in range(2):
        text = _SALUTATION.sub("", text, count=1)
    sentence = _SENTENCE_END.split(text.strip(), maxsplit=1)[0].strip()
    words = sentence.split()
    if len(words) > MAX_WORDS:
        sentence = " ".join(words[:MAX_WORDS]) + "..."
    return sentence


def _template(department: str, urgency: str, urgency_reason: str) -> str:
    head = f"{_DEPT_NAME.get(department, department)} complaint ({urgency})"
    # When no rule fired the reason is only "Model judged this ...": it adds nothing here.
    if urgency_reason and not urgency_reason.startswith("Model judged"):
        return f"{head}: {urgency_reason}"
    return head


def summarise(text: str, language: str, department: str, urgency: str,
              urgency_reason: str = "") -> tuple[str, str]:
    """Return (summary, method); method is "llm:<model>", "first_sentence" or "template"."""
    llm = _llm_summary(text, language, department, urgency)
    if llm:
        return llm, _method_name()
    if language == "en":
        sentence = _first_sentence(text)
        if sentence:
            return sentence, "first_sentence"
    return _template(department, urgency, urgency_reason), "template"
