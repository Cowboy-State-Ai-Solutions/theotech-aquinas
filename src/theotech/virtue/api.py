"""FastAPI application for the Virtue Tracking Engine.

Fixes vs. original spec:
* App is built by ``create_app(repository, api_keys)`` - services are injected,
  not constructed with missing arguments inside each handler.
* Pydantic v2: ``field_validator`` and ``pattern=`` (``validator``/``regex=`` are removed).
* ``.dict()`` was called on dataclasses; replaced with explicit conversion.
* Authentication is a real (simple) API-key check instead of a stub that
  accepted any token as the same mock agent.
* ``HTTPException``s raised inside handlers are no longer swallowed and
  re-raised as 500s.
"""

from __future__ import annotations

from dataclasses import asdict
from datetime import datetime
from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, field_validator

from .models import VirtueCategory, VirtueInstance, VirtueType
from .registry import ThomisticVirtueRegistry
from .repository import InMemoryVirtueRepository, VirtueRepository
from .services import VirtueAnalyticsService, VirtueCalculationService, VirtueReportingService
from .validation import VirtueValidationService


class VirtueInstanceCreate(BaseModel):
    virtue_type: VirtueType
    demonstration_context: str = Field(..., min_length=10, max_length=5000)
    strength_measurement: float = Field(..., ge=0.0, le=1.0)
    confidence_level: float = Field(..., ge=0.0, le=1.0)
    contributing_factors: Dict[str, float] = Field(default_factory=dict)
    circumstantial_modifiers: Dict[str, float] = Field(default_factory=dict)
    validation_sources: List[str] = Field(default_factory=list)

    @field_validator("contributing_factors", "circumstantial_modifiers")
    @classmethod
    def _bounded(cls, v: Dict[str, float]) -> Dict[str, float]:
        for key, value in v.items():
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"factor '{key}' must be between 0.0 and 1.0")
        return v


class VirtueInstanceResponse(BaseModel):
    id: str
    virtue_type: VirtueType
    demonstration_context: str
    strength_measurement: float
    confidence_level: float
    timestamp: datetime
    contributing_factors: Dict[str, float]
    circumstantial_modifiers: Dict[str, float]
    validation_sources: List[str]
    validation: Optional[dict] = None


class VirtueStrengthRequest(BaseModel):
    agent_id: str
    virtue_type: VirtueType
    time_window_days: int = Field(default=30, ge=1, le=365)
    calculation_method: str = "thomistic_standard"


class VirtueStrengthResponse(BaseModel):
    agent_id: str
    virtue_type: VirtueType
    calculated_strength: float
    calculation_timestamp: datetime
    calculation_method: str
    contributing_instances: List[str]
    habit_strength_component: float
    quality_component: float
    consistency_component: float
    virtue_specific_adjustment: float
    is_behavioural_analogue: bool


class VirtueProfileRequest(BaseModel):
    agent_id: str
    include_development_rates: bool = True
    include_virtue_interactions: bool = True
    time_window_days: int = Field(default=90, ge=7, le=730)
    assessment_depth: str = Field(default="comprehensive", pattern="^(basic|standard|comprehensive)$")


class VirtueProfileResponse(BaseModel):
    agent_id: str
    assessment_timestamp: datetime
    virtue_strengths: Dict[VirtueType, float]
    virtue_development_rates: Optional[Dict[VirtueType, float]]
    virtue_interactions: Optional[Dict[str, float]]
    dominant_virtues: List[VirtueType]
    developing_virtues: List[VirtueType]
    virtue_integration_score: float
    moral_character_assessment: str
    thomistic_coherence_score: float
    validation_warnings: List[str]


def _instance_response(inst: VirtueInstance, validation: Optional[dict] = None) -> VirtueInstanceResponse:
    data = asdict(inst)
    return VirtueInstanceResponse(**data, validation=validation)


def create_app(repository: Optional[VirtueRepository] = None,
               api_keys: Optional[Dict[str, dict]] = None) -> FastAPI:
    """Build the app.

    ``api_keys`` maps bearer token -> {"agent_id": str, "permissions": [..]}.
    A permission of "admin" grants access to every agent.
    """
    repo = repository or InMemoryVirtueRepository()
    keys = api_keys or {}
    registry = ThomisticVirtueRegistry()
    calc = VirtueCalculationService(repo, registry)
    analytics = VirtueAnalyticsService(repo, registry)
    reporting = VirtueReportingService(repo, analytics)
    validator = VirtueValidationService(registry)

    app = FastAPI(title="TheoTech Virtue Tracking Engine", version="0.2.0")
    app.state.repository, app.state.calculation_service = repo, calc
    security = HTTPBearer()

    async def current_agent(creds: HTTPAuthorizationCredentials = Depends(security)) -> dict:
        ctx = keys.get(creds.credentials)
        if ctx is None:
            raise HTTPException(status_code=401, detail="Invalid API key")
        return ctx

    def authorize(agent_id: str, ctx: dict) -> None:
        if agent_id != ctx["agent_id"] and "admin" not in ctx.get("permissions", []):
            raise HTTPException(status_code=403, detail="Insufficient permissions")

    @app.post("/api/v1/virtue-instances", response_model=VirtueInstanceResponse, status_code=201)
    async def create_virtue_instance(body: VirtueInstanceCreate, ctx: dict = Depends(current_agent)):
        inst = VirtueInstance(**body.model_dump())
        validation = await validator.validate_virtue_instance(inst)
        stored = await repo.create_virtue_instance(ctx["agent_id"], inst)
        await calc.schedule_strength_recalculation(ctx["agent_id"], inst.virtue_type)
        return _instance_response(stored, validation)

    @app.get("/api/v1/virtue-instances", response_model=List[VirtueInstanceResponse])
    async def list_virtue_instances(
        virtue_type: Optional[VirtueType] = None, start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None, min_strength: Optional[float] = Query(None, ge=0.0, le=1.0),
        limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0),
        ctx: dict = Depends(current_agent),
    ):
        rows = await repo.get_virtue_instances(ctx["agent_id"], virtue_type, start_date, end_date,
                                               min_strength, limit, offset)
        return [_instance_response(r) for r in rows]

    @app.post("/api/v1/virtue-strength/calculate", response_model=VirtueStrengthResponse)
    async def calculate_strength(req: VirtueStrengthRequest, ctx: dict = Depends(current_agent)):
        authorize(req.agent_id, ctx)
        r = await calc.calculate_strength(req.agent_id, req.virtue_type, req.time_window_days, req.calculation_method)
        definition = registry.get_virtue_definition(req.virtue_type)
        return VirtueStrengthResponse(
            agent_id=req.agent_id, virtue_type=req.virtue_type, calculated_strength=r["calculated_strength"],
            calculation_timestamp=datetime.now(), calculation_method=req.calculation_method,
            contributing_instances=r["contributing_instances"],
            habit_strength_component=r["habit_strength_component"], quality_component=r["quality_component"],
            consistency_component=r["consistency_component"],
            virtue_specific_adjustment=r["virtue_specific_adjustment"],
            is_behavioural_analogue=definition.acquisition.value == "infused",
        )

    @app.post("/api/v1/virtue-profile/generate", response_model=VirtueProfileResponse)
    async def generate_profile(req: VirtueProfileRequest, ctx: dict = Depends(current_agent)):
        authorize(req.agent_id, ctx)
        profile = await calc.build_profile(req.agent_id, req.time_window_days, req.include_development_rates,
                                           req.include_virtue_interactions)
        validation = await validator.validate_virtue_profile(profile)
        return VirtueProfileResponse(
            **{k: v for k, v in asdict(profile).items()},
            thomistic_coherence_score=validation["thomistic_coherence_score"],
            validation_warnings=validation["warnings"],
        )

    @app.get("/api/v1/virtue-insights/{agent_id}")
    async def insights(agent_id: str, time_period_days: int = Query(90, ge=7, le=365),
                       ctx: dict = Depends(current_agent)):
        authorize(agent_id, ctx)
        result = await analytics.generate_virtue_insights(agent_id, time_period_days)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    @app.get("/api/v1/virtue-report/{agent_id}")
    async def report(agent_id: str, ctx: dict = Depends(current_agent)):
        authorize(agent_id, ctx)
        result = await reporting.generate_comprehensive_report(agent_id)
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        return result

    @app.get("/api/v1/virtue-trends/{agent_id}")
    async def trends(agent_id: str, time_period_days: int = Query(90, ge=7, le=365),
                     granularity: str = Query("week", pattern="^(day|week|month)$"),
                     ctx: dict = Depends(current_agent)):
        authorize(agent_id, ctx)
        rows = await repo.get_virtue_development_trends(agent_id, time_period_days, granularity)
        return {"agent_id": agent_id, "granularity": granularity, "trends": rows}

    @app.get("/api/v1/virtue-definitions")
    async def definitions(category: Optional[VirtueCategory] = None):
        out = []
        for vt, d in registry.virtue_definitions.items():
            if category is None or d.category == category:
                item = asdict(d)
                item["virtue_type"] = vt.value
                out.append(item)
        return out

    @app.get("/api/v1/virtue-relationships")
    async def relationships(virtue_type: Optional[VirtueType] = None):
        return [asdict(r) for r in registry.virtue_hierarchy.relationships
                if virtue_type is None or virtue_type in (r.primary_virtue, r.secondary_virtue)]

    @app.get("/api/v1/health")
    async def health():
        return {"status": "healthy", "timestamp": datetime.now().isoformat(), "version": "0.2.0"}

    @app.get("/api/v1/metrics")
    async def metrics(ctx: dict = Depends(current_agent)):
        if "admin" not in ctx.get("permissions", []):
            raise HTTPException(status_code=403, detail="Admin access required")
        return await repo.get_system_metrics()

    return app
