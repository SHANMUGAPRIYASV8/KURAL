"""One petition record (SPEC Data schema) and JSONL reading/writing with validation."""
import json
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

from kural.config import DEPARTMENTS, LANGUAGES, URGENCY


@dataclass
class Petition:
    id: str
    text: str
    language: str  # one of LANGUAGES
    department: str  # one of DEPARTMENTS
    urgency: str  # one of URGENCY
    ward: str  # "W01".."W20"
    dup_of: Optional[str]  # id of the earlier petition this repeats, or None
    source: str  # "generated", or for test rows how they were made: "handwritten", "ai_edited",
    #              "ai_drafted", or "team_unknown" (written by the team, AI use not recorded)


def validate(p: Petition) -> None:
    """Raise ValueError naming the bad field and the petition id."""
    checks = [
        ("language", p.language, LANGUAGES),
        ("department", p.department, DEPARTMENTS),
        ("urgency", p.urgency, URGENCY),
        ("source", p.source, ["generated", "handwritten", "ai_edited", "ai_drafted", "team_unknown"]),
    ]
    for field, value, allowed in checks:
        if value not in allowed:
            raise ValueError(f"petition {p.id!r}: bad {field} {value!r}, expected one of {allowed}")


def load_jsonl(path) -> list[Petition]:
    records = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                p = Petition(**json.loads(line))
                validate(p)
                records.append(p)
    return records


def save_jsonl(records: list[Petition], path) -> None:
    for p in records:
        validate(p)  # refuse to write bad data
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        for p in records:
            # ensure_ascii=False keeps Tamil/Hindi readable in the file
            f.write(json.dumps(asdict(p), ensure_ascii=False) + "\n")
