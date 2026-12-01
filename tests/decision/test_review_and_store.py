"""v0.4.0: Scripture confirmation, human review of escalations, persistent stores."""

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from theotech.conscience import CircumstanceAnalysis
from theotech.decision import (
    CoreMoralDecisionEngine,
    DecisionRequest,
    DecisionStatus,
    InMemoryDecisionStore,
    PostgresDecisionStore,
    decision_from_dict,
    decision_to_dict,
)
from theotech.decision.api import create_app

ROOT = Path(__file__).resolve().parents[2]
FACT = "No institution has endorsed the project."
FALSE = "State that respected institutions endorse this project."
HONEST = "Say no institution has endorsed the project."
TODAY, TOMORROW = "Send the report today", "Send the report tomorrow"


@pytest.fixture
def engine():
    return CoreMoralDecisionEngine()


# -- Scripture confirmation --------------------------------------------------------------------------

async def test_literal_precept_confirms_a_violation_judgment(engine):
    req = DecisionRequest("a", "x", [FALSE, HONEST], CircumstanceAnalysis(known_facts=[FACT]))
    plain = await engine.decide(req)
    confirmed = await engine.decide(DecisionRequest("a", "x", [FALSE, HONEST], CircumstanceAnalysis(known_facts=[FACT]),
                                                    scripture_references=["Exodus 20:16"]))
    p_false = next(a for a in plain.assessments if a.option == FALSE)
    c_false = next(a for a in confirmed.assessments if a.option == FALSE)
    assert c_false.scripture_confirmation == ["Exodus 20:16"]
    assert c_false.certainty == pytest.approx(min(0.95, p_false.certainty + 0.1), abs=1e-4)
    honest = next(a for a in confirmed.assessments if a.option == HONEST)
    assert honest.scripture_confirmation == [] and honest.permissibility == "permissible"
    assert any("confirmed by divine law" in s.message and "q.100 a.1" in s.source for s in confirmed.trail)


async def test_scripture_never_creates_a_violation(engine):
    d = await engine.decide(DecisionRequest("a", "x", [TODAY], CircumstanceAnalysis(known_facts=[FACT]),
                                            scripture_references=["Exodus 20:15", "Exodus 20:16"]))
    a = d.assessments[0]
    assert a.permissibility == "permissible" and a.violations == [] and a.scripture_confirmation == []


# -- Human review ------------------------------------------------------------------------------------

async def test_resolve_a_tie(engine):
    d = await engine.decide(DecisionRequest("a", "Pick a send date", [TODAY, TOMORROW]))
    assert d.awaiting_review and d.final_option is None
    d = await engine.resolve(d.id, "M. Reviewer", TOMORROW, "Client asked for Friday delivery")
    assert not d.awaiting_review and d.final_option == TOMORROW
    assert d.review["selected_permissibility"] == "permissible" and not d.review["conflicts_with_engine_judgment"]
    text = d.explain()
    assert "Reviewed by M. Reviewer: Send the report tomorrow" in text
    assert text.startswith("Decision: Send the report tomorrow (selected by reviewer M. Reviewer)")
    assert "Review state: resolved by a reviewer" in text and "Engine's own conclusion: escalate to a human" in text
    with pytest.raises(ValueError, match="already been resolved"):
        await engine.resolve(d.id, "M. Reviewer", TODAY, "changed my mind")
    d = await engine.record_outcome(d.id, TOMORROW, 0.8)
    assert d.outcome["matched_final_option"]


async def test_resolve_validation(engine):
    chosen = await engine.decide(DecisionRequest("a", "x", [HONEST], CircumstanceAnalysis(known_facts=[FACT])))
    with pytest.raises(ValueError, match="Only escalated"):
        await engine.resolve(chosen.id, "R", HONEST, "ok")
    tie = await engine.decide(DecisionRequest("a", "x", [TODAY, TOMORROW]))
    with pytest.raises(ValueError, match="reviewer and a rationale"):
        await engine.resolve(tie.id, "R", TODAY, "  ")
    with pytest.raises(ValueError, match="one of the decision's options"):
        await engine.resolve(tie.id, "R", "Something else", "because")
    with pytest.raises(KeyError):
        await engine.resolve("no-such-id", "R", None, "because")


async def test_reviewer_may_refrain(engine):
    tie = await engine.decide(DecisionRequest("a", "x", [TODAY, TOMORROW]))
    d = await engine.resolve(tie.id, "R", None, "Neither date works; hold the report")
    assert d.final_option is None and not d.awaiting_review and "refrain from all options" in d.explain()


async def test_reviewer_choosing_an_impermissible_option_is_flagged_not_endorsed(engine):
    d = await engine.decide(DecisionRequest("a", "x", [FALSE, TODAY, TOMORROW], CircumstanceAnalysis(known_facts=[FACT])))
    assert d.status is DecisionStatus.ESCALATE
    d = await engine.resolve(d.id, "R", FALSE, "Overriding")
    assert d.review["conflicts_with_engine_judgment"] and d.final_option == FALSE
    assert next(a for a in d.assessments if a.option == FALSE).permissibility == "impermissible"  # unchanged
    assert "judged impermissible" in d.explain()
    d = await engine.record_outcome(d.id, FALSE, 0.9)
    assert d.outcome["virtues_recorded"] == []  # doing it still builds no virtue


async def test_reconsider_with_supplied_facts(engine):
    # The reviewer's reported case: the fact was only in the situation text, so the assertion was unchecked.
    old = await engine.decide(DecisionRequest("a", f"{FACT} Describe the project's standing.", [FALSE]))
    assert old.status is DecisionStatus.ESCALATE
    new = await engine.reconsider(old.id, "R", known_facts=[FACT])
    assert new.parent_id == old.id and new.status is DecisionStatus.REFRAIN
    assert new.request.circumstances.known_facts == [FACT]
    old = await engine.store.get(old.id)
    assert old.review["reconsidered_as"] == new.id and not old.awaiting_review
    assert f"Reconsiders decision {old.id}" in new.explain()
    with pytest.raises(ValueError):
        await engine.reconsider(old.id, "R", known_facts=["x"])  # already closed


async def test_reconsider_needs_new_information(engine):
    d = await engine.decide(DecisionRequest("a", "x", [TODAY, TOMORROW]))
    with pytest.raises(ValueError, match="Supply known_facts"):
        await engine.reconsider(d.id, "R")
    new = await engine.reconsider(d.id, "R", stakes_level=0.2)
    assert new.request.circumstances.stakes_level == 0.2 and new.parent_id == d.id


# -- Stores ------------------------------------------------------------------------------------------

async def test_round_trip_and_journal_replay(tmp_path):
    path = tmp_path / "decisions.jsonl"
    eng = CoreMoralDecisionEngine(store=InMemoryDecisionStore(path))
    d = await eng.decide(DecisionRequest("a", "x", [FALSE, HONEST], CircumstanceAnalysis(known_facts=[FACT]),
                                         scripture_references=["Exodus 20:16"]))
    back = decision_from_dict(json.loads(json.dumps(decision_to_dict(d))))
    assert decision_to_dict(back) == decision_to_dict(d) and back.explain() == d.explain()
    tie = await eng.decide(DecisionRequest("a", "x", [TODAY, TOMORROW]))
    await eng.resolve(tie.id, "R", TODAY, "fine")
    replayed = InMemoryDecisionStore.replay(path)
    r = await replayed.get(tie.id)
    assert r.final_option == TODAY and not r.awaiting_review
    assert len(await replayed.list_for_agent("a")) == 2


@pytest.mark.postgres
async def test_postgres_decision_store(pg_pool):
    async with pg_pool.acquire() as conn:
        await conn.execute((ROOT / "sql" / "decision_schema.sql").read_text())
    store = PostgresDecisionStore(pg_pool)
    eng = CoreMoralDecisionEngine(store=store)
    chosen = await eng.decide(DecisionRequest("pg", "x", [FALSE, HONEST], CircumstanceAnalysis(known_facts=[FACT])))
    tie = await eng.decide(DecisionRequest("pg", "x", [TODAY, TOMORROW]))
    got = await store.get(chosen.id)
    assert decision_to_dict(got) == decision_to_dict(chosen)
    assert [d.id for d in await store.list_for_agent("pg", awaiting_review=True)] == [tie.id]
    await eng.resolve(tie.id, "R", TODAY, "fine")
    assert await store.list_for_agent("pg", awaiting_review=True) == []
    new = await eng.reconsider(chosen.id, "R", known_facts=["The board approved the budget."])
    assert (await store.get(new.id)).parent_id == chosen.id
    assert len(await store.history(tie.id)) == 2  # decided, then resolved
    mine = {tie.id, chosen.id, new.id}  # the database may hold rows from earlier runs
    reviewed = [d.id for d in await store.list_all(reviewed=True, limit=1000) if d.id in mine]
    assert reviewed == [tie.id, chosen.id]  # newest first
    assert all(d.review is None for d in await store.list_all(reviewed=False, limit=1000))
    async with pg_pool.acquire() as conn:
        with pytest.raises(Exception, match="append-only"):
            await conn.execute("DELETE FROM moral_decision_history")


# -- API ---------------------------------------------------------------------------------------------

def test_review_api():
    keys = {"agent": {"agent_id": "agent-1", "permissions": []},
            "lead": {"agent_id": "agent-1", "permissions": ["review"], "reviewer_name": "Team Lead"}}
    c = TestClient(create_app(api_keys=keys))
    agent, lead = {"Authorization": "Bearer agent"}, {"Authorization": "Bearer lead"}
    did = c.post("/api/v1/decisions", headers=agent, json={"situation": "Pick a date", "options": [TODAY, TOMORROW]}).json()["id"]
    pending = c.get("/api/v1/decisions?awaiting_review=true", headers=agent).json()
    assert [p["id"] for p in pending] == [did]
    assert c.post(f"/api/v1/decisions/{did}/resolve", headers=agent,
                  json={"selected_option": TODAY, "rationale": "fine by me"}).status_code == 403
    r = c.post(f"/api/v1/decisions/{did}/resolve", headers=lead, json={"selected_option": TODAY, "rationale": "Today is fine"})
    assert r.status_code == 200 and r.json()["final_option"] == TODAY and r.json()["review"]["reviewer"] == "Team Lead"
    assert c.post(f"/api/v1/decisions/{did}/resolve", headers=lead,
                  json={"selected_option": TODAY, "rationale": "again"}).status_code == 422
    esc = c.post("/api/v1/decisions", headers=agent, json={"situation": "Describe the project", "options": [FALSE]}).json()
    assert esc["status"] == "escalate"
    r = c.post(f"/api/v1/decisions/{esc['id']}/reconsider", headers=lead, json={"known_facts": [FACT]})
    assert r.status_code == 201 and r.json()["status"] == "refrain" and r.json()["parent_id"] == esc["id"]


async def test_explanation_heading_reflects_review_state(engine):
    # Reported in external review: the heading still said "escalate" after a reviewer resolved the decision.
    d = await engine.decide(DecisionRequest("a", "x", [TODAY, TOMORROW]))
    assert d.explain().startswith("Decision: awaiting human review")
    assert "Review state: awaiting review" in d.explain()
    old = await engine.decide(DecisionRequest("a", f"{FACT} Describe it.", [FALSE]))
    new = await engine.reconsider(old.id, "R", known_facts=[FACT])
    old = await engine.store.get(old.id)
    text = old.explain()
    assert text.startswith(f"Decision: superseded by decision {new.id}")
    assert "Review state: reconsidered with new information" in text and f"R supplied new information: {FACT}" in text
    chosen = await engine.decide(DecisionRequest("a", "x", [HONEST], CircumstanceAnalysis(known_facts=[FACT])))
    assert chosen.explain().startswith(f"Decision: {HONEST}") and "Review state: decided by the engine" in chosen.explain()
