"""Integration manager and webhook integration.

Fixes vs. original spec:
* Webhook signature was computed over ``json.dumps(payload)`` while the body
  was re-serialised by aiohttp; receivers could not verify it. The exact signed
  bytes are now sent.
* Health checks of a webhook POSTed a fake event to the customer endpoint on
  every check; ``health_check`` now only reports session state.
* The AI-system, database and message-queue integrations in the original were
  thin wrappers over third-party clients with placeholder endpoints; they are
  not carried over. Implement ``VirtueIntegration`` for a real target.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
from datetime import datetime
from typing import Any, Dict, Optional, Protocol


class VirtueIntegration(Protocol):
    async def initialize_integration(self, config: Dict[str, Any]) -> bool: ...
    async def send_virtue_data(self, data: Dict[str, Any]) -> bool: ...
    async def health_check(self) -> Dict[str, Any]: ...


def sign_payload(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def verify_signature(secret: str, body: bytes, header: str) -> bool:
    return hmac.compare_digest(sign_payload(secret, body), header)


class WebhookIntegration:
    def __init__(self, session_factory: Any = None):
        self._session_factory = session_factory
        self.session = None
        self.webhook_url: Optional[str] = None
        self.secret_key: Optional[str] = None
        self.logger = logging.getLogger(__name__)

    async def initialize_integration(self, config: Dict[str, Any]) -> bool:
        self.webhook_url = config.get("webhook_url")
        self.secret_key = config.get("secret_key")
        if not self.webhook_url:
            return False
        if self._session_factory is None:
            import aiohttp  # optional dependency
            self._session_factory = lambda: aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30))
        self.session = self._session_factory()
        return True

    def build_request(self, data: Dict[str, Any]) -> tuple[bytes, Dict[str, str]]:
        body = json.dumps({"timestamp": datetime.now().isoformat(), "event_type": "virtue_data_update",
                           "data": data}, default=str).encode()
        headers = {"Content-Type": "application/json"}
        if self.secret_key:
            headers["X-Virtue-Signature"] = sign_payload(self.secret_key, body)
        return body, headers

    async def send_virtue_data(self, data: Dict[str, Any]) -> bool:
        if not self.session:
            return False
        body, headers = self.build_request(data)
        try:
            async with self.session.post(self.webhook_url, data=body, headers=headers) as resp:
                return 200 <= resp.status < 300
        except Exception as e:
            self.logger.error("webhook send failed: %s", e)
            return False

    async def health_check(self) -> Dict[str, Any]:
        return {"status": "healthy" if self.session else "unhealthy"}

    async def close(self) -> None:
        if self.session:
            await self.session.close()
            self.session = None


class VirtueIntegrationManager:
    def __init__(self) -> None:
        self.integrations: Dict[str, Dict[str, Any]] = {}
        self.logger = logging.getLogger(__name__)

    async def register_integration(self, name: str, integration: VirtueIntegration, config: Dict[str, Any]) -> None:
        if not await integration.initialize_integration(config):
            raise RuntimeError(f"Failed to initialize integration: {name}")
        self.integrations[name] = {"integration": integration, "config": config, "status": "active",
                                   "last_health_check": None}

    async def send_virtue_event(self, name: str, data: Dict[str, Any]) -> bool:
        info = self.integrations.get(name)
        if info is None:
            raise KeyError(f"Integration not found: {name}")
        if info["status"] != "active":
            return False
        ok = await info["integration"].send_virtue_data(data)
        if not ok:
            self.logger.error("send to %s failed", name)
        return ok

    async def broadcast_virtue_event(self, data: Dict[str, Any]) -> Dict[str, bool]:
        return {name: await self.send_virtue_event(name, data)
                for name, info in self.integrations.items() if info["status"] == "active"}

    async def run_health_checks(self) -> Dict[str, str]:
        for name, info in self.integrations.items():
            try:
                healthy = (await info["integration"].health_check()).get("status") == "healthy"
            except Exception:
                healthy = False
            info["status"] = "active" if healthy else "failed"
            info["last_health_check"] = datetime.now()
        return {n: i["status"] for n, i in self.integrations.items()}

    def get_integration_status(self) -> Dict[str, Any]:
        return {n: {"status": i["status"], "last_health_check": i["last_health_check"],
                    "config": {k: v for k, v in i["config"].items() if k not in ("secret_key", "api_key", "credentials")}}
                for n, i in self.integrations.items()}
