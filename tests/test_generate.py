"""Tests for the synthetic petition generator (kural.generate)."""
import re
from collections import Counter

import pytest

from kural.config import DEPARTMENTS, URGENCY
from kural.generate import STYLES, write_all
from kural.schema import load_jsonl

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
