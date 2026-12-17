"""Tests for the synthetic petition generator (kural.generate)."""
import re
from collections import Counter

import pytest

from kural.config import DEPARTMENTS, URGENCY
from kural.generate import (STYLES, Incident, Facts, Item, build_full, check_incidents, write_all)
from kural.schema import load_jsonl
from kural.templates.problems import PROBLEMS
from kural.templates.slots import LANDMARKS, STREETS

# English trigger phrases from docs/URGENCY.md section 4 (Critical and High rules), as regexes.
CRITICAL_HIGH_EN = [
    r"live wire|wire fallen|wire cut|hanging wire|electric shock",
    r"fire|transformer burst|transformer blast|sparks?|smoke",
    r"sewage in drinking water|drain water (is )?mixing|dirty smelly tap water|worms in water",
    r"unconscious|fainted|heart attack|chest pain|bleeding|snake bite|ambulance not came",
    r"vomiting|diarrhoea|loose motion|cholera|fever|dengue|malaria",
    r"beating|attacked|knife|threatening to kill|child missing|kidnapped",
    r"open manhole|manhole without (a )?lid|uncovered drain|open pit",
    r"wall about to fall|building cracked|tree about to fall|tree fell|pole leaning",
    r"water entered houses|flood|stranded|waist-deep",
    r"no water|water not coming|no drinking water|tanker (did )?not came",
    r"pipe burst|pipeline leak|water wasting on road",
    r"power cut|no current|no electricity|no power",
    r"caved in|sinkhole|big pothole|deep pothole|accident",
    r"street lights? (are |is )?not working",
    r"drain (is )?overflowing|sewage|blocked drain",
    r"dog bite|dog bit|stray dog attacked",
    r"no doctor|no medicine|health centre closed|phc closed",
    r"theft|chain snatching|harass|eve teasing|drunkard",
    r"eviction notice|demolish|encroach|land grabbed",
]
CERT_EN = re.compile(r"certificate")
CERT_DEADLINE_EN = re.compile(r"last date|admission|scholarship|exam")
M1_EN = re.compile(r"(for|since) \d+ days|for a week|since last week|for many days")
M2_EN = re.compile(r"\b(child|children|kids|baby|school|elderly|old man|old woman|pregnant|"
                   r"disabled|patient|patients|hospital)\b")


def has_critical_high_trigger(text, include_m1=False):
    t = text.lower()
    if any(re.search(p, t) for p in CRITICAL_HIGH_EN):
        return True
    if CERT_EN.search(t) and CERT_DEADLINE_EN.search(t):
        return True
    return include_m1 and bool(M1_EN.search(t))


def doubled_words(text):
    """Consecutive repeated words ("near near", "the the"), ignoring case and punctuation.
    Split on spaces, because Tamil and Hindi vowel signs are not matched by the regex \\w."""
    words = [w.strip(".,;:!?()\u0964\"'").lower() for w in text.split()]
    return [a for a, b in zip(words, words[1:]) if a and a == b]


@pytest.fixture(scope="module")
def full():
    """Seed 42, 400 petitions, with the incident behind every petition."""
    return build_full(42, 400)


@pytest.fixture(scope="module")
def generated(tmp_path_factory):
    out = tmp_path_factory.mktemp("gen") / "petitions.jsonl"
    write_all(42, 400, out)
    return out, load_jsonl(out)


def test_same_seed_gives_identical_files(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    write_all(7, 400, a / "p.jsonl")
    write_all(7, 400, b / "p.jsonl")
    for name in ["p.jsonl", "multi_issue_ids.txt", "near_miss_pairs.txt"]:
        assert (a / name).read_bytes() == (b / name).read_bytes()


def test_different_seed_differs(tmp_path):
    write_all(1, 400, tmp_path / "a.jsonl")
    write_all(2, 400, tmp_path / "b.jsonl")
    assert (tmp_path / "a.jsonl").read_bytes() != (tmp_path / "b.jsonl").read_bytes()


def test_schema_and_fields(generated):
    _, recs = generated  # load_jsonl already validated every record
    assert len(recs) == 400
    assert [r.id for r in recs] == [f"gen-{i:04d}" for i in range(1, 401)]
    assert all(r.source == "generated" for r in recs)
    assert {r.language for r in recs} == set(STYLES)
    assert all(re.fullmatch(r"W(0[1-9]|1\d|20)", r.ward) for r in recs)
    assert all(r.text.strip() for r in recs)


def test_balance_and_cells(generated):
    _, recs = generated
    assert all(90 <= c <= 110 for c in Counter(r.language for r in recs).values())
    assert all(50 <= c <= 65 for c in Counter(r.department for r in recs).values())
    lv = Counter(r.urgency for r in recs)
    assert 70 <= lv["Critical"] <= 90 and 125 <= lv["High"] <= 155 and 165 <= lv["Normal"] <= 195
    cells = Counter((r.department, r.urgency, r.language) for r in recs)
    for d in DEPARTMENTS:
        for u in URGENCY:
            for s in STYLES:
                assert cells[(d, u, s)] >= 2, (d, u, s)


def test_duplicate_pairs(generated):
    _, recs = generated
    by_id = {r.id: r for r in recs}
    order = {r.id: i for i, r in enumerate(recs)}
    dups = [r for r in recs if r.dup_of]
    assert len(dups) == 40
    assert len({r.dup_of for r in dups}) == 40  # each original is used once
    cross = 0
    for r in dups:
        orig = by_id[r.dup_of]  # KeyError if it does not exist
        assert order[orig.id] < order[r.id]
        assert orig.ward == r.ward and orig.department == r.department and orig.urgency == r.urgency
        assert orig.dup_of is None and orig.text != r.text
        cross += orig.language != r.language
    assert cross == 15


def test_planted_pair_is_one_incident(full):
    """The two petitions of a planted pair describe the SAME incident: same problem, ward,
    street, landmark and facts. And the text really names that street and landmark."""
    recs, _, _, incident_of = full
    by_id = {r.id: r for r in recs}
    dups = [r for r in recs if r.dup_of]
    assert len(dups) == 40
    for r in dups:
        orig = by_id[r.dup_of]
        a, b = incident_of[orig.id], incident_of[r.id]
        assert a == b  # (ward, problem_id, street, landmark, facts) all equal
        assert a.problem_id.startswith(f"{r.department}.{r.urgency}.")
        for rec in (orig, r):
            assert STREETS[rec.language][a.street] in rec.text, rec.text
            assert LANDMARKS[rec.language][a.landmark] in rec.text, rec.text
        if orig.language == r.language:  # same language: the two phrasings must differ
            assert orig.text != r.text


def test_no_accidental_duplicates(full):
    """Every petition has its own incident, except the 40 planted pairs. No two incidents
    share (ward, problem_id, street); only the 10 near-miss pairs with another street share
    (ward, problem_id)."""
    recs, _, near_pairs, incident_of = full
    distinct = set(incident_of.values())
    assert len(distinct) == 400 - 40
    assert len({(i.ward, i.problem_id, i.street) for i in distinct}) == len(distinct)
    wp = Counter((i.ward, i.problem_id) for i in distinct)
    assert sum(c - 1 for c in wp.values()) == 10
    # and each of those repeats is a near-miss pair
    repeated = {k for k, c in wp.items() if c > 1}
    near_keys = {(incident_of[a].ward, incident_of[a].problem_id) for a, b in near_pairs
                 if incident_of[a].problem_id == incident_of[b].problem_id}
    assert repeated == near_keys


def test_check_incidents_rejects_repeats():
    facts = Facts(3, (), False)
    a = Incident(1, "roads.High.0", 2, 1, facts)
    b = Incident(1, "roads.High.0", 2, 4, facts)  # same (ward, problem, street), other landmark
    items = [Item("roads", "High", "en", 0, 0, a), Item("roads", "High", "en", 0, 1, b)]
    with pytest.raises(ValueError):
        check_incidents(items, 0)
    # two petitions sharing one incident are only allowed as a planted pair
    items = [Item("roads", "High", "en", 0, 0, a), Item("roads", "High", "ta", 0, 1, a)]
    with pytest.raises(ValueError):
        check_incidents(items, 0)


def test_sidecar_files(generated):
    out, recs = generated
    by_id = {r.id: r for r in recs}
    multi = out.parent.joinpath("multi_issue_ids.txt").read_text().split()
    assert len(multi) == 15 and all(i in by_id for i in multi)
    pairs = [line.split() for line in out.parent.joinpath("near_miss_pairs.txt").read_text().splitlines()]
    assert len(pairs) == 20
    for a, b in pairs:
        assert by_id[a].ward == by_id[b].ward and by_id[a].department == by_id[b].department
        assert by_id[a].dup_of is None and by_id[b].dup_of is None


def test_near_miss_pairs_are_different_incidents(full):
    """20 near-miss pairs: same ward and department, but another problem_id (10 pairs) or
    another street (10 pairs). They are never the same incident."""
    recs, _, near_pairs, incident_of = full
    by_id = {r.id: r for r in recs}
    assert len(near_pairs) == 20
    other_problem = other_street = 0
    for a, b in near_pairs:
        ia, ib = incident_of[a], incident_of[b]
        assert by_id[a].ward == by_id[b].ward and by_id[a].department == by_id[b].department
        assert ia != ib
        assert ia.problem_id != ib.problem_id or ia.street != ib.street
        other_problem += ia.problem_id != ib.problem_id
        other_street += ia.street != ib.street
        assert by_id[a].dup_of is None and by_id[b].dup_of is None
    assert (other_problem, other_street) == (10, 10)


def test_every_cell_has_four_problems_with_two_phrasings():
    """Variety: 4 distinct problems per department x level, 2 phrasings per style, and both
    phrasings of a problem carry the same slots (so they say the same thing)."""
    assert len(PROBLEMS) == 21
    for (dept, level), problems in PROBLEMS.items():
        assert len(problems) >= 4, (dept, level)
        for i, p in enumerate(problems):
            for style in STYLES:
                phrasings = p[style]
                assert len(phrasings) >= 2 and len(set(phrasings)) == len(phrasings)
                for t in phrasings:
                    assert "{st}" in t and "{lm}" in t, (dept, level, i, style, t)
                assert len({"{n}" in t for t in phrasings}) == 1, (dept, level, i, style)
            assert len({"{n}" in p[s][0] for s in STYLES}) == 1, (dept, level, i)


def test_generated_data_uses_all_problems(full):
    recs, _, _, incident_of = full
    used = {}
    for r in recs:
        used.setdefault((r.department, r.urgency), set()).add(incident_of[r.id].problem_id)
    for key in PROBLEMS:
        assert len(used[key]) >= 4, (key, used[key])


def test_no_doubled_words(full):
    """No "near near" or "the the" in any template or generated text (a slot typo)."""
    recs, _, _, _ = full
    for r in recs:
        assert not doubled_words(r.text), r.text
    for problems in PROBLEMS.values():
        for p in problems:
            for style in STYLES:
                for t in p[style]:
                    filled = t.format(st=STREETS[style][0], lm=LANDMARKS[style][0], n=3)
                    assert not doubled_words(filled), filled


def test_normal_english_has_no_triggers(generated):
    _, recs = generated
    normal_en = [r for r in recs if r.language == "en" and r.urgency == "Normal"]
    assert len(normal_en) >= 20
    for r in normal_en:
        assert not has_critical_high_trigger(r.text, include_m1=True), r.text
        assert not M2_EN.search(r.text.lower()), r.text
        # U14 needs "dark", "unsafe" or "whole street" together with street lights
        assert not re.search(r"dark|unsafe|whole street|many people|every house", r.text.lower()), r.text


def test_critical_high_english_have_a_trigger(generated):
    _, recs = generated
    for r in recs:
        if r.language == "en" and r.urgency in ("Critical", "High"):
            assert has_critical_high_trigger(r.text, include_m1=True), r.text


def test_fake_numbers_present(generated):
    _, recs = generated
    with_numbers = [r for r in recs if re.search(r"\d{10}|\d{4} \d{4} \d{4}", r.text)]
    assert 12 <= len(with_numbers) <= 28  # about 5% of 400
