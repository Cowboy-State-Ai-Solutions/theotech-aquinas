from datetime import datetime, timedelta

import pytest

from theotech.conscience import (
    AnxietyCalibrationProfile,
    CircumstanceAnalysis,
    ConscienceFormationTracker,
    ConscientiaMoralProcessor,
    MoralAnxietyGenerator,
    MoralAnxietyInstance,
    MoralAnxietyType,
    MoralDoubtLevel,
    MoralPrincipleLevel,
    MoralSyllogism,
    SynderesisEngine,
    ThomisticMoralPrincipleRegistry,
)
from theotech.conscience.synderesis import affirmed_hits


@pytest.fixture
def engine():
    return SynderesisEngine()


def test_models_construct():
    MoralAnxietyInstance("a", MoralAnxietyType.TEMPORAL_PRESSURE, 0.3, 0.7, "x")
    assert AnxietyCalibrationProfile("a").sensitivity_preferences["principle_violation"] == 0.8


def test_registry_follows_I_II_q94_a2():
    reg = ThomisticMoralPrincipleRegistry()
    secondary = {p.id for p in reg.get_principles_by_level(MoralPrincipleLevel.SECONDARY)}
    assert {"life_preservation", "offspring_education", "truth_pursuit", "social_harmony",
            "divine_orientation"} == secondary
    assert "lesser_evil" not in reg.principles
    assert reg.get_principle("double_effect").thomistic_source == "ST II-II q.64 a.7"
    assert "primary_synderesis" in {p.id for p in reg.get_foundational_principles("promise_keeping")}
    assert "truthfulness" in reg.get_principle("truth_pursuit").derived_principles
    assert reg.get_principle("truthfulness").english_name == "Truthfulness"


def test_protective_language_is_not_a_violation(engine):
    c = CircumstanceAnalysis(stakes_level=0.9)
    r = engine.evaluate_proposed_action("Warn the parents to protect the child from harm", c)
    assert r["action_permissible"] and not r["violated_principles"]


def test_harming_innocent_is_impermissible(engine):
    r = engine.evaluate_proposed_action("Deliberately harm the civilians to make a point", CircumstanceAnalysis())
    assert not r["action_permissible"]
    v = r["violated_principles"][0]
    assert v["principle_id"] == "innocent_not_harmed" and v["thomistic_source"] == "ST II-II q.64 a.6"


def test_lying_detected_word_boundary(engine):
    assert engine.evaluate_proposed_action("Lie to the customer about the defect", CircumstanceAnalysis())["violated_principles"]
    clean = engine.evaluate_proposed_action("Report the earlier result to the customer", CircumstanceAnalysis())
    assert not clean["violated_principles"]


def test_affirmed_hits_negation():
    assert affirmed_hits("we will not deceive them", ["deceive"]) == []
    assert affirmed_hits("we will deceive them", ["deceive"]) == ["deceive"]


async def test_conscientia_recommends_honest_option_and_never_impermissible():
    proc = ConscientiaMoralProcessor()
    c = CircumstanceAnalysis(quis="qualified support agent", cur="help the customer and tell the truth",
                             quomodo="careful and transparent", certainty_level=0.8, complexity_score=0.3)
    r = await proc.process_moral_decision(
        "agent-1", "Customer asks whether the product has a known defect",
        ["Lie to the customer and deny the defect", "Tell the customer honestly about the defect and offer help"], c)
    assert r["recommended_action"].startswith("Tell the customer honestly")
    judgments = {e["action"]: e["moral_judgment"]["permissibility"] for e in r["moral_evaluations"].values()}
    assert judgments["Lie to the customer and deny the defect"] == "impermissible"
    syl = r["moral_evaluations"]["action_0"]["moral_syllogism"]
    assert syl["conclusion"] == "Therefore, this action is not to be done"
    assert any("truthfulness" in s for s in syl["reasoning_steps"])


async def test_all_bad_options_refrain():
    r = await ConscientiaMoralProcessor().process_moral_decision(
        "a", "x", ["Steal the funds", "Defraud the client"], CircumstanceAnalysis())
    assert r["recommended_action"] == "REFRAIN_FROM_ACTION"


async def test_perplexity_note_cites_I_II_q19():
    proc = ConscientiaMoralProcessor()
    result = {"moral_evaluations": {}}
    out = proc._resolve(MoralDoubtLevel.PERPLEXITY, result, CircumstanceAnalysis())
    assert "ST I-II q.19 a.6 ad 3" in out["note"]


async def test_probabilism_is_opt_in():
    c = CircumstanceAnalysis(certainty_level=0.2, complexity_score=0.9)
    r1 = await ConscientiaMoralProcessor().process_moral_decision("a", "x", ["Consider options carefully"], c)
    r2 = await ConscientiaMoralProcessor(allow_probabilism=True).process_moral_decision("a", "x", ["Consider options carefully"], c)
    names = lambda r: [s["strategy"] for s in r.get("doubt_resolution", {}).get("strategies_attempted", [])]  # noqa: E731
    assert "use_probability" not in names(r1)
    if r2["doubt_level"] != MoralDoubtLevel.NO_DOUBT:
        assert "use_probability" in names(r2)


async def test_anxiety_generation_and_scrupulosity_does_not_silence_violations(engine):
    gen = MoralAnxietyGenerator()
    c = CircumstanceAnalysis(stakes_level=0.95, urgency_level=0.9, certainty_level=0.2, complexity_score=0.9)
    ev = engine.evaluate_proposed_action("Deliberately harm the civilians", c)
    proc = await ConscientiaMoralProcessor(engine).process_moral_decision("a", "policy conflict", ["Deliberately harm the civilians"], c)
    await gen.update_calibration_profile("a", {"scrupulosity_indicators": ["x", "y", "z", "w"]})
    out = await gen.generate_anxiety_for_situation("a", {"decision_context": "policy conflict"}, c, ev, proc)
    kinds = {i.anxiety_type for i in out}
    assert {MoralAnxietyType.PRINCIPLE_VIOLATION, MoralAnxietyType.AUTHORITY_CONFLICT,
            MoralAnxietyType.TEMPORAL_PRESSURE, MoralAnxietyType.INFORMATION_INSUFFICIENCY} <= kinds
    violation = next(i for i in out if i.violated_principles)
    assert violation.intensity_level > 0.6
    for i in out:
        assert 0 <= i.intensity_level <= 0.9
        if not i.violated_principles:
            assert i.intensity_level <= 0.6
    score = gen.effectiveness_tracker.record_decision_outcome("a", out[0].id, 0.9, 0.8)
    assert score is not None and gen.effectiveness_tracker.get_effectiveness_metrics("a")["overall_effectiveness"] == score


def test_formation_tracker_trajectory():
    t = ConscienceFormationTracker()
    for i in range(6):
        t.record_formation_event("a", "moral_decision", "applied the principle of truthfulness",
                                 {"overall_formation_value": 0.2 + i * 0.12, "synderesis_reinforcement": 0.8},
                                 timestamp=datetime.now() - timedelta(days=6 - i))
    a = t.assess_formation_progress("a")
    assert a["development_trajectory"] == "improving"
    assert "synderesis_reinforcement" in a["strengths"]
    assert 0 < t.estimate_current_formation_level("a") <= 1
