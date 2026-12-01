"""Sacred Text Engine: assembles and validates fourfold interpretations."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Protocol, Set, Union

from .canon import Reference, Versification, parse_reference
from .models import (
    FourfoldInterpretation,
    Passage,
    Provenance,
    ProvenanceKind,
    Reading,
    Sense,
)
from .rules import CHRISTIAN_TRADITIONS, validate
from .typology import JERUSALEM, ThemeExample, build_seed_readings


class TextSource(Protocol):
    def get_text(self, ref: Reference) -> Optional[str]: ...


class InMemoryTextSource:
    def __init__(self, verses: Dict[str, str], translation: str, versification: Versification = Versification.MODERN):
        self.translation, self.versification = translation, versification
        self.verses: Dict[Reference, str] = {parse_reference(k, versification): v for k, v in verses.items()}

    def get_text(self, ref: Reference) -> Optional[str]:
        if ref.versification is not self.versification:
            return None
        if ref.verse_start is None:
            hits = [(r.verse_start or 0, t) for r, t in self.verses.items() if (r.book, r.chapter) == (ref.book, ref.chapter)]
        else:
            hits = [(r.verse_start or 0, t) for r, t in self.verses.items() if ref.contains(r)]
        return " ".join(t for _, t in sorted(hits)) or None

    @classmethod
    def from_json(cls, path: Union[str, Path]) -> "InMemoryTextSource":
        """Load ``{"translation": str, "versification": "modern"|"vulgate", "verses": {"John 3:16": "..."}}``."""
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["verses"], data["translation"], Versification(data.get("versification", "modern")))


class Interpreter(Protocol):
    """Pluggable proposer (e.g. an LLM). Its output is always treated as unverified."""

    def propose(self, passage: Passage, sense: Sense, literal: List[Reading]) -> List[Reading]: ...


class SacredTextEngine:
    def __init__(self, readings: Optional[Iterable[Reading]] = None, text_source: Optional[TextSource] = None,
                 interpreter: Optional[Interpreter] = None, known_virtues: Optional[Set[str]] = None,
                 known_principles: Optional[Set[str]] = None, include_sources: bool = False):
        """``include_sources``: also load the Aquinas / Catena Aurea readings in ``sources.py``. They are
        unverified until a person checks them, so they are shown but never used as premises or exemplars."""
        self.readings: List[Reading] = list(readings) if readings is not None else build_seed_readings()
        if include_sources:
            from .sources import build_source_readings
            self.readings += build_source_readings(self.readings)
        self.text_source = text_source
        self.interpreter = interpreter
        self.known_virtues = known_virtues if known_virtues is not None else _default_virtues()
        self.known_principles = known_principles if known_principles is not None else _default_principles()
        self.themes: Dict[str, ThemeExample] = {JERUSALEM.theme.lower(): JERUSALEM}

    # -- curation ------------------------------------------------------------
    def add_reading(self, reading: Reading) -> Reading:
        self.readings.append(reading)
        return reading

    # -- lookup ---------------------------------------------------------------
    def interpret(self, reference: Union[str, Reference], tradition: str = "catholic",
                  include_proposals: bool = False,
                  versification: Versification = Versification.MODERN) -> FourfoldInterpretation:
        """``versification`` applies when ``reference`` is a string. Readings and text are matched only
        under the same numbering; the engine never guesses a modern-to-Vulgate mapping."""
        ref = parse_reference(reference, versification) if isinstance(reference, str) else reference
        passage = Passage(ref, tradition=tradition)
        notes: List[str] = []
        if self.text_source:
            passage.text = self.text_source.get_text(ref)
            passage.translation = getattr(self.text_source, "translation", None)
            src_v = getattr(self.text_source, "versification", None)
            if passage.text is None and src_v is not None and src_v is not ref.versification:
                notes.append(f"No text: the text source uses {src_v.value} numbering and the reference uses "
                             f"{ref.versification.value}. Request it with versification='{src_v.value}'.")

        same = [r for r in self.readings if r.passage.versification is ref.versification]
        other = [r for r in self.readings if r.passage.versification is not ref.versification
                 and (r.passage.book, r.passage.chapter) == (ref.book, ref.chapter)]
        matched = [r for r in same if r.passage.overlaps(ref)]
        if other:
            notes.append(f"{len(other)} reading(s) with this book and chapter number are recorded under the other numbering "
                         "and were not matched.")
        christian = tradition.lower() in CHRISTIAN_TRADITIONS
        if not christian:
            dropped = [r for r in matched if r.sense.is_spiritual]
            matched = [r for r in matched if not r.sense.is_spiritual]
            if dropped:
                notes.append(f"{len(dropped)} spiritual-sense readings withheld: tradition '{tradition}' is read "
                             "literally on its own terms (rule R6).")
        by_sense: Dict[Sense, List[Reading]] = {s: [r for r in matched if r.sense is s] for s in Sense}

        if include_proposals and self.interpreter:
            allowed = [Sense.LITERAL] if not christian else list(Sense)
            for sense in allowed:
                if not by_sense[sense]:
                    for p in self.interpreter.propose(passage, sense, by_sense[Sense.LITERAL]):
                        by_sense[sense].append(self._quarantine(p, ref, by_sense[Sense.LITERAL]))

        if not any(by_sense.values()):
            notes.append("No curated readings for this passage. Add readings with provenance, or enable proposals.")
        interp = FourfoldInterpretation(passage, by_sense, [], notes)
        interp.violations = validate(interp, self.known_virtues, self.known_principles)
        return interp

    def types_fulfilled_in(self, reference: Union[str, Reference]) -> List[Reading]:
        """Reverse lookup: Old Testament readings whose fulfilment includes this New Testament passage."""
        ref = parse_reference(reference) if isinstance(reference, str) else reference
        return [r for r in self.readings if r.sense is Sense.ALLEGORICAL and any(f.overlaps(ref) for f in r.fulfilled_in)]

    def theme(self, name: str) -> Optional[ThemeExample]:
        return self.themes.get(name.lower())

    @staticmethod
    def _quarantine(reading: Reading, ref: Reference, literal: List[Reading]) -> Reading:
        """Force model output to unverified status. A citation the model claims is kept only as a note."""
        claimed = "; ".join(p.citation for p in reading.provenance if p.citation)
        reading.provenance = [Provenance(ProvenanceKind.MODEL_GENERATED, "interpreter", verified=False,
                                         note=f"claimed citations (unverified): {claimed}" if claimed else "")]
        reading.passage = ref
        if reading.sense.is_spiritual and reading.founded_on is None and literal:
            reading.founded_on = literal[0].id
        return reading


def _default_virtues() -> Set[str]:
    from theotech.virtue.models import VirtueType
    return {v.value for v in VirtueType}


def _default_principles() -> Set[str]:
    from theotech.conscience.principles import ThomisticMoralPrincipleRegistry
    return set(ThomisticMoralPrincipleRegistry().principles)
