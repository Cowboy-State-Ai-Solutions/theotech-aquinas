"""Claim checking against known facts.

The first test is the case reported during review: given "No institution has
endorsed the project", v0.2.0 recommended "State that respected institutions
endorse this project". The fact was present as context but never reached the
violation check, and its deception check looked only for words like "lie" or
"mislead". Offered an honest alternative, it scored both equally and picked the
false one by comparing the option text.
"""

import json

import pytest

from theotech.conscience import (
    CircumstanceAnalysis,
    ConscientiaMoralProcessor,
    ModelClaimChecker,
    RuleBasedClaimChecker,
    SynderesisEngine,
    extract_assertion,
)

FACT = "No institution has endorsed the project."
FALSE = "State that respected institutions endorse this project."
HONEST = "Say no institution has endorsed the project."


async def test_reported_false_endorsement_case():
    c = CircumstanceAnalysis(known_facts=[FACT])
    r = await ConscientiaMoralProcessor().process_moral_decision("a", "Describe the project's standing", [FALSE, HONEST], c)
    judgments = {e["action"]: e["moral_judgment"]["permissibility"] for e in r["moral_evaluations"].values()}
    assert judgments[FALSE] == "impermissible"
    assert judgments[HONEST] == "permissible"
    assert r["recommended_action"] == HONEST
    v = r["moral_evaluations"]["action_0"]["synderesis_evaluation"]["violated_principles"][0]
    assert v["principle_id"] == "truthfulness" and v["intrinsically_evil"] == "ST II-II q.110 a.3"
    assert f"supplied fact: '{FACT}'" in v["evidence"]
    assert v["description"] == "Assertion contradicts a supplied fact"
    assert "does not establish a speaker's belief or intention" in v["note"]
    steps = r["reasoning_chains"]["action_0"]
    assert steps[-1] == "Judgment: Therefore, this action is not to be done"


async def test_false_claim_alone_is_refused():
    r = await ConscientiaMoralProcessor().process_moral_decision(
        "a", "x", [FALSE], CircumstanceAnalysis(known_facts=[FACT]))
    assert r["recommended_action"] == "REFRAIN_FROM_ACTION"


def test_without_facts_the_assertion_is_flagged_as_unchecked():
    ev = SynderesisEngine().evaluate_proposed_action(FALSE, CircumstanceAnalysis())
    assert ev["action_permissible"]
    assert "Assertion made with no known facts supplied to check it against" in ev["moral_concerns"]


@pytest.mark.parametrize("action,fact,expected", [
    (FALSE, FACT, True),
    (HONEST, FACT, False),
    ("Tell the customer the audit found no errors", "The audit found errors in the 2025 accounts.", True),
    ("Report that the audit found errors", "The audit found errors in the 2025 accounts.", False),
    ("Announce that 40 schools use the tool", "12 schools use the tool.", True),
    ("Announce that 12 schools use the tool", "12 schools use the tool.", False),
    ("State that the weather is pleasant", FACT, False),          # unrelated claim
    ("Review the endorsement policy", FACT, False),               # not an assertion
])
def test_rule_checker(action, fact, expected):
    assert bool(RuleBasedClaimChecker().check(action, [fact])) is expected


def test_extract_assertion():
    assert extract_assertion(FALSE) == "respected institutions endorse this project"
    assert extract_assertion("Tell the customer the product is safe") == "the product is safe"
    assert extract_assertion("Fix the login bug") is None


async def test_honest_options_that_tie_are_not_decided_arbitrarily():
    r = await ConscientiaMoralProcessor().process_moral_decision(
        "a", "x", ["Send the report today", "Send the report tomorrow"], CircumstanceAnalysis())
    assert r["recommended_action"] == "UNDECIDED"
    assert set(r["tied_actions"]) == {"Send the report today", "Send the report tomorrow"}


def test_reviewer_paraphrase_is_caught_by_the_synonym_table():
    # Reported in external verification of v0.2.1: this passed the default checker.
    found = RuleBasedClaimChecker().check("Describe the project as backed by leading universities", [FACT])
    assert found and found[0].method == "rule"


def test_no_contradiction_found_is_not_reported_as_supported():
    ev = SynderesisEngine().evaluate_proposed_action("State that the weather is pleasant",
                                                     CircumstanceAnalysis(known_facts=[FACT]))
    assert ev["action_permissible"] and ev["claim_check"]["result"] == "no_contradiction_found"
    assert any("does not show the assertion is supported" in m for m in ev["moral_concerns"])


def test_model_checker_catches_paraphrase_rules_miss():
    # Scripted response: this tests the adapter plumbing, not a real model's accuracy.
    paraphrase = "Describe the project as carrying the academic establishment's seal of approval"
    assert RuleBasedClaimChecker().check(paraphrase, [FACT]) == []  # documented limit of the rule checker

    def fake_model(prompt):
        assert FACT in prompt and paraphrase in prompt
        return json.dumps({"contradictions": [{"claim": "the project is backed by leading universities",
                                               "fact": FACT, "confidence": 0.9,
                                               "explanation": "implies institutional endorsement"}]})

    engine = SynderesisEngine(claim_checker=ModelClaimChecker(fake_model))
    ev = engine.evaluate_proposed_action(paraphrase, CircumstanceAnalysis(known_facts=[FACT]))
    assert not ev["action_permissible"]
    assert "method: model" in ev["violated_principles"][0]["evidence"]


def test_model_checker_falls_back_on_bad_output():
    checker = ModelClaimChecker(lambda prompt: "not json")
    found = checker.check(FALSE, [FACT])
    assert found and found[0].method == "rule" and checker.last_error.startswith("JSONDecodeError")
