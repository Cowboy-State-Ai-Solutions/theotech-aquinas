"""Hosted TheoTech app: the decision API plus the reviewer page, configured from environment variables.

Run locally or on Replit:  python -m theotech.webapp

Environment
-----------
THEOTECH_REVIEWERS   Required. Reviewer sign-ins, one per comma: ``Name Surname=key,Other Person=key2``.
                     Each reviewer can see and resolve every escalated decision.
THEOTECH_AGENTS      Optional. Agent keys that may submit decisions but not review: ``agent-id=key,...``.
DATABASE_URL         Optional PostgreSQL URL. Without it, decisions are kept in memory and appended to
                     ``THEOTECH_JOURNAL`` (default ``decisions.jsonl``), which is replayed on restart.
ANTHROPIC_API_KEY    Optional. With it, the model act classifier and claim checker are switched on.
THEOTECH_MODEL       Model id for that (default ``claude-sonnet-5-5``).
ANTHROPIC_WORKSPACE_ID  Optional, for keys that are not scoped to a workspace.
PORT                 Port to listen on (default 8000).

Keys are compared as given; generate long random ones (for example ``python -c "import secrets;
print(secrets.token_urlsafe(32))"``).
"""

from __future__ import annotations

import os
from pathlib import Path
from typing import Dict

from fastapi import FastAPI

from theotech.decision import CoreMoralDecisionEngine, InMemoryDecisionStore
from theotech.decision.api import create_app


def parse_pairs(value: str) -> Dict[str, str]:
    """``"Name=key,Other=key2"`` -> ``{"Name": "key", ...}``. Names may contain spaces."""
    out: Dict[str, str] = {}
    for part in (value or "").split(","):
        if "=" not in part:
            continue
        name, key = part.rsplit("=", 1)
        name, key = name.strip(), key.strip()
        if name and key:
            out[name] = key
    return out


def keys_from_env(env=os.environ) -> Dict[str, dict]:
    keys: Dict[str, dict] = {}
    for name, key in parse_pairs(env.get("THEOTECH_REVIEWERS", "")).items():
        keys[key] = {"agent_id": "reviewer:" + name.lower().replace(" ", "-"), "reviewer_name": name,
                     "permissions": ["review"]}
    for agent_id, key in parse_pairs(env.get("THEOTECH_AGENTS", "")).items():
        keys.setdefault(key, {"agent_id": agent_id, "permissions": []})
    for key in keys:
        if len(key) < 16:
            raise ValueError("Every key must be at least 16 characters long")
    return keys


def build_engine(env=os.environ, store=None) -> CoreMoralDecisionEngine:
    if store is None:
        journal = Path(env.get("THEOTECH_JOURNAL", "decisions.jsonl"))
        store = InMemoryDecisionStore.replay(journal) if journal.exists() else InMemoryDecisionStore(journal)
    checker = classifier = None
    model = None
    if env.get("ANTHROPIC_API_KEY"):
        from theotech.conscience import ModelActClassifier, ModelClaimChecker, anthropic_complete
        model = env.get("THEOTECH_MODEL", "claude-sonnet-5-5")
        complete = anthropic_complete(model)
        checker, classifier = ModelClaimChecker(complete), ModelActClassifier(complete)
    engine = CoreMoralDecisionEngine(store=store, claim_checker=checker, act_classifier=classifier)
    engine.model_label = model
    return engine


def create_web_app(env=os.environ) -> FastAPI:
    keys = keys_from_env(env)
    if not any("review" in v["permissions"] for v in keys.values()):
        raise SystemExit("Set THEOTECH_REVIEWERS, e.g. 'Jessica Weaver=<long random key>'")
    dsn = env.get("DATABASE_URL")
    if not dsn:
        return create_app(build_engine(env), keys)

    # PostgreSQL: the store gets its connection pool when the app starts
    import asyncpg

    from theotech.decision import PostgresDecisionStore

    store = PostgresDecisionStore(pool=None)
    app = create_app(build_engine(env, store), keys)

    @app.on_event("startup")
    async def _startup():
        store.pool = await asyncpg.create_pool(dsn, min_size=1, max_size=5)
        schema = Path(__file__).resolve().parent / "decision" / "decision_schema.sql"
        async with store.pool.acquire() as conn:
            await conn.execute(schema.read_text())

    @app.on_event("shutdown")
    async def _shutdown():
        if store.pool is not None:
            await store.pool.close()

    return app


def main() -> None:
    import uvicorn

    uvicorn.run(create_web_app(), host="0.0.0.0", port=int(os.environ.get("PORT", "8000")))


if __name__ == "__main__":
    main()
