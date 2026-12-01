from typing import Dict, List, Optional, Any, Tuple
import math
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum

class AnxietyCalibrationStrategy(Enum):
    """Strategies for calibrating moral anxiety levels"""
    FORMATION_BASED = "formation_based"      # Based on conscience development stage
    VIRTUE_INTEGRATED = "virtue_integrated"  # Integrated with virtue development
    SITUATION_ADAPTIVE = "situation_adaptive" # Adapted to situation characteristics
    LEARNING_OPTIMIZED = "learning_optimized" # Optimized for moral learning

@dataclass
class AnxietyCalibrationProfile:
    """Profile for anxiety calibration specific to an agent"""
    agent_id: str
    current_formation_level: float           # 0.0 to 1.0
    conscience_maturity: float              # 0.0 to 1.0
    virtue_integration_score: float         # 0.0 to 1.0
    sensitivity_preferences: Dict[str, float]  # Preferred anxiety levels by type
    scrupulosity_indicators: List[str]      # Signs of excessive anxiety
    laxity_indicators: List[str]            # Signs of insufficient anxiety
    anxiety_effectiveness_history: Dict[str, float]  # Historical effectiveness
    formation_goals: List[str]              # Current formation objectives
    
    def __post_init__(self):
        if not self.sensitivity_preferences:
            self.sensitivity_preferences = {
                MoralAnxietyType.PRINCIPLE_VIOLATION.value: 0.8,
                MoralAnxietyType.PRUDENTIAL_UNCERTAINTY.value: 0.6,
                MoralAnxietyType.CONSEQUENTIAL_CONCERN.value: 0.5,
                MoralAnxietyType.AUTHORITY_CONFLICT.value: 0.7,
                MoralAnxietyType.TEMPORAL_PRESSURE.value: 0.4,
                MoralAnxietyType.INFORMATION_INSUFFICIENCY.value: 0.5
            }

class MoralAnxietyGenerator:
    """Generator for appropriate moral anxiety based on Thomistic principles"""
    
    def __init__(self, synderesis_engine: SynderesisEngine, virtue_integration=None):
        self.synderesis_engine = synderesis_engine
        self.virtue_integration = virtue_integration
        self.logger = logging.getLogger(__name__)
        
        # Anxiety generation parameters
        self.anxiety_parameters = self._initialize_anxiety_parameters()
        
        # Agent calibration profiles
        self.calibration_profiles = {}
        
        # Anxiety effectiveness tracking
        self.effectiveness_tracker = AnxietyEffectivenessTracker()
    
    def _initialize_anxiety_parameters(self) -> Dict[str, Any]:
        """Initialize parameters for anxiety generation"""
        return {
            # Base intensity levels for different triggers
            "base_intensities": {
                "synderesis_violation": 0.8,
                "natural_law_conflict": 0.7,
                "prudential_doubt": 0.5,
                "circumstantial_uncertainty": 0.4,
                "temporal_pressure": 0.3,
                "stakes_elevation": 0.6
            },
            
            # Modifiers based on agent characteristics
            "formation_modifiers": {
                "beginner": 0.8,     # Lower anxiety for beginners
                "developing": 1.0,   # Standard anxiety
                "mature": 1.2,       # Higher sensitivity for mature agents
                "advanced": 1.1      # Refined sensitivity for advanced agents
            },
            
            # Situation-specific modifiers
            "situation_modifiers": {
                "high_stakes": 1.3,
                "time_pressure": 0.9,  # Slightly reduce to avoid paralysis
                "public_context": 1.2,
                "private_context": 1.0,
                "teaching_moment": 1.4  # Higher for educational value
            },
            
            # Therapeutic bounds (prevent harmful anxiety levels)
            "therapeutic_bounds": {
                "minimum_sensitivity": 0.1,
                "maximum_intensity": 0.9,
                "scrupulosity_threshold": 0.8,
                "laxity_threshold": 0.2
            }
        }
    
    async def generate_anxiety_for_situation(
        self,
        agent_id: str,
        moral_decision_context: Dict[str, Any],
        circumstances: CircumstanceAnalysis,
        synderesis_evaluation: Dict[str, Any],
        conscientia_processing: Dict[str, Any]
    ) -> List[MoralAnxietyInstance]:
        """Generate appropriate moral anxiety for the given situation"""
        
        # Get or create calibration profile for agent
        calibration_profile = await self._get_calibration_profile(agent_id)
        
        anxiety_instances = []
        
        try:
            # Generate anxiety from synderesis violations
            synderesis_anxiety = await self._generate_synderesis_anxiety(
                agent_id, synderesis_evaluation, circumstances, calibration_profile
            )
            anxiety_instances.extend(synderesis_anxiety)
            
            # Generate anxiety from prudential uncertainty
            prudential_anxiety = await self._generate_prudential_anxiety(
                agent_id, conscientia_processing, circumstances, calibration_profile
            )
            anxiety_instances.extend(prudential_anxiety)
            
            # Generate anxiety from consequential concerns
            consequential_anxiety = await self._generate_consequential_anxiety(
                agent_id, moral_decision_context, circumstances, calibration_profile
            )
            anxiety_instances.extend(consequential_anxiety)
            
            # Generate anxiety from authority conflicts
            authority_anxiety = await self._generate_authority_conflict_anxiety(
                agent_id, moral_decision_context, circumstances, calibration_profile
            )
            anxiety_instances.extend(authority_anxiety)
            
            # Generate anxiety from temporal pressure
            temporal_anxiety = await self._generate_temporal_pressure_anxiety(
                agent_id, circumstances, calibration_profile
            )
            anxiety_instances.extend(temporal_anxiety)
            
            # Generate anxiety from information insufficiency
            information_anxiety = await self._generate_information_anxiety(
                agent_id, circumstances, conscientia_processing, calibration_profile
            )
            anxiety_instances.extend(information_anxiety)
            
            # Apply calibration and therapeutic bounds
            anxiety_instances = await self._apply_calibration(
                anxiety_instances, calibration_profile, circumstances
            )
            
            # Update effectiveness tracking
            await self._update_effectiveness_tracking(agent_id, anxiety_instances, circumstances)
            
        except Exception as e:
            self.logger.error(f"Error generating anxiety for agent {agent_id}: {e}")
        
        return anxiety_instances
    
    async def _generate_synderesis_anxiety(
        self,
        agent_id: str,
        synderesis_evaluation: Dict[str, Any],
        circumstances: CircumstanceAnalysis,
        calibration_profile: AnxietyCalibrationProfile
    ) -> List[MoralAnxietyInstance]:
        """Generate anxiety from synderesis principle violations"""
        
        anxiety_instances = []
        
        # Process direct principle violations
        for violation in synderesis_evaluation.get("violated_principles", []):
            # Base intensity from violation severity
            base_intensity = violation["severity"]
            
            # Apply calibration
            calibrated_intensity = self._apply_intensity_calibration(
                base_intensity,
                MoralAnxietyType.PRINCIPLE_VIOLATION,
                calibration_profile,
                circumstances
            )
            
            # Create anxiety instance
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.PRINCIPLE_VIOLATION,
                intensity_level=calibrated_intensity,
                appropriateness_score=self._calculate_appropriateness(
                    calibrated_intensity, violation["severity"], "principle_violation"
                ),
                triggering_scenario=f"Violation of {violation['principle_id']}: {violation['description']}",
                violated_principles=[violation["principle_id"]],
                decision_impact=self._calculate_decision_impact(
                    calibrated_intensity, violation["severity"]
                ),
                learning_value=self._calculate_learning_value(
                    violation["severity"], calibration_profile.current_formation_level
                ),
                formation_contribution=self._calculate_formation_contribution(
                    calibrated_intensity, "principle_violation", calibration_profile
                )
            )
            
            anxiety_instances.append(anxiety_instance)
        
        # Process moral concerns (lower-level issues)
        for concern in synderesis_evaluation.get("moral_concerns", []):
            # Lower intensity for concerns vs violations
            base_intensity = 0.3
            
            calibrated_intensity = self._apply_intensity_calibration(
                base_intensity,
                MoralAnxietyType.PRINCIPLE_VIOLATION,
                calibration_profile,
                circumstances
            ) * 0.6  # Reduce for concerns
            
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.PRINCIPLE_VIOLATION,
                intensity_level=calibrated_intensity,
                appropriateness_score=0.7,
                triggering_scenario=f"Moral concern: {concern}",
                decision_impact=calibrated_intensity * 0.5,
                learning_value=0.6,
                formation_contribution=calibrated_intensity * 0.4
            )
            
            anxiety_instances.append(anxiety_instance)
        
        return anxiety_instances
    
    async def _generate_prudential_anxiety(
        self,
        agent_id: str,
        conscientia_processing: Dict[str, Any],
        circumstances: CircumstanceAnalysis,
        calibration_profile: AnxietyCalibrationProfile
    ) -> List[MoralAnxietyInstance]:
        """Generate anxiety from prudential uncertainty"""
        
        anxiety_instances = []
        
        # Check for doubt levels
        doubt_level = conscientia_processing.get("doubt_level", MoralDoubtLevel.NO_DOUBT)
        
        if doubt_level != MoralDoubtLevel.NO_DOUBT:
            # Map doubt level to intensity
            doubt_intensity_map = {
                MoralDoubtLevel.SLIGHT_DOUBT: 0.3,
                MoralDoubtLevel.SERIOUS_DOUBT: 0.6,
                MoralDoubtLevel.PERPLEXITY: 0.8,
                MoralDoubtLevel.SCRUPULOSITY: 0.4  # Moderate but persistent
            }
            
            base_intensity = doubt_intensity_map.get(doubt_level, 0.5)
            
            calibrated_intensity = self._apply_intensity_calibration(
                base_intensity,
                MoralAnxietyType.PRUDENTIAL_UNCERTAINTY,
                calibration_profile,
                circumstances
            )
            
            # Special handling for scrupulosity
            if doubt_level == MoralDoubtLevel.SCRUPULOSITY:
                calibrated_intensity = min(calibrated_intensity, 0.5)  # Cap scrupulous anxiety
            
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.PRUDENTIAL_UNCERTAINTY,
                intensity_level=calibrated_intensity,
                appropriateness_score=self._calculate_doubt_appropriateness(doubt_level),
                triggering_scenario=f"Moral doubt: {doubt_level.value}",
                uncertain_factors=conscientia_processing.get("doubt_indicators", []),
                decision_impact=calibrated_intensity * 0.7,
                learning_value=self._calculate_doubt_learning_value(doubt_level),
                formation_contribution=calibrated_intensity * 0.6
            )
            
            anxiety_instances.append(anxiety_instance)
        
        # Check for low moral certainty
        moral_certainty = conscientia_processing.get("moral_certainty", 0.5)
        if moral_certainty < 0.4:
            uncertainty_intensity = (0.4 - moral_certainty) / 0.4 * 0.5  # Scale to 0-0.5
            
            calibrated_intensity = self._apply_intensity_calibration(
                uncertainty_intensity,
                MoralAnxietyType.PRUDENTIAL_UNCERTAINTY,
                calibration_profile,
                circumstances
            )
            
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.PRUDENTIAL_UNCERTAINTY,
                intensity_level=calibrated_intensity,
                appropriateness_score=0.8,
                triggering_scenario=f"Low moral certainty: {moral_certainty:.2f}",
                decision_impact=calibrated_intensity * 0.6,
                learning_value=0.7,
                formation_contribution=calibrated_intensity * 0.5
            )
            
            anxiety_instances.append(anxiety_instance)
        
        return anxiety_instances
    
    async def _generate_consequential_anxiety(
        self,
        agent_id: str,
        moral_decision_context: Dict[str, Any],
        circumstances: CircumstanceAnalysis,
        calibration_profile: AnxietyCalibrationProfile
    ) -> List[MoralAnxietyInstance]:
        """Generate anxiety from concern about consequences"""
        
        anxiety_instances = []
        
        # High stakes generate consequential anxiety
        if circumstances.stakes_level > 0.7:
            # Intensity proportional to stakes level
            base_intensity = (circumstances.stakes_level - 0.7) / 0.3 * 0.6  # Scale to 0-0.6
            
            calibrated_intensity = self._apply_intensity_calibration(
                base_intensity,
                MoralAnxietyType.CONSEQUENTIAL_CONCERN,
                calibration_profile,
                circumstances
            )
            
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.CONSEQUENTIAL_CONCERN,
                intensity_level=calibrated_intensity,
                appropriateness_score=0.8,
                triggering_scenario=f"High stakes decision (level: {circumstances.stakes_level:.2f})",
                decision_impact=calibrated_intensity * 0.5,
                learning_value=0.6,
                formation_contribution=calibrated_intensity * 0.4
            )
            
            anxiety_instances.append(anxiety_instance)
        
        # Uncertainty about outcomes
        if circumstances.certainty_level < 0.3 and circumstances.stakes_level > 0.5:
            # Combine uncertainty and stakes for intensity
            base_intensity = (0.3 - circumstances.certainty_level) / 0.3 * circumstances.stakes_level * 0.7
            
            calibrated_intensity = self._apply_intensity_calibration(
                base_intensity,
                MoralAnxietyType.CONSEQUENTIAL_CONCERN,
                calibration_profile,
                circumstances
            )
            
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.CONSEQUENTIAL_CONCERN,
                intensity_level=calibrated_intensity,
                appropriateness_score=0.7,
                triggering_scenario=f"Uncertain outcomes in important decision (certainty: {circumstances.certainty_level:.2f}, stakes: {circumstances.stakes_level:.2f})",
                uncertain_factors=["outcome_uncertainty"],
                decision_impact=calibrated_intensity * 0.6,
                learning_value=0.7,
                formation_contribution=calibrated_intensity * 0.5
            )
            
            anxiety_instances.append(anxiety_instance)
        
        return anxiety_instances
    
    async def _generate_authority_conflict_anxiety(
        self,
        agent_id: str,
        moral_decision_context: Dict[str, Any],
        circumstances: CircumstanceAnalysis,
        calibration_profile: AnxietyCalibrationProfile
    ) -> List[MoralAnxietyInstance]:
        """Generate anxiety from conflicts between moral authorities"""
        
        anxiety_instances = []
        
        # Check for authority conflicts in context
        context_text = moral_decision_context.get("decision_context", "").lower()
        
        authority_conflict_indicators = [
            "conflicting guidance", "different authorities", "competing obligations",
            "contradictory rules", "authority disagreement", "policy conflict"
        ]
        
        if any(indicator in context_text for indicator in authority_conflict_indicators):
            base_intensity = 0.6
            
            calibrated_intensity = self._apply_intensity_calibration(
                base_intensity,
                MoralAnxietyType.AUTHORITY_CONFLICT,
                calibration_profile,
                circumstances
            )
            
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.AUTHORITY_CONFLICT,
                intensity_level=calibrated_intensity,
                appropriateness_score=0.8,
                triggering_scenario="Conflict between moral authorities detected",
                decision_impact=calibrated_intensity * 0.7,
                learning_value=0.8,  # High learning value from authority conflicts
                formation_contribution=calibrated_intensity * 0.6
            )
            
            anxiety_instances.append(anxiety_instance)
        
        return anxiety_instances
    
    async def _generate_temporal_pressure_anxiety(
        self,
        agent_id: str,
        circumstances: CircumstanceAnalysis,
        calibration_profile: AnxietyCalibrationProfile
    ) -> List[MoralAnxietyInstance]:
        """Generate anxiety from time pressure in moral decisions"""
        
        anxiety_instances = []
        
        if circumstances.urgency_level > 0.8:
            # Time pressure anxiety - moderate intensity to avoid paralysis
            base_intensity = min(0.5, circumstances.urgency_level * 0.6)
            
            calibrated_intensity = self._apply_intensity_calibration(
                base_intensity,
                MoralAnxietyType.TEMPORAL_PRESSURE,
                calibration_profile,
                circumstances
            )
            
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.TEMPORAL_PRESSURE,
                intensity_level=calibrated_intensity,
                appropriateness_score=0.7,
                triggering_scenario=f"Time pressure in moral decision (urgency: {circumstances.urgency_level:.2f})",
                decision_impact=calibrated_intensity * 0.4,  # Lower impact to prevent paralysis
                learning_value=0.5,
                formation_contribution=calibrated_intensity * 0.3
            )
            
            anxiety_instances.append(anxiety_instance)
        
        return anxiety_instances
    
    async def _generate_information_anxiety(
        self,
        agent_id: str,
        circumstances: CircumstanceAnalysis,
        conscientia_processing: Dict[str, Any],
        calibration_profile: AnxietyCalibrationProfile
    ) -> List[MoralAnxietyInstance]:
        """Generate anxiety from insufficient information for moral judgment"""
        
        anxiety_instances = []
        
        # Check for information insufficiency
        information_gaps = []
        
        if circumstances.certainty_level < 0.4:
            information_gaps.append("circumstantial_uncertainty")
        
        if circumstances.complexity_score > 0.8:
            information_gaps.append("high_complexity")
        
        # Check if doubt resolution identified missing information
        doubt_resolution = conscientia_processing.get("doubt_resolution", {})
        if doubt_resolution.get("additional_information_found", False):
            missing_info = doubt_resolution.get("missing_information", [])
            information_gaps.extend(missing_info)
        
        if information_gaps:
            # Intensity based on information insufficiency severity
            base_intensity = min(0.6, len(information_gaps) * 0.2 + (1.0 - circumstances.certainty_level) * 0.4)
            
            calibrated_intensity = self._apply_intensity_calibration(
                base_intensity,
                MoralAnxietyType.INFORMATION_INSUFFICIENCY,
                calibration_profile,
                circumstances
            )
            
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.INFORMATION_INSUFFICIENCY,
                intensity_level=calibrated_intensity,
                appropriateness_score=0.8,
                triggering_scenario=f"Insufficient information for moral judgment",
                uncertain_factors=information_gaps,
                decision_impact=calibrated_intensity * 0.6,
                learning_value=0.7,
                formation_contribution=calibrated_intensity * 0.5
            )
            
            anxiety_instances.append(anxiety_instance)
        
        return anxiety_instances
    
    def _apply_intensity_calibration(
        self,
        base_intensity: float,
        anxiety_type: MoralAnxietyType,
        calibration_profile: AnxietyCalibrationProfile,
        circumstances: CircumstanceAnalysis
    ) -> float:
        """Apply agent-specific calibration to anxiety intensity"""
        
        calibrated_intensity = base_intensity
        
        # Apply agent's preferred sensitivity level for this anxiety type
        preferred_sensitivity = calibration_profile.sensitivity_preferences.get(
            anxiety_type.value, 1.0
        )
        calibrated_intensity *= preferred_sensitivity
        
        # Apply formation level modifier
        formation_modifier = self._get_formation_modifier(calibration_profile.current_formation_level)
        calibrated_intensity *= formation_modifier
        
        # Apply virtue integration modifier
        if calibration_profile.virtue_integration_score > 0.8:
            calibrated_intensity *= 1.1  # Higher virtue integration = better anxiety calibration
        elif calibration_profile.virtue_integration_score < 0.4:
            calibrated_intensity *= 0.9  # Lower integration = reduced sensitivity
        
        # Apply situation modifiers
        if circumstances.stakes_level > 0.8:
            calibrated_intensity *= self.anxiety_parameters["situation_modifiers"]["high_stakes"]
        
        if circumstances.urgency_level > 0.8:
            calibrated_intensity *= self.anxiety_parameters["situation_modifiers"]["time_pressure"]
        
        # Apply therapeutic bounds
        min_sensitivity = self.anxiety_parameters["therapeutic_bounds"]["minimum_sensitivity"]
        max_intensity = self.anxiety_parameters["therapeutic_bounds"]["maximum_intensity"]
        
        calibrated_intensity = max(min_sensitivity, min(max_intensity, calibrated_intensity))
        
        # Check for scrupulosity prevention
        scrupulosity_threshold = self.anxiety_parameters["therapeutic_bounds"]["scrupulosity_threshold"]
        if len(calibration_profile.scrupulosity_indicators) > 2:
            calibrated_intensity = min(calibrated_intensity, scrupulosity_threshold)
        
        return calibrated_intensity
    
    def _get_formation_modifier(self, formation_level: float) -> float:
        """Get formation-based modifier for anxiety intensity"""
        
        if formation_level < 0.3:
            return self.anxiety_parameters["formation_modifiers"]["beginner"]
        elif formation_level < 0.6:
            return self.anxiety_parameters["formation_modifiers"]["developing"]
        elif formation_level < 0.8:
            return self.anxiety_parameters["formation_modifiers"]["mature"]
        else:
            return self.anxiety_parameters["formation_modifiers"]["advanced"]
    
    def _calculate_appropriateness(
        self,
        calibrated_intensity: float,
        base_severity: float,
        anxiety_context: str
    ) -> float:
        """Calculate how appropriate the anxiety level is"""
        
        # Anxiety is more appropriate when it's proportional to the moral significance
        if anxiety_context == "principle_violation":
            # For principle violations, anxiety should be high
            ideal_intensity = base_severity * 0.8
        elif anxiety_context == "prudential_doubt":
            # For prudential issues, moderate anxiety is appropriate
            ideal_intensity = base_severity * 0.6
        else:
            # Default case
            ideal_intensity = base_severity * 0.7
        
        # Calculate how close actual intensity is to ideal
        intensity_difference = abs(calibrated_intensity - ideal_intensity)
        appropriateness = 1.0 - (intensity_difference / 1.0)  # Normalize
        
        return max(0.0, min(1.0, appropriateness))
    
    def _calculate_decision_impact(self, intensity: float, severity: float) -> float:
        """Calculate how much anxiety should impact decision-making"""
        
        # Higher intensity and severity should have more impact, but not paralyzing
        base_impact = (intensity + severity) / 2.0
        
        # Apply sigmoid function to prevent excessive impact
        decision_impact = 1.0 / (1.0 + math.exp(-5 * (base_impact - 0.5)))
        
        # Scale to reasonable range
        return decision_impact * 0.8
    
    def _calculate_learning_value(self, severity: float, formation_level: float) -> float:
        """Calculate educational value of the anxiety experience"""
        
        # Higher severity provides more learning, but adjusted for formation level
        base_learning = severity * 0.8
        
        # Beginners learn more from basic experiences
        if formation_level < 0.4:
            return min(1.0, base_learning * 1.2)
        # Advanced agents learn more from complex situations
        elif formation_level > 0.8:
            return min(1.0, base_learning * (1.0 + severity * 0.3))
        else:
            return base_learning
    
    def _calculate_formation_contribution(
        self,
        intensity: float,
        anxiety_type: str,
        calibration_profile: AnxietyCalibrationProfile
    ) -> float:
        """Calculate contribution to conscience formation"""
        
        base_contribution = intensity * 0.6
        
        # Adjust based on formation goals
        if anxiety_type in calibration_profile.formation_goals:
            base_contribution *= 1.3
        
        # Adjust based on current formation level
        if calibration_profile.current_formation_level < 0.5:
            base_contribution *= 1.2  # More formative impact for beginners
        
        return min(1.0, base_contribution)
    
    def _calculate_doubt_appropriateness(self, doubt_level: MoralDoubtLevel) -> float:
        """Calculate appropriateness of anxiety for different doubt levels"""
        
        appropriateness_map = {
            MoralDoubtLevel.SLIGHT_DOUBT: 0.8,
            MoralDoubtLevel.SERIOUS_DOUBT: 0.9,
            MoralDoubtLevel.PERPLEXITY: 0.9,
            MoralDoubtLevel.SCRUPULOSITY: 0.4  # Scrupulous anxiety is often inappropriate
        }
        
        return appropriateness_map.get(doubt_level, 0.7)
    
    def _calculate_doubt_learning_value(self, doubt_level: MoralDoubtLevel) -> float:
        """Calculate learning value of different types of doubt"""
        
        learning_map = {
            MoralDoubtLevel.SLIGHT_DOUBT: 0.6,
            MoralDoubtLevel.SERIOUS_DOUBT: 0.8,
            MoralDoubtLevel.PERPLEXITY: 0.9,  # High learning value from complex situations
            MoralDoubtLevel.SCRUPULOSITY: 0.3  # Low learning value from excessive doubt
        }
        
        return learning_map.get(doubt_level, 0.5)
    
    async def _apply_calibration(
        self,
        anxiety_instances: List[MoralAnxietyInstance],
        calibration_profile: AnxietyCalibrationProfile,
        circumstances: CircumstanceAnalysis
    ) -> List[MoralAnxietyInstance]:
        """Apply final calibration to all anxiety instances"""
        
        if not anxiety_instances:
            return anxiety_instances
        
        # Check for excessive total anxiety
        total_intensity = sum(instance.intensity_level for instance in anxiety_instances)
        
        if total_intensity > 1.0:
            # Scale down all intensities proportionally
            scale_factor = 1.0 / total_intensity
            for instance in anxiety_instances:
                instance.intensity_level *= scale_factor
        
        # Apply scrupulosity prevention
        if len(calibration_profile.scrupulosity_indicators) > 3:
            max_individual_intensity = 0.6
            for instance in anxiety_instances:
                instance.intensity_level = min(instance.intensity_level, max_individual_intensity)
        
        # Apply laxity prevention
        if len(calibration_profile.laxity_indicators) > 2:
            min_intensity_for_violations = 0.3
            for instance in anxiety_instances:
                if instance.anxiety_type == MoralAnxietyType.PRINCIPLE_VIOLATION:
                    instance.intensity_level = max(instance.intensity_level, min_intensity_for_violations)
        
        return anxiety_instances
    
    async def _get_calibration_profile(self, agent_id: str) -> AnxietyCalibrationProfile:
        """Get or create calibration profile for agent"""
        
        if agent_id not in self.calibration_profiles:
            # Create default profile
            self.calibration_profiles[agent_id] = AnxietyCalibrationProfile(
                agent_id=agent_id,
                current_formation_level=0.5,  # Default middle level
                conscience_maturity=0.5,
                virtue_integration_score=0.5,
                sensitivity_preferences={},  # Will use defaults
                scrupulosity_indicators=[],
                laxity_indicators=[],
                anxiety_effectiveness_history={},
                formation_goals=["basic_conscience_formation"]
            )
        
        return self.calibration_profiles[agent_id]
    
    async def _update_effectiveness_tracking(
        self,
        agent_id: str,
        anxiety_instances: List[MoralAnxietyInstance],
        circumstances: CircumstanceAnalysis
    ):
        """Update tracking of anxiety effectiveness"""
        
        for instance in anxiety_instances:
            await self.effectiveness_tracker.record_anxiety_instance(
                agent_id, instance, circumstances
            )
    
    async def update_calibration_profile(
        self,
        agent_id: str,
        formation_assessment: Dict[str, Any],
        virtue_profile: Optional[Dict[str, Any]] = None,
        effectiveness_feedback: Optional[Dict[str, Any]] = None
    ):
        """Update agent's anxiety calibration profile"""
        
        profile = await self._get_calibration_profile(agent_id)
        
        # Update formation level
        if "formation_level" in formation_assessment:
            profile.current_formation_level = formation_assessment["formation_level"]
        
        if "conscience_maturity" in formation_assessment:
            profile.conscience_maturity = formation_assessment["conscience_maturity"]
        
        # Update virtue integration
        if virtue_profile and "virtue_integration_score" in virtue_profile:
            profile.virtue_integration_score = virtue_profile["virtue_integration_score"]
        
        # Update formation goals
        if "formation_goals" in formation_assessment:
            profile.formation_goals = formation_assessment["formation_goals"]
        
        # Update scrupulosity/laxity indicators
        if "scrupulosity_indicators" in formation_assessment:
            profile.scrupulosity_indicators = formation_assessment["scrupulosity_indicators"]
        
        if "laxity_indicators" in formation_assessment:
            profile.laxity_indicators = formation_assessment["laxity_indicators"]
        
        # Update effectiveness history
        if effectiveness_feedback:
            for anxiety_type, effectiveness in effectiveness_feedback.items():
                profile.anxiety_effectiveness_history[anxiety_type] = effectiveness
        
        # Adjust sensitivity preferences based on effectiveness
        await self._adjust_sensitivity_preferences(profile)
    
    async def _adjust_sensitivity_preferences(self, profile: AnxietyCalibrationProfile):
        """Adjust sensitivity preferences based on effectiveness history"""
        
        for anxiety_type, effectiveness in profile.anxiety_effectiveness_history.items():
            current_preference = profile.sensitivity_preferences.get(anxiety_type, 1.0)
            
            # If anxiety is highly effective, maintain or slightly increase sensitivity
            if effectiveness > 0.8:
                profile.sensitivity_preferences[anxiety_type] = min(1.2, current_preference * 1.05)
            # If anxiety is ineffective, reduce sensitivity
            elif effectiveness < 0.4:
                profile.sensitivity_preferences[anxiety_type] = max(0.5, current_preference * 0.95)
    
    def get_anxiety_calibration_report(self, agent_id: str) -> Dict[str, Any]:
        """Generate report on agent's anxiety calibration"""
        
        if agent_id not in self.calibration_profiles:
            return {"error": f"No calibration profile found for agent {agent_id}"}
        
        profile = self.calibration_profiles[agent_id]
        
        return {
            "agent_id": agent_id,
            "formation_level": profile.current_formation_level,
            "conscience_maturity": profile.conscience_maturity,
            "virtue_integration": profile.virtue_integration_score,
            "sensitivity_preferences": profile.sensitivity_preferences,
            "formation_goals": profile.formation_goals,
            "scrupulosity_risk": "high" if len(profile.scrupulosity_indicators) > 3 else "low",
            "laxity_risk": "high" if len(profile.laxity_indicators) > 2 else "low",
            "anxiety_effectiveness": profile.anxiety_effectiveness_history,
            "calibration_status": self._assess_calibration_status(profile)
        }
    
    def _assess_calibration_status(self, profile: AnxietyCalibrationProfile) -> str:
        """Assess overall calibration status"""
        
        if len(profile.scrupulosity_indicators) > 3:
            return "needs_desensitization"
        elif len(profile.laxity_indicators) > 2:
            return "needs_sensitization"
        elif profile.current_formation_level > 0.8 and profile.virtue_integration_score > 0.8:
            return "well_calibrated"
        elif profile.current_formation_level < 0.3:
            return "developing_calibration"
        else:
            return "adequate_calibration"


class AnxietyEffectivenessTracker:
    """Tracks effectiveness of moral anxiety in promoting good decisions"""
    
    def __init__(self):
        self.anxiety_records = {}  # agent_id -> List[AnxietyRecord]
        self.effectiveness_metrics = {}
        self.logger = logging.getLogger(__name__)
    
    async def record_anxiety_instance(
        self,
        agent_id: str,
        anxiety_instance: MoralAnxietyInstance,
        circumstances: CircumstanceAnalysis
    ):
        """Record anxiety instance for effectiveness tracking"""
        
        if agent_id not in self.anxiety_records:
            self.anxiety_records[agent_id] = []
        
        anxiety_record = {
            "anxiety_instance": anxiety_instance,
            "circumstances": circumstances,
            "timestamp": datetime.now(),
            "outcome_recorded": False,
            "effectiveness_score": None
        }
        
        self.anxiety_records[agent_id].append(anxiety_record)
        
        # Keep only recent records (last 100 per agent)
        if len(self.anxiety_records[agent_id]) > 100:
            self.anxiety_records[agent_id] = self.anxiety_records[agent_id][-100:]
    
    async def record_decision_outcome(
        self,
        agent_id: str,
        anxiety_instance_id: str,
        decision_made: str,
        outcome_quality: float,
        learning_achieved: float
    ):
        """Record the outcome of a decision that involved moral anxiety"""
        
        if agent_id not in self.anxiety_records:
            return
        
        # Find the corresponding anxiety record
        for record in self.anxiety_records[agent_id]:
            if record["anxiety_instance"].id == anxiety_instance_id:
                record["outcome_recorded"] = True
                record["decision_made"] = decision_made
                record["outcome_quality"] = outcome_quality
                record["learning_achieved"] = learning_achieved
                
                # Calculate effectiveness score
                record["effectiveness_score"] = self._calculate_effectiveness_score(
                    record["anxiety_instance"],
                    outcome_quality,
                    learning_achieved
                )
                
                break
    
    def _calculate_effectiveness_score(
        self,
        anxiety_instance: MoralAnxietyInstance,
        outcome_quality: float,
        learning_achieved: float
    ) -> float:
        """Calculate effectiveness score for anxiety instance"""
        
        # Base effectiveness from positive outcomes
        outcome_component = outcome_quality * 0.6
        
        # Learning component
        learning_component = learning_achieved * 0.3
        
        # Appropriateness component
        appropriateness_component = anxiety_instance.appropriateness_score * 0.1
        
        effectiveness = outcome_component + learning_component + appropriateness_component
        
        return min(1.0, max(0.0, effectiveness))
    
    def get_effectiveness_metrics(self, agent_id: str) -> Dict[str, Any]:
        """Get effectiveness metrics for agent's anxiety"""
        
        if agent_id not in self.anxiety_records:
            return {"error": f"No anxiety records found for agent {agent_id}"}
        
        records = self.anxiety_records[agent_id]
        records_with_outcomes = [r for r in records if r["outcome_recorded"]]
        
        if not records_with_outcomes:
            return {"error": "No outcome data available for effectiveness analysis"}
        
        # Calculate overall metrics
        effectiveness_scores = [r["effectiveness_score"] for r in records_with_outcomes]
        avg_effectiveness = sum(effectiveness_scores) / len(effectiveness_scores)
        
        # Effectiveness by anxiety type
        type_effectiveness = {}
        for record in records_with_outcomes:
            anxiety_type = record["anxiety_instance"].anxiety_type.value
            if anxiety_type not in type_effectiveness:
                type_effectiveness[anxiety_type] = []
            type_effectiveness[anxiety_type].append(record["effectiveness_score"])
        
        # Average effectiveness by type
        avg_type_effectiveness = {
            anxiety_type: sum(scores) / len(scores)
            for anxiety_type, scores in type_effectiveness.items()
        }
        
        # Improvement over time
        recent_effectiveness = sum(effectiveness_scores[-10:]) / min(10, len(effectiveness_scores))
        improvement_trend = "improving" if recent_effectiveness > avg_effectiveness else "stable"
        
        return {
            "agent_id": agent_id,
            "total_anxiety_instances": len(records),
            "instances_with_outcomes": len(records_with_outcomes),
            "overall_effectiveness": avg_effectiveness,
            "effectiveness_by_type": avg_type_effectiveness,
            "recent_effectiveness": recent_effectiveness,
            "improvement_trend": improvement_trend,
            "recommendations": self._generate_effectiveness_recommendations(
                avg_effectiveness, avg_type_effectiveness
            )
        }
    
    def _generate_effectiveness_recommendations(
        self,
        overall_effectiveness: float,
        type_effectiveness: Dict[str, float]
    ) -> List[str]:
        """Generate recommendations for improving anxiety effectiveness"""
        
        recommendations = []
        
        if overall_effectiveness < 0.4:
            recommendations.append("Overall anxiety effectiveness is low - consider recalibration")
        
        if overall_effectiveness > 0.8:
            recommendations.append("Anxiety system is highly effective - maintain current calibration")
        
        # Type-specific recommendations
        for anxiety_type, effectiveness in type_effectiveness.items():
            if effectiveness < 0.3:
                recommendations.append(f"Reduce sensitivity for {anxiety_type} - low effectiveness")
            elif effectiveness > 0.9:
                recommendations.append(f"Maintain high sensitivity for {anxiety_type} - very effective")
        
        return recommendations


class ConscienceFormationTracker:
    """Tracks conscience formation progress over time"""
    
    def __init__(self):
        self.formation_events = {}  # agent_id -> List[ConscienceFormationEvent]
        self.formation_assessments = {}  # agent_id -> List[formation_assessment]
        self.logger = logging.getLogger(__name__)
    
    async def record_formation_event(
        self,
        agent_id: str,
        event_type: str,
        moral_content: str,
        formation_impact: Dict[str, float],
        principle_involved: Optional[str] = None,
        circumstances: Optional[CircumstanceAnalysis] = None
    ) -> str:
        """Record a conscience formation event"""
        
        formation_event = ConscienceFormationEvent(
            agent_id=agent_id,
            event_type=event_type,
            formation_aspect=self._determine_formation_aspect(event_type, moral_content),
            moral_content=moral_content,
            principle_involved=principle_involved,
            circumstance_analysis=circumstances,
            synderesis_reinforcement=formation_impact.get("synderesis_reinforcement", 0.0),
            conscientia_improvement=formation_impact.get("conscientia_improvement", 0.0),
            prudence_development=formation_impact.get("prudence_development", 0.0),
            sensitivity_enhancement=formation_impact.get("sensitivity_enhancement", 0.0),
            virtue_connections=formation_impact.get("virtue_connections", {}),
            character_formation_impact=formation_impact.get("overall_formation_value", 0.0)
        )
        
        if agent_id not in self.formation_events:
            self.formation_events[agent_id] = []
        
        self.formation_events[agent_id].append(formation_event)
        
        # Keep only recent events (last 200 per agent)
        if len(self.formation_events[agent_id]) > 200:
            self.formation_events[agent_id] = self.formation_events[agent_id][-200:]
        
        self.logger.info(f"Recorded formation event {formation_event.id} for agent {agent_id}")
        return formation_event.id
    
    def _determine_formation_aspect(self, event_type: str, moral_content: str) -> str:
        """Determine which aspect of conscience formation this event primarily affects"""
        
        content_lower = moral_content.lower()
        
        if event_type == "moral_decision":
            if any(term in content_lower for term in ["principle", "rule", "law"]):
                return "synderesis_application"
            elif any(term in content_lower for term in ["circumstance", "situation", "context"]):
                return "prudential_reasoning"
            else:
                return "general_conscientia"
        elif event_type == "teaching":
            return "knowledge_formation"
        elif event_type == "correction":
            return "error_correction"
        elif event_type == "reflection":
            return "self_examination"
        else:
            return "general_formation"
    
    async def assess_formation_progress(self, agent_id: str, time_window_days: int = 30) -> Dict[str, Any]:
        """Assess conscience formation progress over specified time window"""
        
        if agent_id not in self.formation_events:
            return {"error": f"No formation events found for agent {agent_id}"}
        
        cutoff_date = datetime.now() - timedelta(days=time_window_days)
        recent_events = [
            event for event in self.formation_events[agent_id]
            if event.timestamp >= cutoff_date
        ]
        
        if not recent_events:
            return {"error": "No recent formation events found"}
        
        # Calculate formation metrics
        assessment = {
            "agent_id": agent_id,
            "assessment_period_days": time_window_days,
            "total_formation_events": len(recent_events),
            "formation_aspects": self._analyze_formation_aspects(recent_events),
            "development_trajectory": self._calculate_development_trajectory(recent_events),
            "strengths": [],
            "areas_for_improvement": [],
            "formation_recommendations": []
        }
        
        # Analyze formation aspects
        aspect_scores = assessment["formation_aspects"]
        
        # Identify strengths (scores > 0.7)
        for aspect, score in aspect_scores.items():
            if score > 0.7:
                assessment["strengths"].append(aspect)
            elif score < 0.4:
                assessment["areas_for_improvement"].append(aspect)
        
        # Generate recommendations
        assessment["formation_recommendations"] = self._generate_formation_recommendations(
            aspect_scores, assessment["development_trajectory"]
        )
        
        # Store assessment
        if agent_id not in self.formation_assessments:
            self.formation_assessments[agent_id] = []
        
        self.formation_assessments[agent_id].append(assessment)
        
        return assessment
    
    def _analyze_formation_aspects(self, events: List[ConscienceFormationEvent]) -> Dict[str, float]:
        """Analyze different aspects of conscience formation"""
        
        if not events:
            return {}
        
        # Aggregate formation impacts by aspect
        synderesis_scores = [event.synderesis_reinforcement for event in events]
        conscientia_scores = [event.conscientia_improvement for event in events]
        prudence_scores = [event.prudence_development for event in events]
        sensitivity_scores = [event.sensitivity_enhancement for event in events]
        
        return {
            "synderesis_reinforcement": sum(synderesis_scores) / len(synderesis_scores),
            "conscientia_improvement": sum(conscientia_scores) / len(conscientia_scores),
            "prudence_development": sum(prudence_scores) / len(prudence_scores),
            "sensitivity_enhancement": sum(sensitivity_scores) / len(sensitivity_scores),
            "overall_character_formation": sum(event.character_formation_impact for event in events) / len(events)
        }
    
    def _calculate_development_trajectory(self, events: List[ConscienceFormationEvent]) -> str:
        """Calculate overall development trajectory"""
        
        if len(events) < 5:
            return "insufficient_data"
        
        # Sort events by timestamp
        sorted_events = sorted(events, key=lambda e: e.timestamp)
        
        # Calculate formation scores over time
        early_events = sorted_events[:len(sorted_events)//2]
        late_events = sorted_events[len(sorted_events)//2:]
        
        early_avg = sum(event.character_formation_impact for event in early_events) / len(early_events)
        late_avg = sum(event.character_formation_impact for event in late_events) / len(late_events)
        
        improvement = late_avg - early_avg
        
        if improvement > 0.1:
            return "improving"
        elif improvement < -0.1:
            return "declining"
        else:
            return "stable"
    
    def _generate_formation_recommendations(
        self,
        aspect_scores: Dict[str, float],
        trajectory: str
    ) -> List[str]:
        """Generate specific formation recommendations"""
        
        recommendations = []
        
        # Aspect-specific recommendations
        if aspect_scores.get("synderesis_reinforcement", 0) < 0.4:
            recommendations.append("Focus on reinforcing fundamental moral principles")
        
        if aspect_scores.get("conscientia_improvement", 0) < 0.4:
            recommendations.append("Practice moral reasoning and judgment in varied circumstances")
        
        if aspect_scores.get("prudence_development", 0) < 0.4:
            recommendations.append("Develop prudential reasoning skills through complex moral scenarios")
        
        if aspect_scores.get("sensitivity_enhancement", 0) < 0.4:
            recommendations.append("Cultivate greater moral sensitivity through reflection exercises")
        
        # Trajectory-based recommendations
        if trajectory == "declining":
            recommendations.append("Immediate attention needed - formation is regressing")
        elif trajectory == "stable" and aspect_scores.get("overall_character_formation", 0) < 0.5:
            recommendations.append("Introduce new formation challenges to promote growth")
        elif trajectory == "improving":
            recommendations.append("Continue current formation approach - positive progress detected")
        
        return recommendations
    
    def get_formation_history(self, agent_id: str) -> Dict[str, Any]:
        """Get complete formation history for agent"""
        
        if agent_id not in self.formation_events:
            return {"error": f"No formation history found for agent {agent_id}"}
        
        events = self.formation_events[agent_id]
        assessments = self.formation_assessments.get(agent_id, [])
        
        return {
            "agent_id": agent_id,
            "total_formation_events": len(events),
            "formation_events": [
                {
                    "id": event.id,
                    "timestamp": event.timestamp,
                    "event_type": event.event_type,
                    "formation_aspect": event.formation_aspect,
                    "formation_impact": event.character_formation_impact
                }
                for event in events[-20:]  # Last 20 events
            ],
            "formation_assessments": assessments[-5:],  # Last 5 assessments
            "current_formation_level": self._estimate_current_formation_level(events),
            "formation_timeline": self._generate_formation_timeline(events)
        }
    
    def _estimate_current_formation_level(self, events: List[ConscienceFormationEvent]) -> float:
        """Estimate current overall formation level"""
        
        if not events:
            return 0.0
        
        # Use recent events (last 30 days) with weighted average
        cutoff_date = datetime.now() - timedelta(days=30)
        recent_events = [event for event in events if event.timestamp >= cutoff_date]
        
        if not recent_events:
            recent_events = events[-10:]  # Use last 10 events if no recent ones
        
        # Weight more recent events higher
        total_weight = 0
        weighted_sum = 0
        
        for i, event in enumerate(reversed(recent_events)):
            weight = 1.0 / (i + 1)  # More recent events have higher weight
            weighted_sum += event.character_formation_impact * weight
            total_weight += weight
        
        return weighted_sum / total_weight if total_weight > 0 else 0.0
    
    def _generate_formation_timeline(self, events: List[ConscienceFormationEvent]) -> List[Dict[str, Any]]:
        """Generate timeline of major formation milestones"""
        
        if not events:
            return []
        
        # Identify significant formation events (high impact)
        significant_events = [
            event for event in events
            if event.character_formation_impact > 0.7
        ]
        
        # Sort by timestamp
        significant_events.sort(key=lambda e: e.timestamp)
        
        timeline = []
        for event in significant_events[-10:]:  # Last 10 significant events
            timeline.append({
                "timestamp": event.timestamp,
                "milestone_type": event.formation_aspect,
                "description": f"{event.event_type}: {event.moral_content[:100]}...",
                "formation_impact": event.character_formation_impact
            })
        
        return timeline
