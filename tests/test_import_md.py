"""The .md table converter (kural.import_md_tables) feeding kural.import_test_csv."""
import csv

from kural.import_md_tables import COLUMNS, apply_slots, main, parse_md
from kural.import_test_csv import convert

MD = """Plan:
- EN-01: retired clerk, formal letter

| id | text | language | department | urgency | ward | dup_of | writer_initials | how_written | notes |
|----|------|----------|-----------|---------|------|--------|-----------------|-------------|-------|
| EN-01 | old draft | en | water_supply | High | W02 | | | ai | S1 |
| EN-02 | Wire hanging low | sparks at night | en | electricity | **High** | W09 | | | ai | S2 |

Corrected table:
| id | text | language | department | urgency | ward | dup_of | writer_initials | how_written | notes |
|---|---|---|---|---|---|---|---|---|---|
| EN-01 | No water for five days behind the school. | en | water_supply | High | W02 | - | | ai | S1 |
"""

SLOTS = """id,text,language,department,urgency,ward,dup_of,writer_initials,how_written,notes
EN-01,,en,water_supply,High,W07,,,,TWIST: S1
EN-02,,en,electricity,Critical,W12,,,,TWIST: S2
"""


def test_parse_keeps_last_and_rejoins_pipes():
    rows = parse_md(MD)
    assert set(rows) == {"EN-01", "EN-02"}
    assert rows["EN-01"]["text"] == "No water for five days behind the school."  # corrected table wins
    assert rows["EN-01"]["dup_of"] == ""                                           # "-" means empty
    assert rows["EN-02"]["text"] == "Wire hanging low | sparks at night"          # "|" inside text
    assert rows["EN-02"]["urgency"] == "High"                                      # **bold** stripped


def test_slots_fix_ward_and_flag_label_changes(tmp_path):
    slots = tmp_path / "slots.csv"
    slots.write_text(SLOTS, encoding="utf-8")
    rows = parse_md(MD)
    problems = apply_slots(rows, slots)
    assert rows["EN-01"]["ward"] == "W07" and rows["EN-02"]["ward"] == "W12"  # ward from the slot
    assert problems == ["EN-02: urgency is 'High', slot says 'Critical'"]     # kept, but flagged


def test_end_to_end_into_importer(tmp_path):
    slots = tmp_path / "slots.csv"
    slots.write_text(SLOTS, encoding="utf-8")
    md = tmp_path / "en.md"
    md.write_text(MD, encoding="utf-8")
    out = tmp_path / "filled.csv"
    assert main([md], out, slots) == 0
    with open(out, encoding="utf-8") as f:
        assert list(csv.DictReader(f).fieldnames) == COLUMNS
    assert convert(out, tmp_path / "test.jsonl") == 2
