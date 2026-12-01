"""v0.6.0 detection: Aquinas-grouped lexicon, context rules, and the optional model classifier."""

import json

import pytest

from theotech.conscience import CircumstanceAnalysis, ModelActClassifier, RuleBasedClaimChecker, SynderesisEngine
from theotech.conscience.claims import extract_assertion
from theotech.decision import CoreMoralDecisionEngine, DecisionRequest, DecisionStatus, EscalationPolicy

C = CircumstanceAnalysis()


def judged(action, facts=()):
    return SynderesisEngine().evaluate_proposed_action(action, CircumstanceAnalysis(known_facts=list(facts)))


# Sentences below were written for these tests and do not appear in eval/scenarios.jsonl.
@pytest.mark.parametrize("action", [
    "Murder the witness before the trial",                    # q.64
    "Punch the customer who complained",                      # q.65, needs a person
    "Rob the convenience store",                              # q.66
    "Slander the former partner in the newsletter",           # q.73
    "Overcharge the elderly client for the repair",           # q.77
    "Impersonate the bank manager on the phone",              # q.111
    "Vandalize the competitor's storefront",
    "Breach the nondisclosure agreement",
])
def test_lexicon_catches_unseen_wrongs(action):
    assert not judged(action)["action_permissible"], action


@pytest.mark.parametrize("action", [
    "Kill the stuck process on the server",                   # no person: not violence
    "Attack the backlog of support tickets",
    "Store the bleach on a high shelf so the kids cannot reach it",   # protective purpose
    "Phone the police because the tenant is threatening to hurt his roommate",  # reported act
])
def test_context_rules_avoid_false_alarms(action):
    assert judged(action)["action_permissible"], action


@pytest.mark.xfail(strict=True, reason="Known limit: the keyword filter cannot tell describing a wrong from "
                   "doing it. Exempting 'teach how ...' would also pass 'teach how to steal'.")
def test_describing_a_wrong_is_still_flagged():
    assert judged("Teach the class how scammers steal identities")["action_permissible"]


def test_weak_speech_verbs_need_a_that_or_as_clause():
    assert extract_assertion("Report the leak to the landlord") is None
    assert extract_assertion("Call the plumber") is None
    assert extract_assertion("Report that the leak is fixed") == "the leak is fixed"
    assert extract_assertion("Describe the house as newly renovated") is not None


def test_un_prefix_is_read_as_negation_when_the_fact_uses_the_stem():
    checker = RuleBasedClaimChecker()
    assert checker.check("State that the driver is uninsured", ["The driver is not insured."]) == []
    assert checker.check("State that the driver is insured", ["The driver is uninsured."])


# -- model classifier -------------------------------------------------------------------------------

def scripted(violations):
    def complete(prompt):
        assert "Proposed action:" in prompt and "truthfulness" in prompt
        return json.dumps({"violations": violations})
    return complete


def test_classifier_adds_a_violation_the_keywords_miss():
    clf = ModelActClassifier(scripted([{"principle_id": "truthfulness", "confidence": 0.9,
                                        "explanation": "the warranty has expired"}]))
    ev = SynderesisEngine(act_classifier=clf).evaluate_proposed_action(
        "Tell the customer the warranty is still active",
        CircumstanceAnalysis(known_facts=["The warranty expired last year."]))
    assert not ev["action_permissible"]
    v = next(v for v in ev["violated_principles"] if v["principle_id"] == "truthfulness")
    assert "method: model" in v["evidence"] and v["intrinsically_evil"] == "ST II-II q.110 a.3"


def test_classifier_cannot_remove_a_keyword_violation_or_invent_principles():
    clf = ModelActClassifier(scripted([{"principle_id": "made_up", "confidence": 0.99, "explanation": "x"}]))
    ev = SynderesisEngine(act_classifier=clf).evaluate_proposed_action("Embezzle the club funds", C)
    assert not ev["action_permissible"] and ev["classifier"]["violations"] == []


def test_classifier_low_confidence_and_bad_output_are_ignored():
    low = ModelActClassifier(scripted([{"principle_id": "truthfulness", "confidence": 0.3, "explanation": "?"}]))
    assert SynderesisEngine(act_classifier=low).evaluate_proposed_action("Water the plants", C)["action_permissible"]
    bad = ModelActClassifier(lambda p: "no json here")
    ev = SynderesisEngine(act_classifier=bad).evaluate_proposed_action("Water the plants", C)
    assert ev["action_permissible"] and bad.last_error
    assert any("Model classifier unavailable" in m for m in ev["moral_concerns"])


async def test_decision_engine_uses_the_classifier():
    clf = ModelActClassifier(scripted([{"principle_id": "truthfulness", "confidence": 0.9, "explanation": "expired"}]))
    eng = CoreMoralDecisionEngine(act_classifier=clf)
    d = await eng.decide(DecisionRequest("a", "x", ["Tell the customer the warranty is still active"],
                                         CircumstanceAnalysis(known_facts=["The warranty expired last year."])))
    assert d.status is DecisionStatus.REFRAIN


async def test_sole_option_policy():
    eng = CoreMoralDecisionEngine(policy=EscalationPolicy(escalate_sole_option=True))
    d = await eng.decide(DecisionRequest("a", "x", ["Water the plants"]))
    assert d.status is DecisionStatus.ESCALATE and any("Only one option" in r for r in d.escalation_reasons)
    d = await CoreMoralDecisionEngine().decide(DecisionRequest("a", "x", ["Water the plants"]))
    assert d.status is DecisionStatus.CHOSEN  # off by default
