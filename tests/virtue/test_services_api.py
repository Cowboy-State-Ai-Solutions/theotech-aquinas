from datetime import datetime, timedelta

import fakeredis.aioredis
import pytest
from fastapi.testclient import TestClient

from theotech.virtue import (
    PostgresVirtueRepository,
    VirtueAnalyticsService,
    VirtueCalculationService,
    VirtueEventProcessor,
    VirtueReportingService,
    VirtueType,
)
from theotech.virtue.api import create_app
from theotech.virtue.cache import VirtueCalculationCache
from theotech.virtue.integrations import VirtueIntegrationManager, WebhookIntegration, verify_signature
from tests.conftest import make_instance

KEYS = {"tok-a": {"agent_id": "agent-a", "permissions": ["read", "write"]},
        "tok-b": {"agent_id": "agent-b", "permissions": ["read", "write"]},
        "tok-admin": {"agent_id": "ops", "permissions": ["admin"]}}
H = lambda t: {"Authorization": f"Bearer {t}"}  # noqa: E731


async def seed(repo, agent="agent-a"):
    for vt in VirtueType:
        for d in range(1, 6):
            await repo.create_virtue_instance(agent, make_instance(vt, 0.6 + 0.05 * (d % 3), d))


async def test_calculation_profile_and_queue(repo):
    await seed(repo)
    calc = VirtueCalculationService(repo)
    r = await calc.calculate_strength("agent-a", VirtueType.PRUDENTIA)
    assert 0 < r["calculated_strength"] <= 1 and len(r["contributing_instances"]) == 5
    profile = await calc.build_profile("agent-a", include_rates=True)
    assert set(profile.virtue_strengths) == set(VirtueType)
    assert len(profile.virtue_interactions) == 55
    await calc.schedule_profile_update("agent-a")
    await calc.schedule_strength_recalculation("agent-a", VirtueType.FIDES)
    assert await calc.process_pending() == 2
    assert len(repo.profiles["agent-a"]) == 2


async def test_development_rate_sign(repo):
    calc = VirtueCalculationService(repo)
    base = datetime.now() - timedelta(days=10)
    for i, s in enumerate([0.3, 0.4, 0.5, 0.6]):
        repo.calculations.append({"agent_id": "x", "virtue_type": "iustitia", "calculated_strength": s,
                                  "calculation_timestamp": base + timedelta(days=i * 2),
                                  "calculation_method": "t", "contributing_instances": [],
                                  "calculation_parameters": {}})
    assert await calc.development_rate("x", VirtueType.IUSTITIA, 30) == pytest.approx(0.05)


async def test_insights_report_and_events(repo):
    await seed(repo)
    calc = VirtueCalculationService(repo)
    analytics = VirtueAnalyticsService(repo)
    assert "error" in await analytics.generate_virtue_insights("agent-a")
    await calc.build_profile("agent-a")
    insights = await analytics.generate_virtue_insights("agent-a")
    assert set(insights["thomistic_comparison"]) == {"prudence_governance", "theological_unity",
                                                     "cardinal_balance", "virtue_integration"}
    report = await VirtueReportingService(repo, analytics).generate_comprehensive_report("agent-a")
    assert set(report["stage_by_virtue"]) == {v.value for v in VirtueType}
    ep = VirtueEventProcessor(calc, analytics)
    assert await ep.process_event("virtue_instance_created", {"agent_id": "agent-a", "virtue_type": "spes",
                                                              "instance_count": 10})
    assert calc.calculation_queue.qsize() == 2
    assert not await ep.process_event("unknown", {})


def test_api_end_to_end():
    app = create_app(api_keys=KEYS)
    c = TestClient(app)
    assert c.get("/api/v1/health").status_code == 200
    assert c.get("/api/v1/virtue-instances", headers=H("bad")).status_code == 401
    body = {"virtue_type": "prudentia", "demonstration_context": "Paused to consult before acting",
            "strength_measurement": 0.8, "confidence_level": 0.9,
            "contributing_factors": {"memoria": 0.7, "providentia": 0.9}}
    r = c.post("/api/v1/virtue-instances", json=body, headers=H("tok-a"))
    assert r.status_code == 201 and r.json()["validation"]["is_valid"]
    bad = dict(body, contributing_factors={"memoria": 1.5})
    assert c.post("/api/v1/virtue-instances", json=bad, headers=H("tok-a")).status_code == 422
    assert len(c.get("/api/v1/virtue-instances", headers=H("tok-a")).json()) == 1
    s = c.post("/api/v1/virtue-strength/calculate", json={"agent_id": "agent-a", "virtue_type": "prudentia"},
               headers=H("tok-a"))
    assert s.status_code == 200 and 0 < s.json()["calculated_strength"] <= 1
    assert c.post("/api/v1/virtue-strength/calculate", json={"agent_id": "agent-a", "virtue_type": "prudentia"},
                  headers=H("tok-b")).status_code == 403
    p = c.post("/api/v1/virtue-profile/generate", json={"agent_id": "agent-a"}, headers=H("tok-a"))
    assert p.status_code == 200 and "thomistic_coherence_score" in p.json()
    assert c.get("/api/v1/virtue-report/agent-a", headers=H("tok-admin")).status_code == 200
    assert c.get("/api/v1/virtue-report/agent-b", headers=H("tok-b")).status_code == 404
    assert len(c.get("/api/v1/virtue-definitions").json()) == 11
    assert c.get("/api/v1/metrics", headers=H("tok-a")).status_code == 403
    assert c.get("/api/v1/metrics", headers=H("tok-admin")).json()["total_virtue_instances"] == 1


async def test_cache_roundtrip_and_invalidation():
    cache = VirtueCalculationCache(fakeredis.aioredis.FakeRedis())
    await cache.set_virtue_strength("agent-a", VirtueType.IUSTITIA, 30, 0.66)
    await cache.set_profile_json("agent-a", {"x": 1})
    await cache.set_virtue_strength("agent-b", VirtueType.IUSTITIA, 30, 0.5)
    assert await cache.get_virtue_strength("agent-a", VirtueType.IUSTITIA, 30) == 0.66
    assert await cache.invalidate_agent_cache("agent-a") == 2
    assert await cache.get_virtue_strength("agent-a", VirtueType.IUSTITIA, 30) is None
    assert await cache.get_virtue_strength("agent-b", VirtueType.IUSTITIA, 30) == 0.5


class _FakeResp:
    status = 204
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False


class _FakeSession:
    def __init__(self): self.sent = []
    def post(self, url, data, headers):
        self.sent.append((url, data, headers))
        return _FakeResp()
    async def close(self): pass


async def test_webhook_signature_verifiable_and_manager():
    session = _FakeSession()
    hook = WebhookIntegration(session_factory=lambda: session)
    mgr = VirtueIntegrationManager()
    await mgr.register_integration("hook", hook, {"webhook_url": "https://example.test/h", "secret_key": "s3"})
    assert await mgr.broadcast_virtue_event({"agent_id": "a", "strength": 0.7}) == {"hook": True}
    _, body, headers = session.sent[0]
    assert verify_signature("s3", body, headers["X-Virtue-Signature"])
    assert "secret_key" not in mgr.get_integration_status()["hook"]["config"]


@pytest.mark.postgres
async def test_postgres_repository_roundtrip(pg_pool):
    repo = PostgresVirtueRepository(pg_pool)
    await seed(repo)
    rows = await repo.get_virtue_instances("agent-a", VirtueType.PRUDENTIA, min_strength=0.6)
    assert len(rows) == 5 and rows[0].timestamp >= rows[-1].timestamp
    calc = VirtueCalculationService(repo)
    await calc.calculate_strength("agent-a", VirtueType.PRUDENTIA)
    profile = await calc.build_profile("agent-a", include_rates=True)
    latest = await repo.get_latest_virtue_profile("agent-a")
    assert latest.virtue_strengths[VirtueType.PRUDENTIA] == pytest.approx(
        profile.virtue_strengths[VirtueType.PRUDENTIA], abs=1e-6)
    trends = await repo.get_virtue_development_trends("agent-a", 30, "week")
    assert trends and trends[0]["measurement_count"] >= 1
    metrics = await repo.get_system_metrics()
    assert metrics["total_virtue_instances"] == 55
    async with pg_pool.acquire() as conn:
        assert await conn.fetchval("SELECT count(*) FROM virtue_tracking_audit") >= 56
