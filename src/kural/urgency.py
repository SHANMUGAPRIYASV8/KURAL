"""Urgency rule engine (docs/URGENCY.md, decisions D4 and D16).

The classifier gives a level. These keyword rules can only RAISE it, never lower it, because a
missed emergency costs more than a false alarm (D4). Every label gets a one-line reason.

    apply_rules(text, department, model_level) -> {"level", "reason", "fired"}

Run `uv run python -m kural.urgency --check data/generated/petitions.jsonl` for the
development check on template data.
"""
import argparse
import itertools
import re
import unicodedata
from collections import defaultdict

from kural import rules_data as data

# Higher number = more urgent. Used to compare levels.
RANK = {"Normal": 0, "High": 1, "Critical": 2}

# Latin-script languages get word-boundary regexes; Tamil and Devanagari get substring checks
# (those scripts have no spaces-and-case word edges that a regex \b handles well).
WORD_LANGS = ("en", "tanglish")
SUBSTRING_LANGS = ("ta", "hi")


def normalise(text: str) -> str:
    """Unicode NFC, lowercase Latin letters, single spaces."""
    text = unicodedata.normalize("NFC", text).lower()
    return re.sub(r"\s+", " ", text).strip()


# ---------------------------------------------------------------------------------------
# Building matchers from rules_data (done once, when this module is imported)
# ---------------------------------------------------------------------------------------

def _expand_variants(phrase: str) -> list:
    """'kambi arunthu/arundhu' -> ['kambi arunthu', 'kambi arundhu']. One "/" word per slot."""
    slots = [word.split("/") for word in phrase.split()]
    return [" ".join(combo) for combo in itertools.product(*slots)]


def _word_regex(phrase: str):
    """Compile an English / Tanglish pattern into regexes that match on word boundaries."""
    open_end = phrase.endswith("*")  # trailing "*": the last word may carry a suffix
    phrase = phrase.rstrip("*")
    regexes = []
    for form in _expand_variants(phrase):
        body = r"\s+".join(re.escape(word) for word in form.split())
        regexes.append(re.compile(r"\b" + body + ("" if open_end else r"\b")))
    return regexes


class _Group:
    """One set of patterns (all languages). Matches if any pattern matches the text."""

    def __init__(self, patterns_by_lang: dict):
        self.regexes = []     # for en / tanglish
        self.substrings = []  # for ta / hi
        for lang, patterns in patterns_by_lang.items():
            for pattern in patterns:
                if lang in WORD_LANGS:
                    self.regexes.extend(_word_regex(normalise(pattern)))
                elif lang in SUBSTRING_LANGS:
                    self.substrings.append(normalise(pattern))

    def matches(self, text: str, masked_text: str) -> bool:
        if any(rx.search(text) for rx in self.regexes):
            return True
        return any(s in masked_text for s in self.substrings)


class _Rule:
    def __init__(self, spec: dict):
        self.id = spec["id"]
        self.level = spec["level"]
        self.reason = spec["reason"]
        self.suppressed_by = spec.get("suppressed_by", [])
        # "any" rules have one group; "all" rules (A + B) need every group to match.
        group_specs = spec["all"] if "all" in spec else [spec["any"]]
        self.groups = [_Group(g) for g in group_specs]

    def fires(self, text: str, masked_text: str) -> bool:
        return all(g.matches(text, masked_text) for g in self.groups)


_MASKED = [normalise(w) for w in data.MASKED_WORDS]
# List order is rule id order (U1..U21), which is also the tie-break order (lowest id wins).
_RULES = [_Rule(spec) for spec in data.RULES]
_M2_GROUP = _Group(data.M2_CUES)


# ---------------------------------------------------------------------------------------
# M1: duration of 2 days or more
# ---------------------------------------------------------------------------------------

def _build_duration_regexes():
    """Regexes for 'NUMBER + unit' per language, plus the fixed phrases. Hours never match."""
    numbered = []
    for lang in data.NUMBER_WORDS:
        words = sorted(data.NUMBER_WORDS[lang], key=len, reverse=True)  # longest first
        number = r"(\d+|" + "|".join(re.escape(normalise(w)) for w in words) + r")"
        units = "|".join(re.escape(normalise(u)) for u in data.NUMBER_UNITS[lang])
        if lang in WORD_LANGS:
            # "3 days", "three more days", "naalu naala"; \b stops matches inside other words.
            rx = r"\b" + number + r"\s+(?:more\s+)?(?:" + units + r")\b"
        else:
            # Tamil / Hindi: the number must not be glued to a preceding letter.
            rx = r"(?<![ऀ-ॿ஀-௿])" + number + r"\s*(?:" + units + ")"
        numbered.append((lang, re.compile(rx), data.NUMBER_WORDS[lang]))
    fixed = []
    for lang, phrases in data.FIXED_PHRASES.items():
        for phrase in phrases:
            if lang in WORD_LANGS:
                fixed.extend(_word_regex(phrase))
            else:
                fixed.append(re.compile(re.escape(normalise(phrase))))
    return numbered, fixed


_NUMBERED, _FIXED = _build_duration_regexes()


def _has_long_duration(text: str) -> bool:
    for fixed in _FIXED:
        if fixed.search(text):
            return True
    for lang, rx, words in _NUMBERED:
        for m in rx.finditer(text):
            token = m.group(1)
            value = int(token) if token.isdigit() else words.get(token, 0)
            if value < 2:
                continue  # "1 days" typo or a word we do not know: not a duration of 2+
            if lang in WORD_LANGS:
                # "within 3 days" asks for a deadline; it does not describe a long outage.
                before = text[:m.start()].split()
                if before and before[-1] in data.EN_NOT_DURATION_BEFORE:
                    continue
            return True
    return False


# ---------------------------------------------------------------------------------------
# The main function
# ---------------------------------------------------------------------------------------

def apply_rules(text: str, department: str, model_level: str) -> dict:
    """Return {"level", "reason", "fired"}. The level is never lower than model_level."""
    if model_level not in RANK:
        raise ValueError(f"unknown urgency level: {model_level!r}")

    clean = normalise(text)
    # Hindi "दस्तावेज़" (document) contains "दस्त" (diarrhoea): blank such words for the
    # substring match.
    masked = clean
    for word in _MASKED:
        masked = masked.replace(word, " ")

    # Candidates: (rank, order, id, reason). Order = position in the list, so U1..U21 come
    # first, then M1, then M2.
    # We check every language's patterns whatever the detected language, because petitions mix
    # languages ("Veetukkulla vellam" next to an English sentence).
    candidates = []
    fired = []
    for order, rule in enumerate(_RULES):
        if rule.fires(clean, masked):
            fired.append(rule.id)
            candidates.append((RANK[rule.level], order, rule.id, rule.reason))
    # Drop rules that another rule overrides (U17 when U5 fired).
    for rule in _RULES:
        if rule.id in fired and any(s in fired for s in rule.suppressed_by):
            fired.remove(rule.id)
            candidates = [c for c in candidates if c[2] != rule.id]

    # M1: long duration, essential-service departments only. It raises Normal to High.
    if department in data.M1_DEPARTMENTS and _has_long_duration(clean):
        fired.append("M1")
        candidates.append((RANK["High"], len(_RULES), "M1", data.M1_REASON))

    # M2: vulnerable person. Raises Normal to High only, never Critical.
    m2_fired = _M2_GROUP.matches(clean, masked)
    if m2_fired:
        fired.append("M2")
        candidates.append((RANK["High"], len(_RULES) + 1, "M2", data.M2_ALONE_REASON))

    if not candidates:
        return {"level": model_level,
                "reason": f"Model judged this {model_level}; no rule matched",
                "fired": []}

    # Highest level wins; on a tie the earliest rule in the list (lowest id) wins.
    best = min(candidates, key=lambda c: (-c[0], c[1]))
    rules_rank, _, best_id, best_reason = best

    # The final level is the higher of the model and the rules: only ever raised.
    final_rank = max(rules_rank, RANK[model_level])
    level = [name for name, r in RANK.items() if r == final_rank][0]

    if rules_rank < RANK[model_level]:
        # The model is already more urgent than any rule. Say so rather than show a rule
        # reason that sounds milder than the label. ASSUMPTION: this wording (not in URGENCY.md).
        reason = f"Model judged this {model_level}; rule matched: {best_reason}"
    elif m2_fired and best_id != "M2" and rules_rank >= RANK["High"]:
        reason = best_reason + data.M2_SUFFIX
    else:
        reason = best_reason
    return {"level": level, "reason": reason, "fired": fired}


# ---------------------------------------------------------------------------------------
# Development check on template data
# ---------------------------------------------------------------------------------------

def check(path: str) -> None:
    import json
    # Per style: [critical/high count, rules reached labelled level, normal count, false alarms]
    stats = defaultdict(lambda: [0, 0, 0, 0])
    with open(path, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            # Rules alone: pretend the model said Normal, so the result shows only what rules do.
            result = apply_rules(row["text"], row["department"], "Normal")
            for key in (row["language"], "ALL"):
                s = stats[key]
                if row["urgency"] == "Normal":
                    s[2] += 1
                    if result["level"] != "Normal":
                        s[3] += 1
                else:
                    s[0] += 1
                    if RANK[result["level"]] >= RANK[row["urgency"]]:
                        s[1] += 1
    print("WARNING: development numbers on TEMPLATE data written with the same keyword lists.")
    print("They are not accuracy results; do not put them in the deck or README.")
    print(f"{'style':<10}{'Crit/High':>10}{'rule recall':>13}{'Normal':>8}{'false alarms':>14}")
    for key in sorted(stats, key=lambda k: (k == "ALL", k)):
        n_ch, hit, n_norm, fa = stats[key]
        recall = f"{100 * hit / n_ch:.1f}%" if n_ch else "n/a"
        print(f"{key:<10}{n_ch:>10}{recall:>13}{n_norm:>8}{fa:>14}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Urgency rule engine")
    parser.add_argument("--check", metavar="JSONL", help="print rule recall and false alarms")
    args = parser.parse_args()
    if args.check:
        check(args.check)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
