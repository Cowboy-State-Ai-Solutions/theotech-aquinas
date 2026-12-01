"""Audit stores for decisions: in-memory (optional JSON-lines journal) and PostgreSQL.

The store protocol is async so a database store can be swapped in without
changing the engine. Every save is a full snapshot of the decision; the
PostgreSQL store also keeps an append-only history of every saved version.
"""

from __future__ import annotations

import json
from dataclasses import asdict, fields
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Dict, List, Optional, Protocol, Union

from theotech.conscience.models import CircumstanceAnalysis

from .models import DecisionRequest, DecisionResult, DecisionStatus, OptionAssessment, Stage, TrailStep


def to_jsonable(obj):
    if isinstance(obj, Enum):
        return obj.value
    if hasattr(obj, "isoformat"):
        return obj.isoformat()
    if isinstance(obj, dict):
        return {str(k.value if isinstance(k, Enum) else k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, set)):
        return [to_jsonable(v) for v in obj]
    return obj


def decision_to_dict(result: DecisionResult) -> dict:
    return to_jsonable(asdict(result))


def _known(cls, data: Dict[str, Any]) -> Dict[str, Any]:
    names = {f.name for f in fields(cls)}
    return {k: v for k, v in data.items() if k in names}


def decision_from_dict(d: Dict[str, Any]) -> DecisionResult:
    """Inverse of ``decision_to_dict`` (used by database stores and journal replay)."""
    req = dict(d["request"])
    circ = _known(CircumstanceAnalysis, dict(req.get("circumstances") or {}))
    if isinstance(circ.get("timestamp"), str):
        circ["timestamp"] = datetime.fromisoformat(circ["timestamp"])
    req["circumstances"] = CircumstanceAnalysis(**circ)
    data = _known(DecisionResult, dict(d))
    data["request"] = DecisionRequest(**_known(DecisionRequest, req))
    data["status"] = DecisionStatus(d["status"])
    data["assessments"] = [OptionAssessment(**_known(OptionAssessment, a)) for a in d["assessments"]]
    data["trail"] = [TrailStep(**{**_known(TrailStep, t), "stage": Stage(t["stage"])}) for t in d["trail"]]
    if isinstance(data.get("created_at"), str):
        data["created_at"] = datetime.fromisoformat(data["created_at"])
    return DecisionResult(**data)


class DecisionStore(Protocol):
    async def save(self, result: DecisionResult) -> None: ...
    async def get(self, decision_id: str) -> Optional[DecisionResult]: ...
    async def list_for_agent(self, agent_id: str, status: Optional[DecisionStatus] = None,
                             awaiting_review: Optional[bool] = None) -> List[DecisionResult]: ...
    async def list_all(self, status: Optional[DecisionStatus] = None, awaiting_review: Optional[bool] = None,
                       reviewed: Optional[bool] = None, limit: int = 200) -> List[DecisionResult]: ...


def _matches(r: DecisionResult, status: Optional[DecisionStatus], awaiting_review: Optional[bool]) -> bool:
    return (status is None or r.status is status) and (awaiting_review is None or r.awaiting_review == awaiting_review)


class InMemoryDecisionStore:
    def __init__(self, journal_path: Optional[Union[str, Path]] = None):
        """``journal_path``: optional JSON-lines file; every save (including outcome updates) is appended."""
        self._items: Dict[str, DecisionResult] = {}
        self.journal_path = Path(journal_path) if journal_path else None

    async def save(self, result: DecisionResult) -> None:
        self._items[result.id] = result
        if self.journal_path:
            with self.journal_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(decision_to_dict(result)) + "\n")

    async def get(self, decision_id: str) -> Optional[DecisionResult]:
        return self._items.get(decision_id)

    async def list_for_agent(self, agent_id: str, status: Optional[DecisionStatus] = None,
                             awaiting_review: Optional[bool] = None) -> List[DecisionResult]:
        return sorted((r for r in self._items.values()
                       if r.request.agent_id == agent_id and _matches(r, status, awaiting_review)),
                      key=lambda r: r.created_at)

    async def list_all(self, status: Optional[DecisionStatus] = None, awaiting_review: Optional[bool] = None,
                       reviewed: Optional[bool] = None, limit: int = 200) -> List[DecisionResult]:
        """All agents' decisions, newest first (for reviewers)."""
        items = [r for r in self._items.values() if _matches(r, status, awaiting_review)
                 and (reviewed is None or (r.review is not None) == reviewed)]
        return sorted(items, key=lambda r: r.created_at, reverse=True)[:limit]

    @classmethod
    def replay(cls, journal_path: Union[str, Path]) -> "InMemoryDecisionStore":
        """Rebuild a store from its journal; the last line for each decision wins."""
        store = cls(journal_path)
        for line in Path(journal_path).read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = decision_from_dict(json.loads(line))
                store._items[r.id] = r
        return store


class PostgresDecisionStore:
    """asyncpg-backed store. Schema: ``sql/decision_schema.sql``. Pass an ``asyncpg.Pool``."""

    def __init__(self, pool: Any):
        self.pool = pool

    async def save(self, result: DecisionResult) -> None:
        doc = json.dumps(decision_to_dict(result))
        async with self.pool.acquire() as conn:
            async with conn.transaction():
                await conn.execute(
                    """INSERT INTO moral_decisions (id, agent_id, status, chosen_option, awaiting_review, parent_id,
                                                     created_at, updated_at, document)
                       VALUES ($1, $2, $3, $4, $5, $6, $7, now(), $8::jsonb)
                       ON CONFLICT (id) DO UPDATE SET status = EXCLUDED.status,
                           chosen_option = EXCLUDED.chosen_option, awaiting_review = EXCLUDED.awaiting_review,
                           updated_at = now(), document = EXCLUDED.document""",
                    result.id, result.request.agent_id, result.status.value, result.chosen_option,
                    result.awaiting_review, result.parent_id, result.created_at, doc)
                await conn.execute("INSERT INTO moral_decision_history (decision_id, document) VALUES ($1, $2::jsonb)",
                                   result.id, doc)

    async def get(self, decision_id: str) -> Optional[DecisionResult]:
        async with self.pool.acquire() as conn:
            row = await conn.fetchrow("SELECT document FROM moral_decisions WHERE id = $1", decision_id)
        return decision_from_dict(json.loads(row["document"])) if row else None

    async def list_for_agent(self, agent_id: str, status: Optional[DecisionStatus] = None,
                             awaiting_review: Optional[bool] = None) -> List[DecisionResult]:
        conds, params = ["agent_id = $1"], [agent_id]
        if status is not None:
            params.append(status.value)
            conds.append(f"status = ${len(params)}")
        if awaiting_review is not None:
            params.append(awaiting_review)
            conds.append(f"awaiting_review = ${len(params)}")
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(f"SELECT document FROM moral_decisions WHERE {' AND '.join(conds)} "
                                    "ORDER BY created_at", *params)
        return [decision_from_dict(json.loads(r["document"])) for r in rows]

    async def list_all(self, status: Optional[DecisionStatus] = None, awaiting_review: Optional[bool] = None,
                       reviewed: Optional[bool] = None, limit: int = 200) -> List[DecisionResult]:
        conds, params = ["TRUE"], []
        if status is not None:
            params.append(status.value)
            conds.append(f"status = ${len(params)}")
        if awaiting_review is not None:
            params.append(awaiting_review)
            conds.append(f"awaiting_review = ${len(params)}")
        if reviewed is not None:
            # "review" is stored as a JSON object once reviewed, otherwise as JSON null
            conds.append("COALESCE(jsonb_typeof(document->'review'), 'null') " + ("= 'object'" if reviewed else "= 'null'"))
        params.append(max(1, min(int(limit), 1000)))
        async with self.pool.acquire() as conn:
            rows = await conn.fetch(f"SELECT document FROM moral_decisions WHERE {' AND '.join(conds)} "
                                    f"ORDER BY created_at DESC LIMIT ${len(params)}", *params)
        return [decision_from_dict(json.loads(r["document"])) for r in rows]

    async def history(self, decision_id: str) -> List[Dict[str, Any]]:
        async with self.pool.acquire() as conn:
            rows = await conn.fetch("SELECT saved_at, document FROM moral_decision_history WHERE decision_id = $1 "
                                    "ORDER BY id", decision_id)
        return [{"saved_at": r["saved_at"], **json.loads(r["document"])} for r in rows]
