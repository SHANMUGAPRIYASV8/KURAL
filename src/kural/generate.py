"""Seeded generator for the synthetic training petitions (milestone M1, deck promise #8).

Run:  uv run python -m kural.generate --seed 42 --n 400 --out data/generated/petitions.jsonl

WARNING (TODO(verify)): the Tamil, Hindi and Tanglish template text was written by Claude,
not by a native speaker, and needs a native-speaker check before we claim it is realistic.
Template data is also much easier than real petitions: the same few sentence shapes repeat,
so models score higher on it than on real text. That is why the 80-petition test set is
hand-written by teammates and never comes from this generator (D6).

The central idea is the INCIDENT. An incident is one real-world event:
    (ward, problem_id, street, landmark, facts)
where facts are the small details (how many days, who is affected). Every petition is written
from exactly one incident, so:
  * a planted duplicate pair = two petitions written from the SAME incident, with different
    wording (and in a different language for the 15 cross-language pairs);
  * every other petition gets its OWN incident, and no two incidents may share
    (ward, problem_id, street), so there are no accidental duplicates (checked in
    check_incidents, which raises ValueError, and again in tests/test_generate.py);
  * a near-miss pair = two petitions from two DIFFERENT incidents in the same ward and
    department that look alike: one pair member has another problem_id, or another street.

What it makes (n = 400 by default):
  * 4 language styles (en, ta, hi, tanglish) spread evenly; no Telugu (D10 condition not met).
  * 7 departments, urgency mix about 20% Critical / 35% High / 45% Normal.
  * every department x level x style cell has at least 2 petitions, and every department x
    level cell uses all 4 of its problems (the problems and their 2 phrasings per style are
    in templates/problems.py).
  * 40 planted duplicate pairs (15 cross-language, 25 same-language). The later petition has
    dup_of = the earlier id; same incident, so same ward, department, urgency, street, landmark.
  * 20 near-miss pairs (dup_of stays null): 10 with another problem_id, 10 with another street.
  * 15 two-problem petitions, labelled with the FIRST problem's department and urgency.
  * about 5% of petitions carry a fake phone or Aadhaar-style number, to exercise masking.
All randomness comes from one random.Random(seed), so the same seed gives the same bytes.
"""
import argparse
import random
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from kural.config import DEPARTMENTS, URGENCY
from kural.schema import Petition, save_jsonl
from kural.templates.extras import (AADHAAR_SENTENCES, CLOSERS, CONNECTORS, DURATION_EXTRAS,
                                    NORMAL_EXTRAS, OPENERS, PHONE_SENTENCES, URGENT_EXTRAS)
from kural.templates.problems import PROBLEMS, PROBLEMS_PER_CELL, problem_id
from kural.templates.slots import LANDMARKS, STREETS

STYLES = ["en", "ta", "hi", "tanglish"]  # the "language" field of each record
N_WARDS = 20
N_STREETS = len(STREETS["en"])
N_LANDMARKS = len(LANDMARKS["en"])
N_DUP_PAIRS = 40
N_CROSS_PAIRS = 15
N_NEAR_MISS = 20  # half have another problem_id, half have another street
N_MULTI = 15
PII_SHARE = 0.05  # share of petitions that get a fake phone / Aadhaar number
URGENCY_SHARE = {"Critical": 0.20, "High": 0.35, "Normal": 0.45}
# URGENCY.md M1 raises a long-running essential service to High, so only these get a duration line.
ESSENTIAL = {"water_supply", "electricity", "sanitation"}
# The 15 cross-language pair types (earlier/later is decided later by position in the file).
CROSS_TYPES = ([("ta", "en")] * 4 + [("tanglish", "en")] * 4 + [("hi", "en")] * 3
               + [("ta", "tanglish")] * 2 + [("hi", "tanglish"), ("ta", "hi")])


@dataclass(frozen=True)
class Facts:
    """The small details of an incident. Every petition about the incident repeats them."""
    n: int  # a number of days or times; used only by templates that contain {n}
    extras: tuple  # indices into URGENT_EXTRAS / NORMAL_EXTRAS: who is affected, what was tried
    duration: bool  # add the "it has been like this for n days" sentence (High, essential dept)


@dataclass(frozen=True)
class Incident:
    """One real-world event. Frozen, so two incidents are equal only if every field matches."""
    ward: int  # 1..20
    problem_id: str  # "<department>.<level>.<index>", see templates/problems.py
    street: int  # index into STREETS (same order in all four styles)
    landmark: int  # index into LANDMARKS
    facts: Facts


@dataclass
class Item:
    """One petition before its text is written."""
    dept: str
    level: str
    style: str
    problem: int  # which of the 4 problems in PROBLEMS[(dept, level)]
    phrasing: int  # 0 or 1: which of the 2 phrasings of that problem
    incident: Incident
    role: str = "single"  # single | dup | near | multi
    group: int = -1  # items of one dup/near pair share a group number
    second: Optional[tuple] = None  # multi-issue only: (dept2, problem2, phrasing2)


class IncidentBook:
    """Creates incidents and remembers them, so that none is ever repeated.

    Rules enforced here:
      * no two incidents share (ward, problem_id, street);
      * no two incidents share (ward, problem_id) at all, except the 10 "another street"
        near-miss pairs, which exist exactly to test that case (allow_same_problem=True).
    The second rule is stricter than the first on purpose: two petitions about the same kind
    of problem in one ward would read almost the same, and we do not want accidental look-alikes.
    """

    def __init__(self, rng):
        self.rng = rng
        self.incidents = []
        self.keys = set()  # (ward, problem_id, street)
        self.ward_problems = set()  # (ward, problem_id)
        self.problem_use = Counter()  # problem_id -> number of incidents, to spread problems evenly

    def pick_problem(self, dept, level):
        """The least-used problem of the cell (random among ties), so all 4 get used."""
        counts = [(self.problem_use[problem_id(dept, level, i)], self.rng.random(), i)
                  for i in range(PROBLEMS_PER_CELL)]
        return min(counts)[2]

    def is_free(self, ward, pid, street, allow_same_problem=False):
        if (ward, pid, street) in self.keys:
            return False
        return allow_same_problem or (ward, pid) not in self.ward_problems

    def make_facts(self, dept, level, problem):
        n = self.rng.randint(3, 9)
        pool = NORMAL_EXTRAS if level == "Normal" else URGENT_EXTRAS
        extras = tuple(sorted(self.rng.sample(range(len(pool["en"])),
                                              self.rng.choice([0, 0, 1, 1, 2]))))
        template = PROBLEMS[(dept, level)][problem]["en"][0]
        duration = (level == "High" and dept in ESSENTIAL and "{n}" not in template
                    and self.rng.random() < 0.3)
        return Facts(n, extras, duration)

    def add(self, dept, level, problem, ward, street, landmark, allow_same_problem=False):
        pid = problem_id(dept, level, problem)
        if not self.is_free(ward, pid, street, allow_same_problem):
            raise ValueError(f"incident ({ward}, {pid}, street {street}) already exists")
        inc = Incident(ward, pid, street, landmark, self.make_facts(dept, level, problem))
        self.incidents.append(inc)
        self.keys.add((ward, pid, street))
        self.ward_problems.add((ward, pid))
        self.problem_use[pid] += 1
        return inc

    def new(self, dept, level, problem=None):
        """A fresh incident with a random free place. problem=None picks the least-used one."""
        if problem is None:
            problem = self.pick_problem(dept, level)
        pid = problem_id(dept, level, problem)
        for _ in range(1000):
            ward, street = self.rng.randint(1, N_WARDS), self.rng.randrange(N_STREETS)
            if self.is_free(ward, pid, street):
                return self.add(dept, level, problem, ward, street, self.rng.randrange(N_LANDMARKS))
        raise ValueError(f"no free place left for problem {pid}")


def check_incidents(items, same_street_pairs):
    """Raise ValueError if the incidents are not all different (no accidental duplicates).

    The checks, over the DISTINCT incidents used by the items:
      1. no two share (ward, problem_id, street);
      2. no two share (ward, problem_id), except the `same_street_pairs` near-miss pairs
         (one shared (ward, problem_id) each).
    Items that share an incident must be a planted duplicate pair (exactly 2 items, role "dup").
    """
    by_incident = {}
    for it in items:
        by_incident.setdefault(it.incident, []).append(it)
    for inc, members in by_incident.items():
        if len(members) > 1 and not (len(members) == 2 and all(m.role == "dup" for m in members)):
            raise ValueError(f"incident {inc} is shared by {len(members)} petitions that are "
                             f"not a planted pair")
    keys = Counter((i.ward, i.problem_id, i.street) for i in by_incident)
    if any(c > 1 for c in keys.values()):
        raise ValueError("two incidents share (ward, problem_id, street)")
    wp = Counter((i.ward, i.problem_id) for i in by_incident)
    repeated = sum(c - 1 for c in wp.values())
    if repeated != same_street_pairs:
        raise ValueError(f"{repeated} incidents repeat a (ward, problem_id); only the "
                         f"{same_street_pairs} near-miss pairs may")


class Planner:
    """Chooses (department, level, style) cells so the totals stay balanced.

    Greedy: each new petition goes to the cell whose style, department and level are furthest
    below their targets. A little random noise breaks ties, using the seeded rng.
    """

    def __init__(self, rng, n):
        self.rng = rng
        self.t_style = n / len(STYLES)
        self.t_dept = n / len(DEPARTMENTS)
        self.t_level = {lv: URGENCY_SHARE[lv] * n for lv in URGENCY}
        self.c_style, self.c_dept, self.c_level, self.c_cell = Counter(), Counter(), Counter(), Counter()

    def add(self, dept, level, style, k=1):
        self.c_style[style] += k
        self.c_dept[dept] += k
        self.c_level[level] += k
        self.c_cell[(dept, level, style)] += k

    def pick(self, styles, other_style=None):
        """Best (dept, level, style) with style in `styles`. other_style: second record's style."""
        best, best_score = None, None
        for d in DEPARTMENTS:
            for lv in URGENCY:
                if (d, lv) not in PROBLEMS:
                    continue
                for s in styles:
                    score = ((self.t_style - self.c_style[s]) / self.t_style
                             + (self.t_dept - self.c_dept[d]) / self.t_dept
                             + (self.t_level[lv] - self.c_level[lv]) / self.t_level[lv]
                             + self.rng.random() * 0.02)
                    if other_style:
                        score += (self.t_style - self.c_style[other_style]) / self.t_style
                    if best_score is None or score > best_score:
                        best, best_score = (d, lv, s), score
        return best


def plan_items(rng, n):
    """Decide every petition's cell, incident and group, without writing any text yet.

    Returns (items, number of "another street" near-miss pairs)."""
    pl = Planner(rng, n)
    book = IncidentBook(rng)
    items = []
    group = 0

    # 1) planted duplicate pairs: 15 cross-language, then 25 same-language.
    #    Both petitions of a pair come from ONE incident.
    cross = CROSS_TYPES[:]
    rng.shuffle(cross)
    same = ["en"] * 7 + ["ta"] * 6 + ["hi"] * 6 + ["tanglish"] * 6
    rng.shuffle(same)
    for k in range(N_DUP_PAIRS):
        sa, sb = cross[k] if k < N_CROSS_PAIRS else (same[k - N_CROSS_PAIRS],) * 2
        if sa != sb and rng.random() < 0.5:
            sa, sb = sb, sa
        d, lv, _ = pl.pick([sa], other_style=sb if sa != sb else None)
        inc = book.new(d, lv)
        problem = int(inc.problem_id.rsplit(".", 1)[1])
        # Same-language pairs use the two different phrasings; cross-language pick freely.
        ph = rng.sample([0, 1], 2) if sa == sb else [rng.randrange(2), rng.randrange(2)]
        items.append(Item(d, lv, sa, problem, ph[0], inc, "dup", group))
        items.append(Item(d, lv, sb, problem, ph[1], inc, "dup", group))
        pl.add(d, lv, sa)
        pl.add(d, lv, sb)
        group += 1

    # 2) near-miss pairs: same ward and department, but two different incidents.
    #    Even k: same problem, another street and landmark. Odd k: same street and landmark,
    #    another problem of the same department and level (so another problem_id).
    near_styles = (STYLES * 5)[:N_NEAR_MISS]
    rng.shuffle(near_styles)
    n_same_street = 0
    for k in range(N_NEAR_MISS):
        s = near_styles[k]
        d, lv, _ = pl.pick([s])
        if k % 2 == 0:
            a = book.new(d, lv)
            pa = int(a.problem_id.rsplit(".", 1)[1])
            street = rng.choice([x for x in range(N_STREETS) if x != a.street
                                 and book.is_free(a.ward, a.problem_id, x, allow_same_problem=True)])
            landmark = rng.choice([x for x in range(N_LANDMARKS) if x != a.landmark])
            b = book.add(d, lv, pa, a.ward, street, landmark, allow_same_problem=True)
            pb = pa
            n_same_street += 1
        else:
            a = book.new(d, lv)
            pa = int(a.problem_id.rsplit(".", 1)[1])
            others = [x for x in range(PROBLEMS_PER_CELL) if x != pa and book.is_free(
                a.ward, problem_id(d, lv, x), a.street)]
            if not others:  # (ward, problem) of every sibling taken: practically never happens
                raise ValueError("no free sibling problem for a near-miss pair; try another seed")
            pb = rng.choice(others)
            b = book.add(d, lv, pb, a.ward, a.street, a.landmark)
        items.append(Item(d, lv, s, pa, rng.randrange(2), a, "near", group))
        items.append(Item(d, lv, s, pb, rng.randrange(2), b, "near", group))
        pl.add(d, lv, s, 2)
        group += 1

    # 3) two-problem petitions: labelled by the first problem; the second is a Normal one
    #    (it is written with the same street and landmark, so it is part of the same text).
    multi_styles = (STYLES * 4)[:N_MULTI]
    rng.shuffle(multi_styles)
    for s in multi_styles:
        d, lv, _ = pl.pick([s])
        inc = book.new(d, lv)
        d2 = rng.choice([x for x in DEPARTMENTS if x != d])
        second = (d2, rng.randrange(PROBLEMS_PER_CELL), rng.randrange(2))
        items.append(Item(d, lv, s, int(inc.problem_id.rsplit(".", 1)[1]), rng.randrange(2), inc,
                          "multi", -1, second))
        pl.add(d, lv, s)

    # 4) singles: first make sure every cell has at least 2 petitions, then balance the rest
    def single(d, lv, s):
        inc = book.new(d, lv)
        items.append(Item(d, lv, s, int(inc.problem_id.rsplit(".", 1)[1]), rng.randrange(2), inc))
        pl.add(d, lv, s)

    for d in DEPARTMENTS:
        for lv in URGENCY:
            if (d, lv) not in PROBLEMS:
                continue
            for s in STYLES:
                for _ in range(max(0, 2 - pl.c_cell[(d, lv, s)])):
                    single(d, lv, s)
    if len(items) > n:
        raise ValueError(f"n={n} is too small: the fixed parts already need {len(items)} petitions")
    while len(items) < n:
        d, lv, s = pl.pick(STYLES)
        single(d, lv, s)
    check_incidents(items, n_same_street)
    return items, n_same_street


def render_core(dept, level, style, problem, phrasing, incident):
    """One problem sentence with the incident's street, landmark and number filled in."""
    template = PROBLEMS[(dept, level)][problem][style][phrasing]
    return template.format(st=STREETS[style][incident.street],
                           lm=LANDMARKS[style][incident.landmark], n=incident.facts.n)


def render_text(item, rng):
    """Opener? + problem sentence(s) + extras? + closer?  Lengths vary from 1 to about 5 sentences.

    The opener and closer are the writer's style and may differ between two petitions about one
    incident. The extras and the duration sentence are FACTS of the incident, so both petitions
    of a planted pair repeat the same ones (in their own language)."""
    s, inc = item.style, item.incident
    parts = []
    if rng.random() < 0.55:
        parts.append(rng.choice(OPENERS[s]))
    parts.append(render_core(item.dept, item.level, s, item.problem, item.phrasing, inc))
    if item.second:
        d2, p2, ph2 = item.second
        parts.append(rng.choice(CONNECTORS[s]))
        parts.append(render_core(d2, "Normal", s, p2, ph2, inc))
    else:
        pool = NORMAL_EXTRAS if item.level == "Normal" else URGENT_EXTRAS
        parts += [pool[s][i] for i in inc.facts.extras]
        if inc.facts.duration:
            parts.append(DURATION_EXTRAS[s].format(n=inc.facts.n))
    if rng.random() < 0.5:
        parts.append(rng.choice(CLOSERS[s]))
    return " ".join(parts)


def fake_number(rng, kind):
    """A made-up number in phone or Aadhaar shape. ASSUMPTION: random digits, not checked against
    any real number, so a hit on a real person is possible in theory but vanishingly unlikely."""
    digits = lambda k: "".join(str(rng.randrange(10)) for _ in range(k))
    if kind == "phone":
        return "98" + digits(8)
    first = str(rng.randint(2, 9))
    d = first + digits(11)
    return f"{d[:4]} {d[4:8]} {d[8:]}"


def build_full(seed, n):
    """Return (records, multi_ids, near_miss_pairs, incident_of): incident_of maps each
    petition id to its Incident (tests and the duplicate evaluation use it)."""
    rng = random.Random(seed)
    items, _ = plan_items(rng, n)
    rng.shuffle(items)  # mix pairs and singles through the file
    ids = [f"gen-{i + 1:04d}" for i in range(len(items))]

    texts = [render_text(it, rng) for it in items]
    # about 5% get a fake number appended (half phone, half Aadhaar-shaped)
    n_pii = round(PII_SHARE * len(items))
    for k, idx in enumerate(rng.sample(range(len(items)), n_pii)):
        kind = "phone" if k % 2 == 0 else "aadhaar"
        sentences = PHONE_SENTENCES if kind == "phone" else AADHAAR_SENTENCES
        sentence = rng.choice(sentences[items[idx].style]).format(num=fake_number(rng, kind))
        texts[idx] += " " + sentence

    members = {}  # group number -> list of positions
    for pos, it in enumerate(items):
        if it.group >= 0:
            members.setdefault(it.group, []).append(pos)

    dup_of = {}
    near_pairs, multi_ids = [], []
    for pos, it in enumerate(items):
        if it.role == "multi":
            multi_ids.append(ids[pos])
    for positions in members.values():
        first, second = sorted(positions)
        if items[first].role == "dup":
            dup_of[second] = ids[first]  # the later petition points at the earlier one
        else:
            near_pairs.append((ids[first], ids[second]))

    records = [Petition(id=ids[i], text=texts[i], language=it.style, department=it.dept,
                        urgency=it.level, ward=f"W{it.incident.ward:02d}", dup_of=dup_of.get(i),
                        source="generated")
               for i, it in enumerate(items)]
    incident_of = {ids[i]: it.incident for i, it in enumerate(items)}
    return records, multi_ids, sorted(near_pairs), incident_of


def build(seed, n):
    """Return (records, multi_ids, near_miss_pairs)."""
    return build_full(seed, n)[:3]


def write_all(seed, n, out):
    out = Path(out)
    records, multi_ids, near_pairs = build(seed, n)
    save_jsonl(records, out)  # validates every record
    (out.parent / "multi_issue_ids.txt").write_text("".join(i + "\n" for i in multi_ids), encoding="utf-8")
    (out.parent / "near_miss_pairs.txt").write_text(
        "".join(f"{a} {b}\n" for a, b in near_pairs), encoding="utf-8")
    return records, multi_ids, near_pairs


def stats_text(records, multi_ids, near_pairs):
    by_id = {r.id: r for r in records}
    lines = [f"total {len(records)}"]
    for title, key in [("style", lambda r: r.language), ("department", lambda r: r.department),
                       ("urgency", lambda r: r.urgency)]:
        c = Counter(key(r) for r in records)
        lines.append(f"{title}: " + ", ".join(f"{k}={c[k]}" for k in sorted(c)))
    cell = Counter((r.department, r.urgency, r.language) for r in records)
    lines.append("cells (department urgency: en/ta/hi/tanglish)")
    skipped = []
    for d in DEPARTMENTS:
        for lv in URGENCY:
            counts = [cell[(d, lv, s)] for s in STYLES]
            if (d, lv) not in PROBLEMS:
                skipped.append((d, lv))
            lines.append(f"  {d:13s} {lv:9s} " + "/".join(f"{c:2d}" for c in counts))
    lines.append("skipped cells (no plausible case): " + (str(skipped) if skipped else "none"))
    dups = [r for r in records if r.dup_of]
    cross = sum(1 for r in dups if by_id[r.dup_of].language != r.language)
    lines.append(f"duplicate pairs {len(dups)} (cross-language {cross}, same-language {len(dups) - cross})")
    lines.append(f"near-miss pairs {len(near_pairs)}; multi-issue petitions {len(multi_ids)}")
    lines.append(f"incidents {len(records) - len(dups)} (one per petition, planted pairs share one)")
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser(description="Generate seeded synthetic Kural petitions.")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--out", default="data/generated/petitions.jsonl")
    ap.add_argument("--stats", action="store_true", help="print the statistics (always printed)")
    args = ap.parse_args()
    records, multi_ids, near_pairs = write_all(args.seed, args.n, args.out)
    print(stats_text(records, multi_ids, near_pairs))


if __name__ == "__main__":
    main()
