import os
import uuid
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from theotech.virtue import InMemoryVirtueRepository, ThomisticVirtueRegistry, VirtueInstance, VirtueType

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def registry():
    return ThomisticVirtueRegistry()


@pytest.fixture
def repo():
    return InMemoryVirtueRepository()


def make_instance(virtue=VirtueType.PRUDENTIA, strength=0.75, days_ago=1, **kw):
    return VirtueInstance(
        virtue_type=virtue,
        demonstration_context=kw.pop("context", "Weighed stakeholder interests before deciding"),
        strength_measurement=strength,
        confidence_level=kw.pop("confidence", 0.85),
        timestamp=datetime.now() - timedelta(days=days_ago),
        **kw,
    )


@pytest.fixture
async def pg_pool():
    """Fresh database per test, built from sql/virtue_tracking_schema.sql.

    Set THEOTECH_TEST_DSN to a server DSN (e.g. postgresql://postgres@localhost:5433/postgres).
    """
    dsn = os.environ.get("THEOTECH_TEST_DSN")
    if not dsn:
        pytest.skip("THEOTECH_TEST_DSN not set")
    asyncpg = pytest.importorskip("asyncpg")
    dbname = "tt_" + uuid.uuid4().hex[:10]
    admin = await asyncpg.connect(dsn)
    await admin.execute(f'CREATE DATABASE "{dbname}"')
    await admin.close()
    test_dsn = dsn.rsplit("/", 1)[0] + "/" + dbname
    conn = await asyncpg.connect(test_dsn)
    await conn.execute((ROOT / "sql" / "virtue_tracking_schema.sql").read_text())
    await conn.close()
    pool = await asyncpg.create_pool(test_dsn, min_size=1, max_size=4)
    yield pool
    await pool.close()
    admin = await asyncpg.connect(dsn)
    await admin.execute(f'DROP DATABASE "{dbname}"')
    await admin.close()
