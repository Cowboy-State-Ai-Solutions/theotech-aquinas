"""Calculation, analytics, reporting and event services.

All services take a ``VirtueRepository`` and a registry explicitly
(the original constructed them with no arguments inside request handlers).
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .measurement import (
    VirtueInteractionCalculator,
    VirtueStrengthCalculator,
    calculate_virtue_integration_score,
    classify_virtues,
    generate_moral_character_assessment,
)
from .models import VirtueProfile, VirtueType
from .registry import ThomisticVirtueRegistry
from .repository import VirtueRepository


def pair_key(v1: VirtueType, v2: VirtueType) -> str:
    return f"{v1.value},{v2.value}"


class VirtueCalculationService:
    def __init__(self, repository: VirtueRepository, registry: Optional[ThomisticVirtueRegistry] = None):
        self.repository = repository
        self.registry = registry or ThomisticVirtueRegistry()
        self.strength_calculator = VirtueStrengthCalculator(self.registry)
        self.interaction_calculator = VirtueInteractionCalculator(self.registry)
        self.logger = logging.getLogger(__name__)
        self.calculation_queue: asyncio.Queue = asyncio.Queue()
        self._task: Optional[asyncio.Task] = None

    # -- direct (synchronous-in-request) calculations ---------------------------
    async def calculate_strength(self, agent_id: str, virtue_type: VirtueType, time_window_days: int = 30,
                                 method: str = "thomistic_standard") -> Dict[str, Any]:
        demos = await self.repository.get_virtue_instances(
            agent_id, virtue_type, start_date=datetime.now() - timedelta(days=time_window_days), limit=10_000)
        calc = self.strength_calculator
        strength = calc.measure_virtue_strength(virtue_type, demos, time_window_days)
        scores = [d.strength_measurement for d in demos]
        habit = calc.habit_strength_model.calculate_habit_strength(
            len(demos), calc._analyze_time_distribution(demos), calc._calculate_consistency(scores))
        quality = sum(scores) / len(scores) if scores else 0.0
        calc_id = await self.repository.store_virtue_strength_calculation(
            agent_id, virtue_type, strength, [d.id for d in demos], method,
            {"time_window_days": time_window_days, "habit_strength": habit, "quality_component": quality})
        return {
            "calculation_id": calc_id, "calculated_strength": strength, "contributing_instances": [d.id for d in demos],
            "habit_strength_component": habit, "quality_component": quality,
            "consistency_component": calc._calculate_consistency(scores),
            "virtue_specific_adjustment": calc._apply_virtue_specific_logic(VirtueType(virtue_type), demos) if demos else 1.0,
        }

    async def development_rate(self, agent_id: str, virtue_type: VirtueType, time_window_days: int) -> float:
        """Least-squares slope of strength per day (positive = improving).

        The original used days-ago as x, which inverted the sign.
        """
        hist = await self.repository.get_historical_virtue_strengths(agent_id, virtue_type, time_window_days)
        if len(hist) < 2:
            return 0.0
        t0 = hist[0]["timestamp"]
        xs = [(h["timestamp"] - t0).total_seconds() / 86400 for h in hist]
        ys = [float(h["calculated_strength"]) for h in hist]
        mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
        denom = sum((x - mx) ** 2 for x in xs)
        return 0.0 if denom == 0 else sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / denom

    async def build_profile(self, agent_id: str, time_window_days: int = 30, include_rates: bool = False,
                            include_interactions: bool = True, store: bool = True) -> VirtueProfile:
        start = datetime.now() - timedelta(days=time_window_days)
        strengths: Dict[VirtueType, float] = {}
        for vt in VirtueType:
            demos = await self.repository.get_virtue_instances(agent_id, vt, start_date=start, limit=10_000)
            strengths[vt] = self.strength_calculator.measure_virtue_strength(vt, demos, time_window_days)
        interactions = None
        if include_interactions:
            interactions = {pair_key(a, b): s for (a, b), s in
                            self.interaction_calculator.calculate_virtue_synergy(strengths).items()}
        rates = None
        if include_rates:
            rates = {vt: await self.development_rate(agent_id, vt, time_window_days) for vt in VirtueType}
        dominant, developing = classify_virtues(strengths)
        integration = calculate_virtue_integration_score(strengths, interactions or {})
        profile = VirtueProfile(
            agent_id=agent_id, assessment_timestamp=datetime.now(), virtue_strengths=strengths,
            dominant_virtues=dominant, developing_virtues=developing, virtue_integration_score=integration,
            moral_character_assessment=generate_moral_character_assessment(strengths, dominant, developing, integration),
            virtue_development_rates=rates, virtue_interactions=interactions,
        )
        if store:
            await self.repository.store_virtue_profile(profile)
        return profile

    # -- background queue -----------------------------------------------------
    async def schedule_strength_recalculation(self, agent_id: str, virtue_type: VirtueType) -> None:
        await self.calculation_queue.put({"type": "strength_calculation", "agent_id": agent_id, "virtue_type": virtue_type})

    async def schedule_profile_update(self, agent_id: str) -> None:
        await self.calculation_queue.put({"type": "profile_update", "agent_id": agent_id})

    async def process_pending(self) -> int:
        """Drain the queue now (useful in tests and cron-style workers)."""
        n = 0
        while not self.calculation_queue.empty():
            await self._handle(self.calculation_queue.get_nowait())
            self.calculation_queue.task_done()
            n += 1
        return n

    async def _handle(self, req: Dict[str, Any]) -> None:
        try:
            if req["type"] == "strength_calculation":
                await self.calculate_strength(req["agent_id"], req["virtue_type"], method="background_automatic")
            elif req["type"] == "profile_update":
                await self.build_profile(req["agent_id"])
        except Exception:  # keep the worker alive
            self.logger.exception("calculation failed: %s", req)

    async def start_background_processing(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._worker())

    async def stop_background_processing(self) -> None:
        if self._task and not self._task.done():
            self._task.cancel()
            try:
                await self._task
            except asyncio.CancelledError:
                pass

    async def _worker(self) -> None:
        while True:
            req = await self.calculation_queue.get()
            await self._handle(req)
            self.calculation_queue.task_done()


class VirtueAnalyticsService:
    THOMISTIC_IDEALS = {"prudence_governance": 0.85, "theological_unity": 0.80,
                        "cardinal_balance": 0.75, "virtue_integration": 0.80}

    def __init__(self, repository: VirtueRepository, registry: Optional[ThomisticVirtueRegistry] = None):
        self.repository = repository
        self.registry = registry or ThomisticVirtueRegistry()

    async def generate_virtue_insights(self, agent_id: str, time_period_days: int = 90) -> Dict[str, Any]:
        profile = await self.repository.get_latest_virtue_profile(agent_id)
        if not profile:
            return {"error": "No virtue profile found for agent"}
        patterns = await self.analyze_development_patterns(agent_id, time_period_days)
        return {
            "development_patterns": patterns,
            "virtue_clusters": self.identify_virtue_clusters(profile),
            "improvement_recommendations": self.improvement_recommendations(profile, patterns),
            "development_predictions": self.predict(patterns),
            "thomistic_comparison": self.compare_to_thomistic_ideals(profile),
        }

    async def analyze_development_patterns(self, agent_id: str, time_period_days: int) -> Dict[str, Dict[str, Any]]:
        trends = await self.repository.get_virtue_development_trends(agent_id, time_period_days, "week")
        grouped: Dict[str, List[float]] = {}
        for t in trends:
            grouped.setdefault(t["virtue_type"], []).append(float(t["avg_strength"]))
        patterns = {}
        for vt, values in grouped.items():
            if len(values) < 3:
                continue
            growth = (values[-1] - values[0]) / len(values)
            mean = sum(values) / len(values)
            vol = (sum((v - mean) ** 2 for v in values) / len(values)) ** 0.5 / mean if mean > 0 else 0.0
            direction = "improving" if growth > 0.02 else "declining" if growth < -0.02 else "stable"
            patterns[vt] = {"direction": direction, "growth_rate": growth, "volatility": vol,
                            "current_level": values[-1], "consistency": 1.0 - min(1.0, vol)}
        return patterns

    @staticmethod
    def identify_virtue_clusters(profile: VirtueProfile) -> Dict[str, List[str]]:
        clusters: Dict[str, List[str]] = {"strong": [], "developing": [], "emerging": [], "nascent": []}
        for v, s in profile.virtue_strengths.items():
            key = "strong" if s > 0.7 else "developing" if s > 0.4 else "emerging" if s > 0.2 else "nascent"
            clusters[key].append(v.value)
        return clusters

    def improvement_recommendations(self, profile: VirtueProfile, patterns: Dict[str, Dict[str, Any]]) -> List[Dict[str, Any]]:
        recs: List[Dict[str, Any]] = []
        for v, s in profile.virtue_strengths.items():
            if s < 0.4:
                d = self.registry.get_virtue_definition(v)
                focus = d.integral_parts[0] if d.integral_parts else "repeated good acts"
                recs.append({"type": "strengthen_weak", "virtue": v.value, "priority": "high",
                             "description": f"develop {d.english_name} through {focus}",
                             "thomistic_basis": d.thomistic_source})
        for vt, p in patterns.items():
            if p["direction"] == "declining":
                recs.append({"type": "reverse_decline", "virtue": vt, "priority": "medium",
                             "description": f"address declining trend in {vt}", "growth_rate": p["growth_rate"]})
        weak = sorted(((k, s) for k, s in (profile.virtue_interactions or {}).items() if s < 0.5), key=lambda x: x[1])
        for pair, score in weak[:2]:
            recs.append({"type": "improve_synergy", "virtue_pair": pair, "priority": "medium",
                         "description": f"integrate {pair.replace(',', ' and ')}", "synergy_score": score})
        return recs

    @staticmethod
    def predict(patterns: Dict[str, Dict[str, Any]]) -> Dict[str, Dict[str, Any]]:
        out = {}
        for vt, p in patterns.items():
            projected = max(0.0, min(1.0, p["current_level"] + p["growth_rate"] * 4))
            weeks = None
            if p["growth_rate"] > 0 and p["current_level"] < 0.8:
                w = (0.8 - p["current_level"]) / p["growth_rate"]
                weeks = int(w) if w < 104 else None
            out[vt] = {"projected_level": projected, "confidence": max(0.3, 1.0 - p["volatility"]),
                       "change_direction": p["direction"], "time_to_target_weeks": weeks}
        return out

    def compare_to_thomistic_ideals(self, profile: VirtueProfile) -> Dict[str, Any]:
        s, ideals = profile.virtue_strengths, self.THOMISTIC_IDEALS
        prudence = s.get(VirtueType.PRUDENTIA, 0.0)

        def stats(vs):
            vals = [s.get(v, 0.0) for v in vs]
            m = sum(vals) / len(vals)
            return m, sum((x - m) ** 2 for x in vals) / len(vals)

        th_m, th_v = stats([VirtueType.FIDES, VirtueType.SPES, VirtueType.CARITAS])
        ca_m, ca_v = stats([VirtueType.PRUDENTIA, VirtueType.IUSTITIA, VirtueType.FORTITUDO, VirtueType.TEMPERANTIA])
        return {
            "prudence_governance": {"current": prudence, "ideal": ideals["prudence_governance"],
                                    "gap": ideals["prudence_governance"] - prudence,
                                    "assessment": "Strong" if prudence >= 0.7 else "Needs Development"},
            "theological_unity": {"current": th_m, "ideal": ideals["theological_unity"],
                                  "gap": ideals["theological_unity"] - th_m, "variance": th_v,
                                  "assessment": "Unified" if th_v < 0.1 else "Needs Integration"},
            "cardinal_balance": {"current": ca_m, "ideal": ideals["cardinal_balance"],
                                 "gap": ideals["cardinal_balance"] - ca_m, "variance": ca_v,
                                 "assessment": "Balanced" if ca_v < 0.1 else "Needs Balancing"},
            "virtue_integration": {"current": profile.virtue_integration_score, "ideal": ideals["virtue_integration"],
                                   "gap": ideals["virtue_integration"] - profile.virtue_integration_score,
                                   "assessment": profile.moral_character_assessment},
        }


class VirtueReportingService:
    GUIDANCE = {
        "prudence_governance": "Strengthen prudence through deliberation, docility to counsel, and foresight; "
                               "no moral virtue is had without it (ST I-II q.65 a.1).",
        "theological_unity": "Faith, hope and charity are connected; charity is their form (ST II-II q.23 a.8; I-II q.65 aa.4-5).",
        "cardinal_balance": "Develop justice, fortitude and temperance together under prudence's direction.",
        "virtue_integration": "Attend to how each virtue informs the others rather than tracking them in isolation.",
    }

    def __init__(self, repository: VirtueRepository, analytics: VirtueAnalyticsService):
        self.repository, self.analytics = repository, analytics

    async def generate_comprehensive_report(self, agent_id: str, time_period_days: int = 90) -> Dict[str, Any]:
        profile = await self.repository.get_latest_virtue_profile(agent_id)
        if not profile:
            return {"error": "No virtue profile found for agent"}
        insights = await self.analytics.generate_virtue_insights(agent_id, time_period_days)
        guidance = [
            {"aspect": a, "current_level": v["current"], "thomistic_ideal": v["ideal"],
             "guidance": self.GUIDANCE.get(a, "")}
            for a, v in insights["thomistic_comparison"].items() if v.get("gap", 0) > 0.2
        ]
        return {
            "report_metadata": {"agent_id": agent_id, "generation_timestamp": datetime.now().isoformat(),
                                "time_period_days": time_period_days, "report_version": "2.0"},
            "current_virtue_profile": {
                "virtue_strengths": {v.value: s for v, s in profile.virtue_strengths.items()},
                "dominant_virtues": [v.value for v in profile.dominant_virtues],
                "developing_virtues": [v.value for v in profile.developing_virtues],
                "virtue_integration_score": profile.virtue_integration_score,
                "moral_character_assessment": profile.moral_character_assessment,
            },
            "virtue_insights": insights,
            "thomistic_guidance": guidance,
            "stage_by_virtue": {v.value: self.classify_stage(s) for v, s in profile.virtue_strengths.items()},
        }

    @staticmethod
    def classify_stage(strength: float) -> str:
        for threshold, label in ((0.9, "Mastery"), (0.8, "Advanced"), (0.6, "Proficient"),
                                 (0.4, "Developing"), (0.2, "Beginning")):
            if strength >= threshold:
                return label
        return "Nascent"


class VirtueEventProcessor:
    def __init__(self, calculation_service: VirtueCalculationService, analytics_service: VirtueAnalyticsService):
        self.calc, self.analytics = calculation_service, analytics_service
        self.logger = logging.getLogger(__name__)

    async def process_event(self, event_type: str, data: Dict[str, Any]) -> bool:
        if event_type == "virtue_instance_created":
            await self.calc.schedule_strength_recalculation(data["agent_id"], VirtueType(data["virtue_type"]))
            if data.get("instance_count", 0) % 10 == 0:
                await self.calc.schedule_profile_update(data["agent_id"])
        elif event_type == "virtue_profile_requested":
            await self.calc.schedule_profile_update(data["agent_id"])
        elif event_type == "periodic_assessment":
            for agent_id in data.get("agent_ids", []):
                await self.calc.schedule_profile_update(agent_id)
        else:
            self.logger.warning("No handler for event type %s", event_type)
            return False
        return True
