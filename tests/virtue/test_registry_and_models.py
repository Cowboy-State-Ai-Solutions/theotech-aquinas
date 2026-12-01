import pytest

from theotech.virtue import Acquisition, VirtueCategory, VirtueInstance, VirtueType
from theotech.virtue.models import VirtueAcquisitionEvent


def test_every_virtue_type_is_defined(registry):
    assert set(registry.virtue_definitions) == set(VirtueType)
    for vt, d in registry.virtue_definitions.items():
        assert d.virtue_type == vt and d.latin_name and d.english_name and d.thomistic_source.startswith("ST ")


def test_categories(registry):
    assert set(registry.get_cardinal_virtues()) == {
        VirtueType.PRUDENTIA, VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA}
    assert set(registry.get_theological_virtues()) == {VirtueType.FIDES, VirtueType.SPES, VirtueType.CARITAS}
    assert set(registry.get_intellectual_virtues()) == {
        VirtueType.INTELLECTUS, VirtueType.SCIENTIA, VirtueType.SAPIENTIA, VirtueType.ARS}


def test_theological_virtues_are_infused_others_acquired(registry):
    for vt, d in registry.virtue_definitions.items():
        expected = Acquisition.INFUSED if d.category == VirtueCategory.THEOLOGICAL else Acquisition.ACQUIRED
        assert d.acquisition == expected


def test_prudence_parts_match_ST_II_II_q48(registry):
    d = registry.get_virtue_definition(VirtueType.PRUDENTIA)
    assert d.integral_parts == ["memoria", "intellectus", "docilitas", "solertia", "ratio",
                                "providentia", "circumspectio", "cautio"]
    assert d.potential_parts == ["eubulia", "synesis", "gnome"]
    assert any("militaris" in p for p in d.subjective_parts)


def test_temperance_parts_match_ST_II_II_q143(registry):
    d = registry.get_virtue_definition(VirtueType.TEMPERANTIA)
    assert len(d.integral_parts) == 2
    assert d.subjective_parts == ["abstinentia", "sobrietas", "castitas", "pudicitia"]


def test_fortitude_has_no_subjective_parts_and_endurance_is_chief_act(registry):
    d = registry.get_virtue_definition(VirtueType.FORTITUDO)
    assert d.subjective_parts == []
    assert "chief act" in d.acts_and_effects[0] and d.acts_and_effects[0].startswith("sustinere")


def test_faith_has_no_acts_of_religion_as_parts(registry):
    d = registry.get_virtue_definition(VirtueType.FIDES)
    assert not ({"devotio", "oratio", "adoratio"} & set(d.potential_parts))


def test_prudence_governs_moral_virtues(registry):
    h = registry.virtue_hierarchy
    for v in (VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA):
        assert h.get_governing_virtue(v) == VirtueType.PRUDENTIA
    assert set(h.get_influenced_virtues(VirtueType.PRUDENTIA, "governs")) == {
        VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA}


def test_every_relationship_cites_a_source(registry):
    for rel in registry.virtue_hierarchy.relationships:
        assert rel.thomistic_basis.startswith("ST ")


def test_dataclasses_construct_without_type_error():
    inst = VirtueInstance(VirtueType.PRUDENTIA, "context text here", 0.7, 0.8)
    assert inst.id and inst.timestamp
    ev = VirtueAcquisitionEvent(VirtueType.IUSTITIA, "choice", "ctx", 0.6, 0.5, 3, 0.4, 0.45)
    assert ev.id


@pytest.mark.parametrize("strength,confidence", [(1.5, 0.8), (0.8, -0.1)])
def test_instance_rejects_out_of_range(strength, confidence):
    with pytest.raises(ValueError):
        VirtueInstance(VirtueType.PRUDENTIA, "context text here", strength, confidence)
