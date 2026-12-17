"""One-line English summary of a petition (SPEC promise 3).

Only the fallback exists so far (decision D13): English petitions get their first sentence,
other languages get an English template built from our own outputs (department, urgency,
urgency reason). A local LLM (mlx-lm) will be plugged in at _llm_summary.
"""
import re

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


def _llm_summary(text: str, language: str, department: str, urgency: str):
    """HOOK for the local LLM summary (D13, mlx-lm). Another task fills this in.
    Return an English one-line summary string, or None to use the fallback below."""
    return None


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
    """Return (summary, method); method is "llm", "first_sentence" or "template"."""
    llm = _llm_summary(text, language, department, urgency)
    if llm:
        return llm, "llm"
    if language == "en":
        sentence = _first_sentence(text)
        if sentence:
            return sentence, "first_sentence"
    return _template(department, urgency, urgency_reason), "template"
