from dataclasses import dataclass, field
from typing import Dict, List, Optional, Union, Any
from datetime import datetime
from enum import Enum
import uuid

class MoralJudgmentType(Enum):
    """Types of moral judgments in conscientia"""
    ANTECEDENT = "antecedent"     # Before action
    CONSEQUENT = "consequent"     # After action  
    HYPOTHETICAL = "hypothetical" # Theoretical evaluation

class MoralAnxietyType(Enum):
    """Types of moral anxiety"""
    PRINCIPLE_VIOLATION = "principle_violation"    # Direct violation of synderesis
    PRUDENTIAL_UNCERTAINTY = "prudential_uncertainty"  # Unclear circumstances
    CONSEQUENTIAL_CONCERN = "consequential_concern"    # Worry about outcomes
    AUTHORITY_CONFLICT = "authority_conflict"      # Competing moral authorities
    TEMPORAL_PRESSURE = "temporal_pressure"        # Time constraints on decision
    INFORMATION_INSUFFICIENCY = "information_insufficiency"  # Lack of relevant data

class DoubtResolutionStrategy(Enum):
    """Strategies for resolving moral doubt"""
    SEEK_INFORMATION = "seek_information"
    CONSULT_AUTHORITY = "consult_authority"
    APPLY_SAFER_COURSE = "apply_safer_course"
    USE_PROBABILITY = "use_probability"
    REFRAIN_FROM_ACTION = "refrain_from_action"

@dataclass
class CircumstanceAnalysis:
    """Analysis of morally relevant circumstances"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    
    # Thomistic circumstantial factors (ST I-II, q. 7)
    quis: Optional[str] = None      # Who (agent)
    quid: Optional[str] = None      # What (object/act)
    ubi: Optional[str] = None       # Where (place)
    quando: Optional[str] = None    # When (time)
    cur: Optional[str] = None       # Why (motive/end)
    quomodo: Optional[str] = None   # How (manner)
    quibus_auxiliis: Optional[str] = None  # By what means (instruments)
    
    # Moral relevance assessment
    morally_relevant_factors: Dict[str, float] = field(default_factory=dict)
    aggravating_factors: List[str] = field(default_factory=list)
    mitigating_factors: List[str] = field(default_factory=list)
    
    # Contextual modifiers
    urgency_level: float = 0.5        # 0.0 = no urgency, 1.0 = extreme urgency
    certainty_level: float = 0.5      # 0.0 = very uncertain, 1.0 = completely certain
    stakes_level: float = 0.5         # 0.0 = low stakes, 1.0 = highest stakes
    complexity_score: float = 0.5     # 0.0 = simple, 1.0 = very complex
    
    # External constraints
    legal_constraints: List[str] = field(default_factory=list)
    cultural_factors: List[str] = field(default_factory=list)
    institutional_policies: List[str] = field(default_factory=list)

@dataclass
class MoralSyllogism:
    """Thomistic moral reasoning structure"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.now)
    
    # Syllogistic structure
    major_premise: str              # Universal principle (from synderesis)
    major_premise_source: str       # Principle ID or source
    major_premise_certainty: MoralCertaintyLevel
    
    minor_premise: str              # Particular circumstances
    minor_premise_analysis: CircumstanceAnalysis
    minor_premise_certainty: float  # 0.0 to 1.0
    
    conclusion: str                 # Specific moral judgment
    conclusion_certainty: float     # 0.0 to 1.0
    conclusion_type: MoralJudgmentType
    
    # Reasoning process
    reasoning_steps: List[str] = field(default_factory=list)
    alternative_conclusions: List[str] = field(default_factory=list)
    
    # Supporting evidence
    supporting_principles: List[str] = field(default_factory=list)
    conflicting_principles: List[str] = field(default_factory=list)
    authoritative_sources: List[str] = field(default_factory=list)
    
    # Quality metrics
    logical_validity: float = 0.0   # 0.0 to 1.0
    practical_applicability: float = 0.0  # 0.0 to 1.0

@dataclass
class MoralAnxietyInstance:
    """Instance of moral anxiety generation"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    
    # Anxiety characteristics
    anxiety_type: MoralAnxietyType
    intensity_level: float          # 0.0 to 1.0
    appropriateness_score: float    # How appropriate this anxiety is
    
    # Triggering context
    triggering_scenario: str
    moral_syllogism: Optional[MoralSyllogism] = None
    violated_principles: List[str] = field(default_factory=list)
    uncertain_factors: List[str] = field(default_factory=list)
    
    # Anxiety effects
    decision_impact: float = 0.0    # How much this affects decision-making
    learning_value: float = 0.0     # Educational value of this anxiety
    formation_contribution: float = 0.0  # Contribution to conscience formation
    
    # Resolution information
    resolution_strategy: Optional[DoubtResolutionStrategy] = None
    resolution_outcome: Optional[str] = None
    resolution_effectiveness: Optional[float] = None
    
    # Metadata
    contributing_factors: Dict[str, float] = field(default_factory=dict)
    contextual_modifiers: Dict[str, Any] = field(default_factory=dict)

@dataclass
class ConscienceFormationEvent:
    """Event contributing to conscience development"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    
    # Event classification
    event_type: str                 # "moral_decision", "teaching", "correction", "reflection"
    formation_aspect: str           # What aspect of conscience was developed
    
    # Content
    moral_content: str              # Description of moral content
    principle_involved: Optional[str] = None
    circumstance_analysis: Optional[CircumstanceAnalysis] = None
    
    # Formation impact
    synderesis_reinforcement: float = 0.0   # 0.0 to 1.0
    conscientia_improvement: float = 0.0    # 0.0 to 1.0
    prudence_development: float = 0.0       # 0.0 to 1.0
    sensitivity_enhancement: float = 0.0    # 0.0 to 1.0
    
    # Learning outcomes
    principle_understanding: Dict[str, float] = field(default_factory=dict)
    circumstance_recognition: Dict[str, float] = field(default_factory=dict)
    judgment_accuracy: float = 0.0
    
    # Integration with virtue system
    virtue_connections: Dict[str, float] = field(default_factory=dict)
    character_formation_impact: float = 0.0

@dataclass
class ConscienceProfile:
    """Complete conscience assessment for AI agent"""
    agent_id: str
    assessment_timestamp: datetime
    
    # Synderesis assessment
    synderesis_integrity: float                    # How well first principles are maintained
    principle_recognition_accuracy: Dict[str, float]  # Accuracy in recognizing principles
    natural_law_understanding: Dict[str, float]    # Understanding of natural law precepts
    
    # Conscientia assessment  
    syllogistic_reasoning_ability: float          # Skill in moral reasoning
    circumstance_analysis_skill: float            # Ability to analyze situations
    judgment_accuracy_rate: float                 # Historical accuracy of moral judgments
    judgment_consistency: float                   # Consistency in similar situations
    
    # Moral anxiety calibration
    anxiety_appropriateness: Dict[MoralAnxietyType, float]  # How appropriate anxiety levels are
    sensitivity_level: float                      # Overall moral sensitivity
    anxiety_resolution_effectiveness: float       # Success in resolving moral doubt
    
    # Formation progress
    conscience_maturity_level: float              # Overall conscience development
    recent_formation_events: List[str]            # Recent formation event IDs
    formation_trajectory: str                     # "improving", "stable", "declining"
    
    # Integration metrics
    virtue_conscience_integration: float          # Integration with virtue system
    prudence_conscience_harmony: float            # Harmony with prudential reasoning
    
    # Problematic patterns
    scrupulosity_indicators: List[str] = field(default_factory=list)
    laxity_indicators: List[str] = field(default_factory=list)
    doubt_patterns: Dict[str, int] = field(default_factory=dict)
    
    # Recommendations
    formation_recommendations: List[str] = field(default_factory=list)
    calibration_adjustments: Dict[str, float] = field(default_factory=dict)

class MoralDoubtLevel(Enum):
    """Levels of moral doubt requiring different responses"""
    NO_DOUBT = "no_doubt"              # Clear moral certainty
    SLIGHT_DOUBT = "slight_doubt"      # Minor uncertainty, proceed with caution
    SERIOUS_DOUBT = "serious_doubt"    # Significant uncertainty, seek guidance
    PERPLEXITY = "perplexity"          # Conflicting obligations
    SCRUPULOSITY = "scrupulosity"      # Excessive doubt where certainty exists

@dataclass
class DoubtResolutionProcess:
    """Process for resolving moral doubt"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    agent_id: str
    timestamp: datetime = field(default_factory=datetime.now)
    
    # Initial doubt
    doubt_level: MoralDoubtLevel
    doubt_description: str
    conflicting_principles: List[str] = field(default_factory=list)
    uncertain_circumstances: List[str] = field(default_factory=list)
    
    # Resolution attempts
    strategies_attempted: List[DoubtResolutionStrategy] = field(default_factory=list)
    additional_information_sought: List[str] = field(default_factory=list)
    authorities_consulted: List[str] = field(default_factory=list)
    
    # Resolution outcome
    final_judgment: Optional[str] = None
    final_certainty_level: Optional[float] = None
    resolution_reasoning: Optional[str] = None
    
    # Learning from resolution
    principles_clarified: List[str] = field(default_factory=list)
    circumstances_better_understood: List[str] = field(default_factory=list)
    future_application_insights: List[str] = field(default_factory=list)
    
    # Formation impact
    conscience_strengthening: float = 0.0
    prudence_development: float = 0.0
    confidence_in_future_judgments: float = 0.0
