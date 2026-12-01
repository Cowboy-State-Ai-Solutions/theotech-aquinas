"""Sacred Text Engine (component C): the senses of Scripture per ST I q.1 a.10."""

from .bridge import FormationExemplar, PremiseCandidate, formation_exemplars, premise_candidates
from .canon import Reference, Testament, Versification, parse_reference
from .engine import InMemoryTextSource, Interpreter, SacredTextEngine, TextSource
from .loaders import BibleTextSource, load_bible, parse_usfx, usfx_to_verses
from .models import FourfoldInterpretation, Passage, Provenance, ProvenanceKind, Reading, RuleViolation, Sense
from .rules import RULES, validate
from .sources import SOURCE_ENTRIES, build_source_readings, verify_source_reading

__all__ = [n for n in dir() if not n.startswith("_")]
