from abc import ABC, abstractmethod
from typing import Protocol, runtime_checkable

@runtime_checkable
class VirtueMeasurementProtocol(Protocol):
    """Protocol for virtue measurement algorithms"""
    
    def measure_virtue_strength(self, virtue_type: VirtueType, evidence: List[Dict]) -> float:
        """Measure current strength of virtue (0.0 to 1.0)"""
        ...
    
    def calculate_development_rate(self, virtue_history: List[VirtueInstance]) -> float:
        """Calculate rate of virtue development"""
        ...
    
    def assess_virtue_quality(self, virtue_demonstration: Dict) -> float:
        """Assess quality of virtue demonstration"""
        ...

class VirtueStrengthCalculator:
    """Calculates virtue strength using Thomistic principles"""
    
    def __init__(self, virtue_registry: ThomisticVirtueRegistry):
        self.virtue_registry = virtue_registry
        self.habit_strength_model = HabitStrengthModel()
        self.circumstance_analyzer = CircumstanceAnalyzer()
    
    def measure_virtue_strength(
        self, 
        virtue_type: VirtueType, 
        recent_demonstrations: List[VirtueInstance],
        time_window_days: int = 30
    ) -> float:
        """
        Calculate current virtue strength based on recent demonstrations
        Uses Thomistic principle: virtue is acquired through repeated acts
        """
        if not recent_demonstrations:
            return 0.0
        
        # Filter demonstrations within time window
        cutoff_date = datetime.now() - timedelta(days=time_window_days)
        relevant_demos = [
            demo for demo in recent_demonstrations 
            if demo.timestamp >= cutoff_date and demo.virtue_type == virtue_type
        ]
        
        if not relevant_demos:
            return 0.0
        
        # Calculate base strength from demonstration quality
        quality_scores = [demo.strength_measurement for demo in relevant_demos]
        base_strength = sum(quality_scores) / len(quality_scores)
        
        # Apply habit strength model (repeated acts strengthen virtue)
        habit_multiplier = self.habit_strength_model.calculate_habit_strength(
            repetition_count=len(relevant_demos),
            time_distribution=self._analyze_time_distribution(relevant_demos),
            consistency_score=self._calculate_consistency(quality_scores)
        )
        
        # Adjust for circumstantial difficulty
        difficulty_adjustment = self._calculate_difficulty_adjustment(relevant_demos)
        
        # Apply virtue-specific calculations
        virtue_specific_adjustment = self._apply_virtue_specific_logic(
            virtue_type, relevant_demos
        )
        
        final_strength = min(1.0, base_strength * habit_multiplier * 
                           difficulty_adjustment * virtue_specific_adjustment)
        
        return final_strength
    
    def _analyze_time_distribution(self, demonstrations: List[VirtueInstance]) -> Dict:
        """Analyze temporal distribution of virtue demonstrations"""
        if len(demonstrations) < 2:
            return {"regularity_score": 0.5, "recent_frequency": 0.5}
        
        # Calculate time intervals between demonstrations
        sorted_demos = sorted(demonstrations, key=lambda x: x.timestamp)
        intervals = []
        for i in range(1, len(sorted_demos)):
            interval = (sorted_demos[i].timestamp - sorted_demos[i-1].timestamp).total_seconds()
            intervals.append(interval)
        
        # Regularity score (lower variance = more regular)
        if len(intervals) > 1:
            mean_interval = sum(intervals) / len(intervals)
            variance = sum((x - mean_interval) ** 2 for x in intervals) / len(intervals)
            regularity_score = 1.0 / (1.0 + variance / (mean_interval ** 2))
        else:
            regularity_score = 0.5
        
        # Recent frequency score
        recent_count = len([d for d in demonstrations 
                          if (datetime.now() - d.timestamp).days <= 7])
        recent_frequency = min(1.0, recent_count / 7.0)  # Normalize to daily practice
        
        return {
            "regularity_score": regularity_score,
            "recent_frequency": recent_frequency,
            "total_count": len(demonstrations)
        }
    
    def _calculate_consistency(self, quality_scores: List[float]) -> float:
        """Calculate consistency of virtue expression"""
        if len(quality_scores) < 2:
            return 0.5
        
        mean_quality = sum(quality_scores) / len(quality_scores)
        variance = sum((score - mean_quality) ** 2 for score in quality_scores) / len(quality_scores)
        
        # Higher consistency = lower variance
        consistency_score = 1.0 / (1.0 + variance)
        return consistency_score
    
    def _calculate_difficulty_adjustment(self, demonstrations: List[VirtueInstance]) -> float:
        """Adjust strength based on difficulty of circumstances"""
        if not demonstrations:
            return 1.0
        
        # Extract difficulty levels from circumstantial modifiers
        difficulty_scores = []
        for demo in demonstrations:
            difficulty = demo.circumstantial_modifiers.get("difficulty_level", 0.5)
            difficulty_scores.append(difficulty)
        
        average_difficulty = sum(difficulty_scores) / len(difficulty_scores)
        
        # Higher difficulty should increase virtue strength when overcome
        # Linear scaling: difficulty 0.5 = 1.0x, difficulty 1.0 = 1.5x
        difficulty_multiplier = 1.0 + (average_difficulty * 0.5)
        
        return difficulty_multiplier
    
    def _apply_virtue_specific_logic(
        self, 
        virtue_type: VirtueType, 
        demonstrations: List[VirtueInstance]
    ) -> float:
        """Apply virtue-specific measurement logic"""
        
        if virtue_type == VirtueType.PRUDENTIA:
            return self._measure_prudence_specific(demonstrations)
        elif virtue_type == VirtueType.IUSTITIA:
            return self._measure_justice_specific(demonstrations)
        elif virtue_type == VirtueType.FORTITUDO:
            return self._measure_fortitude_specific(demonstrations)
        elif virtue_type == VirtueType.TEMPERANTIA:
            return self._measure_temperance_specific(demonstrations)
        elif virtue_type == VirtueType.FIDES:
            return self._measure_faith_specific(demonstrations)
        elif virtue_type == VirtueType.SPES:
            return self._measure_hope_specific(demonstrations)
        elif virtue_type == VirtueType.CARITAS:
            return self._measure_charity_specific(demonstrations)
        else:
            return 1.0  # Default multiplier
    
    def _measure_prudence_specific(self, demonstrations: List[VirtueInstance]) -> float:
        """Measure prudence with emphasis on right reasoning about action"""
        prudence_factors = []
        
        for demo in demonstrations:
            factors = demo.contributing_factors
            
            # Prudence integral parts assessment
            memoria_score = factors.get("memoria", 0.5)  # memory of past
            intellectus_score = factors.get("intellectus", 0.5)  # understanding present
            providentia_score = factors.get("providentia", 0.5)  # foresight
            
            # Weighted average emphasizing foresight (key to prudence)
            prudence_score = (memoria_score * 0.2 + 
                            intellectus_score * 0.3 + 
                            providentia_score * 0.5)
            
            prudence_factors.append(prudence_score)
        
        return sum(prudence_factors) / len(prudence_factors) if prudence_factors else 1.0
    
    def _measure_justice_specific(self, demonstrations: List[VirtueInstance]) -> float:
        """Measure justice with emphasis on giving each their due"""
        justice_factors = []
        
        for demo in demonstrations:
            factors = demo.contributing_factors
            
            # Justice-specific assessments
            fairness_score = factors.get("fairness_to_others", 0.5)
            rights_respect = factors.get("rights_respected", 0.5)
            common_good = factors.get("common_good_consideration", 0.5)
            
            # Equal weighting for justice components
            justice_score = (fairness_score + rights_respect + common_good) / 3.0
            justice_factors.append(justice_score)
        
        return sum(justice_factors) / len(justice_factors) if justice_factors else 1.0
    
    def _measure_fortitude_specific(self, demonstrations: List[VirtueInstance]) -> float:
        """Measure fortitude with emphasis on firmness in difficulty"""
        fortitude_factors = []
        
        for demo in demonstrations:
            factors = demo.contributing_factors
            
            # Fortitude integral parts
            endurance_score = factors.get("sustinere", 0.5)  # endurance
            attack_score = factors.get("aggredi", 0.5)      # attack difficulties
            persistence_score = factors.get("perseverance", 0.5)
            
            # Weighted toward endurance (primary aspect)
            fortitude_score = (endurance_score * 0.4 + 
                             attack_score * 0.3 + 
                             persistence_score * 0.3)
            
            fortitude_factors.append(fortitude_score)
        
        return sum(fortitude_factors) / len(fortitude_factors) if fortitude_factors else 1.0
    
    def _measure_temperance_specific(self, demonstrations: List[VirtueInstance]) -> float:
        """Measure temperance with emphasis on moderation"""
        temperance_factors = []
        
        for demo in demonstrations:
            factors = demo.contributing_factors
            
            # Temperance-specific measures
            moderation_score = factors.get("moderation_shown", 0.5)
            self_control = factors.get("self_control", 0.5)
            appropriate_restraint = factors.get("appropriate_restraint", 0.5)
            
            temperance_score = (moderation_score + self_control + appropriate_restraint) / 3.0
            temperance_factors.append(temperance_score)
        
        return sum(temperance_factors) / len(temperance_factors) if temperance_factors else 1.0
    
    def _measure_faith_specific(self, demonstrations: List[VirtueInstance]) -> float:
        """Measure faith with emphasis on assent to truth"""
        faith_factors = []
        
        for demo in demonstrations:
            factors = demo.contributing_factors
            
            # Faith-specific assessments
            truth_commitment = factors.get("commitment_to_truth", 0.5)
            trust_in_authority = factors.get("trust_in_legitimate_authority", 0.5)
            certainty_despite_obscurity = factors.get("certainty_in_unclear_situations", 0.5)
            
            faith_score = (truth_commitment + trust_in_authority + certainty_despite_obscurity) / 3.0
            faith_factors.append(faith_score)
        
        return sum(faith_factors) / len(faith_factors) if faith_factors else 1.0
    
    def _measure_hope_specific(self, demonstrations: List[VirtueInstance]) -> float:
        """Measure hope with emphasis on confident expectation"""
        hope_factors = []
        
        for demo in demonstrations:
            factors = demo.contributing_factors
            
            # Hope-specific measures
            confidence_level = factors.get("confidence_in_good_outcome", 0.5)
            perseverance_score = factors.get("perseverance_despite_setbacks", 0.5)
            optimism_grounded = factors.get("realistic_optimism", 0.5)
            
            hope_score = (confidence_level + perseverance_score + optimism_grounded) / 3.0
            hope_factors.append(hope_score)
        
        return sum(hope_factors) / len(hope_factors) if hope_factors else 1.0
    
    def _measure_charity_specific(self, demonstrations: List[VirtueInstance]) -> float:
        """Measure charity with emphasis on love properly ordered"""
        charity_factors = []
        
        for demo in demonstrations:
            factors = demo.contributing_factors
            
            # Charity-specific assessments
            love_of_good = factors.get("love_of_genuine_good", 0.5)
            love_of_others = factors.get("love_of_others_wellbeing", 0.5)
            proper_ordering = factors.get("proper_love_ordering", 0.5)
            
            charity_score = (love_of_good + love_of_others + proper_ordering) / 3.0
            charity_factors.append(charity_score)
        
        return sum(charity_factors) / len(charity_factors) if charity_factors else 1.0

class HabitStrengthModel:
    """Models habit development according to Thomistic principles"""
    
    def calculate_habit_strength(
        self, 
        repetition_count: int, 
        time_distribution: Dict, 
        consistency_score: float
    ) -> float:
        """
        Calculate habit strength multiplier based on Thomistic habit theory
        Habits are strengthened through repeated, consistent acts over time
        """
        
        # Base habit strength from repetition (logarithmic growth)
        # More acts = stronger habit, but with diminishing returns
        if repetition_count == 0:
            repetition_strength = 0.0
        else:
            repetition_strength = min(1.0, math.log(repetition_count + 1) / math.log(100))
        
        # Regularity bonus (consistent practice strengthens habit)
        regularity_bonus = time_distribution.get("regularity_score", 0.5)
        
        # Recent practice bonus (maintains habit strength)
        recent_practice_bonus = time_distribution.get("recent_frequency", 0.5)
        
        # Consistency bonus (consistent quality strengthens habit)
        consistency_bonus = consistency_score
        
        # Combine factors with appropriate weights
        habit_strength = (
            repetition_strength * 0.4 +
            regularity_bonus * 0.2 +
            recent_practice_bonus * 0.2 +
            consistency_bonus * 0.2
        )
        
        # Habit strength multiplier ranges from 0.5 to 1.5
        return 0.5 + (habit_strength * 1.0)

class VirtueInteractionCalculator:
    """Calculates how virtues interact and influence each other"""
    
    def __init__(self, virtue_registry: ThomisticVirtueRegistry):
        self.virtue_registry = virtue_registry
        self.virtue_hierarchy = virtue_registry.virtue_hierarchy
    
    def calculate_virtue_synergy(
        self, 
        virtue_strengths: Dict[VirtueType, float]
    ) -> Dict[tuple, float]:
        """Calculate synergy scores between virtue pairs"""
        synergy_scores = {}
        
        virtue_types = list(virtue_strengths.keys())
        
        for i, virtue1 in enumerate(virtue_types):
            for virtue2 in virtue_types[i+1:]:
                synergy = self._calculate_pair_synergy(
                    virtue1, virtue2, virtue_strengths
                )
                synergy_scores[(virtue1, virtue2)] = synergy
        
        return synergy_scores
    
    def _calculate_pair_synergy(
        self, 
        virtue1: VirtueType, 
        virtue2: VirtueType, 
        strengths: Dict[VirtueType, float]
    ) -> float:
        """Calculate synergy between two specific virtues"""
        
        strength1 = strengths.get(virtue1, 0.0)
        strength2 = strengths.get(virtue2, 0.0)
        
        # Base synergy from virtue strengths
        base_synergy = (strength1 + strength2) / 2.0
        
        # Relationship bonus based on Thomistic connections
        relationship_bonus = self._get_relationship_bonus(virtue1, virtue2)
        
        # Special synergy calculations
        special_bonus = self._calculate_special_synergies(virtue1, virtue2, strengths)
        
        return min(1.0, base_synergy * (1.0 + relationship_bonus + special_bonus))
    
    def _get_relationship_bonus(self, virtue1: VirtueType, virtue2: VirtueType) -> float:
        """Get relationship bonus based on Thomistic virtue connections"""
        
        # Check if one virtue governs the other
        if self.virtue_hierarchy.get_governing_virtue(virtue2) == virtue1:
            return 0.3  # Strong positive relationship
        if self.virtue_hierarchy.get_governing_virtue(virtue1) == virtue2:
            return 0.3
        
        # Check for mutual enhancement relationships
        relationships = self.virtue_hierarchy.relationships
        for rel in relationships:
            if ((rel.primary_virtue == virtue1 and rel.secondary_virtue == virtue2) or
                (rel.primary_virtue == virtue2 and rel.secondary_virtue == virtue1)):
                if rel.relationship_type in ["enhances", "requires"]:
                    return rel.strength * 0.2
        
        # Default small bonus for all virtue pairs (unity of virtues)
        return 0.1
    
    def _calculate_special_synergies(
        self, 
        virtue1: VirtueType, 
        virtue2: VirtueType, 
        strengths: Dict[VirtueType, float]
    ) -> float:
        """Calculate special synergy bonuses for specific virtue combinations"""
        
        virtue_pair = {virtue1, virtue2}
        
        # Prudence + any cardinal virtue = strong synergy
        if VirtueType.PRUDENTIA in virtue_pair and len(virtue_pair & {
            VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA
        }) > 0:
            return 0.2
        
        # Theological virtues work together strongly
        theological_virtues = {VirtueType.FIDES, VirtueType.SPES, VirtueType.CARITAS}
        if virtue_pair.issubset(theological_virtues):
            return 0.25
        
        # Justice + Fortitude (courage for justice)
        if virtue_pair == {VirtueType.IUSTITIA, VirtueType.FORTITUDO}:
            return 0.15
        
        # Temperance + Fortitude (moderation and strength)
        if virtue_pair == {VirtueType.TEMPERANTIA, VirtueType.FORTITUDO}:
            return 0.1
        
        return 0.0

import math
from datetime import datetime, timedelta
