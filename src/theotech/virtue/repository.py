"""Storage for virtue data.

The original spec constructed ``VirtueTrackingDatabaseService()`` with no
connection pool and wired it straight into every endpoint. Storage is now an
interface (``VirtueRepository``) with two implementations:

* ``InMemoryVirtueRepository`` - for tests, prototypes and Replit-style demos.
* ``PostgresVirtueRepository`` - asyncpg, matching ``sql/virtue_tracking_schema.sql``.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import replace
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Protocol

from .models import VirtueInstance, VirtueProfile, VirtueType


class VirtueRepository(Protocol):
    async def ensure_agent(self, agent_id: str, agent_name: str = "") -> None: ...
    async def create_virtue_instance(self, agent_id: str, inst: VirtueInstance) -> VirtueInstance: ...
    async def get_virtue_instances(
        self, agent_id: str, virtue_type: Optional[VirtueType] = None,
        start_date: Optional[datetime] = None, end_date: Optional[datetime] = None,
        min_strength: Optional[float] = None, limit: int = 100, offset: int = 0,
    ) -> List[VirtueInstance]: ...
    async def store_virtue_strength_calculation(
        self, agent_id: str, virtue_type: VirtueType, calculated_strength: float,
        contributing_instances: List[str], calculation_method: str, calculation_parameters: Dict[str, Any],
    ) -> str: ...
    async def store_virtue_profile(self, profile: VirtueProfile) -> str: ...
    async def get_latest_virtue_profile(self, agent_id: str) -> Optional[VirtueProfile]: ...
    async def get_virtue_development_trends(self, agent_id: str, time_period_days: int, granularity: str) -> List[Dict]: ...
    async def get_historical_virtue_strengths(self, agent_id: str, virtue_type: VirtueType, time_window_days: int) -> List[Dict]: ...
    async def get_system_metrics(self) -> Dict[str, Any]: ...


def _truncate(ts: datetime, granularity: str) -> datetime:
    if granularity == "day":
        return ts.replace(hour=0, minute=0, second=0, microsecond=0)
    if granularity == "month":
        return ts.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    start = ts - timedelta(days=ts.weekday())  # ISO week starts Monday, like date_trunc('week')
    return start.replace(hour=0, minute=0, second=0, microsecond=0)


class InMemoryVirtueRepository:
    def __init__(self) -> None:
        self.agents: Dict[str, str] = {}
        self.instances: Dict[str, List[VirtueInstance]] = {}
        self.calculations: List[Dict[str, Any]] = []
        self.profiles: Dict[str, List[VirtueProfile]] = {}

    async def ensure_agent(self, agent_id: str, agent_name: str = "") -> None:
        self.agents.setdefault(agent_id, agent_name or agent_id)

    async def create_virtue_instance(self, agent_id: str, inst: VirtueInstance) -> VirtueInstance:
        await self.ensure_agent(agent_id)
        self.instances.setdefault(agent_id, []).append(inst)
        return inst

    async def get_virtue_instances(self, agent_id, virtue_type=None, start_date=None, end_date=None,
                                   min_strength=None, limit=100, offset=0):
        rows = [
            i for i in self.instances.get(agent_id, [])
            if (virtue_type is None or i.virtue_type == VirtueType(virtue_type))
            and (start_date is None or i.timestamp >= start_date)
            and (end_date is None or i.timestamp <= end_date)
            and (min_strength is None or i.strength_measurement >= min_strength)
        ]
        rows.sort(key=lambda i: i.timestamp, reverse=True)
        return rows[offset: offset + limit]

    async def store_virtue_strength_calculation(self, agent_id, virtue_type, calculated_strength,
                                                contributing_instances, calculation_method, calculation_parameters):
        calc_id = str(uuid.uuid4())
        self.calculations.append({
            "id": calc_id, "agent_id": agent_id, "virtue_type": VirtueType(virtue_type).value,
            "calculation_timestamp": datetime.now(), "calculated_strength": calculated_strength,
            "contributing_instances": list(contributing_instances), "calculation_method": calculation_method,
            "calculation_parameters": dict(calculation_parameters),
        })
        return calc_id

    async def store_virtue_profile(self, profile: VirtueProfile) -> str:
        await self.ensure_agent(profile.agent_id)
        self.profiles.setdefault(profile.agent_id, []).append(replace(profile))
        return str(uuid.uuid4())

    async def get_latest_virtue_profile(self, agent_id):
        profiles = self.profiles.get(agent_id)
        return max(profiles, key=lambda p: p.assessment_timestamp) if profiles else None

    async def get_virtue_development_trends(self, agent_id, time_period_days, granularity):
        start = datetime.now() - timedelta(days=time_period_days)
        buckets: Dict[tuple, List[float]] = {}
        for c in self.calculations:
            if c["agent_id"] == agent_id and c["calculation_timestamp"] >= start:
                key = (c["virtue_type"], _truncate(c["calculation_timestamp"], granularity))
                buckets.setdefault(key, []).append(c["calculated_strength"])
        out = []
        for (vt, period), vals in sorted(buckets.items()):
            mean = sum(vals) / len(vals)
            var = (sum((v - mean) ** 2 for v in vals) / (len(vals) - 1)) ** 0.5 if len(vals) > 1 else None
            out.append({"virtue_type": vt, "period": period, "avg_strength": mean,
                        "measurement_count": len(vals), "strength_variance": var})
        return out

    async def get_historical_virtue_strengths(self, agent_id, virtue_type, time_window_days):
        start = datetime.now() - timedelta(days=time_window_days)
        return [
            {"timestamp": c["calculation_timestamp"], "calculated_strength": c["calculated_strength"],
             "calculation_method": c["calculation_method"]}
            for c in sorted(self.calculations, key=lambda c: c["calculation_timestamp"])
            if c["agent_id"] == agent_id and c["virtue_type"] == VirtueType(virtue_type).value
            and c["calculation_timestamp"] >= start
        ]

    async def get_system_metrics(self):
        return {
            "total_virtue_instances": sum(len(v) for v in self.instances.values()),
            "total_calculations": len(self.calculations),
            "active_agents": len(self.agents),
        }


class PostgresVirtueRepository:
    """asyncpg-backed repository. Pass an ``asyncpg.Pool``."""

    def __init__(self, pool: Any):
        self.pool = pool

    async def ensure_agent(self, agent_id: str, agent_name: str = "") -> None:
        async with self.pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO ai_agents (agent_id, agent_name) VALUES ($1, $2) ON CONFLICT (agent_id) DO NOTHING",
                agent_id, agent_name or agent_id,
            )

    async def create_virtue_instance(self, agent_id: str, inst: VirtueInstance) -> VirtueInstance:
        await self.ensure_agent(agent_id)
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                """INSERT INTO virtue_instances (id, agent_id, virtue_type, demonstration_context,
                       strength_measurement, confidence_level, timestamp, contributing_factors,
                       circumstantial_modifiers, validation_sources)
                   VALUES ($1,$2,$3,$4,$5,$6,$7,$8::jsonb,$9::jsonb,$10) RETURNING *""",
                uuid.UUID(inst.id), agent_id, inst.virtue_type.value, inst.demonstration_context,
                inst.strength_measurement, inst.confidence_level, inst.timestamp,
                json.dumps(inst.contributing_factors), json.dumps(inst.circumstantial_modifiers),
                inst.validation_sources,
            )
        return self._row_to_instance(row)

    async def get_virtue_instances(self, agent_id, virtue_type=None, start_date=None, end_date=None,
                                   min_strength=None, limit=100, offset=0):
        conds, params = ["agent_id = $1"], [agent_id]
        for clause, value in (("virtue_type = ${}", VirtueType(virtue_type).value if virtue_type else None),
                              ("timestamp >= ${}", start_date), ("timestamp <= ${}", end_date),
                              ("strength_measurement >= ${}", min_strength)):
            if value is not None:
                params.append(value)
                conds.append(clause.format(len(params)))
        params += [limit, offset]
        query = (f"SELECT * FROM virtue_instances WHERE {' AND '.join(conds)} "
                 f"ORDER BY timestamp DESC LIMIT ${len(params) - 1} OFFSET ${len(params)}")
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(query, *params)
        return [self._row_to_instance(r) for r in rows]

    async def store_virtue_strength_calculation(self, agent_id, virtue_type, calculated_strength,
                                                contributing_instances, calculation_method, calculation_parameters):
        calc_id = uuid.uuid4()
        async with self.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO virtue_strength_calculations (id, agent_id, virtue_type, calculation_timestamp,
                       calculated_strength, contributing_instances, calculation_method, calculation_parameters)
                   VALUES ($1,$2,$3,$4,$5,$6,$7,$8::jsonb)""",
                calc_id, agent_id, VirtueType(virtue_type).value, datetime.now(), round(calculated_strength, 3),
                [uuid.UUID(i) for i in contributing_instances], calculation_method, json.dumps(calculation_parameters),
            )
        return str(calc_id)

    async def store_virtue_profile(self, profile: VirtueProfile) -> str:
        await self.ensure_agent(profile.agent_id)
        pid = uuid.uuid4()
        async with self.pool.acquire() as conn:
            await conn.execute(
                """INSERT INTO virtue_profiles (id, agent_id, assessment_timestamp, virtue_strengths,
                       virtue_development_rates, virtue_interactions, dominant_virtues, developing_virtues,
                       virtue_integration_score, moral_character_assessment)
                   VALUES ($1,$2,$3,$4::jsonb,$5::jsonb,$6::jsonb,$7,$8,$9,$10)""",
                pid, profile.agent_id, profile.assessment_timestamp,
                json.dumps({k.value: v for k, v in profile.virtue_strengths.items()}),
                json.dumps({k.value: v for k, v in profile.virtue_development_rates.items()})
                if profile.virtue_development_rates else None,
                json.dumps(profile.virtue_interactions) if profile.virtue_interactions else None,
                [v.value for v in profile.dominant_virtues], [v.value for v in profile.developing_virtues],
                round(profile.virtue_integration_score, 3), profile.moral_character_assessment,
            )
        return str(pid)

    async def get_latest_virtue_profile(self, agent_id):
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT * FROM virtue_profiles WHERE agent_id = $1 ORDER BY assessment_timestamp DESC LIMIT 1", agent_id)
        return self._row_to_profile(row) if row else None

    async def get_virtue_development_trends(self, agent_id, time_period_days, granularity):
        trunc = {"day": "day", "week": "week", "month": "month"}.get(granularity, "week")
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                f"""SELECT virtue_type, date_trunc('{trunc}', calculation_timestamp) AS period,
                           AVG(calculated_strength)::float8 AS avg_strength, COUNT(*) AS measurement_count,
                           STDDEV(calculated_strength)::float8 AS strength_variance
                    FROM virtue_strength_calculations
                    WHERE agent_id = $1 AND calculation_timestamp >= $2
                    GROUP BY virtue_type, period ORDER BY virtue_type, period""",
                agent_id, datetime.now() - timedelta(days=time_period_days))
        return [dict(r) for r in rows]

    async def get_historical_virtue_strengths(self, agent_id, virtue_type, time_window_days):
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(
                """SELECT calculation_timestamp, calculated_strength::float8 AS s, calculation_method
                   FROM virtue_strength_calculations WHERE agent_id = $1 AND virtue_type = $2
                   AND calculation_timestamp >= $3 ORDER BY calculation_timestamp""",
                agent_id, VirtueType(virtue_type).value, datetime.now() - timedelta(days=time_window_days))
        return [{"timestamp": r["calculation_timestamp"], "calculated_strength": r["s"],
                 "calculation_method": r["calculation_method"]} for r in rows]

    async def get_system_metrics(self):
        async with self.pool.acquire() as conn:
            return {
                "total_virtue_instances": await conn.fetchval("SELECT COUNT(*) FROM virtue_instances"),
                "total_calculations": await conn.fetchval("SELECT COUNT(*) FROM virtue_strength_calculations"),
                "active_agents": await conn.fetchval("SELECT COUNT(*) FROM ai_agents WHERE is_active"),
            }

    @staticmethod
    def _json(value):
        if value is None:
            return {}
        return json.loads(value) if isinstance(value, str) else value

    def _row_to_instance(self, row) -> VirtueInstance:
        return VirtueInstance(
            id=str(row["id"]), virtue_type=VirtueType(row["virtue_type"]),
            demonstration_context=row["demonstration_context"],
            strength_measurement=float(row["strength_measurement"]), confidence_level=float(row["confidence_level"]),
            timestamp=row["timestamp"], contributing_factors=self._json(row["contributing_factors"]),
            circumstantial_modifiers=self._json(row["circumstantial_modifiers"]),
            validation_sources=list(row["validation_sources"] or []),
        )

    def _row_to_profile(self, row) -> VirtueProfile:
        rates = self._json(row["virtue_development_rates"]) or None
        return VirtueProfile(
            agent_id=row["agent_id"], assessment_timestamp=row["assessment_timestamp"],
            virtue_strengths={VirtueType(k): float(v) for k, v in self._json(row["virtue_strengths"]).items()},
            virtue_development_rates={VirtueType(k): float(v) for k, v in rates.items()} if rates else None,
            virtue_interactions=self._json(row["virtue_interactions"]) or None,
            dominant_virtues=[VirtueType(v) for v in (row["dominant_virtues"] or [])],
            developing_virtues=[VirtueType(v) for v in (row["developing_virtues"] or [])],
            virtue_integration_score=float(row["virtue_integration_score"]),
            moral_character_assessment=row["moral_character_assessment"],
        )
