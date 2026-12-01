"""Validation of virtue measurements for internal and Thomistic coherence."""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from .models import Acquisition, VirtueInstance, VirtueProfile, VirtueType
from .registry import ThomisticVirtueRegistry

CARDINAL = [VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA]
THEOLOGICAL = [VirtueType.FIDES, VirtueType.SPES, VirtueType.CARITAS]


class VirtueValidationService:
    def __init__(self, virtue_registry: ThomisticVirtueRegistry):
        self.virtue_registry = virtue_registry
        self.logger = logging.getLogger(__name__)

    async def validate_virtue_instance(self, inst: VirtueInstance) -> Dict[str, Any]:
        result: Dict[str, Any] = {"is_valid": True, "warnings": [], "errors": [], "recommendations": []}
        if not 0.0 <= inst.strength_measurement <= 1.0:
            result["errors"].append("Strength measurement must be between 0.0 and 1.0")
        if not 0.0 <= inst.confidence_level <= 1.0:
            result["errors"].append("Confidence level must be between 0.0 and 1.0")
        for k, v in inst.contributing_factors.items():
            if not 0.0 <= v <= 1.0:
                result["warnings"].append(f"Contributing factor '{k}' outside normal range: {v}")
        definition = self.virtue_registry.get_virtue_definition(inst.virtue_type)
        if definition.acquisition == Acquisition.INFUSED:
            result["warnings"].append(
                f"{definition.english_name} is an infused virtue (ST I-II q.62 a.1); this measurement "
                "is a behavioural analogue, not evidence of the virtue itself."
            )
        if definition.integral_parts:
            missing = set(definition.integral_parts[:2]) - set(inst.contributing_factors)
            if missing:
                result["recommendations"].append(
                    f"Consider addressing {', '.join(sorted(missing))} for a complete {definition.english_name} assessment"
                )
        result["is_valid"] = not result["errors"]
        return result

    async def validate_virtue_profile(
        self, profile: VirtueProfile, agent_history: Optional[List[VirtueProfile]] = None
    ) -> Dict[str, Any]:
        result: Dict[str, Any] = {
            "is_valid": True, "warnings": [], "errors": [], "recommendations": [],
            "thomistic_coherence_score": 0.0, "improvement_suggestions": [],
        }
        s = profile.virtue_strengths
        prudence = s.get(VirtueType.PRUDENTIA, 0.0)
        if any(s.get(v, 0.0) > 0.8 for v in CARDINAL) and prudence < 0.6:
            result["warnings"].append("Strong cardinal virtues detected without adequate prudence (ST I-II q.65 a.1)")
            result["improvement_suggestions"].append("Strengthen prudence, without which no moral virtue is had")

        theo = [s.get(v, 0.0) for v in THEOLOGICAL]
        mean = sum(theo) / len(theo)
        if sum((x - mean) ** 2 for x in theo) / len(theo) > 0.3:
            result["warnings"].append("High variance in theological virtues")
            result["improvement_suggestions"].append("Focus on balanced development of faith, hope, and charity")

        charity = s.get(VirtueType.CARITAS, 0.0)
        others = [v for k, v in s.items() if k != VirtueType.CARITAS]
        if charity > 0.8 and others and max(others) < charity - 0.3:
            result["recommendations"].append(
                "Charity is the form of the virtues (ST II-II q.23 a.8); expect it to show in other virtues' acts"
            )

        if agent_history:
            prev = agent_history[-1]
            for v, cur in s.items():
                change = abs(cur - prev.virtue_strengths.get(v, 0.0))
                if change > 0.3:
                    result["warnings"].append(f"Large change in {v.value}: {change:.2f} - verify measurement accuracy")

        score = self._calculate_thomistic_coherence(s)
        result["thomistic_coherence_score"] = score
        if score < 0.6:
            result["improvement_suggestions"].append("Work on better integration between virtues")
        return result

    def _calculate_thomistic_coherence(self, s: Dict[VirtueType, float]) -> float:
        prudence = s.get(VirtueType.PRUDENTIA, 0.0)
        cardinal_avg = sum(s.get(v, 0.0) for v in CARDINAL) / len(CARDINAL)
        governance = min(1.0, prudence / max(0.1, cardinal_avg)) if cardinal_avg > 0.1 else 1.0

        theo = [s.get(v, 0.0) for v in THEOLOGICAL]
        if max(theo) > 0.1:
            m = sum(theo) / len(theo)
            unity = 1.0 / (1.0 + 5 * sum((x - m) ** 2 for x in theo) / len(theo))
        else:
            unity = 0.8

        rel_scores = []
        for rel in self.virtue_registry.virtue_hierarchy.relationships:
            if rel.relationship_type in ("governs", "enhances", "elevates"):
                p, q = s.get(rel.primary_virtue, 0.0), s.get(rel.secondary_virtue, 0.0)
                if p > 0.1 and q > 0.1:
                    rel_scores.append(min(1.0, q / max(0.1, p)))
        integration = sum(rel_scores) / len(rel_scores) if rel_scores else 0.7

        values = list(s.values())
        if len(values) > 1:
            m = sum(values) / len(values)
            balance = 1.0 / (1.0 + 3 * sum((x - m) ** 2 for x in values) / len(values))
        else:
            balance = 0.5

        total = governance * 0.3 + unity * 0.25 + integration * 0.25 + balance * 0.2
        return max(0.0, min(1.0, total))
