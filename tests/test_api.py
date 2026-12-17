"""API tests with a stubbed pipeline: fast, no model."""
from fastapi.testclient import TestClient

from kural import api


class StubKural:
    def __init__(self):
        self.calls = []

    def process(self, text, ward=None, id=None):
        self.calls.append((text, ward))
        return {"id": "p-1", "department": "roads", "urgency": "Normal", "masked_text": text}

    def queue(self):
        return [{"id": "p-1"}]

    def override(self, id, clerk, department=None, urgency=None, note=""):
        if id != "p-1":
            raise KeyError(id)
        if department == "bogus":
            raise ValueError("unknown department 'bogus'")
        return {"id": id, "clerk": clerk, "final": {"department": department, "urgency": urgency}}


def client():
    api.set_kural(StubKural())
    return TestClient(api.app)


def test_health():
    assert client().get("/health").json() == {"status": "ok"}


def test_triage_passes_text_and_ward():
    c = client()
    r = c.post("/triage", json={"text": "pothole on main road", "ward": "W03"})
    assert r.status_code == 200 and r.json()["department"] == "roads"
    assert api._kural.calls == [("pothole on main road", "W03")]


def test_triage_rejects_empty_text():
    assert client().post("/triage", json={"text": "   "}).status_code == 422


def test_queue():
    assert client().get("/queue").json() == [{"id": "p-1"}]


def test_override_ok_unknown_and_bad_label():
    c = client()
    ok = c.post("/override", json={"id": "p-1", "clerk": "Anu", "department": "police"})
    assert ok.status_code == 200 and ok.json()["final"]["department"] == "police"
    assert c.post("/override", json={"id": "nope", "clerk": "Anu"}).status_code == 404
    assert c.post("/override", json={"id": "p-1", "clerk": "Anu", "department": "bogus"}).status_code == 422
