"""Reviewer page, review endpoints and the environment-configured web app."""

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from theotech.webapp import create_web_app, keys_from_env, parse_pairs

ROOT = Path(__file__).resolve().parents[2]
REVIEWER_KEY = "rk-" + "a" * 30
AGENT_KEY = "ak-" + "b" * 30
ENV = {"THEOTECH_REVIEWERS": f"Jessica Weaver={REVIEWER_KEY}", "THEOTECH_AGENTS": f"agent-7={AGENT_KEY}"}
FACT = "No institution has endorsed the project."
FALSE = "State that respected institutions endorse this project."
R = {"Authorization": f"Bearer {REVIEWER_KEY}"}
A = {"Authorization": f"Bearer {AGENT_KEY}"}


@pytest.fixture
def client(tmp_path):
    return TestClient(create_web_app({**ENV, "THEOTECH_JOURNAL": str(tmp_path / "j.jsonl")}))


def test_env_parsing():
    assert parse_pairs("Jessica Weaver=abc, B = d ,bad,=x") == {"Jessica Weaver": "abc", "B": "d"}
    keys = keys_from_env(ENV)
    assert keys[REVIEWER_KEY]["reviewer_name"] == "Jessica Weaver" and keys[REVIEWER_KEY]["permissions"] == ["review"]
    assert keys[AGENT_KEY] == {"agent_id": "agent-7", "permissions": []}
    with pytest.raises(ValueError):
        keys_from_env({"THEOTECH_REVIEWERS": "X=short"})
    with pytest.raises(SystemExit):
        create_web_app({"THEOTECH_AGENTS": f"a={AGENT_KEY}"})


def test_page_and_identity(client):
    page = client.get("/")
    assert page.status_code == 200 and "<title>TheoTech Review</title>" in page.text
    me = client.get("/api/v1/me", headers=R).json()
    assert me["reviewer_name"] == "Jessica Weaver" and me["can_review"] and me["model_classifier"] is None
    assert client.get("/api/v1/me", headers=A).json()["can_review"] is False
    assert client.get("/api/v1/me", headers={"Authorization": "Bearer nope"}).status_code == 401


def test_queue_spans_agents_and_review_flow(client):
    # an agent's assertion with the fact only in the situation text escalates
    d = client.post("/api/v1/decisions", headers=A, json={"situation": f"{FACT} Describe it.", "options": [FALSE]}).json()
    assert d["status"] == "escalate"
    assert client.get("/api/v1/review/queue", headers=A).status_code == 403  # agents cannot review
    queue = client.get("/api/v1/review/queue", headers=R).json()
    assert [q["id"] for q in queue] == [d["id"]] and queue[0]["agent_id"] == "agent-7"
    assert client.get(f"/api/v1/decisions/{d['id']}", headers=R).status_code == 200  # reviewer may open it
    new = client.post(f"/api/v1/decisions/{d['id']}/reconsider", headers=R, json={"known_facts": [FACT]}).json()
    assert new["status"] == "refrain" and new["parent_id"] == d["id"]
    assert client.get("/api/v1/review/queue", headers=R).json() == []
    hist = client.get("/api/v1/review/history", headers=R).json()
    assert hist[0]["id"] == d["id"] and hist[0]["review"]["reconsidered_as"] == new["id"]


def test_journal_survives_restart(tmp_path):
    env = {**ENV, "THEOTECH_JOURNAL": str(tmp_path / "j.jsonl")}
    c1 = TestClient(create_web_app(env))
    d = c1.post("/api/v1/decisions", headers=A, json={"situation": "Pick a day", "options": ["Meet Tuesday", "Meet Wednesday"]}).json()
    c1.post(f"/api/v1/decisions/{d['id']}/resolve", headers=R, json={"selected_option": "Meet Tuesday", "rationale": "Room is free"})
    c2 = TestClient(create_web_app(env))
    got = c2.get(f"/api/v1/decisions/{d['id']}", headers=R).json()
    assert got["final_option"] == "Meet Tuesday" and got["review"]["reviewer"] == "Jessica Weaver"


def test_packaged_schema_matches_sql_folder():
    a = (ROOT / "sql" / "decision_schema.sql").read_text()
    b = (ROOT / "src" / "theotech" / "decision" / "decision_schema.sql").read_text()
    assert a == b
