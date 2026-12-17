"""Convert the humans' filled data/test_template.csv into data/test_handwritten.jsonl."""
import csv
import sys

from kural.config import DATA_DIR
from kural.schema import Petition, save_jsonl


def convert(csv_path, out_path) -> int:
    records = []
    with open(csv_path, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["id"].startswith("EXAMPLE"):
                continue  # template examples are not real test data
            records.append(Petition(
                id=row["id"].strip(),
                text=row["text"].strip(),
                language=row["language"].strip(),
                department=row["department"].strip(),
                urgency=row["urgency"].strip(),
                ward=row["ward"].strip(),
                dup_of=row["dup_of"].strip() or None,
                source="handwritten",
            ))
    save_jsonl(records, out_path)  # validates labels
    return len(records)


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else DATA_DIR / "test_template.csv"
    dst = sys.argv[2] if len(sys.argv) > 2 else DATA_DIR / "test_handwritten.jsonl"
    print(f"wrote {convert(src, dst)} petitions to {dst}")
