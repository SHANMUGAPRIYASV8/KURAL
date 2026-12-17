"""FastAPI service. Everything is local: run it bound to 127.0.0.1 only.

    uv run uvicorn kural.api:app --host 127.0.0.1 --port 8765
"""
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Kural petition triage (local)")

_kural = None  # the pipeline, created on first use so importing this module stays fast


def get_kural():
    """Return the one shared pipeline. Tests replace it with set_kural(stub)."""
    global _kural
    if _kural is None:
        from kural.pipeline import Kural
        _kural = Kural()
    return _kural


def set_kural(kural) -> None:
    global _kural
    _kural = kural


class TriageIn(BaseModel):
    text: str
    ward: Optional[str] = None


class OverrideIn(BaseModel):
    id: str
    clerk: str
    department: Optional[str] = None
    urgency: Optional[str] = None
    note: Optional[str] = ""


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/triage")
def triage(body: TriageIn):
    if not body.text.strip():
        raise HTTPException(status_code=422, detail="text is empty")
    return get_kural().process(body.text, ward=body.ward)


@app.get("/queue")
def queue():
    return get_kural().queue()


@app.post("/override")
def override(body: OverrideIn):
    try:
        return get_kural().override(body.id, body.clerk, body.department, body.urgency, body.note or "")
    except KeyError:
        raise HTTPException(status_code=404, detail=f"no petition with id {body.id!r}")
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
