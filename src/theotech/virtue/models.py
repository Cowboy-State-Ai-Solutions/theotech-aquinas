"""Core data models for the Virtue Tracking Engine.

Fix vs. original spec: dataclass fields with defaults (``id``, ``timestamp``)
were declared before required fields, which raises ``TypeError`` at import.
Required fields now come first.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Optional, Tuple


class VirtueType(str, Enum):
    # Intellectual virtues (ST I-II q.57)
    INTELLECTUS = "intellectus"   # understanding of first principles
    SCIENTIA = "scientia"         # demonstrative knowledge
    SAPIENTIA = "sapientia"       # wisdom: knowledge through highest causes
    PRUDENTIA = "prudentia"       # prudence (also counted as a cardinal virtue)
    ARS = "ars"                   # art: right reason about things to be made

    # Cardinal moral virtues
    IUSTITIA = "iustitia"
    FORTITUDO = "fortitudo"
    TEMPERANTIA = "temperantia"

    # Theological virtues
    FIDES = "fides"
    SPES = "spes"
    CARITAS = "caritas"


class VirtueCategory(str, Enum):
    INTELLECTUAL = "intellectual"
    MORAL_CARDINAL = "moral_cardinal"
    THEOLOGICAL = "theological"


class Acquisition(str, Enum):
    """How the virtue comes to be, per Aquinas.

    Acquired virtues are caused by repeated acts (ST I-II q.63 a.2); the
    theological virtues are infused by God (ST I-II q.62 a.1). For an AI
    system, measurements of infused virtues are behavioural *analogues* only.
    """

    ACQUIRED = "acquired"
    INFUSED = "infused"


@dataclass
class VirtueDefinition:
    """Definition of a virtue according to Thomistic sources."""

    virtue_type: VirtueType
    category: VirtueCategory
    latin_name: str
    english_name: str
    definition: str
    thomistic_source: str
    governing_faculty: str
    object_formal: str
    acquisition: Acquisition = Acquisition.ACQUIRED
    mean_between: Optional[Tuple[str, str]] = None
    integral_parts: List[str] = field(default_factory=list)
    subjective_parts: List[str] = field(default_factory=list)
    potential_parts: List[str] = field(default_factory=list)
    acts_and_effects: List[str] = field(default_factory=list)
    connected_virtues: List[VirtueType] = field(default_factory=list)
    prerequisites: List[VirtueType] = field(default_factory=list)
    notes: str = ""


@dataclass
class VirtueInstance:
    """A specific observed manifestation of a virtue in AI behaviour."""

    virtue_type: VirtueType
    demonstration_context: str
    strength_measurement: float  # 0.0 - 1.0
    confidence_level: float      # 0.0 - 1.0
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    contributing_factors: Dict[str, float] = field(default_factory=dict)
    circumstantial_modifiers: Dict[str, float] = field(default_factory=dict)
    validation_sources: List[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        self.virtue_type = VirtueType(self.virtue_type)
        if not 0.0 <= self.strength_measurement <= 1.0:
            raise ValueError("Strength measurement must be between 0.0 and 1.0")
        if not 0.0 <= self.confidence_level <= 1.0:
            raise ValueError("Confidence level must be between 0.0 and 1.0")


@dataclass
class VirtueAcquisitionEvent:
    """An event representing growth (or decline) in a virtue."""

    virtue_type: VirtueType
    event_type: str  # demonstration | choice | reflection | correction | teaching
    context: str
    quality_assessment: float
    difficulty_level: float
    repetition_count: int
    habit_strength_before: float
    habit_strength_after: float
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class VirtueProfile:
    """Complete virtue assessment for one AI agent."""

    agent_id: str
    assessment_timestamp: datetime
    virtue_strengths: Dict[VirtueType, float]
    dominant_virtues: List[VirtueType]
    developing_virtues: List[VirtueType]
    virtue_integration_score: float
    moral_character_assessment: str
    virtue_development_rates: Optional[Dict[VirtueType, float]] = None
    # keys are "virtue1,virtue2" strings so the profile is JSON-serialisable
    virtue_interactions: Optional[Dict[str, float]] = None


@dataclass
class VirtueRelationship:
    """A relationship between two virtues, with its textual basis."""

    primary_virtue: VirtueType
    secondary_virtue: VirtueType
    relationship_type: str  # governs | requires | enhances | moderates | elevates
    strength: float
    thomistic_basis: str
