import json

import pytest

from theotech.scripture import (
    InMemoryTextSource,
    Passage,
    Provenance,
    ProvenanceKind,
    Reading,
    SacredTextEngine,
    Sense,
    Testament as TestamentKind,
    Versification,
    formation_exemplars,
    parse_reference,
    premise_candidates,
)
from theotech.scripture.canon import book_count
from theotech.virtue.models import VirtueType


@pytest.fixture
def engine():
    return SacredTextEngine()


def test_canon_is_73_books():
    assert book_count() == (46, 27)


@pytest.mark.parametrize("text,book,ch,vs,ve", [
    ("1 Cor 5:7", "1 Corinthians", 5, 7, None), ("Ex 12:1-14", "Exodus", 12, 1, 14),
    ("Jn 6", "John", 6, None, None), ("Sirach 3:3", "Sirach", 3, 3, None), ("Apoc 19:9", "Revelation", 19, 9, None),
    ("2Kgs 5:14", "2 Kings", 5, 14, None),
])
def test_parse_reference(text, book, ch, vs, ve):
    r = parse_reference(text)
    assert (r.book, r.chapter, r.verse_start, r.verse_end) == (book, ch, vs, ve)


def test_bad_references():
    with pytest.raises(ValueError):
        parse_reference("Hezekiah 1:1")
    with pytest.raises(ValueError):
        parse_reference("John 3:16-10")


def test_every_seed_reading_is_valid_and_sourced(engine):
    assert engine.readings
    for r in engine.readings:
        assert r.provenance and r.trusted
    for ref in {str(r.passage) for r in engine.readings}:
        interp = engine.interpret(ref)
        assert interp.is_valid, [v.message for v in interp.violations if v.severity == "error"]


def test_passover_fourfold(engine):
    i = engine.interpret("Exodus 12:5")
    assert set(i.senses_present()) == set(Sense)
    allegory = i.readings[Sense.ALLEGORICAL][0]
    assert any(str(f) == "1 Corinthians 5:7" for f in allegory.fulfilled_in)
    assert all(f.testament is TestamentKind.NEW for f in allegory.fulfilled_in)
    assert allegory.founded_on == i.readings[Sense.LITERAL][0].id
    assert not allegory.usable_as_argument


def test_only_literal_is_argument_and_premises_flow_to_conscience(engine):
    i = engine.interpret("Exodus 20:16")
    premises = premise_candidates(i)
    assert [p.principle_id for p in premises] == ["truthfulness"]
    passover = engine.interpret("Exodus 12:1-14")
    assert premise_candidates(passover) == []  # the 'truthfulness' link is on a spiritual reading
    assert any(v.rule == "R3_argument_only_from_literal" and v.severity == "warning" for v in passover.violations)


def test_reverse_lookup(engine):
    types = engine.types_fulfilled_in("John 6:35")
    assert [str(t.passage) for t in types] == ["Exodus 16:1-36"]


def test_exemplars_map_to_virtue_engine(engine):
    ex = formation_exemplars(engine.interpret("1 Peter 2:21"))
    assert ex and ex[0].virtue is VirtueType.FORTITUDO and ex[0].usable_as_argument


def test_allegory_of_new_testament_passage_is_rejected(engine):
    lit = engine.add_reading(Reading(parse_reference("John 2:19-21"), Sense.LITERAL, "Jesus speaks of the temple of his body",
                                     [Provenance(ProvenanceKind.SCRIPTURE_ITSELF, "John 2:21")]))
    engine.add_reading(Reading(parse_reference("John 2:19-21"), Sense.ALLEGORICAL, "bad", [Provenance(ProvenanceKind.EDITOR, "x")],
                               founded_on=lit.id, fulfilled_in=[parse_reference("Hebrews 9:11")]))
    i = engine.interpret("John 2:19")
    assert not i.is_valid and any(v.rule == "R2_allegory_old_to_new" for v in i.violations)


def test_spiritual_reading_without_literal_and_without_source_rejected(engine):
    engine.add_reading(Reading(parse_reference("Ruth 1:16"), Sense.ANAGOGICAL, "x", []))
    rules = {v.rule for v in engine.interpret("Ruth 1:16").violations}
    assert {"R1_founded_on_literal", "R4_provenance_required"} <= rules


def test_unknown_virtue_rejected(engine):
    engine.add_reading(Reading(parse_reference("Ruth 1:16"), Sense.LITERAL, "Ruth's fidelity",
                               [Provenance(ProvenanceKind.EDITOR, "curator")], virtues=["loyalty"]))
    assert any(v.rule == "R7_known_identifiers" for v in engine.interpret("Ruth 1:16").violations)


class FabricatingInterpreter:
    """Pretends to cite a Church Father for an invented reading."""

    def propose(self, passage, sense, literal):
        return [Reading(passage.reference, sense, f"invented {sense.value} reading",
                        [Provenance(ProvenanceKind.PATRISTIC, "Augustine, Sermon 9999")])]


def test_model_proposals_are_quarantined():
    engine = SacredTextEngine(interpreter=FabricatingInterpreter())
    without = engine.interpret("Ruth 1:16")
    assert not any(without.readings.values()) and without.notes
    i = engine.interpret("Ruth 1:16", include_proposals=True)
    for readings in i.readings.values():
        for r in readings:
            assert r.provenance[0].kind is ProvenanceKind.MODEL_GENERATED and not r.trusted
            assert "Sermon 9999" in r.provenance[0].note
            assert not r.usable_as_argument
    assert any(v.rule == "R5_model_output_is_proposal" for v in i.violations)
    assert formation_exemplars(i) == []


def test_other_traditions_are_read_literally(engine):
    i = engine.interpret("Exodus 12:1-14", tradition="jewish")
    assert i.senses_present() == [Sense.LITERAL] and i.is_valid
    assert any("R6" in n for n in i.notes)
    j = SacredTextEngine(interpreter=FabricatingInterpreter()).interpret("Ruth 1:16", tradition="jewish",
                                                                          include_proposals=True)
    assert j.senses_present() == [Sense.LITERAL]


def test_text_source_and_versification(tmp_path, engine):
    p = tmp_path / "dr.json"
    p.write_text(json.dumps({"translation": "Douay-Rheims (sample)", "versification": "vulgate",
                             "verses": {"Jonah 2:1": "[verse text]", "Jonah 2:2": "[next]"}}))
    src = InMemoryTextSource.from_json(p)
    assert src.get_text(parse_reference("Jonah 2:1-2", Versification.VULGATE)) == "[verse text] [next]"
    assert src.get_text(parse_reference("Jonah 2:1")) is None  # modern numbering not silently mixed
    eng = SacredTextEngine(text_source=src)
    i = eng.interpret(parse_reference("Jonah 2:1", Versification.VULGATE))
    assert i.passage.text == "[verse text]"


def test_cassian_jerusalem_example(engine):
    t = engine.theme("Jerusalem")
    assert t.readings[Sense.ANAGOGICAL] == "the heavenly city of God"
    assert t.provenance.citation == "John Cassian, Conferences XIV.8"


def test_readings_with_rule_errors_never_reach_downstream_outputs():
    # External verification of v0.2.1 found invalid readings could still reach exemplars and premises.
    from theotech.scripture import Provenance, ProvenanceKind, Reading, SacredTextEngine, Sense
    from theotech.scripture.bridge import formation_exemplars, premise_candidates
    from theotech.scripture.canon import parse_reference
    ref = parse_reference("John 2:1-11")
    bad = [Reading(ref, Sense.ALLEGORICAL, "Allegory of a New Testament passage (violates R2)",
                   [Provenance(ProvenanceKind.EDITOR, "test")], virtues=["caritas"]),
           Reading(ref, Sense.LITERAL, "Literal reading naming an unknown principle (violates R7)",
                   [Provenance(ProvenanceKind.EDITOR, "test")], principles=["no_such_principle"])]
    interp = SacredTextEngine(readings=bad).interpret(ref)
    assert {v.rule for v in interp.violations} >= {"R2_allegory_old_to_new", "R7_known_identifiers"}
    assert formation_exemplars(interp) == [] and premise_candidates(interp) == []
