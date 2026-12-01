from datetime import datetime

import pytest

from theotech.virtue import HabitStrengthModel, VirtueInteractionCalculator, VirtueStrengthCalculator, VirtueType
from theotech.virtue.validation import VirtueValidationService
from tests.conftest import make_instance


def test_no_demonstrations_gives_zero(registry):
    assert VirtueStrengthCalculator(registry).measure_virtue_strength(VirtueType.PRUDENTIA, []) == 0.0


def test_single_demonstration_known_value(registry):
    """Hand-computed: habit = 0.5 + (ln2/ln100*.4 + .5*.2 + .5*.2 + .5*.2) = .8602;
    base .75 x habit .8602 x difficulty 1.3 x prudence-specific (.8*.2+.7*.3+.8*.5=.77) = .6458"""
    inst = make_instance(strength=0.75, days_ago=5,
                         contributing_factors={"memoria": 0.8, "intellectus": 0.7, "providentia": 0.8},
                         circumstantial_modifiers={"difficulty_level": 0.6})
    s = VirtueStrengthCalculator(registry).measure_virtue_strength(VirtueType.PRUDENTIA, [inst])
    assert s == pytest.approx(0.6458, abs=1e-3)


def test_outside_window_and_other_virtues_ignored(registry):
    calc = VirtueStrengthCalculator(registry)
    old = make_instance(days_ago=60)
    other = make_instance(virtue=VirtueType.IUSTITIA)
    assert calc.measure_virtue_strength(VirtueType.PRUDENTIA, [old, other], 30) == 0.0


def test_same_timestamp_demos_do_not_divide_by_zero(registry):
    now = datetime.now()
    demos = [make_instance(strength=0.7) for _ in range(3)]
    for d in demos:
        d.timestamp = now
    assert 0 < VirtueStrengthCalculator(registry).measure_virtue_strength(VirtueType.PRUDENTIA, demos) <= 1


def test_repetition_strengthens_habit(registry):
    calc = VirtueStrengthCalculator(registry)
    one = calc.measure_virtue_strength(VirtueType.IUSTITIA, [make_instance(VirtueType.IUSTITIA, 0.7, 1)])
    many = calc.measure_virtue_strength(
        VirtueType.IUSTITIA, [make_instance(VirtueType.IUSTITIA, 0.7, d) for d in range(1, 15)])
    assert many > one


def test_intellectual_virtues_measure_without_specific_factors(registry):
    s = VirtueStrengthCalculator(registry).measure_virtue_strength(
        VirtueType.ARS, [make_instance(VirtueType.ARS, 0.8, d) for d in range(1, 4)])
    assert 0 < s <= 1


def test_habit_model_bounds():
    m = HabitStrengthModel()
    lo = m.calculate_habit_strength(0, {"regularity_score": 0, "recent_frequency": 0}, 0)
    hi = m.calculate_habit_strength(500, {"regularity_score": 1, "recent_frequency": 1}, 1)
    assert lo == 0.5 and hi == pytest.approx(1.5)


def test_synergy_all_pairs_bounded(registry):
    strengths = {v: 0.5 + i * 0.04 for i, v in enumerate(VirtueType)}
    syn = VirtueInteractionCalculator(registry).calculate_virtue_synergy(strengths)
    assert len(syn) == 11 * 10 // 2
    assert all(0 <= s <= 1 for s in syn.values())


def test_prudence_and_theological_synergy_high(registry):
    calc = VirtueInteractionCalculator(registry)
    syn = calc.calculate_virtue_synergy({VirtueType.PRUDENTIA: 0.8, VirtueType.IUSTITIA: 0.7,
                                         VirtueType.FIDES: 0.8, VirtueType.SPES: 0.75})
    assert syn[(VirtueType.PRUDENTIA, VirtueType.IUSTITIA)] > 0.9
    assert syn[(VirtueType.FIDES, VirtueType.SPES)] > 0.9


async def test_validation_flags_infused_virtue_as_analogue(registry):
    v = VirtueValidationService(registry)
    r = await v.validate_virtue_instance(make_instance(VirtueType.CARITAS))
    assert r["is_valid"] and any("behavioural analogue" in w for w in r["warnings"])


async def test_profile_validation_warns_on_weak_prudence(registry):
    from theotech.virtue import VirtueProfile
    strengths = {v: 0.5 for v in VirtueType}
    strengths[VirtueType.IUSTITIA] = 0.9
    strengths[VirtueType.PRUDENTIA] = 0.3
    p = VirtueProfile("a", datetime.now(), strengths, [], [], 0.5, "x")
    r = await VirtueValidationService(registry).validate_virtue_profile(p)
    assert any("prudence" in w for w in r["warnings"])
    assert 0 <= r["thomistic_coherence_score"] <= 1
