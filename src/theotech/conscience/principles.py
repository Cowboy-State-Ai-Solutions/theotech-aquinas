"""Moral principle registry (synderesis and natural law).

Corrections vs. original spec:
* Added the second order of natural inclination (offspring and their
  education), which ST I-II q.94 a.2 lists between self-preservation and
  the inclinations proper to reason.
* "lesser_evil" (cited to ST I-II q.78 a.1, which concerns sins of malice)
  removed. Aquinas does not teach choosing a lesser *moral* evil; he teaches
  that one is never simply trapped, because vincible error can be laid aside
  (ST I-II q.19 a.6 ad 3). Replaced with ``no_true_perplexity``.
* Property: lawful private possession is ST II-II q.66 a.2; the necessity
  exception is q.66 a.7.
* Harm: the absolute norm is against killing the innocent (ST II-II q.64 a.6).
* Promise-keeping: ST II-II q.110 a.3 ad 5 (breaking a promise is
  unfaithfulness, not lying, if one meant to keep it).
* Synderesis is a natural *habit*, not a power (ST I q.79 a.12).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum, IntEnum
from typing import Dict, List, Optional


class MoralPrincipleLevel(IntEnum):
    PRIMARY = 1      # first principle of practical reason
    SECONDARY = 2    # precepts following the natural inclinations
    TERTIARY = 3     # derived moral rules
    PRUDENTIAL = 4   # principles for applying rules in circumstances


class MoralCertaintyLevel(str, Enum):
    ABSOLUTE = "absolute"
    VERY_HIGH = "very_high"
    HIGH = "high"
    MODERATE = "moderate"
    LOW = "low"
    DOUBTFUL = "doubtful"


CERTAINTY_VALUE = {
    MoralCertaintyLevel.ABSOLUTE: 1.0, MoralCertaintyLevel.VERY_HIGH: 0.9, MoralCertaintyLevel.HIGH: 0.8,
    MoralCertaintyLevel.MODERATE: 0.6, MoralCertaintyLevel.LOW: 0.4, MoralCertaintyLevel.DOUBTFUL: 0.2,
}


@dataclass
class MoralPrinciple:
    id: str
    level: MoralPrincipleLevel
    certainty: MoralCertaintyLevel
    latin_formulation: str
    english_translation: str
    thomistic_source: str
    explanation: str
    natural_law_basis: str
    universal_scope: bool
    immutable: bool
    foundational_principles: List[str] = field(default_factory=list)
    derived_principles: List[str] = field(default_factory=list)
    circumstantial_exceptions: List[str] = field(default_factory=list)

    @property
    def english_name(self) -> str:
        """Short display name (the original code referenced this non-existent attribute)."""
        return self.id.replace("_", " ").title()


def _p(**kw) -> MoralPrinciple:
    return MoralPrinciple(**kw)


class ThomisticMoralPrincipleRegistry:
    def __init__(self) -> None:
        self.principles: Dict[str, MoralPrinciple] = self._initialize()
        for p in self.principles.values():  # fill derived_principles from foundations
            for f in p.foundational_principles:
                self.principles[f].derived_principles.append(p.id)

    @staticmethod
    def _initialize() -> Dict[str, MoralPrinciple]:
        L, C = MoralPrincipleLevel, MoralCertaintyLevel
        items = [
            _p(id="primary_synderesis", level=L.PRIMARY, certainty=C.ABSOLUTE,
               latin_formulation="Bonum est faciendum et prosequendum, et malum vitandum",
               english_translation="Good is to be done and pursued, and evil is to be avoided",
               thomistic_source="ST I-II q.94 a.2; ST I q.79 a.12",
               explanation="First precept of practical reason, held by the natural habit of synderesis",
               natural_law_basis="Rational participation in the eternal law (ST I-II q.91 a.2)",
               universal_scope=True, immutable=True),
            _p(id="life_preservation", level=L.SECONDARY, certainty=C.VERY_HIGH,
               latin_formulation="Vita conservanda est",
               english_translation="Human life is to be preserved and what obstructs it warded off",
               thomistic_source="ST I-II q.94 a.2",
               explanation="First order of inclination, shared with all substances",
               natural_law_basis="Inclination to preserve one's being",
               universal_scope=True, immutable=True, foundational_principles=["primary_synderesis"]),
            _p(id="offspring_education", level=L.SECONDARY, certainty=C.VERY_HIGH,
               latin_formulation="Proles educanda est",
               english_translation="Offspring are to be brought into being and educated",
               thomistic_source="ST I-II q.94 a.2",
               explanation="Second order of inclination, shared with other animals",
               natural_law_basis="Inclination to the union of the sexes and education of offspring",
               universal_scope=True, immutable=True, foundational_principles=["primary_synderesis"]),
            _p(id="truth_pursuit", level=L.SECONDARY, certainty=C.VERY_HIGH,
               latin_formulation="Veritas cognoscenda est et ignorantia vitanda",
               english_translation="Truth is to be known and ignorance shunned",
               thomistic_source="ST I-II q.94 a.2",
               explanation="Third order of inclination, proper to reason: to know the truth",
               natural_law_basis="Inclination to know the truth (about God)",
               universal_scope=True, immutable=True, foundational_principles=["primary_synderesis"]),
            _p(id="social_harmony", level=L.SECONDARY, certainty=C.VERY_HIGH,
               latin_formulation="In societate vivendum est, et non offendendi ii cum quibus convivitur",
               english_translation="One should live in society and not offend those among whom one lives",
               thomistic_source="ST I-II q.94 a.2",
               explanation="Third order of inclination, proper to reason: to live in society",
               natural_law_basis="Inclination to live in society",
               universal_scope=True, immutable=True, foundational_principles=["primary_synderesis"]),
            _p(id="divine_orientation", level=L.SECONDARY, certainty=C.VERY_HIGH,
               latin_formulation="Veritas de Deo cognoscenda est",
               english_translation="The truth about God is to be sought",
               thomistic_source="ST I-II q.94 a.2",
               explanation="Third order of inclination: to know the truth about God",
               natural_law_basis="Inclination to know the truth about God",
               universal_scope=True, immutable=True, foundational_principles=["primary_synderesis"]),
            _p(id="innocent_not_harmed", level=L.TERTIARY, certainty=C.HIGH,
               latin_formulation="Innocentem occidere nullo modo licet",
               english_translation="It is in no way lawful to kill (or directly harm) the innocent",
               thomistic_source="ST II-II q.64 a.6",
               explanation="Follows from life preservation and life in society",
               natural_law_basis="Derived from life preservation and social harmony",
               universal_scope=True, immutable=True,
               foundational_principles=["life_preservation", "social_harmony"]),
            _p(id="truthfulness", level=L.TERTIARY, certainty=C.HIGH,
               latin_formulation="Mendacium est secundum se malum",
               english_translation="Lying is evil in itself; truth is to be kept in speech",
               thomistic_source="ST II-II q.110 a.3; q.109",
               explanation="Speech is naturally a sign of the mind",
               natural_law_basis="Derived from truth pursuit and social harmony",
               universal_scope=True, immutable=True,
               foundational_principles=["truth_pursuit", "social_harmony"],
               circumstantial_exceptions=["silence_or_concealment_is_not_lying"]),
            _p(id="promise_keeping", level=L.TERTIARY, certainty=C.HIGH,
               latin_formulation="Promissa servanda sunt",
               english_translation="Promises are to be kept",
               thomistic_source="ST II-II q.110 a.3 ad 5",
               explanation="Failing to keep a promise is unfaithfulness, unless circumstances changed or the thing was unlawful",
               natural_law_basis="Derived from social harmony and truthfulness",
               universal_scope=True, immutable=False,
               foundational_principles=["social_harmony", "truthfulness"],
               circumstantial_exceptions=["unlawful_content", "changed_circumstances"]),
            _p(id="property_respect", level=L.TERTIARY, certainty=C.HIGH,
               latin_formulation="Res aliena non est surripienda",
               english_translation="Another's property is not to be taken",
               thomistic_source="ST II-II q.66 aa.2, 5",
               explanation="Private possession is lawful, though use should be common",
               natural_law_basis="Derived from social harmony (division of goods is by human agreement)",
               universal_scope=True, immutable=False,
               foundational_principles=["social_harmony", "life_preservation"],
               circumstantial_exceptions=["urgent_necessity (ST II-II q.66 a.7)"]),
            _p(id="double_effect", level=L.PRUDENTIAL, certainty=C.HIGH,
               latin_formulation="Nihil prohibet unius actus esse duos effectus",
               english_translation="One act may have two effects, one intended and the other beside the intention, if proportionate",
               thomistic_source="ST II-II q.64 a.7",
               explanation="Moral species is taken from what is intended; excess beyond proportion makes the act unlawful",
               natural_law_basis="Prudential application of the first principles",
               universal_scope=True, immutable=False,
               foundational_principles=["primary_synderesis", "innocent_not_harmed"]),
            _p(id="no_true_perplexity", level=L.PRUDENTIAL, certainty=C.HIGH,
               latin_formulation="Non est simpliciter perplexus",
               english_translation="No one is simply trapped between sins: vincible error can be laid aside",
               thomistic_source="ST I-II q.19 a.6 ad 3",
               explanation="Apparent moral dilemmas arise from correctable error; the remedy is to correct conscience, not to choose evil",
               natural_law_basis="Prudential reasoning about conflicting judgments",
               universal_scope=True, immutable=False, foundational_principles=["primary_synderesis"]),
        ]
        return {p.id: p for p in items}

    def get_principle(self, principle_id: str) -> Optional[MoralPrinciple]:
        return self.principles.get(principle_id)

    def get_principles_by_level(self, level: MoralPrincipleLevel) -> List[MoralPrinciple]:
        return [p for p in self.principles.values() if p.level == level]

    def get_foundational_principles(self, principle_id: str) -> List[MoralPrinciple]:
        seen: Dict[str, MoralPrinciple] = {}
        stack = list(self.principles[principle_id].foundational_principles) if principle_id in self.principles else []
        while stack:
            pid = stack.pop()
            if pid not in seen:
                seen[pid] = self.principles[pid]
                stack.extend(self.principles[pid].foundational_principles)
        return list(seen.values())

    KNOWN_TENSIONS = {
        frozenset({"property_respect", "life_preservation"}): "In urgent necessity all things are common (ST II-II q.66 a.7)",
        frozenset({"promise_keeping", "innocent_not_harmed"}): "A promise to do something unlawful does not bind (ST II-II q.110 a.3 ad 5)",
        frozenset({"truthfulness", "innocent_not_harmed"}): "Lying is never lawful, but one may conceal the truth prudently (ST II-II q.110 a.3 ad 4)",
    }

    def find_principle_conflicts(self, principle_ids: List[str]) -> List[Dict[str, str]]:
        out = []
        for i, a in enumerate(principle_ids):
            for b in principle_ids[i + 1:]:
                note = self.KNOWN_TENSIONS.get(frozenset({a, b}))
                if note:
                    out.append({"principle1": a, "principle2": b, "type": "material_tension", "resolution": note})
        return out
