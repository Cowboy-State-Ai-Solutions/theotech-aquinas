"""Conscience formation tracking over time."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .models import CircumstanceAnalysis, ConscienceFormationEvent

ASPECTS = ("synderesis_reinforcement", "conscientia_improvement", "prudence_development", "sensitivity_enhancement")


class ConscienceFormationTracker:
    def __init__(self, max_events: int = 200):
        self.events: Dict[str, List[ConscienceFormationEvent]] = {}
        self.assessments: Dict[str, List[Dict[str, Any]]] = {}
        self.max_events = max_events

    @staticmethod
    def determine_formation_aspect(event_type: str, content: str) -> str:
        text = content.lower()
        if event_type == "moral_decision":
            if any(t in text for t in ("principle", "rule", "law")):
                return "synderesis_application"
            if any(t in text for t in ("circumstance", "situation", "context")):
                return "prudential_reasoning"
            return "general_conscientia"
        return {"teaching": "knowledge_formation", "correction": "error_correction",
                "reflection": "self_examination"}.get(event_type, "general_formation")

    def record_formation_event(self, agent_id: str, event_type: str, moral_content: str,
                               formation_impact: Dict[str, float], principle_involved: Optional[str] = None,
                               circumstances: Optional[CircumstanceAnalysis] = None,
                               timestamp: Optional[datetime] = None) -> str:
        ev = ConscienceFormationEvent(
            agent_id=agent_id, event_type=event_type,
            formation_aspect=self.determine_formation_aspect(event_type, moral_content),
            moral_content=moral_content, principle_involved=principle_involved, circumstance_analysis=circumstances,
            character_formation_impact=formation_impact.get("overall_formation_value", 0.0),
            **{a: formation_impact.get(a, 0.0) for a in ASPECTS},
        )
        if timestamp:
            ev.timestamp = timestamp
        evs = self.events.setdefault(agent_id, [])
        evs.append(ev)
        del evs[:-self.max_events]
        return ev.id

    def assess_formation_progress(self, agent_id: str, time_window_days: int = 30) -> Dict[str, Any]:
        cutoff = datetime.now() - timedelta(days=time_window_days)
        recent = [e for e in self.events.get(agent_id, []) if e.timestamp >= cutoff]
        if not recent:
            return {"error": "No recent formation events"}
        scores = {a: sum(getattr(e, a) for e in recent) / len(recent) for a in ASPECTS}
        scores["overall_character_formation"] = sum(e.character_formation_impact for e in recent) / len(recent)
        trajectory = self._trajectory(recent)
        recs = []
        labels = {"synderesis_reinforcement": "Reinforce fundamental moral principles",
                  "conscientia_improvement": "Practise applying principles across varied cases",
                  "prudence_development": "Work through complex cases requiring counsel and foresight",
                  "sensitivity_enhancement": "Use reflection exercises to increase moral sensitivity"}
        recs += [labels[a] for a in ASPECTS if scores[a] < 0.4]
        if trajectory == "declining":
            recs.append("Immediate attention needed - formation is regressing")
        assessment = {"agent_id": agent_id, "total_formation_events": len(recent), "formation_aspects": scores,
                      "development_trajectory": trajectory,
                      "strengths": [a for a, s in scores.items() if s > 0.7],
                      "areas_for_improvement": [a for a, s in scores.items() if s < 0.4],
                      "formation_recommendations": recs}
        self.assessments.setdefault(agent_id, []).append(assessment)
        return assessment

    @staticmethod
    def _trajectory(events: List[ConscienceFormationEvent]) -> str:
        if len(events) < 5:
            return "insufficient_data"
        ordered = sorted(events, key=lambda e: e.timestamp)
        half = len(ordered) // 2
        early = sum(e.character_formation_impact for e in ordered[:half]) / half
        late = sum(e.character_formation_impact for e in ordered[half:]) / (len(ordered) - half)
        return "improving" if late - early > 0.1 else "declining" if late - early < -0.1 else "stable"

    def estimate_current_formation_level(self, agent_id: str) -> float:
        events = self.events.get(agent_id, [])
        if not events:
            return 0.0
        recent = sorted(events, key=lambda e: e.timestamp)[-10:]
        weights = [1.0 / (i + 1) for i in range(len(recent))]
        return sum(w * e.character_formation_impact for w, e in zip(weights, reversed(recent))) / sum(weights)
