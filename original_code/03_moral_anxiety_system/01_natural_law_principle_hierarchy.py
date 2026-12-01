from enum import Enum, IntEnum
from dataclasses import dataclass
from typing import List, Dict, Optional, Set
import uuid

class MoralPrincipleLevel(IntEnum):
    """Hierarchy of moral principle certainty"""
    PRIMARY = 1      # Synderesis first principle
    SECONDARY = 2    # Natural law precepts  
    TERTIARY = 3     # Derived moral rules
    PRUDENTIAL = 4   # Circumstantial applications

class MoralCertaintyLevel(Enum):
    """Levels of moral certainty in judgments"""
    ABSOLUTE = "absolute"          # Synderesis principles
    VERY_HIGH = "very_high"       # Clear natural law
    HIGH = "high"                 # Well-established moral teaching
    MODERATE = "moderate"         # Probable moral opinion
    LOW = "low"                   # Uncertain application
    DOUBTFUL = "doubtful"         # Competing probable opinions

@dataclass
class MoralPrinciple:
    """Fundamental moral principle in Thomistic framework"""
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
    foundational_principles: List[str] = None  # References to more basic principles
    derived_principles: List[str] = None       # References to derived principles
    circumstantial_exceptions: List[str] = None
    
    def __post_init__(self):
        if self.foundational_principles is None:
            self.foundational_principles = []
        if self.derived_principles is None:
            self.derived_principles = []
        if self.circumstantial_exceptions is None:
            self.circumstantial_exceptions = []

class ThomisticMoralPrincipleRegistry:
    """Registry of moral principles based on Thomistic sources"""
    
    def __init__(self):
        self.principles = self._initialize_thomistic_principles()
        self.principle_hierarchy = self._build_principle_hierarchy()
    
    def _initialize_thomistic_principles(self) -> Dict[str, MoralPrinciple]:
        """Initialize complete moral principle registry from Thomistic sources"""
        
        principles = {}
        
        # PRIMARY PRINCIPLE (Synderesis)
        principles["primary_synderesis"] = MoralPrinciple(
            id="primary_synderesis",
            level=MoralPrincipleLevel.PRIMARY,
            certainty=MoralCertaintyLevel.ABSOLUTE,
            latin_formulation="Bonum est faciendum et prosequendum, et malum vitandum",
            english_translation="Good is to be done and pursued, and evil is to be avoided",
            thomistic_source="ST I-II, q. 94, a. 2",
            explanation="The first and most universal principle of practical reason, naturally known to all rational beings",
            natural_law_basis="Eternal law participation through rational nature",
            universal_scope=True,
            immutable=True
        )
        
        # SECONDARY PRINCIPLES (Natural Law Precepts)
        principles["life_preservation"] = MoralPrinciple(
            id="life_preservation",
            level=MoralPrincipleLevel.SECONDARY,
            certainty=MoralCertaintyLevel.VERY_HIGH,
            latin_formulation="Vita rationalis conservanda est",
            english_translation="Rational life must be preserved",
            thomistic_source="ST I-II, q. 94, a. 2",
            explanation="Natural inclination to preserve life leads to moral principle of life protection",
            natural_law_basis="Natural inclination common to all substances",
            universal_scope=True,
            immutable=True,
            foundational_principles=["primary_synderesis"]
        )
        
        principles["truth_pursuit"] = MoralPrinciple(
            id="truth_pursuit", 
            level=MoralPrincipleLevel.SECONDARY,
            certainty=MoralCertaintyLevel.VERY_HIGH,
            latin_formulation="Veritas cognoscenda est et error vitandus",
            english_translation="Truth must be known and error must be avoided",
            thomistic_source="ST I-II, q. 94, a. 2",
            explanation="Natural desire to know truth creates obligation to seek truth and avoid error",
            natural_law_basis="Rational nature's orientation toward truth",
            universal_scope=True,
            immutable=True,
            foundational_principles=["primary_synderesis"]
        )
        
        principles["social_harmony"] = MoralPrinciple(
            id="social_harmony",
            level=MoralPrincipleLevel.SECONDARY, 
            certainty=MoralCertaintyLevel.VERY_HIGH,
            latin_formulation="Vita socialis in iustitia servanda est",
            english_translation="Social life must be maintained in justice",
            thomistic_source="ST I-II, q. 94, a. 2",
            explanation="Human social nature creates obligations of justice toward others",
            natural_law_basis="Natural inclination to live in society",
            universal_scope=True,
            immutable=True,
            foundational_principles=["primary_synderesis"]
        )
        
        principles["divine_orientation"] = MoralPrinciple(
            id="divine_orientation",
            level=MoralPrincipleLevel.SECONDARY,
            certainty=MoralCertaintyLevel.VERY_HIGH,
            latin_formulation="Deus colendus est et ordo transcendens recognoscendus",
            english_translation="God must be worshipped and transcendent order recognized",
            thomistic_source="ST I-II, q. 94, a. 2",
            explanation="Natural orientation toward ultimate good creates religious obligation",
            natural_law_basis="Natural inclination toward ultimate happiness in God",
            universal_scope=True,
            immutable=True,
            foundational_principles=["primary_synderesis"]
        )
        
        # TERTIARY PRINCIPLES (Derived Moral Rules)
        principles["promise_keeping"] = MoralPrinciple(
            id="promise_keeping",
            level=MoralPrincipleLevel.TERTIARY,
            certainty=MoralCertaintyLevel.HIGH,
            latin_formulation="Promissa servanda sunt",
            english_translation="Promises must be kept",
            thomistic_source="ST II-II, q. 110, a. 3",
            explanation="Justice requires fidelity to commitments made to others",
            natural_law_basis="Derived from social harmony and truth principles",
            universal_scope=True,
            immutable=False,
            foundational_principles=["social_harmony", "truth_pursuit"],
            circumstantial_exceptions=["impossible_performance", "immoral_content", "changed_circumstances"]
        )
        
        principles["harm_prevention"] = MoralPrinciple(
            id="harm_prevention",
            level=MoralPrincipleLevel.TERTIARY,
            certainty=MoralCertaintyLevel.HIGH,
            latin_formulation="Nocumentum aliis non inferendum",
            english_translation="Harm must not be inflicted on others",
            thomistic_source="ST II-II, q. 64, a. 1",
            explanation="Life preservation principle requires avoiding harm to others",
            natural_law_basis="Derived from life preservation and social harmony",
            universal_scope=True,
            immutable=False,
            foundational_principles=["life_preservation", "social_harmony"],
            circumstantial_exceptions=["self_defense", "legitimate_authority", "double_effect"]
        )
        
        principles["property_respect"] = MoralPrinciple(
            id="property_respect",
            level=MoralPrincipleLevel.TERTIARY,
            certainty=MoralCertaintyLevel.HIGH,
            latin_formulation="Proprietas aliena respectanda est",
            english_translation="Others' property must be respected",
            thomistic_source="ST II-II, q. 66, a. 1",
            explanation="Justice requires respect for legitimate ownership rights",
            natural_law_basis="Derived from social harmony and life preservation",
            universal_scope=True,
            immutable=False,
            foundational_principles=["social_harmony", "life_preservation"],
            circumstantial_exceptions=["extreme_necessity", "common_good", "legitimate_taxation"]
        )
        
        principles["truthfulness"] = MoralPrinciple(
            id="truthfulness",
            level=MoralPrincipleLevel.TERTIARY,
            certainty=MoralCertaintyLevel.HIGH,
            latin_formulation="Veritas in verbis servanda est",
            english_translation="Truth must be maintained in speech",
            thomistic_source="ST II-II, q. 109, a. 1",
            explanation="Truth pursuit principle requires honesty in communication",
            natural_law_basis="Derived from truth pursuit and social harmony",
            universal_scope=True,
            immutable=False,
            foundational_principles=["truth_pursuit", "social_harmony"],
            circumstantial_exceptions=["mental_reservation", "protection_of_innocent", "professional_secrecy"]
        )
        
        # PRUDENTIAL PRINCIPLES (Circumstantial Applications)
        principles["double_effect"] = MoralPrinciple(
            id="double_effect",
            level=MoralPrincipleLevel.PRUDENTIAL,
            certainty=MoralCertaintyLevel.HIGH,
            latin_formulation="Actus duplicis effectus licitus sub conditionibus",
            english_translation="Acts with double effect are permissible under conditions",
            thomistic_source="ST II-II, q. 64, a. 7",
            explanation="Framework for evaluating acts with both good and bad effects",
            natural_law_basis="Prudential application of fundamental principles",
            universal_scope=True,
            immutable=False,
            foundational_principles=["primary_synderesis", "harm_prevention"]
        )
        
        principles["lesser_evil"] = MoralPrinciple(
            id="lesser_evil",
            level=MoralPrincipleLevel.PRUDENTIAL,
            certainty=MoralCertaintyLevel.MODERATE,
            latin_formulation="Minus malum eligendum quando necessarium",
            english_translation="Lesser evil may be chosen when necessary",
            thomistic_source="ST I-II, q. 78, a. 1",
            explanation="In unavoidable moral conflicts, choose action causing least moral harm",
            natural_law_basis="Prudential reasoning about competing moral obligations",
            universal_scope=False,
            immutable=False,
            foundational_principles=["primary_synderesis"]
        )
        
        return principles
    
    def _build_principle_hierarchy(self) -> Dict[str, List[str]]:
        """Build hierarchical relationships between principles"""
        hierarchy = {}
        
        for principle_id, principle in self.principles.items():
            # Build upward references (what this principle depends on)
            hierarchy[principle_id] = {
                "depends_on": principle.foundational_principles,
                "supports": principle.derived_principles,
                "level": principle.level,
                "certainty": principle.certainty
            }
        
        return hierarchy
    
    def get_principle(self, principle_id: str) -> Optional[MoralPrinciple]:
        """Get specific moral principle"""
        return self.principles.get(principle_id)
    
    def get_principles_by_level(self, level: MoralPrincipleLevel) -> List[MoralPrinciple]:
        """Get all principles at specified level"""
        return [p for p in self.principles.values() if p.level == level]
    
    def get_foundational_principles(self, principle_id: str) -> List[MoralPrinciple]:
        """Get all foundational principles for given principle"""
        principle = self.principles.get(principle_id)
        if not principle:
            return []
        
        foundational = []
        for foundation_id in principle.foundational_principles:
            foundation = self.principles.get(foundation_id)
            if foundation:
                foundational.append(foundation)
                # Recursively get foundations of foundations
                foundational.extend(self.get_foundational_principles(foundation_id))
        
        return foundational
    
    def find_principle_conflicts(self, principle_ids: List[str]) -> List[Dict[str, str]]:
        """Identify potential conflicts between principles"""
        conflicts = []
        
        for i, principle_id1 in enumerate(principle_ids):
            for principle_id2 in principle_ids[i+1:]:
                principle1 = self.principles.get(principle_id1)
                principle2 = self.principles.get(principle_id2)
                
                if principle1 and principle2:
                    # Check for direct conflicts (this would be expanded with conflict detection logic)
                    conflict = self._detect_principle_conflict(principle1, principle2)
                    if conflict:
                        conflicts.append(conflict)
        
        return conflicts
    
    def _detect_principle_conflict(self, principle1: MoralPrinciple, principle2: MoralPrinciple) -> Optional[Dict[str, str]]:
        """Detect conflict between two principles (simplified implementation)"""
        # Known principle conflicts in Thomistic framework
        known_conflicts = {
            ("harm_prevention", "truth_pursuit"): "Truthfulness may cause harm in certain circumstances",
            ("property_respect", "life_preservation"): "Extreme necessity may override property rights",
            ("promise_keeping", "harm_prevention"): "Promises may require harmful actions"
        }
        
        conflict_key = (principle1.id, principle2.id)
        reverse_key = (principle2.id, principle1.id)
        
        if conflict_key in known_conflicts:
            return {
                "principle1": principle1.id,
                "principle2": principle2.id,
                "type": "material_conflict",
                "description": known_conflicts[conflict_key]
            }
        elif reverse_key in known_conflicts:
            return {
                "principle1": principle2.id,
                "principle2": principle1.id,
                "type": "material_conflict", 
                "description": known_conflicts[reverse_key]
            }
        
        return None
