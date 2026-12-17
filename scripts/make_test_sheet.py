"""Build data/test_sheet_prefilled.csv: the 80 empty test rows (from the slot lists in
docs/TEST_PROMPTS.md) with id, language, department, urgency, ward, dup_of and the twist
already filled in, so writers only type the petition text. Run: python3 scripts/make_test_sheet.py

Wards: given in the slot when it says "(ward Wxx)"; a duplicate copies its original's ward;
the rest are assigned with a fixed seed so that no two different petitions share BOTH a ward
and a department (that would create accidental look-alike duplicates in the test set)."""
import csv
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SLOT = re.compile(r"^(EN|TA|HI|TM)-(\d\d) (\w+) / (\w+) / (.*)$")
LANG = {"EN": "en", "TA": "ta", "HI": "hi", "TM": "ta_mixed"}
WARDS = [f"W{i:02d}" for i in range(1, 21)]

rows = []
for line in (ROOT / "docs/TEST_PROMPTS.md").read_text(encoding="utf-8").splitlines():
    m = SLOT.match(line.strip())
    if m:
        prefix, num, dept, urg, twist = m.groups()
        rows.append({"id": f"{prefix}-{num}", "prefix": prefix, "num": int(num),
                     "department": dept, "urgency": urg, "twist": twist})
assert len(rows) == 80, len(rows)

used = set()  # (ward, department) pairs already taken by a different incident
by_id = {r["id"]: r for r in rows}
rng = random.Random(42)
for r in rows:
    r["dup_of"] = ""
    given = re.search(r"\(ward (W\d\d)\)", r["twist"])
    dup = re.search(r"DUPLICATE of ((?:EN|TA|HI|TM)-\d\d)", r["twist"])
    if r["num"] in (1, 2, 3):                      # shared incidents S1-S3: all link to the English one
        r["ward"] = given.group(1)
        if r["prefix"] != "EN":
            r["dup_of"] = f"EN-{r['num']:02d}"
    elif dup:                                     # planted same-language duplicate
        r["dup_of"] = dup.group(1)
        r["ward"] = by_id[dup.group(1)]["ward"]
        continue
    else:
        free = [w for w in WARDS if (w, r["department"]) not in used and w not in ("W03", "W07", "W12")]
        r["ward"] = rng.choice(free)
    used.add((r["ward"], r["department"]))

out = ROOT / "data/test_sheet_prefilled.csv"
cols = ["id", "text", "language", "department", "urgency", "ward", "dup_of", "writer_initials", "how_written", "notes"]
with open(out, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        w.writerow({"id": r["id"], "text": "", "language": LANG[r["prefix"]], "department": r["department"],
                    "urgency": r["urgency"], "ward": r["ward"], "dup_of": r["dup_of"],
                    "writer_initials": "", "how_written": "", "notes": "TWIST: " + r["twist"]})
print(f"wrote {len(rows)} rows to {out.relative_to(ROOT)}")
