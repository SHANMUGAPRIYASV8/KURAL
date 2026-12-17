"""Text cleaning: PII masking (SPEC promise #6) and script-based language detection."""
import re
import unicodedata

# Indian mobile: optional +91 / 91 / 0 prefix, then 10 digits starting 6-9. Spaces or hyphens
# may appear anywhere between digits, e.g. "98765 43210" or "98-7654-3210".
# (?<!\d) and (?!\d) stop us matching inside a longer digit run such as a 12-digit Aadhaar.
_SEP = r"[ -]?"
PHONE_RE = re.compile(
    r"(?<!\d)(?:(?:\+91|91|0)" + _SEP + r")?[6-9]\d" + r"(?:" + _SEP + r"\d){8}(?!\d)"
)

# Aadhaar-like: 12 digits, either plain or grouped 4-4-4 with a space or hyphen.
AADHAAR_RE = re.compile(r"(?<!\d)\d{4}[ -]?\d{4}[ -]?\d{4}(?!\d)")

# Words that are common in Tamil typed in English letters.
TANGLISH_WORDS = {
    "illa", "romba", "theru", "thanni", "varala", "irukku", "pannunga",
    "vendum", "seiyunga", "enna", "naan", "ungal", "kudinga",
}


def mask_pii(text: str) -> str:
    # Aadhaar first: a 12-digit number could otherwise be partly eaten by the phone pattern.
    text = AADHAAR_RE.sub("[AADHAAR]", text)
    return PHONE_RE.sub("[PHONE]", text)


def detect_language(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    # Unicode blocks: Tamil U+0B80-0BFF, Devanagari U+0900-097F, Telugu U+0C00-0C7F.
    counts = {"ta": 0, "hi": 0, "te": 0}
    for ch in text:
        cp = ord(ch)
        if 0x0B80 <= cp <= 0x0BFF:
            counts["ta"] += 1
        elif 0x0900 <= cp <= 0x097F:
            counts["hi"] += 1
        elif 0x0C00 <= cp <= 0x0C7F:
            counts["te"] += 1
    best = max(counts, key=counts.get)
    if counts[best] > 0:
        return best  # the script with the most characters wins
    words = set(re.findall(r"[a-z]+", text.lower()))
    if words & TANGLISH_WORDS:
        return "tanglish"
    return "en"
