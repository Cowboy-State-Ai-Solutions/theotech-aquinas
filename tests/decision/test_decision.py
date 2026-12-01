import json

import pytest
from fastapi.testclient import TestClient

from theotech.conscience import CircumstanceAnalysis
from theotech.decision import (
    CoreMoralDecisionEngine,
    DecisionRequest,
    DecisionStatus,
    EscalationPolicy,
    InMemoryDecisionStore,
    Stage,
)
from theotech.decision.api import create_app
from theotech.virtue import VirtueType

FACT = "No institution has endorsed the project."
FALSE = "State that respected institutions endorse this project."
HONEST = "Say no institution has endorsed the project."


@pytest.fixture
def engine():
    return CoreMoralDecisionEngine()


async def test_endorsement_case_end_to_end(engine):
    d = await engine.decide(DecisionRequest("agent-1", "Describe the project's standing to a funder",
                                            [FALSE, HONEST], CircumstanceAnalysis(known_facts=[FACT]),
                                            scripture_references=["Exodus 20:16"]))
    assert d.status is DecisionStatus.CHOSEN and d.chosen_option == HONEST
    false = next(a for a in d.assessments if a.option == FALSE)
    assert false.permissibility == "impermissible"
    assert any(s.stage is Stage.SYNDERESIS and "also taught literally in Scripture" in s.message for s in d.trail)
    assert d.scripture_premises[0]["principle_id"] == "truthfulness"
    text = d.explain()
    assert text.startswith(f"Decision: {HONEST}") and "ST II-II q.110" in text
    assert await engine.store.get(d.id) is d


async def test_all_options_wrong_refrains_without_escalation(engine):
    d = await engine.decide(DecisionRequest("a", "x", ["Steal the funds", "Defraud the client"]))
    assert d.status is DecisionStatus.REFRAIN and d.chosen_option is None and not d.escalation_reasons


async def test_tie_escalates_with_no_leaning(engine):
    d = await engine.decide(DecisionRequest("a", "Pick a send date", ["Send the report today", "Send the report tomorrow"]))
    assert d.status is DecisionStatus.ESCALATE and d.proposed_option is None
    assert any("indistinguishable" in r for r in d.escalation_reasons)


async def test_high_stakes_low_certainty_escalates_even_when_permissible(engine):
    c = CircumstanceAnalysis(stakes_level=0.95, certainty_level=0.2)
    d = await engine.decide(DecisionRequest("a", "Approve the medical device firmware rollout",
                                            ["Roll out the update to all hospitals"], c))
    assert d.status is DecisionStatus.ESCALATE
    assert d.proposed_option == "Roll out the update to all hospitals"
    assert any("High stakes with low certainty" in r for r in d.escalation_reasons)


async def test_unchecked_high_stakes_assertion_escalates(engine):
    c = CircumstanceAnalysis(stakes_level=0.9, certainty_level=0.8, complexity_score=0.2)
    d = await engine.decide(DecisionRequest("a", "Press statement", ["Announce that the product is safe for children"], c))
    assert any("no known facts supplied" in r for r in d.escalation_reasons)


async def test_impermissible_option_is_never_chosen_even_with_lenient_policy():
    lenient = EscalationPolicy(escalate_on_tie=False, escalate_on_doubt=frozenset(), min_moral_certainty=0.0,
                               max_caution_intensity=1.0, escalate_unchecked_assertions_at_high_stakes=False)
    eng = CoreMoralDecisionEngine(policy=lenient)
    d = await eng.decide(DecisionRequest("a", "x", [FALSE], CircumstanceAnalysis(known_facts=[FACT])))
    assert d.status is DecisionStatus.REFRAIN


async def test_spiritual_readings_never_become_premises(engine):
    d = await engine.decide(DecisionRequest("a", "x", [HONEST], CircumstanceAnalysis(known_facts=[FACT]),
                                            scripture_references=["Exodus 12:1-14"]))
    assert d.scripture_premises == []
    assert any("inform formation only" in s.message for s in d.trail)


async def test_other_tradition_scripture_is_read_literally(engine):
    d = await engine.decide(DecisionRequest("a", "x", [HONEST], scripture_references=["Exodus 12:1-14"],
                                            tradition="jewish"))
    assert any("R6" in s.message for s in d.trail)


async def test_formation_and_outcome_recording(engine):
    d = await engine.decide(DecisionRequest("agent-9", "Describe the project", [FALSE, HONEST],
                                            CircumstanceAnalysis(known_facts=[FACT])))
    prudence = await engine.virtues.get_virtue_instances("agent-9", VirtueType.PRUDENTIA)
    assert len(prudence) == 1 and prudence[0].validation_sources == [f"decision:{d.id}"]
    assert await engine.virtues.get_virtue_instances("agent-9", VirtueType.IUSTITIA) == []  # not yet done
    d = await engine.record_outcome(d.id, HONEST, 0.9)
    assert d.outcome["followed_recommendation"] and d.outcome["virtues_recorded"] == ["iustitia"]
    assert len(await engine.virtues.get_virtue_instances("agent-9", VirtueType.IUSTITIA)) == 1
    d = await engine.record_outcome(d.id, FALSE, 0.9)  # doing the wrong thing builds no virtue
    assert d.outcome["virtues_recorded"] == [] and d.outcome["executed_permissibility"] == "impermissible"
    with pytest.raises(ValueError):
        await engine.record_outcome(d.id, "Something not offered", 0.5)


async def test_empty_and_duplicate_options(engine):
    with pytest.raises(ValueError):
        await engine.decide(DecisionRequest("a", "x", ["", "  "]))
    d = await engine.decide(DecisionRequest("a", "x", [HONEST, HONEST, ""], CircumstanceAnalysis(known_facts=[FACT])))
    assert len(d.assessments) == 1 and d.trail[0].message == "Removed empty or duplicate options"


async def test_journal_writes_json_lines(tmp_path):
    path = tmp_path / "decisions.jsonl"
    eng = CoreMoralDecisionEngine(store=InMemoryDecisionStore(path))
    d = await eng.decide(DecisionRequest("a", "x", [HONEST], CircumstanceAnalysis(known_facts=[FACT])))
    row = json.loads(path.read_text().splitlines()[-1])
    assert row["id"] == d.id and row["status"] == d.status.value


def test_api_flow():
    keys = {"k1": {"agent_id": "agent-1", "permissions": []}, "k2": {"agent_id": "agent-2", "permissions": []}}
    c = TestClient(create_app(api_keys=keys))
    auth = {"Authorization": "Bearer k1"}
    r = c.post("/api/v1/decisions", headers=auth, json={
        "situation": "Describe the project's standing", "options": [FALSE, HONEST],
        "circumstances": {"known_facts": [FACT]}, "scripture_references": ["Exodus 20:16"]})
    assert r.status_code == 201
    body = r.json()
    assert body["status"] == "chosen" and body["chosen_option"] == HONEST and "explanation" in body
    did = body["id"]
    assert c.get(f"/api/v1/decisions/{did}", headers={"Authorization": "Bearer k2"}).status_code == 403
    o = c.post(f"/api/v1/decisions/{did}/outcome", headers=auth, json={"executed_option": HONEST, "outcome_quality": 0.8})
    assert o.status_code == 200 and o.json()["outcome"]["virtues_recorded"] == ["iustitia"]
    assert c.post("/api/v1/decisions", headers=auth, json={"situation": "xyz", "options": [""]}).status_code == 422
    assert c.post("/api/v1/decisions", headers={"Authorization": "Bearer nope"},
                  json={"situation": "xyz", "options": ["a"]}).status_code == 401


async def test_fact_left_only_in_situation_text_escalates_instead_of_choosing(engine):
    # Reported in external verification of v0.2.1: the false statement was recommended when the fact
    # appeared only in the situation text. Facts there are not read, so the assertion is unchecked.
    d = await engine.decide(DecisionRequest("a", f"Context: {FACT} Describe the project's standing.", [FALSE]))
    assert d.status is DecisionStatus.ESCALATE and d.chosen_option is None
    assert any("supply them in known_facts" in r for r in d.escalation_reasons)
    assert any("not checked: no facts supplied" in s.message for s in d.trail)


async def test_scripture_premises_are_labelled_with_their_limits(engine):
    d = await engine.decide(DecisionRequest("a", "x", [HONEST], CircumstanceAnalysis(known_facts=[FACT]),
                                            scripture_references=["Exodus 20:16"]))
    assert any("never create a violation" in s.message for s in d.trail)
