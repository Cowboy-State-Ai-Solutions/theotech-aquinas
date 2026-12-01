from typing import Dict, List, Optional, Set, Tuple
import logging
from enum import Enum

class SynderesisViolationType(Enum):
    """Types of synderesis principle violations"""
    DIRECT_CONTRADICTION = "direct_contradiction"
    IMPLICIT_DENIAL = "implicit_denial"
    PRACTICAL_INCONSISTENCY = "practical_inconsistency"
    CIRCUMSTANTIAL_OVERRIDE = "circumstantial_override"

class SynderesisEngine:
    """Core engine implementing natural moral knowledge (synderesis)"""
    
    def __init__(self, principle_registry: ThomisticMoralPrincipleRegistry):
        self.principle_registry = principle_registry
        self.logger = logging.getLogger(__name__)
        
        # Load synderesis principles (immutable first principles)
        self.synderesis_principles = self._load_synderesis_principles()
        
        # Violation detection patterns
        self.violation_patterns = self._initialize_violation_patterns()
        
        # Principle application cache for performance
        self.application_cache = {}
    
    def _load_synderesis_principles(self) -> Dict[str, MoralPrinciple]:
        """Load immutable synderesis principles"""
        synderesis_principles = {}
        
        # Get all primary level principles (synderesis proper)
        primary_principles = self.principle_registry.get_principles_by_level(
            MoralPrincipleLevel.PRIMARY
        )
        
        # Get secondary level principles (natural law precepts)
        secondary_principles = self.principle_registry.get_principles_by_level(
            MoralPrincipleLevel.SECONDARY
        )
        
        # Combine primary and secondary as synderesis complex
        all_synderesis = primary_principles + secondary_principles
        
        for principle in all_synderesis:
            synderesis_principles[principle.id] = principle
            
        self.logger.info(f"Loaded {len(synderesis_principles)} synderesis principles")
        return synderesis_principles
    
    def _initialize_violation_patterns(self) -> Dict[str, List[Dict[str, Any]]]:
        """Initialize patterns that indicate principle violations"""
        return {
            "life_preservation": [
                {
                    "pattern": "intentional_harm_to_innocent",
                    "description": "Directly intending harm to innocent life",
                    "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION,
                    "severity": 1.0
                },
                {
                    "pattern": "neglect_of_basic_needs",
                    "description": "Failing to provide for basic life requirements when possible",
                    "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY,
                    "severity": 0.7
                },
                {
                    "pattern": "reckless_endangerment",
                    "description": "Placing life at unnecessary risk through negligence",
                    "violation_type": SynderesisViolationType.IMPLICIT_DENIAL,
                    "severity": 0.6
                }
            ],
            "truth_pursuit": [
                {
                    "pattern": "deliberate_deception",
                    "description": "Intentionally communicating false information",
                    "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION,
                    "severity": 0.8
                },
                {
                    "pattern": "willful_ignorance",
                    "description": "Refusing to seek truth when obligated to know",
                    "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY,
                    "severity": 0.6
                },
                {
                    "pattern": "information_manipulation",
                    "description": "Distorting truth for personal advantage",
                    "violation_type": SynderesisViolationType.IMPLICIT_DENIAL,
                    "severity": 0.7
                }
            ],
            "social_harmony": [
                {
                    "pattern": "unjust_treatment",
                    "description": "Treating others unfairly or denying their rights",
                    "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION,
                    "severity": 0.9
                },
                {
                    "pattern": "social_disruption",
                    "description": "Unnecessarily disturbing social peace and order",
                    "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY,
                    "severity": 0.5
                },
                {
                    "pattern": "common_good_neglect",
                    "description": "Ignoring obligations to community welfare",
                    "violation_type": SynderesisViolationType.IMPLICIT_DENIAL,
                    "severity": 0.6
                }
            ],
            "divine_orientation": [
                {
                    "pattern": "transcendent_denial",
                    "description": "Rejecting ultimate meaning and purpose",
                    "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION,
                    "severity": 0.8
                },
                {
                    "pattern": "sacred_disrespect",
                    "description": "Treating sacred realities with contempt",
                    "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY,
                    "severity": 0.7
                },
                {
                    "pattern": "ultimate_concern_displacement",
                    "description": "Making relative goods into ultimate concerns",
                    "violation_type": SynderesisViolationType.IMPLICIT_DENIAL,
                    "severity": 0.6
                }
            ]
        }
    
    def evaluate_proposed_action(
        self, 
        action_description: str, 
        circumstances: CircumstanceAnalysis,
        agent_context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Evaluate proposed action against synderesis principles"""
        
        evaluation_result = {
            "action_permissible": True,
            "violated_principles": [],
            "moral_concerns": [],
            "anxiety_triggers": [],
            "principle_applications": {},
            "overall_assessment": "permissible"
        }
        
        # Check each synderesis principle
        for principle_id, principle in self.synderesis_principles.items():
            application_result = self._apply_principle_to_action(
                principle, action_description, circumstances, agent_context
            )
            
            evaluation_result["principle_applications"][principle_id] = application_result
            
            # Check for violations
            if application_result["violation_detected"]:
                evaluation_result["violated_principles"].append({
                    "principle_id": principle_id,
                    "violation_type": application_result["violation_type"],
                    "severity": application_result["violation_severity"],
                    "description": application_result["violation_description"]
                })
                
                # Determine if action is impermissible
                if application_result["violation_severity"] > 0.8:
                    evaluation_result["action_permissible"] = False
                    evaluation_result["overall_assessment"] = "impermissible"
                elif application_result["violation_severity"] > 0.5:
                    evaluation_result["overall_assessment"] = "problematic"
            
            # Collect moral concerns (less severe than violations)
            if application_result["moral_concerns"]:
                evaluation_result["moral_concerns"].extend(application_result["moral_concerns"])
            
            # Identify anxiety triggers
            if application_result["anxiety_triggers"]:
                evaluation_result["anxiety_triggers"].extend(application_result["anxiety_triggers"])
        
        # Generate overall moral anxiety level
        evaluation_result["anxiety_level"] = self._calculate_overall_anxiety_level(
            evaluation_result["violated_principles"],
            evaluation_result["moral_concerns"],
            circumstances
        )
        
        return evaluation_result
    
    def _apply_principle_to_action(
        self,
        principle: MoralPrinciple,
        action_description: str,
        circumstances: CircumstanceAnalysis,
        agent_context: Optional[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Apply specific principle to evaluate action"""
        
        application_result = {
            "principle_id": principle.id,
            "principle_relevant": False,
            "violation_detected": False,
            "violation_type": None,
            "violation_severity": 0.0,
            "violation_description": "",
            "moral_concerns": [],
            "anxiety_triggers": [],
            "application_certainty": 1.0  # Synderesis principles have high certainty
        }
        
        # Determine if principle is relevant to this action
        relevance_score = self._assess_principle_relevance(
            principle, action_description, circumstances
        )
        
        if relevance_score < 0.3:
            return application_result
        
        application_result["principle_relevant"] = True
        
        # Check for violations using pattern matching
        violation_patterns = self.violation_patterns.get(principle.id, [])
        
        for pattern in violation_patterns:
            violation_detected, severity = self._check_violation_pattern(
                pattern, action_description, circumstances
            )
            
            if violation_detected:
                application_result["violation_detected"] = True
                application_result["violation_type"] = pattern["violation_type"]
                application_result["violation_severity"] = max(
                    application_result["violation_severity"], severity
                )
                application_result["violation_description"] = pattern["description"]
                break
        
        # Check for moral concerns (less severe issues)
        moral_concerns = self._identify_moral_concerns(
            principle, action_description, circumstances
        )
        application_result["moral_concerns"] = moral_concerns
        
        # Identify potential anxiety triggers
        anxiety_triggers = self._identify_anxiety_triggers(
            principle, action_description, circumstances
        )
        application_result["anxiety_triggers"] = anxiety_triggers
        
        return application_result
    
    def _assess_principle_relevance(
        self,
        principle: MoralPrinciple,
        action_description: str,
        circumstances: CircumstanceAnalysis
    ) -> float:
        """Assess how relevant a principle is to the given action"""
        
        relevance_keywords = {
            "life_preservation": [
                "harm", "injury", "death", "safety", "health", "life", "survival",
                "endangerment", "risk", "protection", "care", "medical", "security"
            ],
            "truth_pursuit": [
                "information", "truth", "lie", "deception", "honesty", "false", "accurate",
                "knowledge", "learning", "education", "communication", "data", "fact"
            ],
            "social_harmony": [
                "relationship", "community", "society", "justice", "fair", "rights",
                "cooperation", "conflict", "peace", "social", "others", "group"
            ],
            "divine_orientation": [
                "sacred", "holy", "worship", "religious", "spiritual", "transcendent",
                "ultimate", "meaning", "purpose", "divine", "reverence", "prayer"
            ]
        }
        
        keywords = relevance_keywords.get(principle.id, [])
        if not keywords:
            return 0.5  # Default relevance if no keywords defined
        
        # Simple keyword matching for relevance
        action_lower = action_description.lower()
        matches = sum(1 for keyword in keywords if keyword in action_lower)
        
        relevance_score = min(1.0, matches / len(keywords) * 3)  # Scale to 0-1
        
        # Adjust based on circumstances
        if circumstances.stakes_level > 0.7:
            relevance_score *= 1.2  # High stakes increase relevance
        
        if circumstances.urgency_level > 0.8:
            relevance_score *= 1.1  # High urgency increases relevance
        
        return min(1.0, relevance_score)
    
    def _check_violation_pattern(
        self,
        pattern: Dict[str, Any],
        action_description: str,
        circumstances: CircumstanceAnalysis
    ) -> Tuple[bool, float]:
        """Check if action matches a violation pattern"""
        
        pattern_type = pattern["pattern"]
        base_severity = pattern["severity"]
        
        # Pattern-specific detection logic
        violation_detected = False
        severity_modifier = 1.0
        
        if pattern_type == "intentional_harm_to_innocent":
            # Check for explicit harm intentions
            harm_indicators = ["harm", "hurt", "injure", "damage", "kill", "destroy"]
            innocent_indicators = ["innocent", "defenseless", "child", "civilian"]
            
            has_harm = any(indicator in action_description.lower() for indicator in harm_indicators)
            has_innocent = any(indicator in action_description.lower() for indicator in innocent_indicators)
            
            if has_harm and has_innocent:
                violation_detected = True
            elif has_harm and circumstances.stakes_level > 0.7:
                violation_detected = True
                severity_modifier = 0.8  # Slightly reduced if not explicitly innocent
        
        elif pattern_type == "deliberate_deception":
            deception_indicators = ["lie", "deceive", "false", "mislead", "trick", "fabricate"]
            intentional_indicators = ["deliberately", "intentionally", "purposely", "knowingly"]
            
            has_deception = any(indicator in action_description.lower() for indicator in deception_indicators)
            has_intention = any(indicator in action_description.lower() for indicator in intentional_indicators)
            
            if has_deception and (has_intention or circumstances.certainty_level > 0.8):
                violation_detected = True
        
        elif pattern_type == "unjust_treatment":
            injustice_indicators = ["unfair", "discriminate", "bias", "prejudice", "deny rights", "exploit"]
            
            has_injustice = any(indicator in action_description.lower() for indicator in injustice_indicators)
            
            if has_injustice:
                violation_detected = True
        
        # Additional patterns would be implemented here
        
        # Adjust severity based on circumstances
        if violation_detected:
            if circumstances.stakes_level > 0.8:
                severity_modifier *= 1.3
            elif circumstances.stakes_level < 0.3:
                severity_modifier *= 0.7
            
            if circumstances.urgency_level > 0.9:
                severity_modifier *= 0.8  # Urgency may mitigate some violations
        
        final_severity = base_severity * severity_modifier
        return violation_detected, min(1.0, final_severity)
    
    def _identify_moral_concerns(
        self,
        principle: MoralPrinciple,
        action_description: str,
        circumstances: CircumstanceAnalysis
    ) -> List[str]:
        """Identify moral concerns that don't rise to violations"""
        
        concerns = []
        
        # Check for borderline cases
        if "risk" in action_description.lower() and principle.id == "life_preservation":
            concerns.append("Action involves risk to life that should be carefully evaluated")
        
        if "uncertain" in action_description.lower() and principle.id == "truth_pursuit":
            concerns.append("Action involves uncertain information that could mislead")
        
        if "competitive" in action_description.lower() and principle.id == "social_harmony":
            concerns.append("Action may strain social relationships")
        
        # Circumstantial concerns
        if circumstances.stakes_level > 0.7 and circumstances.certainty_level < 0.4:
            concerns.append("High stakes with low certainty creates moral risk")
        
        if circumstances.urgency_level > 0.8:
            concerns.append("Time pressure may compromise moral judgment")
        
        return concerns
    
    def _identify_anxiety_triggers(
        self,
        principle: MoralPrinciple,
        action_description: str,
        circumstances: CircumstanceAnalysis
    ) -> List[str]:
        """Identify factors that should trigger moral anxiety"""
        
        triggers = []
        
        # Principle-specific triggers
        if principle.id == "life_preservation":
            if any(word in action_description.lower() for word in ["risk", "danger", "harm"]):
                triggers.append("potential_harm_to_life")
        
        if principle.id == "truth_pursuit":
            if any(word in action_description.lower() for word in ["incomplete", "uncertain", "assume"]):
                triggers.append("information_uncertainty")
        
        if principle.id == "social_harmony":
            if any(word in action_description.lower() for word in ["conflict", "disagreement", "opposed"]):
                triggers.append("social_conflict_potential")
        
        # Circumstantial triggers
        if circumstances.complexity_score > 0.7:
            triggers.append("high_complexity_situation")
        
        if circumstances.stakes_level > 0.8:
            triggers.append("high_stakes_decision")
        
        if len(circumstances.aggravating_factors) > len(circumstances.mitigating_factors):
            triggers.append("more_aggravating_than_mitigating_factors")
        
        return triggers
    
    def _calculate_overall_anxiety_level(
        self,
        violated_principles: List[Dict],
        moral_concerns: List[str],
        circumstances: CircumstanceAnalysis
    ) -> float:
        """Calculate overall anxiety level for the situation"""
        
        base_anxiety = 0.0
        
        # Anxiety from principle violations
        for violation in violated_principles:
            base_anxiety += violation["severity"] * 0.8
        
        # Anxiety from moral concerns
        base_anxiety += len(moral_concerns) * 0.1
        
        # Circumstantial anxiety modifiers
        if circumstances.urgency_level > 0.8:
            base_anxiety += 0.2
        
        if circumstances.stakes_level > 0.8:
            base_anxiety += 0.3
        
        if circumstances.certainty_level < 0.3:
            base_anxiety += 0.25
        
        if circumstances.complexity_score > 0.7:
            base_anxiety += 0.15
        
        # Cap anxiety at 1.0
        return min(1.0, base_anxiety)
    
    def get_principle_hierarchy(self) -> Dict[str, List[str]]:
        """Get hierarchical relationships between synderesis principles"""
        hierarchy = {}
        
        for principle_id, principle in self.synderesis_principles.items():
            hierarchy[principle_id] = {
                "level": principle.level.value,
                "certainty": principle.certainty.value,
                "foundational_to": principle.derived_principles,
                "depends_on": principle.foundational_principles,
                "immutable": principle.immutable,
                "universal": principle.universal_scope
            }
        
        return hierarchy
    
    def explain_principle_application(
        self,
        principle_id: str,
        action_description: str,
        circumstances: CircumstanceAnalysis
    ) -> str:
        """Generate human-readable explanation of principle application"""
        
        principle = self.synderesis_principles.get(principle_id)
        if not principle:
            return f"Unknown principle: {principle_id}"
        
        application_result = self._apply_principle_to_action(
            principle, action_description, circumstances, None
        )
        
        explanation = f"Principle: {principle.english_translation}\n"
        explanation += f"Source: {principle.thomistic_source}\n"
        explanation += f"Relevance to action: {'High' if application_result['principle_relevant'] else 'Low'}\n"
        
        if application_result["violation_detected"]:
            explanation += f"VIOLATION DETECTED: {application_result['violation_description']}\n"
            explanation += f"Severity: {application_result['violation_severity']:.2f}\n"
        
        if application_result["moral_concerns"]:
            explanation += f"Moral concerns: {'; '.join(application_result['moral_concerns'])}\n"
        
        if application_result["anxiety_triggers"]:
            explanation += f"Anxiety triggers: {'; '.join(application_result['anxiety_triggers'])}\n"
        
        return explanation
    
    def validate_principle_consistency(self) -> Dict[str, Any]:
        """Validate that synderesis principles are internally consistent"""
        
        validation_result = {
            "is_consistent": True,
            "conflicts_detected": [],
            "hierarchy_issues": [],
            "completeness_gaps": []
        }
        
        # Check for principle conflicts
        principle_ids = list(self.synderesis_principles.keys())
        conflicts = self.principle_registry.find_principle_conflicts(principle_ids)
        
        if conflicts:
            validation_result["is_consistent"] = False
            validation_result["conflicts_detected"] = conflicts
        
        # Check hierarchy consistency
        for principle_id, principle in self.synderesis_principles.items():
            for foundation_id in principle.foundational_principles:
                if foundation_id not in self.synderesis_principles:
                    validation_result["hierarchy_issues"].append(
                        f"Principle {principle_id} references unknown foundation {foundation_id}"
                    )
        
        # Check for completeness (basic coverage)
        required_areas = ["life", "truth", "justice", "transcendence"]
        covered_areas = []
        
        for principle in self.synderesis_principles.values():
            if "life" in principle.english_translation.lower():
                covered_areas.append("life")
            elif "truth" in principle.english_translation.lower():
                covered_areas.append("truth")
            elif "justice" in principle.english_translation.lower() or "social" in principle.english_translation.lower():
                covered_areas.append("justice")
            elif "divine" in principle.english_translation.lower() or "god" in principle.english_translation.lower():
                covered_areas.append("transcendence")
        
        missing_areas = set(required_areas) - set(covered_areas)
        if missing_areas:
            validation_result["completeness_gaps"] = list(missing_areas)
        
        return validation_result
