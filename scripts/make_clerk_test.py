"""Make the clerk timing test kit (deck promise #12): two sets of 20 petitions, A and B.

Protocol (docs/EVAL.md): each volunteer routes one set BY HAND and the other set WITH KURAL.
The record sheet varies which set and which method come first, so neither a set's
difficulty nor practice on the first set decides the result. We record minutes and routing errors per volunteer.

Petitions come from the generated data (not the test set, which is never shown around).
Each set: 5 per language style (en, ta, hi, tanglish), all 7 departments, a mix of urgencies.
Output: data/clerk_test/set_A.csv, set_B.csv (id, text: what volunteers see),
        data/clerk_test/answers.csv (id, department, urgency: kept by the timer, not shown),
        data/clerk_test/record_sheet.csv (one row per volunteer and set to fill in)."""
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data/clerk_test"
rng = random.Random(7)

recs = [json.loads(l) for l in open(ROOT / "data/generated/petitions.jsonl", encoding="utf-8")]
recs = [r for r in recs if not r["dup_of"]]  # no duplicates, so each petition is a fresh decision
rng.shuffle(recs)

sets = {"A": [], "B": []}
for name in ("A", "B"):
    for style in ("en", "ta", "hi", "tanglish"):
        pool = [r for r in recs if r["language"] == style and r not in sets["A"]]
        chosen, depts = [], set()
        for r in pool:  # prefer departments not yet in this style's 5, for spread
            if r["department"] not in depts:
                chosen.append(r); depts.add(r["department"])
            if len(chosen) == 5:
                break
        sets[name] += chosen
    rng.shuffle(sets[name])

OUT.mkdir(parents=True, exist_ok=True)
for name, rows in sets.items():
    with open(OUT / f"set_{name}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(["id", "text", "your_department", "your_urgency"])
        for r in rows:
            w.writerow([r["id"], r["text"], "", ""])
with open(OUT / "answers.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f); w.writerow(["set", "id", "department", "urgency"])
    for name, rows in sets.items():
        for r in rows:
            w.writerow([name, r["id"], r["department"], r["urgency"]])
with open(OUT / "record_sheet.csv", "w", encoding="utf-8", newline="") as f:
    w = csv.writer(f)
    w.writerow(["volunteer", "set", "method (hand/kural)", "order (1st/2nd)", "start_time", "end_time", "minutes", "wrong_departments", "wrong_urgencies", "notes"])
    # Balanced as far as 3 people allow: sets and the hand/Kural order both vary,
    # so practice on the first set does not all count in Kural's favour.
    plan = [("V1", ("A", "hand"), ("B", "kural")),
            ("V2", ("A", "kural"), ("B", "hand")),
            ("V3", ("B", "hand"), ("A", "kural"))]
    for v, first, second in plan:
        w.writerow([v, first[0], first[1], "1st", "", "", "", "", "", ""])
        w.writerow([v, second[0], second[1], "2nd", "", "", "", "", "", ""])
for name, rows in sets.items():
    print(name, len(rows), sorted({r["department"] for r in rows}).__len__(), "departments")
print("wrote", OUT.relative_to(ROOT))
