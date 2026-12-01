"""Aquinas and Catena Aurea readings: shown, but untrusted until a person verifies them."""

import pytest

from theotech.scripture import SOURCE_ENTRIES, SacredTextEngine, Sense, formation_exemplars, verify_source_reading


@pytest.fixture
def engine():
    return SacredTextEngine(include_sources=True)


def test_every_source_attaches_to_a_literal_reading_and_validates(engine):
    passages = {e.passage for e in SOURCE_ENTRIES}
    for p in passages:
        interp = engine.interpret(p)
        assert interp.is_valid, [v.message for v in interp.violations]
    added = [r for r in engine.readings if any(x.source_url for x in r.provenance)]
    assert len(added) == len(SOURCE_ENTRIES) == 7
    assert all(r.founded_on and not r.trusted for r in added)
    assert all(x.citation and x.source_url.startswith("https://") for r in added for x in r.provenance)


def test_unverified_sources_are_shown_but_never_used(engine):
    interp = engine.interpret("Numbers 21:4-9")
    cites = [p.citation for rs in interp.readings.values() for r in rs for p in r.provenance]
    assert "Aquinas, Super Ioannem c.3 lect.2 n.475 (on John 3:15)" in cites
    assert not any("Super Ioannem" in e.citations[0] for e in formation_exemplars(interp))


def test_human_verification_makes_a_reading_usable(engine):
    moral = next(r for r in engine.readings if r.sense is Sense.MORAL and "n.475" in r.provenance[0].citation)
    with pytest.raises(ValueError):
        verify_source_reading(moral, "", "Larcher tr., Magi Books 1980")
    verify_source_reading(moral, "J. Reviewer", "Larcher tr., Commentary on John, Part I")
    assert moral.trusted and moral.provenance[0].checked_by == "J. Reviewer"
    ex = formation_exemplars(engine.interpret("Numbers 21:4-9"))
    assert any(e.virtue.value == "fides" and not e.usable_as_argument for e in ex)  # moral sense: formation only


def test_sources_are_opt_in():
    assert not any(any(x.source_url for x in r.provenance) for r in SacredTextEngine().readings)
