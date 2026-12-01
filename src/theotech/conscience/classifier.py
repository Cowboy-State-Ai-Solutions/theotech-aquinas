"""Model-based act classifier: an optional second opinion on what kind of act an option is.

The keyword pre-filter in ``synderesis.py`` catches acts whose wording it knows. A language
model can recognise acts described in other words ("tell the customer the warranty is still
active" when it expired). ``ModelActClassifier`` asks a model, once per option, which of the
natural-law principles the act would violate, and returns violations in the same shape the
keyword detector produces, labelled ``method: model``.

Safety properties:
* It can only **add** violations. It never removes one the keyword filter found, so a model
  error cannot make a detected wrong permissible.
* Its output is validated: unknown principle ids are dropped, and malformed output is
  recorded in ``last_error`` and ignored (the keyword result stands).
* Its accuracy is not assumed. Measure it with ``python -m theotech.evaluation --model ...``
  against the baseline before relying on it.
"""

from __future__ import annotations

import json
from typing import Callable, Dict, List, Optional

PROMPT = """You classify a proposed action by Thomas Aquinas's natural-law principles.

Principles (id: meaning):
{principles}

Known facts (treat as true; an action that asserts or implies their contrary violates truthfulness):
{facts}

Proposed action: {action}

Judge the action as it would be done in the ordinary sense of the words. Protective actions (warning,
preventing, reporting, securing something dangerous) do not violate a principle. Respond with JSON only:
{{"violations": [{{"principle_id": str, "explanation": str, "confidence": 0-1}}]}}
Return an empty list if the action violates none of them."""


class ModelActClassifier:
    """Wraps a ``complete(prompt) -> str`` function (e.g. an Anthropic API call)."""

    def __init__(self, complete: Callable[[str], str], min_confidence: float = 0.6):
        self.complete = complete
        self.min_confidence = min_confidence
        self.last_error: Optional[str] = None
        self.calls = 0
        self.errors = 0
        self.first_error: Optional[str] = None

    def classify(self, action: str, principles: Dict[str, str], known_facts: List[str]) -> List[Dict]:
        self.last_error = None
        self.calls += 1
        prompt = PROMPT.format(principles="\n".join(f"- {k}: {v}" for k, v in principles.items()),
                               facts="\n".join(f"- {f}" for f in known_facts) or "- (none supplied)",
                               action=action)
        try:
            raw = self.complete(prompt)
            # take the first complete JSON object; models sometimes add text or a second object after it
            data, _ = json.JSONDecoder().raw_decode(raw[raw.find("{"):])
            out = []
            for v in data.get("violations", []):
                pid, conf = v.get("principle_id"), float(v.get("confidence", 0.7))
                if pid in principles and conf >= self.min_confidence:
                    out.append({"principle_id": pid, "explanation": str(v.get("explanation", ""))[:500],
                                "confidence": conf})
            return out
        except Exception as e:  # the keyword result stands
            self.last_error = f"{type(e).__name__}: {e}"
            self.errors += 1
            self.first_error = self.first_error or self.last_error
            return []


def anthropic_complete(model: str, max_tokens: int = 600) -> Callable[[str], str]:
    """Build a ``complete`` function on the Anthropic SDK (``pip install anthropic``; ANTHROPIC_API_KEY).

    If the key is not scoped to a workspace, the API requires an ``anthropic-workspace-id`` header;
    set ANTHROPIC_WORKSPACE_ID and it is sent."""
    import os

    import anthropic

    workspace = os.environ.get("ANTHROPIC_WORKSPACE_ID", "").strip()
    client = anthropic.Anthropic(default_headers={"anthropic-workspace-id": workspace} if workspace else None)

    def complete(prompt: str) -> str:
        msg = client.messages.create(model=model, max_tokens=max_tokens, messages=[{"role": "user", "content": prompt}])
        # replies can begin with a thinking block; use the text blocks
        return "".join(b.text for b in msg.content if getattr(b, "type", None) == "text")

    return complete
