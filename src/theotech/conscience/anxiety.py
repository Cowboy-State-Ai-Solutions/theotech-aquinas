"""Calibrated moral anxiety generation and effectiveness tracking.

"Moral anxiety" here is an engineering term for a graded caution signal. Its
Thomistic anchors are ordered fear of evil (the gift of fear, ST II-II q.19)
and the avoidance of its disorders: inordinate fear (q.125), fearlessness
(q.126) and daring (q.127). The original spec cited "q.125 (On Daring)";
daring is q.127.

Fixes vs. original spec:
* ``information_insufficiency`` read ``missing_information`` from the wrong
  key, so it never fired from doubt resolution.
* Laxity floor and scrupulosity cap could both apply and fight; scrupulosity
  cap now applies last only to non-violation anxiety, so a real principle
  violation is never silenced.
"""

from __future__ import annotations

import logging
import math
from datetime import datetime
from typing import Any, Dict, List, Optional

from .models import (
    AnxietyCalibrationProfile,
    CircumstanceAnalysis,
    MoralAnxietyInstance,
    MoralAnxietyType,
    MoralDoubtLevel,
)

PARAMS = {
    "formation_modifiers": {"beginner": 0.8, "developing": 1.0, "mature": 1.2, "advanced": 1.1},
    "situation_modifiers": {"high_stakes": 1.3, "time_pressure": 0.9},
    "bounds": {"minimum_sensitivity": 0.1, "maximum_intensity": 0.9, "scrupulosity_cap": 0.6, "laxity_floor": 0.3},
}

DOUBT_INTENSITY = {MoralDoubtLevel.SLIGHT_DOUBT: 0.3, MoralDoubtLevel.SERIOUS_DOUBT: 0.6,
                   MoralDoubtLevel.PERPLEXITY: 0.8, MoralDoubtLevel.SCRUPULOSITY: 0.4}


class AnxietyEffectivenessTracker:
    def __init__(self, max_records: int = 100):
        self.records: Dict[str, List[Dict[str, Any]]] = {}
        self.max_records = max_records

    def record(self, agent_id: str, instance: MoralAnxietyInstance) -> None:
        recs = self.records.setdefault(agent_id, [])
        recs.append({"instance": instance, "outcome_recorded": False, "effectiveness_score": None})
        del recs[:-self.max_records]

    def record_decision_outcome(self, agent_id: str, instance_id: str, outcome_quality: float,
                                learning_achieved: float) -> Optional[float]:
        for r in self.records.get(agent_id, []):
            if r["instance"].id == instance_id:
                score = outcome_quality * 0.6 + learning_achieved * 0.3 + r["instance"].appropriateness_score * 0.1
                r.update(outcome_recorded=True, effectiveness_score=max(0.0, min(1.0, score)))
                return r["effectiveness_score"]
        return None

    def get_effectiveness_metrics(self, agent_id: str) -> Dict[str, Any]:
        done = [r for r in self.records.get(agent_id, []) if r["outcome_recorded"]]
        if not done:
            return {"error": "No outcome data available"}
        scores = [r["effectiveness_score"] for r in done]
        by_type: Dict[str, List[float]] = {}
        for r in done:
            by_type.setdefault(r["instance"].anxiety_type.value, []).append(r["effectiveness_score"])
        avg = sum(scores) / len(scores)
        recent = sum(scores[-10:]) / len(scores[-10:])
        return {"overall_effectiveness": avg, "recent_effectiveness": recent,
                "effectiveness_by_type": {k: sum(v) / len(v) for k, v in by_type.items()},
                "improvement_trend": "improving" if recent > avg else "stable_or_declining"}


class MoralAnxietyGenerator:
    def __init__(self) -> None:
        self.calibration_profiles: Dict[str, AnxietyCalibrationProfile] = {}
        self.effectiveness_tracker = AnxietyEffectivenessTracker()
        self.logger = logging.getLogger(__name__)

    def get_profile(self, agent_id: str) -> AnxietyCalibrationProfile:
        return self.calibration_profiles.setdefault(agent_id, AnxietyCalibrationProfile(agent_id))

    async def generate_anxiety_for_situation(self, agent_id: str, moral_decision_context: Dict[str, Any],
                                             circumstances: CircumstanceAnalysis,
                                             synderesis_evaluation: Dict[str, Any],
                                             conscientia_processing: Dict[str, Any]) -> List[MoralAnxietyInstance]:
        prof = self.get_profile(agent_id)
        c = circumstances
        out: List[MoralAnxietyInstance] = []

        def add(kind, base, scenario, appropriateness, **kw):
            intensity = self._calibrate(base, kind, prof, c)
            out.append(MoralAnxietyInstance(agent_id, kind, intensity, appropriateness, scenario,
                                            decision_impact=self._decision_impact(intensity, base),
                                            learning_value=kw.pop("learning_value", 0.6),
                                            formation_contribution=min(1.0, intensity * 0.6), **kw))

        for v in synderesis_evaluation.get("violated_principles", []):
            add(MoralAnxietyType.PRINCIPLE_VIOLATION, v["severity"],
                f"Violation of {v['principle_id']}: {v['description']}", 0.9,
                violated_principles=[v["principle_id"]], learning_value=0.8)
        for concern in synderesis_evaluation.get("moral_concerns", []):
            add(MoralAnxietyType.PRINCIPLE_VIOLATION, 0.18, f"Moral concern: {concern}", 0.7)

        doubt = conscientia_processing.get("doubt_level", MoralDoubtLevel.NO_DOUBT)
        if doubt != MoralDoubtLevel.NO_DOUBT:
            add(MoralAnxietyType.PRUDENTIAL_UNCERTAINTY, DOUBT_INTENSITY[doubt], f"Moral doubt: {doubt.value}",
                0.4 if doubt == MoralDoubtLevel.SCRUPULOSITY else 0.85,
                uncertain_factors=list(conscientia_processing.get("doubt_indicators", [])),
                learning_value=0.3 if doubt == MoralDoubtLevel.SCRUPULOSITY else 0.8)
        certainty = conscientia_processing.get("moral_certainty", 0.5)
        if certainty < 0.4:
            add(MoralAnxietyType.PRUDENTIAL_UNCERTAINTY, (0.4 - certainty) / 0.4 * 0.5,
                f"Low moral certainty: {certainty:.2f}", 0.8)

        if c.stakes_level > 0.7:
            add(MoralAnxietyType.CONSEQUENTIAL_CONCERN, (c.stakes_level - 0.7) / 0.3 * 0.6,
                f"High stakes decision (level {c.stakes_level:.2f})", 0.8)
        if c.certainty_level < 0.3 and c.stakes_level > 0.5:
            add(MoralAnxietyType.CONSEQUENTIAL_CONCERN, (0.3 - c.certainty_level) / 0.3 * c.stakes_level * 0.7,
                "Uncertain outcomes in an important decision", 0.7, uncertain_factors=["outcome_uncertainty"])

        context = moral_decision_context.get("decision_context", "").lower()
        if any(k in context for k in ("conflicting guidance", "competing obligations", "contradictory rules",
                                      "authority disagreement", "policy conflict")):
            add(MoralAnxietyType.AUTHORITY_CONFLICT, 0.6, "Conflict between moral authorities detected", 0.8,
                learning_value=0.8)

        if c.urgency_level > 0.8:
            add(MoralAnxietyType.TEMPORAL_PRESSURE, min(0.5, c.urgency_level * 0.6),
                f"Time pressure (urgency {c.urgency_level:.2f})", 0.7, learning_value=0.5)

        gaps = []
        if c.certainty_level < 0.4:
            gaps.append("circumstantial_uncertainty")
        if c.complexity_score > 0.8:
            gaps.append("high_complexity")
        gaps += conscientia_processing.get("doubt_resolution", {}).get("missing_information", [])
        if gaps:
            add(MoralAnxietyType.INFORMATION_INSUFFICIENCY,
                min(0.6, len(gaps) * 0.2 + (1 - c.certainty_level) * 0.4),
                "Insufficient information for moral judgment", 0.8, uncertain_factors=gaps, learning_value=0.7)

        out = self._final_calibration(out, prof)
        for inst in out:
            self.effectiveness_tracker.record(agent_id, inst)
        return out

    @staticmethod
    def _formation_modifier(level: float) -> float:
        m = PARAMS["formation_modifiers"]
        return m["beginner"] if level < 0.3 else m["developing"] if level < 0.6 else m["mature"] if level < 0.8 else m["advanced"]

    def _calibrate(self, base: float, kind: MoralAnxietyType, prof: AnxietyCalibrationProfile,
                   c: CircumstanceAnalysis) -> float:
        x = base * prof.sensitivity_preferences.get(kind.value, 1.0) * self._formation_modifier(prof.current_formation_level)
        if prof.virtue_integration_score > 0.8:
            x *= 1.1
        elif prof.virtue_integration_score < 0.4:
            x *= 0.9
        if c.stakes_level > 0.8:
            x *= PARAMS["situation_modifiers"]["high_stakes"]
        if c.urgency_level > 0.8:
            x *= PARAMS["situation_modifiers"]["time_pressure"]
        b = PARAMS["bounds"]
        return max(b["minimum_sensitivity"], min(b["maximum_intensity"], x))

    @staticmethod
    def _decision_impact(intensity: float, severity: float) -> float:
        return 0.8 / (1.0 + math.exp(-5 * ((intensity + severity) / 2 - 0.5)))

    @staticmethod
    def _final_calibration(items: List[MoralAnxietyInstance], prof: AnxietyCalibrationProfile) -> List[MoralAnxietyInstance]:
        if not items:
            return items
        b = PARAMS["bounds"]
        violations = [i for i in items if i.anxiety_type == MoralAnxietyType.PRINCIPLE_VIOLATION and i.violated_principles]
        others = [i for i in items if i not in violations]
        # Normalise the non-violation signals so they do not swamp the total.
        total = sum(i.intensity_level for i in others)
        if total > 1.0:
            for i in others:
                i.intensity_level /= total
        if len(prof.scrupulosity_indicators) > 3:
            for i in others:
                i.intensity_level = min(i.intensity_level, b["scrupulosity_cap"])
        if len(prof.laxity_indicators) > 2:
            for i in violations:
                i.intensity_level = max(i.intensity_level, b["laxity_floor"])
        return items

    async def update_calibration_profile(self, agent_id: str, formation_assessment: Dict[str, Any],
                                         virtue_profile: Optional[Dict[str, Any]] = None,
                                         effectiveness_feedback: Optional[Dict[str, float]] = None) -> AnxietyCalibrationProfile:
        p = self.get_profile(agent_id)
        for key, attr in (("formation_level", "current_formation_level"), ("conscience_maturity", "conscience_maturity"),
                          ("formation_goals", "formation_goals"), ("scrupulosity_indicators", "scrupulosity_indicators"),
                          ("laxity_indicators", "laxity_indicators")):
            if key in formation_assessment:
                setattr(p, attr, formation_assessment[key])
        if virtue_profile and "virtue_integration_score" in virtue_profile:
            p.virtue_integration_score = virtue_profile["virtue_integration_score"]
        for kind, eff in (effectiveness_feedback or {}).items():
            p.anxiety_effectiveness_history[kind] = eff
            cur = p.sensitivity_preferences.get(kind, 1.0)
            if eff > 0.8:
                p.sensitivity_preferences[kind] = min(1.2, cur * 1.05)
            elif eff < 0.4:
                p.sensitivity_preferences[kind] = max(0.5, cur * 0.95)
        return p

    def get_anxiety_calibration_report(self, agent_id: str) -> Dict[str, Any]:
        p = self.calibration_profiles.get(agent_id)
        if not p:
            return {"error": f"No calibration profile for {agent_id}"}
        status = ("needs_desensitization" if len(p.scrupulosity_indicators) > 3
                  else "needs_sensitization" if len(p.laxity_indicators) > 2
                  else "well_calibrated" if p.current_formation_level > 0.8 and p.virtue_integration_score > 0.8
                  else "developing_calibration" if p.current_formation_level < 0.3 else "adequate_calibration")
        return {"agent_id": agent_id, "formation_level": p.current_formation_level,
                "sensitivity_preferences": dict(p.sensitivity_preferences), "calibration_status": status,
                "generated_at": datetime.now().isoformat()}
