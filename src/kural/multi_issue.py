"""Two-problem detection (SPEC promise 5, second half).

Idea: a petition that complains about two different things ("no water ... also garbage is piling
up") has sentences that point to two different departments. We cut the masked text into
fragments, classify each fragment with the SAME fitted department classifier, and call the
petition "two problems" when at least two fragments with DIFFERENT top departments are each
confident (probability >= p_sent). p_sent is tuned by scripts/tune_needs_human.py.

Plain functions only: split_fragments (text -> pieces), fragment_predictions (pieces -> top
department and probability each), two_problem_departments (the decision rule).
"""
import re

# Sentence ends: full stop, ! ?, the Devanagari danda (।, and ॥) and line breaks.
_SENTENCE_END = re.compile(r"[.!?।॥\n]+")
# Optional extra cut points inside a sentence. Only used if the tuning script shows it helps.
_CLAUSE_WORDS = re.compile(r"\s(?:and also|also|மேலும்|और)\s")

MIN_WORDS = 4  # shorter fragments ("Please help.") carry no problem of their own


def split_fragments(text: str, split_clauses: bool = False) -> list[str]:
    """Cut text into fragments of at least MIN_WORDS words. split_clauses=True also cuts at
    ' and also ' / ' also ' / 'மேலும்' / 'और'."""
    pieces = _SENTENCE_END.split(text)
    if split_clauses:
        pieces = [p for piece in pieces for p in _CLAUSE_WORDS.split(piece)]
    return [p.strip() for p in pieces if len(p.split()) >= MIN_WORDS]


def fragment_predictions(setup, text: str, split_clauses: bool = False) -> list[tuple[str, float]]:
    """(top department, its probability) for each fragment. All fragments are embedded in one
    batch call, so latency grows by one embedding pass, not one per fragment. Fewer than two
    fragments means there is nothing to compare, so no model call is made."""
    fragments = split_fragments(text, split_clauses)
    if len(fragments) < 2:
        return []
    proba = setup.dept_model.predict_proba(setup.embed(fragments))
    classes = setup.dept_model.classes_
    return [(str(classes[row.argmax()]), float(row.max())) for row in proba]


def two_problem_departments(whole_dept: str, frags: list[tuple[str, float]], p_sent: float):
    """Return (dept_a, dept_b, prob_b) if the petition looks like two problems, else None.
    dept_a is the whole-petition department; dept_b is the most confident confident fragment
    department that differs from it. The rule needs two distinct departments among the
    fragments with probability >= p_sent (so a lone confident fragment is not enough)."""
    confident = {}  # department -> best probability among its confident fragments
    for dept, p in frags:
        if p >= p_sent:
            confident[dept] = max(p, confident.get(dept, 0.0))
    if len(confident) < 2:
        return None
    others = {d: p for d, p in confident.items() if d != whole_dept}
    dept_b = max(others, key=others.get)
    return whole_dept, dept_b, others[dept_b]
