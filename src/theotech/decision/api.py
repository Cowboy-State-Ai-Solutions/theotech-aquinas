"""HTTP API for the Core Moral Decision Engine."""

from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from theotech.conscience.models import CircumstanceAnalysis

from .engine import CoreMoralDecisionEngine
from .models import DecisionRequest, DecisionStatus
from .store import decision_to_dict


class CircumstancesIn(BaseModel):
    quis: Optional[str] = None
    quid: Optional[str] = None
    ubi: Optional[str] = None
    quando: Optional[str] = None
    cur: Optional[str] = None
    quomodo: Optional[str] = None
    quibus_auxiliis: Optional[str] = None
    known_facts: List[str] = Field(default_factory=list)
    aggravating_factors: List[str] = Field(default_factory=list)
    mitigating_factors: List[str] = Field(default_factory=list)
    urgency_level: float = Field(0.5, ge=0, le=1)
    certainty_level: float = Field(0.5, ge=0, le=1)
    stakes_level: float = Field(0.5, ge=0, le=1)
    complexity_score: float = Field(0.5, ge=0, le=1)


class DecisionIn(BaseModel):
    situation: str = Field(..., min_length=3, max_length=5000)
    options: List[str] = Field(..., min_length=1, max_length=20)
    circumstances: CircumstancesIn = Field(default_factory=CircumstancesIn)
    scripture_references: List[str] = Field(default_factory=list, max_length=20)
    tradition: str = "catholic"
    record_formation: bool = True


class ResolveIn(BaseModel):
    selected_option: Optional[str] = None          # None = refrain from all options
    rationale: str = Field(..., min_length=3, max_length=5000)


class ReconsiderIn(BaseModel):
    known_facts: List[str] = Field(default_factory=list, max_length=100)
    stakes_level: Optional[float] = Field(None, ge=0, le=1)
    certainty_level: Optional[float] = Field(None, ge=0, le=1)


class OutcomeIn(BaseModel):
    executed_option: str
    outcome_quality: float = Field(..., ge=0, le=1)
    note: str = ""


def create_app(engine: Optional[CoreMoralDecisionEngine] = None,
               api_keys: Optional[Dict[str, dict]] = None) -> FastAPI:
    engine = engine or CoreMoralDecisionEngine()
    keys = api_keys or {}
    app = FastAPI(title="TheoTech Core Moral Decision Engine")
    app.state.engine = engine
    security = HTTPBearer()

    async def agent(creds: HTTPAuthorizationCredentials = Depends(security)) -> dict:
        ctx = keys.get(creds.credentials)
        if ctx is None:
            raise HTTPException(401, "Invalid API key")
        return ctx

    def view(d) -> dict:
        out = decision_to_dict(d)
        out["explanation"] = d.explain()
        out["final_option"] = d.final_option
        out["awaiting_review"] = d.awaiting_review
        return out

    def reviewer_name(ctx: dict) -> str:
        if "review" not in ctx.get("permissions", []) and "admin" not in ctx.get("permissions", []):
            raise HTTPException(403, "Resolving an escalation requires the 'review' permission")
        return ctx.get("reviewer_name") or ctx["agent_id"]

    async def owned(decision_id: str, ctx: dict):
        d = await engine.store.get(decision_id)
        if d is None:
            raise HTTPException(404, "Decision not found")
        if d.request.agent_id != ctx["agent_id"] and "admin" not in ctx.get("permissions", []):
            raise HTTPException(403, "Insufficient permissions")
        return d

    @app.post("/api/v1/decisions", status_code=201)
    async def decide(body: DecisionIn, ctx: dict = Depends(agent)):
        req = DecisionRequest(ctx["agent_id"], body.situation, body.options,
                              CircumstanceAnalysis(**body.circumstances.model_dump()),
                              body.scripture_references, body.tradition, body.record_formation)
        try:
            d = await engine.decide(req)
        except ValueError as e:
            raise HTTPException(422, str(e))
        return view(d)

    @app.get("/api/v1/decisions")
    async def list_decisions(status: Optional[DecisionStatus] = None, awaiting_review: Optional[bool] = None,
                             ctx: dict = Depends(agent)):
        items = await engine.store.list_for_agent(ctx["agent_id"], status, awaiting_review)
        return [{"id": d.id, "status": d.status.value, "situation": d.request.situation,
                 "final_option": d.final_option, "awaiting_review": d.awaiting_review,
                 "created_at": d.created_at.isoformat()} for d in items]

    @app.get("/api/v1/decisions/{decision_id}")
    async def get_decision(decision_id: str, ctx: dict = Depends(agent)):
        return view(await owned(decision_id, ctx))

    @app.post("/api/v1/decisions/{decision_id}/resolve")
    async def resolve(decision_id: str, body: ResolveIn, ctx: dict = Depends(agent)):
        await owned(decision_id, ctx)
        try:
            d = await engine.resolve(decision_id, reviewer_name(ctx), body.selected_option, body.rationale)
        except ValueError as e:
            raise HTTPException(422, str(e))
        return view(d)

    @app.post("/api/v1/decisions/{decision_id}/reconsider", status_code=201)
    async def reconsider(decision_id: str, body: ReconsiderIn, ctx: dict = Depends(agent)):
        await owned(decision_id, ctx)
        updates = {k: v for k, v in body.model_dump().items() if k != "known_facts" and v is not None}
        try:
            d = await engine.reconsider(decision_id, reviewer_name(ctx), body.known_facts, **updates)
        except ValueError as e:
            raise HTTPException(422, str(e))
        return view(d)

    @app.post("/api/v1/decisions/{decision_id}/outcome")
    async def outcome(decision_id: str, body: OutcomeIn, ctx: dict = Depends(agent)):
        await owned(decision_id, ctx)
        try:
            d = await engine.record_outcome(decision_id, body.executed_option, body.outcome_quality, body.note)
        except ValueError as e:
            raise HTTPException(422, str(e))
        return {"decision_id": d.id, "outcome": d.outcome}

    @app.get("/api/v1/health")
    async def health():
        return {"status": "healthy"}

    return app
