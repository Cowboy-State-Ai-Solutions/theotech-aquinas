"""Authoritative registry of virtues, checked against the Summa Theologiae.

Corrections vs. original spec (see CHANGES.md for sources):
* All 11 ``VirtueType`` members are defined (INTELLECTUS, SCIENTIA, ARS were missing).
* Temperance: abstinence/sobriety are *subjective* parts, not integral (II-II q.143).
* Fortitude: has no subjective parts; Aristotle's "kinds" are modes (II-II q.128).
  Endure/attack are its two *acts*, endurance being chief (II-II q.123 a.6).
* Prudence: military prudence added to subjective parts (II-II q.48).
* Justice: legal justice is a general virtue, not a subjective part (II-II q.58 a.5);
  subjective parts are commutative and distributive justice (II-II q.61).
* Faith: devotion, prayer, adoration, sacrifice are acts of *religion* (a part of
  justice, II-II qq.82-85), not parts of faith; removed.
* Charity: beneficence, mercy, almsgiving, fraternal correction, peace are its
  acts/effects (II-II qq.28-33), not "potential parts".
* Unsupported relationships removed (faith->prudence citing q.4 a.8;
  temperance->fortitude citing q.141 a.1; justice->fortitude citing q.123 a.1).
"""

from __future__ import annotations

from typing import Dict, List, Optional

from .models import (
    Acquisition,
    VirtueCategory,
    VirtueDefinition,
    VirtueRelationship,
    VirtueType,
)

V = VirtueType


class VirtueHierarchy:
    """Relationships between virtues, each with its textual basis."""

    def __init__(self) -> None:
        self.relationships: List[VirtueRelationship] = self._initialize()

    @staticmethod
    def _initialize() -> List[VirtueRelationship]:
        prudence_basis = (
            "ST II-II q.47 aa.6-7 (prudence regulates the means and finds the mean; "
            "synderesis appoints the end); ST I-II q.65 a.1 (moral virtues connected through prudence)"
        )
        rels = [
            VirtueRelationship(V.PRUDENTIA, v, "governs", 1.0, prudence_basis)
            for v in (V.IUSTITIA, V.FORTITUDO, V.TEMPERANTIA)
        ]
        # Charity is the form of the virtues: it directs their acts to the last end.
        rels += [
            VirtueRelationship(V.CARITAS, v, "elevates", 0.9, "ST II-II q.23 aa.7-8")
            for v in (V.PRUDENTIA, V.IUSTITIA, V.FORTITUDO, V.TEMPERANTIA)
        ]
        # The praise of fortitude depends in some way on justice.
        rels.append(
            VirtueRelationship(V.FORTITUDO, V.IUSTITIA, "requires", 0.7, "ST II-II q.123 a.12 ad 3")
        )
        return rels

    def get_governing_virtue(self, virtue: VirtueType) -> Optional[VirtueType]:
        for rel in self.relationships:
            if rel.secondary_virtue == virtue and rel.relationship_type == "governs":
                return rel.primary_virtue
        return None

    def get_influenced_virtues(self, virtue: VirtueType, relationship_type: Optional[str] = None) -> List[VirtueType]:
        return [
            rel.secondary_virtue
            for rel in self.relationships
            if rel.primary_virtue == virtue
            and (relationship_type is None or rel.relationship_type == relationship_type)
        ]


class ThomisticVirtueRegistry:
    """Registry of the eleven virtues tracked by the engine."""

    def __init__(self) -> None:
        self.virtue_definitions: Dict[VirtueType, VirtueDefinition] = self._initialize()
        self.virtue_hierarchy = VirtueHierarchy()

    @staticmethod
    def _initialize() -> Dict[VirtueType, VirtueDefinition]:
        d: Dict[VirtueType, VirtueDefinition] = {}

        d[V.INTELLECTUS] = VirtueDefinition(
            V.INTELLECTUS, VirtueCategory.INTELLECTUAL, "Intellectus", "Understanding",
            "Habit of the speculative intellect by which first principles are known",
            "ST I-II q.57 a.2", "speculative_intellect", "first_principles_known_in_themselves",
            notes="Counterpart in practical reason is synderesis (ST I q.79 a.12).",
        )
        d[V.SCIENTIA] = VirtueDefinition(
            V.SCIENTIA, VirtueCategory.INTELLECTUAL, "Scientia", "Science",
            "Habit of the speculative intellect perfecting it with regard to conclusions demonstrated from principles",
            "ST I-II q.57 a.2", "speculative_intellect", "conclusions_known_through_causes",
        )
        d[V.SAPIENTIA] = VirtueDefinition(
            V.SAPIENTIA, VirtueCategory.INTELLECTUAL, "Sapientia", "Wisdom",
            "Habit of the speculative intellect that considers the highest causes and judges all things by them",
            "ST I-II q.57 a.2", "speculative_intellect", "highest_causes",
            connected_virtues=[V.FIDES, V.CARITAS],
            notes="Distinct from the Gift of Wisdom, treated in ST II-II q.45.",
        )
        d[V.ARS] = VirtueDefinition(
            V.ARS, VirtueCategory.INTELLECTUAL, "Ars", "Art",
            "Right reason about things to be made (recta ratio factibilium)",
            "ST I-II q.57 aa.3-4", "practical_intellect", "works_to_be_made",
            notes="Art is a virtue only in a qualified sense: it makes a good work, not a good user (I-II q.57 a.3).",
        )
        d[V.PRUDENTIA] = VirtueDefinition(
            V.PRUDENTIA, VirtueCategory.MORAL_CARDINAL, "Prudentia", "Prudence",
            "Right reason applied to action (recta ratio agibilium)",
            "ST II-II q.47 a.2; ST I-II q.57 a.4", "practical_intellect",
            "means_to_the_end_in_human_action",
            integral_parts=["memoria", "intellectus", "docilitas", "solertia", "ratio",
                            "providentia", "circumspectio", "cautio"],
            subjective_parts=["prudentia_monastica (self-rule)", "prudentia_regnativa",
                              "prudentia_politica", "prudentia_oeconomica", "prudentia_militaris"],
            potential_parts=["eubulia", "synesis", "gnome"],
            acts_and_effects=["counsel", "judgment", "command (chief act, ST II-II q.47 a.8)"],
            connected_virtues=[V.IUSTITIA, V.FORTITUDO, V.TEMPERANTIA],
            notes="Parts per ST II-II q.48. Intellectual in essence, counted among the cardinal virtues (ST I-II q.61).",
        )
        d[V.IUSTITIA] = VirtueDefinition(
            V.IUSTITIA, VirtueCategory.MORAL_CARDINAL, "Iustitia", "Justice",
            "A habit whereby one renders to each his due by a constant and perpetual will",
            "ST II-II q.58 a.1", "will", "the_right_due_to_another",
            integral_parts=["doing_good", "declining_from_evil"],
            subjective_parts=["commutative_justice", "distributive_justice"],
            potential_parts=["religio", "pietas", "observantia", "veritas", "gratitudo",
                             "vindicatio", "liberalitas", "affabilitas (amicitia)"],
            prerequisites=[V.PRUDENTIA],
            connected_virtues=[V.FORTITUDO, V.TEMPERANTIA],
            notes=("Integral parts: II-II q.79 a.1. Subjective parts: II-II q.61. Annexed virtues: II-II q.80. "
                   "Legal (general) justice directs all virtues to the common good (II-II q.58 aa.5-6); "
                   "epikeia is annexed to it (II-II q.80)."),
        )
        d[V.FORTITUDO] = VirtueDefinition(
            V.FORTITUDO, VirtueCategory.MORAL_CARDINAL, "Fortitudo", "Fortitude",
            "Firmness of mind in enduring and repelling whatever makes steadfastness in good difficult",
            "ST II-II q.123 aa.1-2", "irascible_appetite", "fear_and_daring_regarding_grave_dangers",
            mean_between=("timidity / fearlessness", "daring"),
            integral_parts=["magnificentia", "fiducia", "patientia", "perseverantia"],
            potential_parts=["magnificentia", "fiducia", "patientia", "perseverantia"],
            acts_and_effects=["sustinere (endure; chief act, ST II-II q.123 a.6)", "aggredi (attack)"],
            prerequisites=[V.PRUDENTIA],
            connected_virtues=[V.IUSTITIA, V.TEMPERANTIA],
            notes=("ST II-II q.128: the four parts are integral when they concern dangers of death, potential "
                   "when they concern lesser matters; fortitude has no subjective parts. Opposed vices: "
                   "fear (q.125), fearlessness (q.126), daring (q.127)."),
        )
        d[V.TEMPERANTIA] = VirtueDefinition(
            V.TEMPERANTIA, VirtueCategory.MORAL_CARDINAL, "Temperantia", "Temperance",
            "Moderation of the desires and pleasures of touch according to reason",
            "ST II-II q.141 aa.2-4", "concupiscible_appetite", "pleasures_of_touch",
            mean_between=("insensibility", "intemperance"),
            integral_parts=["verecundia (shamefacedness)", "honestas (honesty)"],
            subjective_parts=["abstinentia", "sobrietas", "castitas", "pudicitia"],
            potential_parts=["continentia", "humilitas", "mansuetudo / clementia", "modestia"],
            prerequisites=[V.PRUDENTIA],
            connected_virtues=[V.IUSTITIA, V.FORTITUDO],
            notes="Parts per ST II-II q.143.",
        )
        d[V.FIDES] = VirtueDefinition(
            V.FIDES, VirtueCategory.THEOLOGICAL, "Fides", "Faith",
            "A habit of the mind whereby eternal life is begun in us, making the intellect assent to what is non-apparent",
            "ST II-II q.4 a.1", "intellect_moved_by_will", "first_truth",
            acquisition=Acquisition.INFUSED,
            acts_and_effects=["credere (II-II q.2)", "confessio (II-II q.3)"],
            connected_virtues=[V.SPES, V.CARITAS],
        )
        d[V.SPES] = VirtueDefinition(
            V.SPES, VirtueCategory.THEOLOGICAL, "Spes", "Hope",
            "Virtue by which one tends toward eternal happiness as a future, difficult but possible good, relying on divine help",
            "ST II-II q.17 aa.1-2", "will", "eternal_happiness_attained_by_divine_assistance",
            acquisition=Acquisition.INFUSED,
            mean_between=("despair", "presumption"),
            connected_virtues=[V.FIDES, V.CARITAS],
            notes="Theological virtues observe a mean only accidentally, in reference to us (ST I-II q.64 a.4).",
        )
        d[V.CARITAS] = VirtueDefinition(
            V.CARITAS, VirtueCategory.THEOLOGICAL, "Caritas", "Charity",
            "The friendship of man for God, extending to neighbour for God's sake",
            "ST II-II q.23 a.1", "will", "divine_goodness_communicated_in_beatitude",
            acquisition=Acquisition.INFUSED,
            acts_and_effects=["dilectio (love)", "gaudium (q.28)", "pax (q.29)", "misericordia (q.30)",
                              "beneficentia (q.31)", "eleemosyna (q.32)", "correctio fraterna (q.33)"],
            connected_virtues=[V.FIDES, V.SPES],
            notes="Charity is the form of the virtues (ST II-II q.23 a.8).",
        )
        return d

    def get_virtue_definition(self, virtue_type: VirtueType) -> VirtueDefinition:
        return self.virtue_definitions[VirtueType(virtue_type)]

    def _by_category(self, category: VirtueCategory) -> List[VirtueType]:
        return [v for v in VirtueType if self.virtue_definitions[v].category == category]

    def get_cardinal_virtues(self) -> List[VirtueType]:
        return self._by_category(VirtueCategory.MORAL_CARDINAL)

    def get_theological_virtues(self) -> List[VirtueType]:
        return self._by_category(VirtueCategory.THEOLOGICAL)

    def get_intellectual_virtues(self) -> List[VirtueType]:
        return self._by_category(VirtueCategory.INTELLECTUAL)
