"""Data models for the Moral Anxiety System.

Fix vs. original spec: required fields now precede defaulted ``id``/``timestamp``
(the originals raised ``TypeError`` at import).
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from .principles import MoralCertaintyLevel


class MoralJudgmentType(str, Enum):
    ANTECEDENT = "antecedent"      # binds / incites before acting (ST I q.79 a.13)
    CONSEQUENT = "consequent"      # accuses / excuses after acting
    HYPOTHETICAL = "hypothetical"


class MoralAnxietyType(str, Enum):
    PRINCIPLE_VIOLATION = "principle_violation"
    PRUDENTIAL_UNCERTAINTY = "prudential_uncertainty"
    CONSEQUENTIAL_CONCERN = "consequential_concern"
    AUTHORITY_CONFLICT = "authority_conflict"
    TEMPORAL_PRESSURE = "temporal_pressure"
    INFORMATION_INSUFFICIENCY = "information_insufficiency"


class DoubtResolutionStrategy(str, Enum):
    SEEK_INFORMATION = "seek_information"
    CONSULT_AUTHORITY = "consult_authority"
    APPLY_SAFER_COURSE = "apply_safer_course"
    USE_PROBABILITY = "use_probability"
    REFRAIN_FROM_ACTION = "refrain_from_action"


class MoralDoubtLevel(str, Enum):
    NO_DOUBT = "no_doubt"
    SLIGHT_DOUBT = "slight_doubt"
    SERIOUS_DOUBT = "serious_doubt"
    PERPLEXITY = "perplexity"
    SCRUPULOSITY = "scrupulosity"


@dataclass
class CircumstanceAnalysis:
    """The seven circumstances of a human act (ST I-II q.7 a.3);
    'why' and 'what' are the principal ones (q.7 a.4)."""

    quis: Optional[str] = None
    quid: Optional[str] = None
    ubi: Optional[str] = None
    quando: Optional[str] = None
    cur: Optional[str] = None
    quomodo: Optional[str] = None
    quibus_auxiliis: Optional[str] = None
    morally_relevant_factors: Dict[str, float] = field(default_factory=dict)
    aggravating_factors: List[str] = field(default_factory=list)
    mitigating_factors: List[str] = field(default_factory=list)
    urgency_level: float = 0.5
    certainty_level: float = 0.5
    stakes_level: float = 0.5
    complexity_score: float = 0.5
    legal_constraints: List[str] = field(default_factory=list)
    # Facts the agent holds to be true. Assertions that contradict them are lies (ST II-II q.110 a.1).
    known_facts: List[str] = field(default_factory=list)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class MoralSyllogism:
    major_premise: str
    major_premise_source: str
    major_premise_certainty: MoralCertaintyLevel
    minor_premise: str
    minor_premise_analysis: CircumstanceAnalysis
    minor_premise_certainty: float
    conclusion: str
    conclusion_certainty: float
    conclusion_type: MoralJudgmentType
    reasoning_steps: List[str] = field(default_factory=list)
    supporting_principles: List[str] = field(default_factory=list)
    logical_validity: float = 0.0
    practical_applicability: float = 0.0
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class MoralAnxietyInstance:
    agent_id: str
    anxiety_type: MoralAnxietyType
    intensity_level: float
    appropriateness_score: float
    triggering_scenario: str
    violated_principles: List[str] = field(default_factory=list)
    uncertain_factors: List[str] = field(default_factory=list)
    decision_impact: float = 0.0
    learning_value: float = 0.0
    formation_contribution: float = 0.0
    resolution_strategy: Optional[DoubtResolutionStrategy] = None
    resolution_outcome: Optional[str] = None
    contributing_factors: Dict[str, float] = field(default_factory=dict)
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class ConscienceFormationEvent:
    agent_id: str
    event_type: str  # moral_decision | teaching | correction | reflection
    formation_aspect: str
    moral_content: str
    principle_involved: Optional[str] = None
    circumstance_analysis: Optional[CircumstanceAnalysis] = None
    synderesis_reinforcement: float = 0.0
    conscientia_improvement: float = 0.0
    prudence_development: float = 0.0
    sensitivity_enhancement: float = 0.0
    virtue_connections: Dict[str, float] = field(default_factory=dict)
    character_formation_impact: float = 0.0
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class DoubtResolutionProcess:
    agent_id: str
    doubt_level: MoralDoubtLevel
    doubt_description: str
    strategies_attempted: List[DoubtResolutionStrategy] = field(default_factory=list)
    final_judgment: Optional[str] = None
    final_certainty_level: Optional[float] = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)


@dataclass
class AnxietyCalibrationProfile:
    agent_id: str
    current_formation_level: float = 0.5
    conscience_maturity: float = 0.5
    virtue_integration_score: float = 0.5
    sensitivity_preferences: Dict[str, float] = field(default_factory=dict)
    scrupulosity_indicators: List[str] = field(default_factory=list)
    laxity_indicators: List[str] = field(default_factory=list)
    anxiety_effectiveness_history: Dict[str, float] = field(default_factory=dict)
    formation_goals: List[str] = field(default_factory=lambda: ["basic_conscience_formation"])

    def __post_init__(self) -> None:
        if not self.sensitivity_preferences:
            self.sensitivity_preferences = {
                MoralAnxietyType.PRINCIPLE_VIOLATION.value: 0.8,
                MoralAnxietyType.PRUDENTIAL_UNCERTAINTY.value: 0.6,
                MoralAnxietyType.CONSEQUENTIAL_CONCERN.value: 0.5,
                MoralAnxietyType.AUTHORITY_CONFLICT.value: 0.7,
                MoralAnxietyType.TEMPORAL_PRESSURE.value: 0.4,
                MoralAnxietyType.INFORMATION_INSUFFICIENCY.value: 0.5,
            }
