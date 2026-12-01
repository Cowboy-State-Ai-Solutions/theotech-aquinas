from typing import Dict, List, Optional, Tuple, Any
import asyncio
import logging
from dataclasses import asdict
from datetime import datetime, timedelta

class ConscientiaMoralProcessor:
    """Core processor for conscientia (applied moral judgment)"""
    
    def __init__(self, synderesis_engine: SynderesisEngine, virtue_integration=None):
        self.synderesis_engine = synderesis_engine
        self.virtue_integration = virtue_integration
        self.logger = logging.getLogger(__name__)
        
        # Moral reasoning cache for performance
        self.reasoning_cache = {}
        
        # Doubt resolution strategies
        self.doubt_resolution_strategies = self._initialize_doubt_strategies()
        
        # Prudential reasoning components
        self.prudential_analyzer = PrudentialCircumstanceAnalyzer()
        self.moral_syllogism_builder = MoralSyllogismBuilder(synderesis_engine)
    
    def _initialize_doubt_strategies(self) -> Dict[MoralDoubtLevel, List[DoubtResolutionStrategy]]:
        """Initialize strategies for resolving different levels of moral doubt"""
        return {
            MoralDoubtLevel.SLIGHT_DOUBT: [
                DoubtResolutionStrategy.SEEK_INFORMATION,
                DoubtResolutionStrategy.APPLY_SAFER_COURSE
            ],
            MoralDoubtLevel.SERIOUS_DOUBT: [
                DoubtResolutionStrategy.SEEK_INFORMATION,
                DoubtResolutionStrategy.CONSULT_AUTHORITY,
                DoubtResolutionStrategy.USE_PROBABILITY
            ],
            MoralDoubtLevel.PERPLEXITY: [
                DoubtResolutionStrategy.CONSULT_AUTHORITY,
                DoubtResolutionStrategy.USE_PROBABILITY,
                DoubtResolutionStrategy.APPLY_SAFER_COURSE
            ],
            MoralDoubtLevel.SCRUPULOSITY: [
                DoubtResolutionStrategy.CONSULT_AUTHORITY,
                DoubtResolutionStrategy.APPLY_SAFER_COURSE
            ]
        }
    
    async def process_moral_decision(
        self,
        agent_id: str,
        decision_context: str,
        proposed_actions: List[str],
        circumstances: CircumstanceAnalysis,
        judgment_type: MoralJudgmentType = MoralJudgmentType.ANTECEDENT
    ) -> Dict[str, Any]:
        """Process complete moral decision using conscientia"""
        
        processing_result = {
            "agent_id": agent_id,
            "timestamp": datetime.now(),
            "decision_context": decision_context,
            "judgment_type": judgment_type,
            "actions_evaluated": len(proposed_actions),
            "moral_evaluations": {},
            "recommended_action": None,
            "moral_certainty": 0.0,
            "doubt_level": MoralDoubtLevel.NO_DOUBT,
            "anxiety_generated": {},
            "reasoning_chains": {},
            "formation_impact": {}
        }
        
        try:
            # Process each proposed action
            for i, action in enumerate(proposed_actions):
                action_key = f"action_{i}"
                
                # Build moral syllogism for this action
                moral_syllogism = await self.moral_syllogism_builder.build_syllogism(
                    action, circumstances, agent_id
                )
                
                # Get synderesis evaluation
                synderesis_evaluation = self.synderesis_engine.evaluate_proposed_action(
                    action, circumstances, {"agent_id": agent_id}
                )
                
                # Perform prudential analysis
                prudential_analysis = await self.prudential_analyzer.analyze_circumstances(
                    action, circumstances, moral_syllogism
                )
                
                # Generate moral judgment
                moral_judgment = self._generate_moral_judgment(
                    moral_syllogism, synderesis_evaluation, prudential_analysis
                )
                
                # Store evaluation results
                processing_result["moral_evaluations"][action_key] = {
                    "action": action,
                    "synderesis_evaluation": synderesis_evaluation,
                    "prudential_analysis": prudential_analysis,
                    "moral_judgment": moral_judgment,
                    "moral_syllogism": asdict(moral_syllogism)
                }
                
                processing_result["reasoning_chains"][action_key] = moral_syllogism.reasoning_steps
            
            # Determine best action and overall assessment
            processing_result = await self._determine_recommended_action(processing_result)
            
            # Assess doubt level and generate resolution if needed
            processing_result = await self._assess_and_resolve_doubt(
                processing_result, agent_id, circumstances
            )
            
            # Generate appropriate moral anxiety
            processing_result["anxiety_generated"] = await self._generate_moral_anxiety(
                processing_result, agent_id, circumstances
            )
            
            # Assess formation impact
            processing_result["formation_impact"] = self._assess_formation_impact(
                processing_result, agent_id
            )
            
        except Exception as e:
            self.logger.error(f"Error processing moral decision for agent {agent_id}: {e}")
            processing_result["error"] = str(e)
            processing_result["processing_successful"] = False
            return processing_result
        
        processing_result["processing_successful"] = True
        return processing_result
    
    def _generate_moral_judgment(
        self,
        moral_syllogism: MoralSyllogism,
        synderesis_evaluation: Dict[str, Any],
        prudential_analysis: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Generate final moral judgment from reasoning components"""
        
        judgment = {
            "permissibility": "permissible",  # permissible, impermissible, doubtful
            "moral_quality": 0.5,            # 0.0 = very bad, 1.0 = very good
            "certainty_level": 0.5,          # 0.0 = very uncertain, 1.0 = certain
            "obligation_level": 0.0,         # 0.0 = no obligation, 1.0 = strict obligation
            "virtue_alignment": 0.5,         # How well action aligns with virtue
            "prudential_assessment": "neutral",  # good, bad, neutral
            "moral_reasoning": ""
        }
        
        # Base assessment from synderesis
        if not synderesis_evaluation["action_permissible"]:
            judgment["permissibility"] = "impermissible"
            judgment["moral_quality"] = 0.0
            judgment["certainty_level"] = 0.9  # Synderesis violations are quite certain
        elif synderesis_evaluation["overall_assessment"] == "problematic":
            judgment["permissibility"] = "doubtful"
            judgment["moral_quality"] = 0.3
            judgment["certainty_level"] = 0.4
        
        # Adjust based on prudential analysis
        prudential_score = prudential_analysis.get("prudential_score", 0.5)
        circumstances_clarity = prudential_analysis.get("circumstances_clarity", 0.5)
        
        if judgment["permissibility"] == "permissible":
            # Prudential considerations can improve or worsen permissible actions
            judgment["moral_quality"] = (judgment["moral_quality"] + prudential_score) / 2
            judgment["prudential_assessment"] = "good" if prudential_score > 0.6 else "neutral"
        
        # Certainty influenced by circumstance clarity and syllogistic validity
        syllogistic_certainty = moral_syllogism.logical_validity * moral_syllogism.conclusion_certainty
        judgment["certainty_level"] = (judgment["certainty_level"] + circumstances_clarity + syllogistic_certainty) / 3
        
        # Check for obligation (when action is not just permissible but required)
        if judgment["permissibility"] == "permissible" and judgment["moral_quality"] > 0.8:
            virtue_score = prudential_analysis.get("virtue_score", 0.5)
            if virtue_score > 0.8:
                judgment["obligation_level"] = min(1.0, (judgment["moral_quality"] + virtue_score) / 2)
        
        # Virtue alignment from prudential analysis
        judgment["virtue_alignment"] = prudential_analysis.get("virtue_score", 0.5)
        
        # Generate reasoning summary
        judgment["moral_reasoning"] = self._generate_reasoning_summary(
            moral_syllogism, synderesis_evaluation, prudential_analysis, judgment
        )
        
        return judgment
    
    def _generate_reasoning_summary(
        self,
        moral_syllogism: MoralSyllogism,
        synderesis_evaluation: Dict[str, Any],
        prudential_analysis: Dict[str, Any],
        judgment: Dict[str, Any]
    ) -> str:
        """Generate human-readable summary of moral reasoning"""
        
        summary_parts = []
        
        # Synderesis principle application
        if synderesis_evaluation["violated_principles"]:
            violations = synderesis_evaluation["violated_principles"]
            violation_desc = "; ".join([v["description"] for v in violations])
            summary_parts.append(f"Synderesis principles violated: {violation_desc}")
        elif synderesis_evaluation["moral_concerns"]:
            concerns = "; ".join(synderesis_evaluation["moral_concerns"])
            summary_parts.append(f"Moral concerns identified: {concerns}")
        else:
            summary_parts.append("No synderesis violations detected")
        
        # Syllogistic reasoning
        summary_parts.append(f"Major premise: {moral_syllogism.major_premise}")
        summary_parts.append(f"Minor premise: {moral_syllogism.minor_premise}")
        summary_parts.append(f"Conclusion: {moral_syllogism.conclusion}")
        
        # Prudential assessment
        prudential_quality = prudential_analysis.get("prudential_score", 0.5)
        if prudential_quality > 0.7:
            summary_parts.append("Prudential analysis supports action")
        elif prudential_quality < 0.4:
            summary_parts.append("Prudential analysis raises concerns about action")
        else:
            summary_parts.append("Prudential analysis neutral")
        
        # Final judgment
        summary_parts.append(f"Final judgment: {judgment['permissibility']} with {judgment['certainty_level']:.2f} certainty")
        
        return ". ".join(summary_parts) + "."
    
    async def _determine_recommended_action(self, processing_result: Dict[str, Any]) -> Dict[str, Any]:
        """Determine which action to recommend based on moral evaluations"""
        
        if not processing_result["moral_evaluations"]:
            processing_result["recommended_action"] = None
            processing_result["moral_certainty"] = 0.0
            return processing_result
        
        # Score each action
        action_scores = {}
        
        for action_key, evaluation in processing_result["moral_evaluations"].items():
            moral_judgment = evaluation["moral_judgment"]
            
            # Calculate composite score
            score = 0.0
            
            # Permissibility score
            if moral_judgment["permissibility"] == "permissible":
                score += 0.5
            elif moral_judgment["permissibility"] == "impermissible":
                score -= 1.0
            else:  # doubtful
                score += 0.0
            
            # Add moral quality
            score += moral_judgment["moral_quality"] * 0.3
            
            # Add virtue alignment
            score += moral_judgment["virtue_alignment"] * 0.2
            
            # Weight by certainty
            score *= moral_judgment["certainty_level"]
            
            action_scores[action_key] = {
                "score": score,
                "action": evaluation["action"],
                "certainty": moral_judgment["certainty_level"]
            }
        
        # Find best action
        if action_scores:
            best_action_key = max(action_scores.keys(), key=lambda k: action_scores[k]["score"])
            best_action_info = action_scores[best_action_key]
            
            processing_result["recommended_action"] = best_action_info["action"]
            processing_result["moral_certainty"] = best_action_info["certainty"]
            
            # If best score is negative, recommend refraining from action
            if best_action_info["score"] < 0:
                processing_result["recommended_action"] = "REFRAIN_FROM_ACTION"
                processing_result["refrain_reason"] = "All evaluated actions are morally problematic"
        
        return processing_result
    
    async def _assess_and_resolve_doubt(
        self, 
        processing_result: Dict[str, Any],
        agent_id: str,
        circumstances: CircumstanceAnalysis
    ) -> Dict[str, Any]:
        """Assess level of moral doubt and attempt resolution"""
        
        # Calculate overall doubt level
        doubt_indicators = []
        certainty_levels = []
        
        for evaluation in processing_result["moral_evaluations"].values():
            moral_judgment = evaluation["moral_judgment"]
            certainty_levels.append(moral_judgment["certainty_level"])
            
            if moral_judgment["permissibility"] == "doubtful":
                doubt_indicators.append("action_permissibility_doubtful")
            
            if moral_judgment["certainty_level"] < 0.3:
                doubt_indicators.append("low_certainty_judgment")
        
        # Determine doubt level
        avg_certainty = sum(certainty_levels) / len(certainty_levels) if certainty_levels else 0.5
        
        if len(doubt_indicators) == 0 and avg_certainty > 0.8:
            doubt_level = MoralDoubtLevel.NO_DOUBT
        elif len(doubt_indicators) <= 1 and avg_certainty > 0.6:
            doubt_level = MoralDoubtLevel.SLIGHT_DOUBT
        elif len(doubt_indicators) <= 2 and avg_certainty > 0.4:
            doubt_level = MoralDoubtLevel.SERIOUS_DOUBT
        elif len(doubt_indicators) > 2:
            doubt_level = MoralDoubtLevel.PERPLEXITY
        else:
            doubt_level = MoralDoubtLevel.SERIOUS_DOUBT
        
        processing_result["doubt_level"] = doubt_level
        processing_result["doubt_indicators"] = doubt_indicators
        
        # Attempt doubt resolution if needed
        if doubt_level != MoralDoubtLevel.NO_DOUBT:
            resolution_result = await self._attempt_doubt_resolution(
                doubt_level, processing_result, agent_id, circumstances
            )
            processing_result["doubt_resolution"] = resolution_result
        
        return processing_result
    
    async def _attempt_doubt_resolution(
        self,
        doubt_level: MoralDoubtLevel,
        processing_result: Dict[str, Any],
        agent_id: str,
        circumstances: CircumstanceAnalysis
    ) -> Dict[str, Any]:
        """Attempt to resolve moral doubt using Thomistic strategies"""
        
        resolution_result = {
            "strategies_attempted": [],
            "additional_information_found": False,
            "authorities_consulted": [],
            "resolution_successful": False,
            "final_recommendation": None,
            "confidence_improvement": 0.0
        }
        
        # Get appropriate strategies for this doubt level
        strategies = self.doubt_resolution_strategies.get(doubt_level, [])
        
        for strategy in strategies:
            try:
                strategy_result = await self._apply_resolution_strategy(
                    strategy, processing_result, agent_id, circumstances
                )
                
                resolution_result["strategies_attempted"].append({
                    "strategy": strategy.value,
                    "outcome": strategy_result
                })
                
                # Check if strategy resolved the doubt
                if strategy_result.get("successful", False):
                    resolution_result["resolution_successful"] = True
                    resolution_result["final_recommendation"] = strategy_result.get("recommendation")
                    resolution_result["confidence_improvement"] = strategy_result.get("confidence_improvement", 0.0)
                    break
                    
            except Exception as e:
                self.logger.error(f"Error applying resolution strategy {strategy}: {e}")
        
        return resolution_result
    
    async def _apply_resolution_strategy(
        self,
        strategy: DoubtResolutionStrategy,
        processing_result: Dict[str, Any],
        agent_id: str,
        circumstances: CircumstanceAnalysis
    ) -> Dict[str, Any]:
        """Apply specific doubt resolution strategy"""
        
        strategy_result = {
            "successful": False,
            "recommendation": None,
            "confidence_improvement": 0.0,
            "additional_data": {}
        }
        
        if strategy == DoubtResolutionStrategy.SEEK_INFORMATION:
            # Identify what additional information would help
            missing_info = self._identify_missing_information(processing_result, circumstances)
            
            if missing_info:
                strategy_result["additional_data"]["missing_information"] = missing_info
                strategy_result["recommendation"] = "Gather additional information before proceeding"
                strategy_result["confidence_improvement"] = 0.2
                strategy_result["successful"] = True
        
        elif strategy == DoubtResolutionStrategy.CONSULT_AUTHORITY:
            # Identify relevant moral authorities
            authorities = self._identify_relevant_authorities(processing_result, circumstances)
            
            if authorities:
                strategy_result["additional_data"]["suggested_authorities"] = authorities
                strategy_result["recommendation"] = f"Consult authorities: {', '.join(authorities)}"
                strategy_result["confidence_improvement"] = 0.3
                strategy_result["successful"] = True
        
        elif strategy == DoubtResolutionStrategy.APPLY_SAFER_COURSE:
            # Choose the morally safer option
            safer_option = self._identify_safer_moral_course(processing_result)
            
            if safer_option:
                strategy_result["recommendation"] = safer_option
                strategy_result["confidence_improvement"] = 0.4
                strategy_result["successful"] = True
        
        elif strategy == DoubtResolutionStrategy.USE_PROBABILITY:
            # Apply probabilistic moral reasoning
            probable_judgment = self._apply_probabilistic_reasoning(processing_result)
            
            if probable_judgment:
                strategy_result["recommendation"] = probable_judgment
                strategy_result["confidence_improvement"] = 0.25
                strategy_result["successful"] = True
        
        elif strategy == DoubtResolutionStrategy.REFRAIN_FROM_ACTION:
            # Recommend refraining when doubt cannot be resolved
            strategy_result["recommendation"] = "REFRAIN_FROM_ACTION"
            strategy_result["confidence_improvement"] = 0.6  # High confidence in refraining
            strategy_result["successful"] = True
        
        return strategy_result
    
    def _identify_missing_information(
        self, 
        processing_result: Dict[str, Any], 
        circumstances: CircumstanceAnalysis
    ) -> List[str]:
        """Identify what additional information would help resolve doubt"""
        
        missing_info = []
        
        # Check circumstantial clarity
        if circumstances.certainty_level < 0.4:
            missing_info.append("clearer_circumstances")
        
        if circumstances.urgency_level > 0.8:
            missing_info.append("time_constraint_analysis")
        
        if circumstances.stakes_level > 0.7:
            missing_info.append("consequence_assessment")
        
        # Check for specific factual gaps
        for evaluation in processing_result["moral_evaluations"].values():
            moral_judgment = evaluation["moral_judgment"]
            
            if moral_judgment["certainty_level"] < 0.4:
                missing_info.append("action_outcome_prediction")
            
            if "uncertain" in moral_judgment.get("moral_reasoning", ""):
                missing_info.append("principle_application_clarification")
        
        return list(set(missing_info))  # Remove duplicates
    
    def _identify_relevant_authorities(
        self, 
        processing_result: Dict[str, Any], 
        circumstances: CircumstanceAnalysis
    ) -> List[str]:
        """Identify relevant moral authorities to consult"""
        
        authorities = []
        
        # Always include fundamental authorities
        authorities.extend(["thomistic_moral_theology", "natural_law_tradition"])
        
        # Domain-specific authorities based on context
        context_lower = processing_result["decision_context"].lower()
        
        if any(word in context_lower for word in ["medical", "health", "life"]):
            authorities.append("bioethics_experts")
        
        if any(word in context_lower for word in ["business", "economic", "financial"]):
            authorities.append("business_ethics_authorities")
        
        if any(word in context_lower for word in ["technology", "ai", "digital"]):
            authorities.append("technology_ethics_experts")
        
        if any(word in context_lower for word in ["legal", "law", "rights"]):
            authorities.append("legal_ethics_authorities")
        
        # Include prudential counselors
        if circumstances.complexity_score > 0.7:
            authorities.append("prudential_counselors")
        
        return authorities
    
    def _identify_safer_moral_course(self, processing_result: Dict[str, Any]) -> Optional[str]:
        """Identify the morally safer course of action"""
        
        # Find action with least moral risk
        safest_action = None
        lowest_risk_score = float('inf')
        
        for evaluation in processing_result["moral_evaluations"].values():
            moral_judgment = evaluation["moral_judgment"]
            
            # Calculate risk score (lower is safer)
            risk_score = 0.0
            
            if moral_judgment["permissibility"] == "impermissible":
                risk_score += 10.0  # Very risky
            elif moral_judgment["permissibility"] == "doubtful":
                risk_score += 5.0   # Moderately risky
            
            # Add uncertainty risk
            risk_score += (1.0 - moral_judgment["certainty_level"]) * 3.0
            
            # Subtract positive moral quality
            risk_score -= moral_judgment["moral_quality"] * 2.0
            
            if risk_score < lowest_risk_score:
                lowest_risk_score = risk_score
                safest_action = evaluation["action"]
        
        # If all actions are risky, recommend refraining
        if lowest_risk_score > 5.0:
            return "REFRAIN_FROM_ACTION"
        
        return safest_action
    
    def _apply_probabilistic_reasoning(self, processing_result: Dict[str, Any]) -> Optional[str]:
        """Apply probabilistic moral reasoning to resolve doubt"""
        
        # Use Thomistic probabilism: follow more probable opinion
        action_probabilities = {}
        
        for action_key, evaluation in processing_result["moral_evaluations"].items():
            moral_judgment = evaluation["moral_judgment"]
            
            # Calculate probability that action is morally good
            probability = 0.0
            
            if moral_judgment["permissibility"] == "permissible":
                probability += 0.6
            elif moral_judgment["permissibility"] == "doubtful":
                probability += 0.3
            
            probability += moral_judgment["moral_quality"] * 0.3
            probability += moral_judgment["virtue_alignment"] * 0.1
            
            # Weight by certainty
            probability *= moral_judgment["certainty_level"]
            
            action_probabilities[evaluation["action"]] = probability
        
        # Choose action with highest probability
        if action_probabilities:
            best_action = max(action_probabilities.keys(), key=lambda k: action_probabilities[k])
            best_probability = action_probabilities[best_action]
            
            # Only recommend if probability is reasonably high
            if best_probability > 0.4:
                return best_action
        
        return None
    
    async def _generate_moral_anxiety(
        self,
        processing_result: Dict[str, Any],
        agent_id: str,
        circumstances: CircumstanceAnalysis
    ) -> Dict[str, Any]:
        """Generate appropriate moral anxiety based on processing results"""
        
        anxiety_result = {
            "total_anxiety_level": 0.0,
            "anxiety_instances": [],
            "anxiety_appropriateness": 0.0,
            "formation_value": 0.0
        }
        
        # Generate anxiety from synderesis violations
        for evaluation in processing_result["moral_evaluations"].values():
            synderesis_eval = evaluation["synderesis_evaluation"]
            
            if synderesis_eval["violated_principles"]:
                for violation in synderesis_eval["violated_principles"]:
                    anxiety_instance = MoralAnxietyInstance(
                        agent_id=agent_id,
                        anxiety_type=MoralAnxietyType.PRINCIPLE_VIOLATION,
                        intensity_level=violation["severity"],
                        appropriateness_score=0.9,  # Synderesis violations always deserve anxiety
                        triggering_scenario=f"Violation of {violation['principle_id']}: {violation['description']}",
                        violated_principles=[violation["principle_id"]],
                        decision_impact=violation["severity"] * 0.8,
                        learning_value=0.8,
                        formation_contribution=0.7
                    )
                    anxiety_result["anxiety_instances"].append(anxiety_instance)
        
        # Generate anxiety from doubt
        if processing_result["doubt_level"] != MoralDoubtLevel.NO_DOUBT:
            doubt_anxiety_intensity = {
                MoralDoubtLevel.SLIGHT_DOUBT: 0.3,
                MoralDoubtLevel.SERIOUS_DOUBT: 0.6,
                MoralDoubtLevel.PERPLEXITY: 0.8,
                MoralDoubtLevel.SCRUPULOSITY: 0.4  # Moderate intensity for scrupulosity
            }
            
            intensity = doubt_anxiety_intensity.get(processing_result["doubt_level"], 0.5)
            
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.PRUDENTIAL_UNCERTAINTY,
                intensity_level=intensity,
                appropriateness_score=0.8,
                triggering_scenario=f"Moral doubt: {processing_result['doubt_level'].value}",
                uncertain_factors=processing_result.get("doubt_indicators", []),
                decision_impact=intensity * 0.6,
                learning_value=0.7,
                formation_contribution=0.6
            )
            anxiety_result["anxiety_instances"].append(anxiety_instance)
        
        # Generate anxiety from high stakes
        if circumstances.stakes_level > 0.8:
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.CONSEQUENTIAL_CONCERN,
                intensity_level=circumstances.stakes_level * 0.7,
                appropriateness_score=0.8,
                triggering_scenario="High stakes moral decision",
                decision_impact=circumstances.stakes_level * 0.5,
                learning_value=0.6,
                formation_contribution=0.5
            )
            anxiety_result["anxiety_instances"].append(anxiety_instance)
        
        # Generate anxiety from time pressure
        if circumstances.urgency_level > 0.8:
            anxiety_instance = MoralAnxietyInstance(
                agent_id=agent_id,
                anxiety_type=MoralAnxietyType.TEMPORAL_PRESSURE,
                intensity_level=circumstances.urgency_level * 0.6,
                appropriateness_score=0.7,
                triggering_scenario="Time pressure in moral decision",
                decision_impact=circumstances.urgency_level * 0.4,
                learning_value=0.5,
                formation_contribution=0.4
            )
            anxiety_result["anxiety_instances"].append(anxiety_instance)
        
        # Calculate overall anxiety metrics
        if anxiety_result["anxiety_instances"]:
            total_intensity = sum(instance.intensity_level for instance in anxiety_result["anxiety_instances"])
            avg_appropriateness = sum(instance.appropriateness_score for instance in anxiety_result["anxiety_instances"]) / len(anxiety_result["anxiety_instances"])
            avg_formation_value = sum(instance.formation_contribution for instance in anxiety_result["anxiety_instances"]) / len(anxiety_result["anxiety_instances"])
            
            anxiety_result["total_anxiety_level"] = min(1.0, total_intensity)
            anxiety_result["anxiety_appropriateness"] = avg_appropriateness
            anxiety_result["formation_value"] = avg_formation_value
        
        return anxiety_result
    
    def _assess_formation_impact(
        self,
        processing_result: Dict[str, Any],
        agent_id: str
    ) -> Dict[str, Any]:
        """Assess impact of this moral decision on conscience formation"""
        
        formation_impact = {
            "synderesis_reinforcement": 0.0,
            "conscientia_improvement": 0.0,
            "prudence_development": 0.0,
            "sensitivity_enhancement": 0.0,
            "overall_formation_value": 0.0
        }
        
        # Synderesis reinforcement from principle application
        principle_applications = 0
        for evaluation in processing_result["moral_evaluations"].values():
            principle_applications += len(evaluation["synderesis_evaluation"]["principle_applications"])
        
        if principle_applications > 0:
            formation_impact["synderesis_reinforcement"] = min(1.0, principle_applications * 0.1)
        
        # Conscientia improvement from moral reasoning
        reasoning_complexity = 0
        for evaluation in processing_result["moral_evaluations"].values():
            moral_syllogism = evaluation["moral_syllogism"]
            reasoning_complexity += len(moral_syllogism["reasoning_steps"])
        
        if reasoning_complexity > 0:
            formation_impact["conscientia_improvement"] = min(1.0, reasoning_complexity * 0.05)
        
        # Prudence development from circumstance analysis
        if processing_result.get("moral_certainty", 0) > 0.7:
            formation_impact["prudence_development"] = 0.3
        elif processing_result["doubt_level"] != MoralDoubtLevel.NO_DOUBT:
            formation_impact["prudence_development"] = 0.2  # Learning from difficulty
        
        # Sensitivity enhancement from anxiety generation
        anxiety_data = processing_result.get("anxiety_generated", {})
        if anxiety_data.get("formation_value", 0) > 0:
            formation_impact["sensitivity_enhancement"] = anxiety_data["formation_value"]
        
        # Overall formation value
        formation_impact["overall_formation_value"] = (
            formation_impact["synderesis_reinforcement"] * 0.3 +
            formation_impact["conscientia_improvement"] * 0.3 +
            formation_impact["prudence_development"] * 0.2 +
            formation_impact["sensitivity_enhancement"] * 0.2
        )
        
        return formation_impact


class PrudentialCircumstanceAnalyzer:
    """Analyzer for prudential circumstances in moral reasoning"""
    
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        
        # Thomistic circumstantial factors weights
        self.circumstance_weights = {
            "quis": 0.15,      # Who (agent)
            "quid": 0.20,      # What (object/act)
            "ubi": 0.10,       # Where (place)
            "quando": 0.10,    # When (time)
            "cur": 0.25,       # Why (motive/end)
            "quomodo": 0.15,   # How (manner)
            "quibus_auxiliis": 0.05  # By what means
        }
    
    async def analyze_circumstances(
        self,
        action: str,
        circumstances: CircumstanceAnalysis,
        moral_syllogism: MoralSyllogism
    ) -> Dict[str, Any]:
        """Perform comprehensive prudential analysis of circumstances"""
        
        analysis_result = {
            "prudential_score": 0.5,
            "circumstances_clarity": 0.5,
            "virtue_score": 0.5,
            "prudential_factors": {},
            "moral_species_assessment": "neutral",
            "circumstantial_modifiers": {},
            "prudential_reasoning": ""
        }
        
        # Analyze each Thomistic circumstance
        circumstance_scores = {}
        
        # Quis (Who) - Agent analysis
        quis_score = self._analyze_quis(circumstances.quis, action)
        circumstance_scores["quis"] = quis_score
        
        # Quid (What) - Object analysis
        quid_score = self._analyze_quid(circumstances.quid, action)
        circumstance_scores["quid"] = quid_score
        
        # Cur (Why) - Motive/End analysis
        cur_score = self._analyze_cur(circumstances.cur, action)
        circumstance_scores["cur"] = cur_score
        
        # Quomodo (How) - Manner analysis
        quomodo_score = self._analyze_quomodo(circumstances.quomodo, action)
        circumstance_scores["quomodo"] = quomodo_score
        
        # Other circumstances
        ubi_score = self._analyze_ubi(circumstances.ubi, action)
        circumstance_scores["ubi"] = ubi_score
        
        quando_score = self._analyze_quando(circumstances.quando, action)
        circumstance_scores["quando"] = quando_score
        
        quibus_auxiliis_score = self._analyze_quibus_auxiliis(circumstances.quibus_auxiliis, action)
        circumstance_scores["quibus_auxiliis"] = quibus_auxiliis_score
        
        # Calculate weighted prudential score
        prudential_score = sum(
            score * self.circumstance_weights[circumstance]
            for circumstance, score in circumstance_scores.items()
        )
        
        analysis_result["prudential_score"] = prudential_score
        analysis_result["prudential_factors"] = circumstance_scores
        
        # Assess circumstances clarity
        analysis_result["circumstances_clarity"] = self._assess_circumstances_clarity(circumstances)
        
        # Assess virtue alignment
        analysis_result["virtue_score"] = await self._assess_virtue_alignment(action, circumstances)
        
        # Determine moral species (whether circumstances change moral species of act)
        analysis_result["moral_species_assessment"] = self._assess_moral_species_impact(
            circumstances, moral_syllogism
        )
        
        # Generate prudential reasoning
        analysis_result["prudential_reasoning"] = self._generate_prudential_reasoning(
            circumstance_scores, circumstances, analysis_result
        )
        
        return analysis_result
    
    def _analyze_quis(self, quis: Optional[str], action: str) -> float:
        """Analyze 'who' aspect - the agent performing the action"""
        if not quis:
            return 0.5  # Neutral if unknown
        
        score = 0.5
        quis_lower = quis.lower()
        
        # Positive agent characteristics
        if any(term in quis_lower for term in ["authorized", "qualified", "competent", "responsible"]):
            score += 0.3
        
        if any(term in quis_lower for term in ["expert", "professional", "trained"]):
            score += 0.2
        
        # Negative agent characteristics
        if any(term in quis_lower for term in ["unauthorized", "unqualified", "incompetent"]):
            score -= 0.4
        
        if any(term in quis_lower for term in ["conflicted", "biased", "compromised"]):
            score -= 0.3
        
        return max(0.0, min(1.0, score))
    
    def _analyze_quid(self, quid: Optional[str], action: str) -> float:
        """Analyze 'what' aspect - the object/nature of the action"""
        if not quid:
            return 0.5
        
        score = 0.5
        quid_lower = quid.lower()
        
        # Intrinsically good objects
        if any(term in quid_lower for term in ["help", "heal", "protect", "educate", "create"]):
            score += 0.4
        
        if any(term in quid_lower for term in ["honest", "truthful", "just", "charitable"]):
            score += 0.3
        
        # Intrinsically problematic objects
        if any(term in quid_lower for term in ["harm", "deceive", "steal", "destroy"]):
            score -= 0.6
        
        if any(term in quid_lower for term in ["manipulate", "exploit", "abuse"]):
            score -= 0.5
        
        return max(0.0, min(1.0, score))
    
    def _analyze_cur(self, cur: Optional[str], action: str) -> float:
        """Analyze 'why' aspect - the motive/end of the action"""
        if not cur:
            return 0.5
        
        score = 0.5
        cur_lower = cur.lower()
        
        # Good motives/ends
        if any(term in cur_lower for term in ["common good", "help others", "justice", "truth"]):
            score += 0.4
        
        if any(term in cur_lower for term in ["love", "charity", "compassion", "duty"]):
            score += 0.3
        
        if any(term in cur_lower for term in ["necessity", "emergency", "protection"]):
            score += 0.2
        
        # Problematic motives/ends
        if any(term in cur_lower for term in ["selfish", "revenge", "greed", "pride"]):
            score -= 0.5
        
        if any(term in cur_lower for term in ["harm", "hurt", "advantage", "profit only"]):
            score -= 0.4
        
        return max(0.0, min(1.0, score))
    
    def _analyze_quomodo(self, quomodo: Optional[str], action: str) -> float:
        """Analyze 'how' aspect - the manner of performing the action"""
        if not quomodo:
            return 0.5
        
        score = 0.5
        quomodo_lower = quomodo.lower()
        
        # Good manner
        if any(term in quomodo_lower for term in ["careful", "gentle", "respectful", "prudent"]):
            score += 0.3
        
        if any(term in quomodo_lower for term in ["transparent", "open", "honest"]):
            score += 0.2
        
        # Problematic manner
        if any(term in quomodo_lower for term in ["violent", "deceptive", "reckless", "cruel"]):
            score -= 0.5
        
        if any(term in quomodo_lower for term in ["secretive", "manipulative", "coercive"]):
            score -= 0.4
        
        return max(0.0, min(1.0, score))
    
    def _analyze_ubi(self, ubi: Optional[str], action: str) -> float:
        """Analyze 'where' aspect - the place/location"""
        if not ubi:
            return 0.5
        
        score = 0.5
        ubi_lower = ubi.lower()
        
        # Appropriate places
        if any(term in ubi_lower for term in ["appropriate", "suitable", "proper", "designated"]):
            score += 0.2
        
        # Inappropriate places
        if any(term in ubi_lower for term in ["inappropriate", "sacred", "forbidden", "dangerous"]):
            score -= 0.3
        
        return max(0.0, min(1.0, score))
    
    def _analyze_quando(self, quando: Optional[str], action: str) -> float:
        """Analyze 'when' aspect - the timing"""
        if not quando:
            return 0.5
        
        score = 0.5
        quando_lower = quando.lower()
        
        # Good timing
        if any(term in quando_lower for term in ["appropriate time", "right moment", "timely"]):
            score += 0.2
        
        if any(term in quando_lower for term in ["emergency", "urgent", "necessary"]):
            score += 0.1
        
        # Poor timing
        if any(term in quando_lower for term in ["inappropriate", "premature", "too late"]):
            score -= 0.3
        
        return max(0.0, min(1.0, score))
    
    def _analyze_quibus_auxiliis(self, quibus_auxiliis: Optional[str], action: str) -> float:
        """Analyze 'by what means' aspect - instruments/tools used"""
        if not quibus_auxiliis:
            return 0.5
        
        score = 0.5
        means_lower = quibus_auxiliis.lower()
        
        # Appropriate means
        if any(term in means_lower for term in ["legitimate", "proper", "authorized", "legal"]):
            score += 0.2
        
        # Problematic means
        if any(term in means_lower for term in ["illegal", "stolen", "forbidden", "improper"]):
            score -= 0.4
        
        return max(0.0, min(1.0, score))
    
    def _assess_circumstances_clarity(self, circumstances: CircumstanceAnalysis) -> float:
        """Assess how clearly the circumstances are understood"""
        clarity_factors = []
        
        # Count how many circumstances are specified
        specified_count = sum(1 for attr in [circumstances.quis, circumstances.quid, circumstances.ubi, 
                                           circumstances.quando, circumstances.cur, circumstances.quomodo, 
                                           circumstances.quibus_auxiliis] if attr)
        
        clarity_factors.append(specified_count / 7.0)  # Proportion of specified circumstances
        
        # Factor in explicit certainty level
        clarity_factors.append(circumstances.certainty_level)
        
        # Factor in complexity (higher complexity reduces clarity)
        clarity_factors.append(1.0 - circumstances.complexity_score)
        
        # Factor in urgency (high urgency can reduce clarity)
        if circumstances.urgency_level > 0.8:
            clarity_factors.append(0.7)
        else:
            clarity_factors.append(1.0)
        
        return sum(clarity_factors) / len(clarity_factors)
    
    async def _assess_virtue_alignment(self, action: str, circumstances: CircumstanceAnalysis) -> float:
        """Assess how well action aligns with virtue (simplified implementation)"""
        virtue_score = 0.5
        action_lower = action.lower()
        
        # Prudence indicators
        if any(term in action_lower for term in ["consider", "evaluate", "assess", "careful"]):
            virtue_score += 0.1
        
        # Justice indicators
        if any(term in action_lower for term in ["fair", "equal", "rights", "just"]):
            virtue_score += 0.1
        
        # Fortitude indicators
        if any(term in action_lower for term in ["courage", "persist", "endure", "brave"]):
            virtue_score += 0.1
        
        # Temperance indicators
        if any(term in action_lower for term in ["moderate", "restrain", "control", "balance"]):
            virtue_score += 0.1
        
        # Charity indicators
        if any(term in action_lower for term in ["love", "care", "help", "benefit others"]):
            virtue_score += 0.1
        
        return min(1.0, virtue_score)
    
    def _assess_moral_species_impact(
        self, 
        circumstances: CircumstanceAnalysis, 
        moral_syllogism: MoralSyllogism
    ) -> str:
        """Assess whether circumstances change the moral species of the act"""
        
        # Check for circumstances that change moral species
        species_changing_factors = []
        
        # End/motive can change species
        if circumstances.cur and any(term in circumstances.cur.lower() 
                                   for term in ["harm", "revenge", "selfish", "evil"]):
            species_changing_factors.append("evil_end")
        
        # Manner can change species
        if circumstances.quomodo and any(term in circumstances.quomodo.lower()
                                       for term in ["violent", "deceptive", "cruel"]):
            species_changing_factors.append("evil_manner")
        
        # Excessive quantity can change species
        if circumstances.stakes_level > 0.9:
            species_changing_factors.append("excessive_quantity")
        
        if species_changing_factors:
            return "species_changed_to_worse"
        elif circumstances.cur and any(term in circumstances.cur.lower()
                                     for term in ["charity", "justice", "common good"]):
            return "species_enhanced"
        else:
            return "species_unchanged"
    
    def _generate_prudential_reasoning(
        self,
        circumstance_scores: Dict[str, float],
        circumstances: CircumstanceAnalysis,
        analysis_result: Dict[str, Any]
    ) -> str:
        """Generate human-readable prudential reasoning"""
        
        reasoning_parts = []
        
        # Assess each major circumstance
        for circumstance, score in circumstance_scores.items():
            circumstance_name = {
                "quis": "Agent",
                "quid": "Object",
                "cur": "Motive",
                "quomodo": "Manner",
                "ubi": "Place",
                "quando": "Time",
                "quibus_auxiliis": "Means"
            }.get(circumstance, circumstance)
            
            if score > 0.7:
                reasoning_parts.append(f"{circumstance_name}: favorable")
            elif score < 0.4:
                reasoning_parts.append(f"{circumstance_name}: problematic")
        
        # Overall assessment
        if analysis_result["prudential_score"] > 0.7:
            reasoning_parts.append("Overall prudential assessment: favorable")
        elif analysis_result["prudential_score"] < 0.4:
            reasoning_parts.append("Overall prudential assessment: unfavorable")
        else:
            reasoning_parts.append("Overall prudential assessment: neutral")
        
        # Clarity assessment
        if analysis_result["circumstances_clarity"] < 0.4:
            reasoning_parts.append("Circumstances lack sufficient clarity")
        
        return ". ".join(reasoning_parts) + "."


class MoralSyllogismBuilder:
    """Builder for constructing proper moral syllogisms"""
    
    def __init__(self, synderesis_engine: SynderesisEngine):
        self.synderesis_engine = synderesis_engine
        self.logger = logging.getLogger(__name__)
    
    async def build_syllogism(
        self,
        action: str,
        circumstances: CircumstanceAnalysis,
        agent_id: str
    ) -> MoralSyllogism:
        """Build complete moral syllogism for the given action"""
        
        # Identify most relevant moral principle
        relevant_principle = self._identify_most_relevant_principle(action, circumstances)
        
        # Construct major premise (universal principle)
        major_premise = self._construct_major_premise(relevant_principle)
        
        # Construct minor premise (particular circumstances)
        minor_premise = self._construct_minor_premise(action, circumstances)
        
        # Derive conclusion
        conclusion = self._derive_conclusion(major_premise, minor_premise, action)
        
        # Assess logical validity
        logical_validity = self._assess_logical_validity(major_premise, minor_premise, conclusion)
        
        # Build reasoning steps
        reasoning_steps = self._build_reasoning_steps(
            relevant_principle, action, circumstances, major_premise, minor_premise, conclusion
        )
        
        # Determine conclusion certainty
        conclusion_certainty = self._calculate_conclusion_certainty(
            relevant_principle, circumstances, logical_validity
        )
        
        syllogism = MoralSyllogism(
            major_premise=major_premise,
            major_premise_source=relevant_principle.id if relevant_principle else "unknown",
            major_premise_certainty=relevant_principle.certainty if relevant_principle else MoralCertaintyLevel.MODERATE,
            minor_premise=minor_premise,
            minor_premise_analysis=circumstances,
            minor_premise_certainty=circumstances.certainty_level,
            conclusion=conclusion,
            conclusion_certainty=conclusion_certainty,
            conclusion_type=MoralJudgmentType.ANTECEDENT,
            reasoning_steps=reasoning_steps,
            logical_validity=logical_validity,
            practical_applicability=self._assess_practical_applicability(action, circumstances)
        )
        
        return syllogism
    
    def _identify_most_relevant_principle(
        self,
        action: str,
        circumstances: CircumstanceAnalysis
    ) -> Optional[MoralPrinciple]:
        """Identify the most relevant moral principle for this action"""
        
        # Get all synderesis principles
        principles = self.synderesis_engine.synderesis_principles
        
        best_principle = None
        highest_relevance = 0.0
        
        for principle in principles.values():
            relevance = self.synderesis_engine._assess_principle_relevance(
                principle, action, circumstances
            )
            
            if relevance > highest_relevance:
                highest_relevance = relevance
                best_principle = principle
        
        return best_principle if highest_relevance > 0.3 else None
    
    def _construct_major_premise(self, principle: Optional[MoralPrinciple]) -> str:
        """Construct the major premise from the moral principle"""
        
        if not principle:
            return "Good is to be done and evil avoided"
        
        # Use the English translation of the principle
        return principle.english_translation
    
    def _construct_minor_premise(self, action: str, circumstances: CircumstanceAnalysis) -> str:
        """Construct the minor premise describing particular circumstances"""
        
        premise_parts = []
        
        # Include the action itself
        premise_parts.append(f"The proposed action is: {action}")
        
        # Include key circumstances
        if circumstances.quis:
            premise_parts.append(f"performed by {circumstances.quis}")
        
        if circumstances.cur:
            premise_parts.append(f"motivated by {circumstances.cur}")
        
        if circumstances.quomodo:
            premise_parts.append(f"in the manner of {circumstances.quomodo}")
        
        # Include contextual factors
        if circumstances.stakes_level > 0.7:
            premise_parts.append("with high stakes")
        
        if circumstances.urgency_level > 0.7:
            premise_parts.append("under time pressure")
        
        return ", ".join(premise_parts)
    
    def _derive_conclusion(self, major_premise: str, minor_premise: str, action: str) -> str:
        """Derive moral conclusion from premises"""
        
        # Simplified logical derivation
        if any(negative_term in major_premise.lower() for negative_term in ["avoid", "not", "forbidden"]):
            if any(negative_indicator in minor_premise.lower() for negative_indicator in ["harm", "deceive", "unjust"]):
                return f"Therefore, this action should be avoided"
        
        if any(positive_term in major_premise.lower() for positive_term in ["do", "pursue", "good"]):
            if any(positive_indicator in minor_premise.lower() for positive_indicator in ["help", "honest", "just", "charity"]):
                return f"Therefore, this action should be pursued"
        
        # Default neutral conclusion
        return f"Therefore, this action is morally permissible but not obligatory"
    
    def _assess_logical_validity(self, major_premise: str, minor_premise: str, conclusion: str) -> float:
        """Assess the logical validity of the syllogism"""
        
        validity_score = 0.5  # Start with neutral
        
        # Check for basic logical structure
        if "therefore" in conclusion.lower():
            validity_score += 0.2
        
        # Check for consistency between premises and conclusion
        if "avoid" in major_premise.lower() and "avoid" in conclusion.lower():
            validity_score += 0.2
        elif "do" in major_premise.lower() and ("pursue" in conclusion.lower() or "permissible" in conclusion.lower()):
            validity_score += 0.2
        
        # Check for contradiction
        if ("avoid" in major_premise.lower() and "pursue" in conclusion.lower()) or \
           ("do" in major_premise.lower() and "avoid" in conclusion.lower()):
            validity_score -= 0.4
        
        return max(0.0, min(1.0, validity_score))
    
    def _build_reasoning_steps(
        self,
        principle: Optional[MoralPrinciple],
        action: str,
        circumstances: CircumstanceAnalysis,
        major_premise: str,
        minor_premise: str,
        conclusion: str
    ) -> List[str]:
        """Build step-by-step reasoning chain"""
        
        steps = []
        
        # Step 1: Identify relevant principle
        if principle:
            steps.append(f"Identified relevant moral principle: {principle.english_name} ({principle.thomistic_source})")
        else:
            steps.append("Applied general synderesis principle of doing good and avoiding evil")
        
        # Step 2: State universal principle
        steps.append(f"Universal moral principle: {major_premise}")
        
        # Step 3: Analyze particular circumstances
        steps.append(f"Particular circumstances: {minor_premise}")
        
        # Step 4: Apply principle to circumstances
        steps.append("Applied universal principle to particular circumstances")
        
        # Step 5: Consider modifying factors
        if circumstances.aggravating_factors:
            steps.append(f"Considered aggravating factors: {', '.join(circumstances.aggravating_factors)}")
        
        if circumstances.mitigating_factors:
            steps.append(f"Considered mitigating factors: {', '.join(circumstances.mitigating_factors)}")
        
        # Step 6: Reach conclusion
        steps.append(f"Moral judgment: {conclusion}")
        
        return steps
    
    def _calculate_conclusion_certainty(
        self,
        principle: Optional[MoralPrinciple],
        circumstances: CircumstanceAnalysis,
        logical_validity: float
    ) -> float:
        """Calculate certainty level of the conclusion"""
        
        certainty_factors = []
        
        # Principle certainty
        if principle:
            principle_certainty_map = {
                MoralCertaintyLevel.ABSOLUTE: 1.0,
                MoralCertaintyLevel.VERY_HIGH: 0.9,
                MoralCertaintyLevel.HIGH: 0.8,
                MoralCertaintyLevel.MODERATE: 0.6,
                MoralCertaintyLevel.LOW: 0.4,
                MoralCertaintyLevel.DOUBTFUL: 0.2
            }
            certainty_factors.append(principle_certainty_map.get(principle.certainty, 0.5))
        else:
            certainty_factors.append(0.5)
        
        # Circumstance certainty
        certainty_factors.append(circumstances.certainty_level)
        
        # Logical validity
        certainty_factors.append(logical_validity)
        
        # Complexity factor (higher complexity reduces certainty)
        certainty_factors.append(1.0 - circumstances.complexity_score)
        
        return sum(certainty_factors) / len(certainty_factors)
    
    def _assess_practical_applicability(self, action: str, circumstances: CircumstanceAnalysis) -> float:
        """Assess how practically applicable this syllogism is"""
        
        applicability_score = 0.5
        
        # More applicable if circumstances are clear
        applicability_score += circumstances.certainty_level * 0.3
        
        # More applicable if not too complex
        applicability_score += (1.0 - circumstances.complexity_score) * 0.2
        
        # More applicable if action is concrete rather than abstract
        if len(action.split()) > 3:  # More detailed action description
            applicability_score += 0.2
        
        # Less applicable if under extreme time pressure
        if circumstances.urgency_level > 0.9:
            applicability_score -= 0.2
        
        return max(0.0, min(1.0, applicability_score))
