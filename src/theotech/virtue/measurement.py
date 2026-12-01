"""Virtue strength measurement and virtue-interaction calculations.

Fixes vs. original spec:
* ``CircumstanceAnalyzer`` was referenced but never defined; the unused
  attribute is removed.
* ``_analyze_time_distribution`` divided by zero when demonstrations shared a
  timestamp; guarded.
* ``import math`` / ``timedelta`` were at the bottom of the module; moved up.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta
from typing import Dict, List, Tuple

from .models import VirtueInstance, VirtueType
from .registry import ThomisticVirtueRegistry


class HabitStrengthModel:
    """Habit development: habits grow by repeated, regular, consistent acts
    (ST I-II q.51 a.2; q.52)."""

    def calculate_habit_strength(
        self, repetition_count: int, time_distribution: Dict, consistency_score: float
    ) -> float:
        """Return a multiplier in [0.5, 1.5]."""
        if repetition_count <= 0:
            repetition_strength = 0.0
        else:
            # logarithmic growth with diminishing returns; saturates at 99 repetitions
            repetition_strength = min(1.0, math.log(repetition_count + 1) / math.log(100))

        habit_strength = (
            repetition_strength * 0.4
            + time_distribution.get("regularity_score", 0.5) * 0.2
            + time_distribution.get("recent_frequency", 0.5) * 0.2
            + consistency_score * 0.2
        )
        return 0.5 + habit_strength


# contributing-factor keys and weights for each virtue's specific adjustment
_VIRTUE_FACTOR_WEIGHTS: Dict[VirtueType, List[Tuple[str, float]]] = {
    VirtueType.PRUDENTIA: [("memoria", 0.2), ("intellectus", 0.3), ("providentia", 0.5)],
    VirtueType.IUSTITIA: [("fairness_to_others", 1 / 3), ("rights_respected", 1 / 3),
                          ("common_good_consideration", 1 / 3)],
    VirtueType.FORTITUDO: [("sustinere", 0.4), ("aggredi", 0.3), ("perseverance", 0.3)],
    VirtueType.TEMPERANTIA: [("moderation_shown", 1 / 3), ("self_control", 1 / 3),
                             ("appropriate_restraint", 1 / 3)],
    VirtueType.FIDES: [("commitment_to_truth", 1 / 3), ("trust_in_legitimate_authority", 1 / 3),
                       ("certainty_in_unclear_situations", 1 / 3)],
    VirtueType.SPES: [("confidence_in_good_outcome", 1 / 3), ("perseverance_despite_setbacks", 1 / 3),
                      ("realistic_optimism", 1 / 3)],
    VirtueType.CARITAS: [("love_of_genuine_good", 1 / 3), ("love_of_others_wellbeing", 1 / 3),
                         ("proper_love_ordering", 1 / 3)],
}


class VirtueStrengthCalculator:
    """Calculates current virtue strength from recent demonstrations."""

    def __init__(self, virtue_registry: ThomisticVirtueRegistry):
        self.virtue_registry = virtue_registry
        self.habit_strength_model = HabitStrengthModel()

    def measure_virtue_strength(
        self,
        virtue_type: VirtueType,
        recent_demonstrations: List[VirtueInstance],
        time_window_days: int = 30,
        now: datetime | None = None,
    ) -> float:
        now = now or datetime.now()
        cutoff = now - timedelta(days=time_window_days)
        relevant = [
            d for d in recent_demonstrations
            if d.timestamp >= cutoff and d.virtue_type == VirtueType(virtue_type)
        ]
        if not relevant:
            return 0.0

        quality_scores = [d.strength_measurement for d in relevant]
        base_strength = sum(quality_scores) / len(quality_scores)
        habit_multiplier = self.habit_strength_model.calculate_habit_strength(
            repetition_count=len(relevant),
            time_distribution=self._analyze_time_distribution(relevant, now),
            consistency_score=self._calculate_consistency(quality_scores),
        )
        difficulty = self._calculate_difficulty_adjustment(relevant)
        specific = self._apply_virtue_specific_logic(VirtueType(virtue_type), relevant)
        return max(0.0, min(1.0, base_strength * habit_multiplier * difficulty * specific))

    # -- components ----------------------------------------------------------
    def _analyze_time_distribution(self, demonstrations: List[VirtueInstance], now: datetime | None = None) -> Dict:
        now = now or datetime.now()
        if len(demonstrations) < 2:
            return {"regularity_score": 0.5, "recent_frequency": 0.5, "total_count": len(demonstrations)}

        ordered = sorted(demonstrations, key=lambda x: x.timestamp)
        intervals = [
            (ordered[i].timestamp - ordered[i - 1].timestamp).total_seconds()
            for i in range(1, len(ordered))
        ]
        mean_interval = sum(intervals) / len(intervals)
        if len(intervals) > 1 and mean_interval > 0:
            variance = sum((x - mean_interval) ** 2 for x in intervals) / len(intervals)
            regularity = 1.0 / (1.0 + variance / (mean_interval ** 2))
        else:
            regularity = 0.5

        recent_count = sum(1 for d in demonstrations if (now - d.timestamp).days <= 7)
        return {
            "regularity_score": regularity,
            "recent_frequency": min(1.0, recent_count / 7.0),
            "total_count": len(demonstrations),
        }

    @staticmethod
    def _calculate_consistency(quality_scores: List[float]) -> float:
        if len(quality_scores) < 2:
            return 0.5
        mean = sum(quality_scores) / len(quality_scores)
        variance = sum((s - mean) ** 2 for s in quality_scores) / len(quality_scores)
        return 1.0 / (1.0 + variance)

    @staticmethod
    def _calculate_difficulty_adjustment(demonstrations: List[VirtueInstance]) -> float:
        """Acts done in harder circumstances count for more: multiplier 1.0-1.5."""
        if not demonstrations:
            return 1.0
        avg = sum(d.circumstantial_modifiers.get("difficulty_level", 0.5) for d in demonstrations) / len(demonstrations)
        return 1.0 + avg * 0.5

    @staticmethod
    def _apply_virtue_specific_logic(virtue_type: VirtueType, demonstrations: List[VirtueInstance]) -> float:
        """Weighted average of the virtue's specific contributing factors.

        Missing factors default to 0.5. Intellectual virtues other than prudence
        have no specific factors and return a neutral 1.0.
        """
        weights = _VIRTUE_FACTOR_WEIGHTS.get(virtue_type)
        if not weights or not demonstrations:
            return 1.0
        scores = [
            sum(d.contributing_factors.get(key, 0.5) * w for key, w in weights)
            for d in demonstrations
        ]
        return sum(scores) / len(scores)


class VirtueInteractionCalculator:
    """Synergy between pairs of virtues, reflecting their connection (ST I-II q.65)."""

    def __init__(self, virtue_registry: ThomisticVirtueRegistry):
        self.virtue_registry = virtue_registry
        self.virtue_hierarchy = virtue_registry.virtue_hierarchy

    def calculate_virtue_synergy(self, virtue_strengths: Dict[VirtueType, float]) -> Dict[Tuple[VirtueType, VirtueType], float]:
        types = list(virtue_strengths.keys())
        return {
            (v1, v2): self._calculate_pair_synergy(v1, v2, virtue_strengths)
            for i, v1 in enumerate(types)
            for v2 in types[i + 1:]
        }

    def _calculate_pair_synergy(self, v1: VirtueType, v2: VirtueType, strengths: Dict[VirtueType, float]) -> float:
        base = (strengths.get(v1, 0.0) + strengths.get(v2, 0.0)) / 2.0
        bonus = self._get_relationship_bonus(v1, v2) + self._calculate_special_synergies(v1, v2)
        return min(1.0, base * (1.0 + bonus))

    def _get_relationship_bonus(self, v1: VirtueType, v2: VirtueType) -> float:
        if self.virtue_hierarchy.get_governing_virtue(v2) == v1 or self.virtue_hierarchy.get_governing_virtue(v1) == v2:
            return 0.3
        for rel in self.virtue_hierarchy.relationships:
            if {rel.primary_virtue, rel.secondary_virtue} == {v1, v2} and rel.relationship_type in ("enhances", "requires", "elevates"):
                return rel.strength * 0.2
        return 0.1  # connection of the virtues in general

    @staticmethod
    def _calculate_special_synergies(v1: VirtueType, v2: VirtueType) -> float:
        pair = {v1, v2}
        if VirtueType.PRUDENTIA in pair and pair & {VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA}:
            return 0.2
        if pair <= {VirtueType.FIDES, VirtueType.SPES, VirtueType.CARITAS}:
            return 0.25
        if pair == {VirtueType.IUSTITIA, VirtueType.FORTITUDO}:
            return 0.15
        return 0.0


def calculate_virtue_integration_score(virtue_strengths: Dict[VirtueType, float], virtue_interactions: Dict[str, float]) -> float:
    if not virtue_strengths:
        return 0.0
    values = list(virtue_strengths.values())
    avg = sum(values) / len(values)
    bonus = (sum(virtue_interactions.values()) / len(virtue_interactions)) * 0.3 if virtue_interactions else 0.0
    variance = sum((v - avg) ** 2 for v in values) / len(values) if len(values) > 1 else 0.0
    return max(0.0, min(1.0, avg + bonus - variance * 0.2))


def generate_moral_character_assessment(
    virtue_strengths: Dict[VirtueType, float],
    dominant_virtues: List[VirtueType],
    developing_virtues: List[VirtueType],
    integration_score: float,
) -> str:
    avg = sum(virtue_strengths.values()) / len(virtue_strengths) if virtue_strengths else 0.0
    if avg >= 0.8:
        level = "Highly Virtuous"
    elif avg >= 0.6:
        level = "Developing Virtue"
    elif avg >= 0.4:
        level = "Beginning Virtue Formation"
    else:
        level = "Early Moral Development"
    parts = [f"{level}."]
    if dominant_virtues:
        parts.append(f"Shows particular strength in {', '.join(v.value.title() for v in dominant_virtues)}.")
    if developing_virtues:
        parts.append(f"Currently developing {', '.join(v.value.title() for v in developing_virtues)}.")
    if integration_score >= 0.8:
        parts.append("Demonstrates excellent integration and harmony between virtues.")
    elif integration_score >= 0.6:
        parts.append("Shows good coordination between different virtues.")
    else:
        parts.append("Virtue development could benefit from better integration and balance.")
    return " ".join(parts)


def classify_virtues(virtue_strengths: Dict[VirtueType, float]) -> Tuple[List[VirtueType], List[VirtueType]]:
    """Return (dominant, developing) virtue lists."""
    ordered = sorted(virtue_strengths.items(), key=lambda x: x[1], reverse=True)
    dominant = [v for v, s in ordered[:3] if s > 0.7]
    developing = [v for v, s in ordered if 0.3 <= s <= 0.6]
    return dominant, developing
