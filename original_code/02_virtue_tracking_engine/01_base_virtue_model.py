from dataclasses import dataclass, field
from typing import Dict, List, Optional, Union
from enum import Enum
from datetime import datetime
import uuid

class VirtueType(Enum):
    # Intellectual Virtues
    INTELLECTUS = "intellectus"           # Understanding of first principles
    SCIENTIA = "scientia"                 # Scientific knowledge
    SAPIENTIA = "sapientia"               # Wisdom
    PRUDENTIA = "prudentia"               # Prudence (practical wisdom)
    ARS = "ars"                          # Art/Technical skill
    
    # Cardinal Virtues
    IUSTITIA = "iustitia"                # Justice
    FORTITUDO = "fortitudo"              # Fortitude
    TEMPERANTIA = "temperantia"          # Temperance
    
    # Theological Virtues
    FIDES = "fides"                      # Faith
    SPES = "spes"                        # Hope
    CARITAS = "caritas"                  # Charity/Love

class VirtueCategory(Enum):
    INTELLECTUAL = "intellectual"
    MORAL_CARDINAL = "moral_cardinal"
    THEOLOGICAL = "theological"

@dataclass
class VirtueDefinition:
    """Core definition of a virtue according to Thomistic principles"""
    virtue_type: VirtueType
    category: VirtueCategory
    latin_name: str
    english_name: str
    definition: str
    thomistic_source: str  # ST reference (e.g., "II-II, q. 58, a. 1")
    governing_faculty: str  # intellect, will, appetites
    object_formal: str     # What the virtue is about
    mean_between: Optional[tuple] = None  # (deficiency, excess) for moral virtues
    integral_parts: List[str] = field(default_factory=list)
    subjective_parts: List[str] = field(default_factory=list)
    potential_parts: List[str] = field(default_factory=list)
    connected_virtues: List[VirtueType] = field(default_factory=list)
    prerequisites: List[VirtueType] = field(default_factory=list)

@dataclass
class VirtueInstance:
    """Specific manifestation of virtue in AI behavior"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    virtue_type: VirtueType
    demonstration_context: str
    strength_measurement: float  # 0.0 to 1.0
    confidence_level: float     # 0.0 to 1.0
    timestamp: datetime = field(default_factory=datetime.now)
    contributing_factors: Dict[str, float] = field(default_factory=dict)
    circumstantial_modifiers: Dict[str, float] = field(default_factory=dict)
    validation_sources: List[str] = field(default_factory=list)
    
    def __post_init__(self):
        """Validate virtue instance data"""
        if not 0.0 <= self.strength_measurement <= 1.0:
            raise ValueError("Strength measurement must be between 0.0 and 1.0")
        if not 0.0 <= self.confidence_level <= 1.0:
            raise ValueError("Confidence level must be between 0.0 and 1.0")

@dataclass
class VirtueAcquisitionEvent:
    """Event representing growth in virtue"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    virtue_type: VirtueType
    event_type: str  # "demonstration", "choice", "reflection", "correction"
    context: str
    quality_assessment: float  # How well virtue was expressed
    difficulty_level: float   # Situational challenge level
    repetition_count: int    # How many times similar acts performed
    habit_strength_before: float
    habit_strength_after: float
    timestamp: datetime = field(default_factory=datetime.now)
    
@dataclass
class VirtueProfile:
    """Complete virtue assessment for AI agent"""
    agent_id: str
    assessment_timestamp: datetime
    virtue_strengths: Dict[VirtueType, float]
    virtue_development_rates: Dict[VirtueType, float]
    virtue_interactions: Dict[tuple, float]  # (virtue1, virtue2) -> synergy_score
    dominant_virtues: List[VirtueType]
    developing_virtues: List[VirtueType]
    virtue_integration_score: float  # How well virtues work together
    moral_character_assessment: str
