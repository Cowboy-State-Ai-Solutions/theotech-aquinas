"""Connects scripture readings to the Virtue Tracking Engine and Moral Anxiety System.

* Literal readings that state a moral teaching may supply a conscience
  engine's major premise (ST I q.1 a.10 ad 1).
* Spiritual-sense readings may supply *exemplars* for virtue formation, but
  never premises.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List

from theotech.conscience.principles import ThomisticMoralPrincipleRegistry
from theotech.virtue.models import VirtueType

from .models import FourfoldInterpretation, Sense


@dataclass
class FormationExemplar:
    virtue: VirtueType
    passage: str
    sense: Sense
    summary: str
    citations: List[str]
    usable_as_argument: bool


@dataclass
class PremiseCandidate:
    principle_id: str
    principle_text: str
    passage: str
    summary: str
    citations: List[str]


def _invalid_ids(interp: FourfoldInterpretation) -> set:
    """Readings with an error-level rule violation (R1-R8) are never passed downstream."""
    return {v.reading_id for v in interp.violations if v.severity == "error"}


def formation_exemplars(interp: FourfoldInterpretation, trusted_only: bool = True) -> List[FormationExemplar]:
    out = []
    invalid = _invalid_ids(interp)
    for readings in interp.readings.values():
        for r in readings:
            if (trusted_only and not r.trusted) or r.id in invalid:
                continue
            for v in r.virtues:
                out.append(FormationExemplar(VirtueType(v), str(r.passage), r.sense, r.summary,
                                             [p.citation for p in r.provenance], r.usable_as_argument))
    return out


def premise_candidates(interp: FourfoldInterpretation,
                       registry: ThomisticMoralPrincipleRegistry | None = None) -> List[PremiseCandidate]:
    registry = registry or ThomisticMoralPrincipleRegistry()
    out = []
    invalid = _invalid_ids(interp)
    for r in interp.argument_premises():
        if r.id in invalid:
            continue
        for pid in r.principles:
            p = registry.get_principle(pid)
            if p:
                out.append(PremiseCandidate(pid, p.english_translation, str(r.passage), r.summary,
                                            [x.citation for x in r.provenance]))
    return out
