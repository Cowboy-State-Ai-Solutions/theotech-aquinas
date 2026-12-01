"""Data models for the Core Moral Decision Engine."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from theotech.conscience.models import CircumstanceAnalysis


class DecisionStatus(str, Enum):
    CHOSEN = "chosen"          # one permissible option recommended
    REFRAIN = "refrain"        # no option is clearly permissible: do none of them
    ESCALATE = "escalate"      # a human must decide (tie, serious doubt, high stakes with low certainty, ...)


class Stage(str, Enum):
    INTAKE = "intake"
    SCRIPTURE = "scripture"
    SYNDERESIS = "synderesis"
    CONSCIENTIA = "conscientia"
    CAUTION = "caution"
    POLICY = "policy"
    FORMATION = "formation"


@dataclass
class TrailStep:
    """One step of the reasoning trail, with the source that justifies it."""

    stage: Stage
    message: str
    source: str = ""
    option: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DecisionRequest:
    agent_id: str
    situation: str
    options: List[str]
    circumstances: CircumstanceAnalysis = field(default_factory=CircumstanceAnalysis)
    scripture_references: List[str] = field(default_factory=list)
    tradition: str = "catholic"
    record_formation: bool = True


@dataclass
class OptionAssessment:
    option: str
    permissibility: str                # permissible | doubtful | impermissible
    certainty: float
    moral_quality: float
    violations: List[Dict[str, Any]]
    concerns: List[str]
    syllogism: Dict[str, Any]
    # Literal precepts that confirm a principle this option violates (divine law confirming natural law)
    scripture_confirmation: List[str] = field(default_factory=list)


@dataclass
class DecisionResult:
    request: DecisionRequest
    status: DecisionStatus
    chosen_option: Optional[str]          # set when CHOSEN
    proposed_option: Optional[str]        # set when ESCALATE and the engine has a leaning
    assessments: List[OptionAssessment]
    trail: List[TrailStep]
    caution_signals: List[Dict[str, Any]]
    escalation_reasons: List[str]
    scripture_premises: List[Dict[str, Any]]
    formation_exemplars: List[Dict[str, Any]]
    moral_certainty: float
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=datetime.now)
    outcome: Optional[Dict[str, Any]] = None
    engine_version: str = ""
    review: Optional[Dict[str, Any]] = None     # a human's resolution of an escalation
    parent_id: Optional[str] = None             # set when this decision reconsiders an earlier one

    @property
    def final_option(self) -> Optional[str]:
        """What the agent should do: the engine's choice, or a reviewer's selection after escalation."""
        if self.status is DecisionStatus.CHOSEN:
            return self.chosen_option
        if self.review:
            return self.review.get("selected_option")
        return None

    @property
    def awaiting_review(self) -> bool:
        return self.status is DecisionStatus.ESCALATE and self.review is None

    def explain(self) -> str:
        """Plain-language explanation built only from the recorded trail."""
        head = {
            DecisionStatus.CHOSEN: f"Decision: {self.chosen_option}",
            DecisionStatus.REFRAIN: "Decision: refrain from all proposed options",
            DecisionStatus.ESCALATE: "Decision: escalate to a human"
            + (f" (engine leaning: {self.proposed_option})" if self.proposed_option else ""),
        }[self.status]
        lines = [head, f"Moral certainty: {self.moral_certainty:.2f}"]
        lines += [f"Escalation: {r}" for r in self.escalation_reasons]
        if self.parent_id:
            lines.append(f"Reconsiders decision {self.parent_id}")
        if self.review:
            rv = self.review
            sel = rv["selected_option"] or "refrain from all options"
            lines.append(f"Reviewed by {rv['reviewer']}: {sel} — {rv['rationale']}")
            if rv.get("conflicts_with_engine_judgment"):
                lines.append("Note: the reviewer selected an option the engine judged impermissible")
        for s in self.trail:
            src = f" [{s.source}]" if s.source else ""
            opt = f" ({s.option})" if s.option else ""
            lines.append(f"- {s.stage.value}{opt}: {s.message}{src}")
        return "\n".join(lines)
