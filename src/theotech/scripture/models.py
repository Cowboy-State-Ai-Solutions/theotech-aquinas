"""Data models for the Sacred Text Engine."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict, List, Optional

from .canon import Reference


class Sense(str, Enum):
    """The senses of Scripture (ST I q.1 a.10)."""

    LITERAL = "literal"          # what the author intends by the words (includes figurative speech, ad 3)
    ALLEGORICAL = "allegorical"  # things of the Old Law signify things of the New Law
    MORAL = "moral"              # (tropological) things done in Christ / signifying Christ are signs of what we ought to do
    ANAGOGICAL = "anagogical"    # things signify what relates to eternal glory

    @property
    def is_spiritual(self) -> bool:
        return self is not Sense.LITERAL


class ProvenanceKind(str, Enum):
    SCRIPTURE_ITSELF = "scripture_itself"      # the NT explicitly interprets the OT passage
    MAGISTERIAL = "magisterial"
    PATRISTIC = "patristic"
    THOMAS_AQUINAS = "thomas_aquinas"
    SCHOLARLY = "scholarly"
    EDITOR = "editor"                          # a named human curator in your organisation
    MODEL_GENERATED = "model_generated"        # produced by an AI interpreter; never verified by default


@dataclass(frozen=True)
class Provenance:
    kind: ProvenanceKind
    citation: str                  # e.g. "1 Corinthians 5:7", "ST I q.1 a.10", "Cassian, Conferences XIV.8"
    verified: bool = True          # has a human checked the citation against the source?
    note: str = ""
    source_url: str = ""           # where the cited text can be read
    checked_by: str = ""           # the person who verified it (set by sources.verify_source_reading)

    @property
    def trusted(self) -> bool:
        return self.verified and self.kind is not ProvenanceKind.MODEL_GENERATED


@dataclass
class Reading:
    """One interpretation of a passage in one sense."""

    passage: Reference
    sense: Sense
    summary: str
    provenance: List[Provenance]
    founded_on: Optional[str] = None          # id of the literal Reading a spiritual reading rests on
    fulfilled_in: List[Reference] = field(default_factory=list)  # allegory: New-Law realities signified
    theme: str = ""
    virtues: List[str] = field(default_factory=list)            # VirtueType values (moral sense)
    principles: List[str] = field(default_factory=list)         # MoralPrinciple ids
    id: str = field(default_factory=lambda: str(uuid.uuid4()))

    @property
    def trusted(self) -> bool:
        return any(p.trusted for p in self.provenance)

    @property
    def usable_as_argument(self) -> bool:
        """Only the literal sense grounds argument (ST I q.1 a.10 ad 1)."""
        return self.sense is Sense.LITERAL and self.trusted


@dataclass
class Passage:
    reference: Reference
    text: Optional[str] = None
    translation: Optional[str] = None
    tradition: str = "catholic"


@dataclass
class RuleViolation:
    rule: str
    reading_id: str
    message: str
    severity: str = "error"  # error | warning


@dataclass
class FourfoldInterpretation:
    passage: Passage
    readings: Dict[Sense, List[Reading]]
    violations: List[RuleViolation]
    notes: List[str] = field(default_factory=list)

    def senses_present(self) -> List[Sense]:
        return [s for s, rs in self.readings.items() if rs]

    def argument_premises(self) -> List[Reading]:
        return [r for r in self.readings.get(Sense.LITERAL, []) if r.usable_as_argument]

    @property
    def is_valid(self) -> bool:
        return not any(v.severity == "error" for v in self.violations)
