"""Redis cache for virtue calculations.

Fixes vs. original spec:
* Used the synchronous ``redis.Redis`` client with ``await``; now expects
  ``redis.asyncio.Redis`` (or any client with async get/setex/scan_iter/delete).
* ``invalidate_agent_cache`` searched for ``*{agent_id}*`` but keys were MD5
  hashes, so nothing ever matched. Keys now embed the agent id.
* Pickle replaced with JSON (pickle from a shared cache is a code-execution risk).
"""

from __future__ import annotations

import hashlib
import json
import logging
from typing import Any, Dict, Optional

from .models import VirtueType


class VirtueCalculationCache:
    STRENGTH = "virtue:strength:"
    PROFILE = "virtue:profile:"

    def __init__(self, redis_client: Any, default_ttl: int = 3600):
        self.redis = redis_client
        self.default_ttl = default_ttl
        self.logger = logging.getLogger(__name__)

    @staticmethod
    def _key(prefix: str, agent_id: str, *parts: Any) -> str:
        suffix = hashlib.sha256(":".join(map(str, parts)).encode()).hexdigest()[:16] if parts else "current"
        return f"{prefix}{agent_id}:{suffix}"

    async def get_virtue_strength(self, agent_id: str, virtue_type: VirtueType, window: int) -> Optional[float]:
        try:
            raw = await self.redis.get(self._key(self.STRENGTH, agent_id, VirtueType(virtue_type).value, window))
            return json.loads(raw)["strength"] if raw else None
        except Exception as e:  # cache failures must never break calculations
            self.logger.warning("cache get failed: %s", e)
            return None

    async def set_virtue_strength(self, agent_id: str, virtue_type: VirtueType, window: int,
                                  strength: float, metadata: Optional[Dict] = None) -> None:
        try:
            await self.redis.setex(self._key(self.STRENGTH, agent_id, VirtueType(virtue_type).value, window),
                                   self.default_ttl, json.dumps({"strength": strength, "metadata": metadata or {}}))
        except Exception as e:
            self.logger.warning("cache set failed: %s", e)

    async def get_profile_json(self, agent_id: str) -> Optional[dict]:
        try:
            raw = await self.redis.get(self._key(self.PROFILE, agent_id))
            return json.loads(raw) if raw else None
        except Exception as e:
            self.logger.warning("cache get failed: %s", e)
            return None

    async def set_profile_json(self, agent_id: str, profile: dict, ttl: Optional[int] = None) -> None:
        try:
            await self.redis.setex(self._key(self.PROFILE, agent_id), ttl or self.default_ttl,
                                   json.dumps(profile, default=str))
        except Exception as e:
            self.logger.warning("cache set failed: %s", e)

    async def invalidate_agent_cache(self, agent_id: str) -> int:
        deleted = 0
        for prefix in (self.STRENGTH, self.PROFILE):
            async for key in self.redis.scan_iter(match=f"{prefix}{agent_id}:*"):
                deleted += await self.redis.delete(key)
        return deleted
