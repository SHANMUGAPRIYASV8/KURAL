"""Convert the humans' filled data/test_template.csv into data/test_handwritten.jsonl.

The how_written column records honestly how each petition was made (docs/TEST_PROMPTS.md):
human -> "handwritten" (typed by a teammate, no AI), ai_edited -> "ai_edited", ai -> "ai_drafted".
We report accuracy on all rows and on "handwritten" rows alone."""
import csv
import sys

from kural.clean import mask_pii
from kural.config import DATA_DIR
from kural.schema import Petition, save_jsonl


# "unknown": the writer did not record it. Such rows are never counted as hand-written.
HOW_WRITTEN = {"human": "handwritten", "ai_edited": "ai_edited", "ai": "ai_drafted",
               "unknown": "team_unknown"}


def convert(csv_path, out_path) -> int:
    records = []
    skipped = []
    # utf-8-sig also strips the invisible BOM that Excel's "CSV UTF-8" export adds.
    with open(csv_path, encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["id"].startswith("EXAMPLE"):
                continue  # template examples are not real test data
            if not (row.get("text") or "").strip():
                skipped.append(row["id"])  # a prefilled row nobody has written yet
                continue
            how = (row.get("how_written") or "").strip().lower()
            if how not in HOW_WRITTEN:
                raise ValueError(f"{row['id']}: how_written must be human, ai_edited, ai or unknown, got {how!r}")
            records.append(Petition(
                id=row["id"].strip(),
                # Phone / Aadhaar numbers are masked before the text is stored in the repo.
                text=mask_pii(row["text"].strip()),
                language=row["language"].strip(),
                department=row["department"].strip(),
                urgency=row["urgency"].strip(),
                ward=row["ward"].strip(),
                dup_of=row["dup_of"].strip() or None,
                source=HOW_WRITTEN[how],
            ))
    if skipped:
        print(f"skipped {len(skipped)} rows with no text yet: {', '.join(skipped)}")
    save_jsonl(records, out_path)  # validates labels
    return len(records)


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else DATA_DIR / "test_template.csv"
    dst = sys.argv[2] if len(sys.argv) > 2 else DATA_DIR / "test_handwritten.jsonl"
    print(f"wrote {convert(src, dst)} petitions to {dst}")
