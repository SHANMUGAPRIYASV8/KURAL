"""Seeded generator for the synthetic training petitions (milestone M1, deck promise #8).

Run:  uv run python -m kural.generate --seed 42 --n 400 --out data/generated/petitions.jsonl

WARNING (TODO(verify)): the Tamil, Hindi and Tanglish template text was written by Claude,
not by a native speaker, and needs a native-speaker check before we claim it is realistic.
Template data is also much easier than real petitions: the same few sentence shapes repeat,
so models score higher on it than on real text. That is why the 80-petition test set is
hand-written by teammates and never comes from this generator (D6).

What it makes (n = 400 by default):
  * 4 language styles (en, ta, hi, tanglish) spread evenly; no Telugu (D10 condition not met).
  * 7 departments, urgency mix about 20% Critical / 35% High / 45% Normal.
  * every department x level x style cell has at least 2 petitions.
  * 40 planted duplicate pairs (15 cross-language, 25 same-language). The later petition has
    dup_of = the earlier id, same ward, department and urgency, same complaint reworded.
  * 20 "near-miss" pairs: same ward and department, but a different problem or street
    (dup_of stays null), so duplicate precision is tested honestly.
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
from kural.templates.problems import PROBLEMS
from kural.templates.slots import LANDMARKS, STREETS

STYLES = ["en", "ta", "hi", "tanglish"]  # the "language" field of each record
N_WARDS = 20
N_DUP_PAIRS = 40
N_CROSS_PAIRS = 15
N_NEAR_MISS = 20
N_MULTI = 15
PII_SHARE = 0.05  # share of petitions that get a fake phone / Aadhaar number
URGENCY_SHARE = {"Critical": 0.20, "High": 0.35, "Normal": 0.45}
# URGENCY.md M1 raises a long-running essential service to High, so only these get a duration line.
ESSENTIAL = {"water_supply", "electricity", "sanitation"}
# The 15 cross-language pair types (earlier/later is decided later by position in the file).
CROSS_TYPES = ([("ta", "en")] * 4 + [("tanglish", "en")] * 4 + [("hi", "en")] * 3
               + [("ta", "tanglish")] * 2 + [("hi", "tanglish"), ("ta", "hi")])


@dataclass
class Item:
    """One petition before its text is written."""
    dept: str
    level: str
    style: str
    problem: int  # 0 or 1: which of the 2 problems in PROBLEMS[(dept, level)]
    phrasing: int  # 0 or 1: which of the 2 phrasings of that problem
    facts: dict  # slot values: st (street index), lm (landmark index), n (days)
    ward: int
    role: str = "single"  # single | dup | near | multi
    group: int = -1  # items of one dup/near pair share a group number
    second: Optional[tuple] = None  # multi-issue only: (dept2, problem2, phrasing2)


def new_facts(rng):
    return {"st": rng.randrange(len(STREETS["en"])), "lm": rng.randrange(len(LANDMARKS["en"])),
            "n": rng.randint(3, 9)}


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
    """Decide every petition's cell, problem and group, without writing any text yet."""
    pl = Planner(rng, n)
    items = []
    group = 0

    def ward():
        return rng.randint(1, N_WARDS)

    # 1) planted duplicate pairs: 15 cross-language, then 25 same-language
    cross = CROSS_TYPES[:]
    rng.shuffle(cross)
    same = ["en"] * 7 + ["ta"] * 6 + ["hi"] * 6 + ["tanglish"] * 6
    rng.shuffle(same)
    for k in range(N_DUP_PAIRS):
        sa, sb = cross[k] if k < N_CROSS_PAIRS else (same[k - N_CROSS_PAIRS],) * 2
        if sa != sb and rng.random() < 0.5:
            sa, sb = sb, sa
        d, lv, _ = pl.pick([sa], other_style=sb if sa != sb else None)
        problem, facts, w = rng.randrange(2), new_facts(rng), ward()
        # Same-language pairs use the two different phrasings; cross-language pick freely.
        ph = rng.sample([0, 1], 2) if sa == sb else [rng.randrange(2), rng.randrange(2)]
        items.append(Item(d, lv, sa, problem, ph[0], dict(facts), w, "dup", group))
        items.append(Item(d, lv, sb, problem, ph[1], dict(facts), w, "dup", group))
        pl.add(d, lv, sa)
        pl.add(d, lv, sb)
        group += 1

    # 2) near-miss pairs: same ward + dept, different street or different problem
    near_styles = (STYLES * 5)[:N_NEAR_MISS]
    rng.shuffle(near_styles)
    for k in range(N_NEAR_MISS):
        s = near_styles[k]
        d, lv, _ = pl.pick([s])
        problem, facts, w = rng.randrange(2), new_facts(rng), ward()
        a = Item(d, lv, s, problem, rng.randrange(2), dict(facts), w, "near", group)
        if k % 2 == 0:  # same problem, different street and landmark
            f2 = dict(facts)
            f2["st"] = (facts["st"] + rng.randint(1, 9)) % len(STREETS["en"])
            f2["lm"] = (facts["lm"] + rng.randint(1, 5)) % len(LANDMARKS["en"])
            b = Item(d, lv, s, problem, rng.randrange(2), f2, w, "near", group)
        else:  # other problem of the same dept and level, same street
            b = Item(d, lv, s, 1 - problem, rng.randrange(2), dict(facts), w, "near", group)
        items += [a, b]
        pl.add(d, lv, s, 2)
        group += 1

    # 3) two-problem petitions: labelled by the first problem; the second is a Normal one
    multi_styles = (STYLES * 4)[:N_MULTI]
    rng.shuffle(multi_styles)
    for s in multi_styles:
        d, lv, _ = pl.pick([s])
        d2 = rng.choice([x for x in DEPARTMENTS if x != d])
        second = (d2, rng.randrange(2), rng.randrange(2))
        items.append(Item(d, lv, s, rng.randrange(2), rng.randrange(2), new_facts(rng), ward(),
                          "multi", -1, second))
        pl.add(d, lv, s)

    # 4) singles: first make sure every cell has at least 2 petitions, then balance the rest
    def single(d, lv, s):
        items.append(Item(d, lv, s, rng.randrange(2), rng.randrange(2), new_facts(rng), ward()))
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
    return items


def render_core(dept, level, style, problem, phrasing, facts):
    template = PROBLEMS[(dept, level)][problem][style][phrasing]
    return template.format(st=STREETS[style][facts["st"]], lm=LANDMARKS[style][facts["lm"]],
                           n=facts["n"])


def render_text(item, rng):
    """Opener? + problem sentence(s) + extras? + closer?  Lengths vary from 1 to about 5 sentences."""
    s = item.style
    parts = []
    if rng.random() < 0.55:
        parts.append(rng.choice(OPENERS[s]))
    parts.append(render_core(item.dept, item.level, s, item.problem, item.phrasing, item.facts))
    if item.second:
        d2, p2, ph2 = item.second
        parts.append(rng.choice(CONNECTORS[s]))
        parts.append(render_core(d2, "Normal", s, p2, ph2, item.facts))
    else:
        pool = NORMAL_EXTRAS if item.level == "Normal" else URGENT_EXTRAS
        parts += rng.sample(pool[s], rng.choice([0, 0, 1, 1, 2]))
        template = PROBLEMS[(item.dept, item.level)][item.problem][s][item.phrasing]
        if (item.level == "High" and item.dept in ESSENTIAL and "{n}" not in template
                and rng.random() < 0.3):
            parts.append(DURATION_EXTRAS[s].format(n=item.facts["n"]))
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


def build(seed, n):
    """Return (records, multi_ids, near_miss_pairs)."""
    rng = random.Random(seed)
    items = plan_items(rng, n)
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
                        urgency=it.level, ward=f"W{it.ward:02d}", dup_of=dup_of.get(i),
                        source="generated")
               for i, it in enumerate(items)]
    return records, multi_ids, sorted(near_pairs)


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
