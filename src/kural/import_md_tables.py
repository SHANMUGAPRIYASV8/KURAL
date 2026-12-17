"""Turn the teammates' .md files (the markdown table the docs/TEST_PROMPTS.md prompts ask for)
into one CSV in the same columns as data/test_template.csv, ready for kural.import_test_csv.

Usage:
    uv run python -m kural.import_md_tables data/test_md/*.md            # writes data/test_filled.csv
    uv run python -m kural.import_test_csv data/test_filled.csv          # then import as usual

Rules:
- Only table rows whose first cell looks like a slot id (EN-01, TA-07, HI-12, TM-20) are read;
  the header, the |---| line and the "plan" lines are ignored.
- If an id appears twice (the prompt asks the AI to re-show a corrected table), the LAST one wins.
- A "|" inside the petition text would split the cell; extra cells are joined back into text.
- ward, dup_of and language are taken from data/test_sheet_prefilled.csv (the slot design), because
  the prompts let the AI pick wards and don't tell each writer that S1-S3 duplicate the EN rows,
  and duplicate search needs the planned wards. These are metadata the text does not decide.
- department and urgency are kept as written, but every difference from the slot is printed,
  because an AI sometimes quietly changes a label; a human reads the text and decides."""
import csv
import re
import sys
from pathlib import Path

from kural.config import DATA_DIR

COLUMNS = ["id", "text", "language", "department", "urgency", "ward", "dup_of",
           "writer_initials", "how_written", "notes"]
ID_RE = re.compile(r"^(EN|TA|HI|TM)-\d{2}$")
FROM_SLOT = ["language", "ward", "dup_of"]   # always taken from the slot sheet
CHECKED = ["department", "urgency"]          # kept as written, differences printed


def _clean(cell: str) -> str:
    cell = cell.strip()
    # Chat apps sometimes wrap values in **bold** or `code`; strip that markup only at the edges.
    for mark in ("**", "`"):
        if cell.startswith(mark) and cell.endswith(mark) and len(cell) > 2 * len(mark):
            cell = cell[len(mark):-len(mark)].strip()
    return cell


def parse_md(text: str) -> dict[str, dict]:
    """Return {id: row} for every slot row in one markdown file (last occurrence wins)."""
    rows = {}
    for line in text.splitlines():
        line = line.strip()
        if not line.startswith("|"):
            continue
        cells = [_clean(c) for c in line.strip("|").split("|")]
        if not cells or not ID_RE.match(cells[0]):
            continue  # header row, separator row, or not a slot
        if len(cells) < len(COLUMNS):
            cells += [""] * (len(COLUMNS) - len(cells))  # empty trailing cells some apps drop
        extra = len(cells) - len(COLUMNS)
        if extra > 0:  # a "|" inside the text: join the pieces back together
            cells = [cells[0], " | ".join(cells[1:2 + extra])] + cells[2 + extra:]
        row = dict(zip(COLUMNS, cells))
        if row["dup_of"].lower() in {"-", "none", "n/a", "empty"}:
            row["dup_of"] = ""
        rows[row["id"]] = row
    return rows


def apply_slots(rows: dict[str, dict], prefilled_path) -> list[str]:
    """Copy ward/dup_of/language from the slot sheet; list department/urgency differences."""
    with open(prefilled_path, encoding="utf-8-sig", newline="") as f:
        slots = {r["id"]: r for r in csv.DictReader(f)}
    problems = []
    for pid, row in rows.items():
        slot = slots.get(pid)
        if slot is None:
            problems.append(f"{pid}: not a slot in {Path(prefilled_path).name}")
            continue
        for col in FROM_SLOT:
            row[col] = slot[col].strip()
        for col in CHECKED:
            if row[col].strip() != slot[col].strip():
                problems.append(f"{pid}: {col} is {row[col]!r}, slot says {slot[col]!r}")
    return problems


def main(md_paths, out_path, prefilled_path) -> int:
    rows = {}
    for p in md_paths:
        found = parse_md(Path(p).read_text(encoding="utf-8"))
        print(f"{p}: {len(found)} rows")
        rows.update(found)
    if not rows:
        print("no slot rows found; is the table in the file?")
        return 1
    for msg in apply_slots(rows, prefilled_path):
        print("CHECK", msg)
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS)
        w.writeheader()
        for pid in sorted(rows):
            w.writerow(rows[pid])
    print(f"wrote {len(rows)} rows to {out_path}")
    return 0


if __name__ == "__main__":
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    sys.exit(main(args, DATA_DIR / "test_filled.csv", DATA_DIR / "test_sheet_prefilled.csv"))
