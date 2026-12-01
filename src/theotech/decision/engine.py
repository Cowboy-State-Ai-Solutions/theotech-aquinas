"""Core Moral Decision Engine: one entry point over the three engines.

Pipeline (each stage writes to the reasoning trail):
  1. intake       validate and de-duplicate options
  2. scripture    literal precepts -> premises; exemplars -> formation (ST I q.1 a.10 ad 1)
  3. conscience   synderesis + conscientia judge every option (incl. claims vs known facts)
  4. caution      calibrated caution signals for the option the engine leans toward
  5. policy       choose, refrain, or escalate to a human (EscalationPolicy)
  6. formation    record the deliberation as an act of prudence; record formation event
Later, ``record_outcome`` records the act actually done. Virtues grow by acts
actually performed (ST I-II q.51 a.2), so act-virtues are recorded on outcome,
not at decision time.

Human review (v0.4.0): an escalated decision is closed by ``resolve`` (a named
reviewer selects an option, or refrains, with a rationale) or by
``reconsider`` (the reviewer supplies missing facts and the engine decides
again; the new decision links to the old one).
"""

from __future__ import annotations

import logging
from dataclasses import asdict, replace
from datetime import datetime
from typing import Any, Dict, List, Optional

from theotech import __version__
from theotech.conscience import (
    ConscienceFormationTracker,
    ConscientiaMoralProcessor,
    MoralAnxietyGenerator,
    MoralDoubtLevel,
    SynderesisEngine,
)
from theotech.conscience.claims import ClaimChecker
from theotech.scripture import SacredTextEngine, formation_exemplars, premise_candidates
from theotech.virtue import InMemoryVirtueRepository, VirtueInstance, VirtueRepository, VirtueType

from .models import DecisionRequest, DecisionResult, DecisionStatus, OptionAssessment, Stage, TrailStep
from .policy import EscalationPolicy
from .store import DecisionStore, InMemoryDecisionStore

# Which virtue an act in accordance with each principle exercises. Truth, piety and religion
# are parts of justice (ST II-II q.80); homicide and theft are treated as sins against justice (qq.64, 66).
PRINCIPLE_VIRTUE = {
    "truthfulness": VirtueType.IUSTITIA, "promise_keeping": VirtueType.IUSTITIA,
    "property_respect": VirtueType.IUSTITIA, "social_harmony": VirtueType.IUSTITIA,
    "innocent_not_harmed": VirtueType.IUSTITIA, "offspring_education": VirtueType.IUSTITIA,
    "divine_orientation": VirtueType.IUSTITIA, "life_preservation": VirtueType.FORTITUDO,
    "truth_pursuit": VirtueType.PRUDENTIA,
}


class CoreMoralDecisionEngine:
    def __init__(self, scripture: Optional[SacredTextEngine] = None,
                 claim_checker: Optional[ClaimChecker] = None,
                 virtue_repository: Optional[VirtueRepository] = None,
                 store: Optional[DecisionStore] = None,
                 policy: Optional[EscalationPolicy] = None,
                 allow_probabilism: bool = False,
                 act_classifier: Optional[Any] = None):
        self.scripture = scripture or SacredTextEngine()
        self.synderesis = SynderesisEngine(claim_checker=claim_checker, act_classifier=act_classifier)
        self.conscience = ConscientiaMoralProcessor(self.synderesis, allow_probabilism=allow_probabilism)
        self.caution = MoralAnxietyGenerator()
        self.virtues = virtue_repository or InMemoryVirtueRepository()
        self.formation = ConscienceFormationTracker()
        self.store = store or InMemoryDecisionStore()
        self.policy = policy or EscalationPolicy()
        self.logger = logging.getLogger(__name__)

    async def decide(self, req: DecisionRequest, parent_id: Optional[str] = None) -> DecisionResult:
        trail: List[TrailStep] = []
        c = req.circumstances

        # 1. intake
        options = list(dict.fromkeys(o.strip() for o in req.options if o and o.strip()))
        if not options:
            raise ValueError("At least one non-empty option is required")
        if len(options) < len(req.options):
            trail.append(TrailStep(Stage.INTAKE, "Removed empty or duplicate options"))
        trail.append(TrailStep(Stage.INTAKE, f"{len(options)} option(s); {len(c.known_facts)} known fact(s) supplied"))

        # 2. scripture
        premises: List[Dict[str, Any]] = []
        exemplars: List[Dict[str, Any]] = []
        for ref in req.scripture_references:
            interp = self.scripture.interpret(ref, tradition=req.tradition)
            for p in premise_candidates(interp):
                premises.append(asdict(p))
                trail.append(TrailStep(Stage.SCRIPTURE, f"Literal precept supports principle '{p.principle_id}': {p.summary}",
                                       source=f"{p.passage}; ST I q.1 a.10 ad 1"))
            for e in formation_exemplars(interp):
                exemplars.append({"virtue": e.virtue.value, "passage": e.passage, "sense": e.sense.value,
                                  "summary": e.summary, "usable_as_argument": e.usable_as_argument})
            spiritual = sum(len(v) for s, v in interp.readings.items() if s.is_spiritual)
            if spiritual:
                trail.append(TrailStep(Stage.SCRIPTURE, f"{spiritual} spiritual-sense reading(s) of {ref} inform formation "
                                       "only; not used as premises", source="ST I q.1 a.10 ad 1"))
            for n in interp.notes:
                if not n.startswith("No text:"):  # verse text is not used in the decision; omit text-lookup notes
                    trail.append(TrailStep(Stage.SCRIPTURE, n))
        supported = {p["principle_id"] for p in premises}
        if premises:
            trail.append(TrailStep(Stage.SCRIPTURE, "Scripture premises can raise the certainty of a judgment that an "
                                   "option violates the principle they teach; they never create a violation or "
                                   "permit an option"))

        # 3. conscience
        result = await self.conscience.process_moral_decision(req.agent_id, req.situation, options, c)
        assessments: List[OptionAssessment] = []
        for ev in result["moral_evaluations"].values():
            se, j = ev["synderesis_evaluation"], ev["moral_judgment"]
            assessments.append(OptionAssessment(ev["action"], j["permissibility"], j["certainty_level"], j["moral_quality"],
                                                se["violated_principles"], se["moral_concerns"], ev["moral_syllogism"]))
            for v in se["violated_principles"]:
                extra = " (also taught literally in Scripture)" if v["principle_id"] in supported else ""
                trail.append(TrailStep(Stage.SYNDERESIS, f"Violates '{v['principle_id']}': {v['description']}{extra}; "
                                       f"evidence: {', '.join(v['evidence'])}", source=v["thomistic_source"],
                                       option=ev["action"]))
            cc = se.get("claim_check") or {}
            if cc.get("result") == "no_contradiction_found":
                trail.append(TrailStep(Stage.SYNDERESIS, f"Assertion '{cc['assertion']}' checked against "
                                       f"{cc['facts_supplied']} supplied fact(s): no contradiction found (not the same as "
                                       "verified)", option=ev["action"]))
            elif cc.get("result") == "unchecked":
                trail.append(TrailStep(Stage.SYNDERESIS, f"Assertion '{cc['assertion']}' not checked: no facts supplied "
                                       "in known_facts", option=ev["action"]))
            trail.append(TrailStep(Stage.CONSCIENTIA, f"{ev['moral_syllogism']['conclusion']} (certainty {j['certainty_level']:.2f})",
                                   source="ST I q.79 a.13", option=ev["action"]))

        # 3b. divine law confirms natural law: the moral precepts of the Old Law belong to the natural law
        # (ST I-II q.100 a.1), and divine law was given so that judgment would be more certain (q.91 a.4).
        # A literal precept therefore raises the certainty of a judgment that an option violates the
        # principle it teaches. It never creates a violation and never makes an option permissible.
        if premises:
            by_principle: Dict[str, List[str]] = {}
            for p in premises:
                by_principle.setdefault(p["principle_id"], []).append(p["passage"])
            for a in assessments:
                confirmed = sorted({ps for v in a.violations for ps in by_principle.get(v["principle_id"], [])})
                if confirmed and a.permissibility in ("impermissible", "doubtful"):
                    before = a.certainty
                    a.scripture_confirmation = confirmed
                    a.certainty = round(min(0.95, a.certainty + 0.1), 4)
                    trail.append(TrailStep(Stage.SCRIPTURE, f"Judgment confirmed by divine law ({', '.join(confirmed)}): "
                                           f"certainty {before:.2f} -> {a.certainty:.2f}",
                                           source="ST I-II q.100 a.1; q.91 a.4", option=a.option))

        rec = result["recommended_action"]
        doubt: MoralDoubtLevel = result["doubt_level"]
        tie = rec == "UNDECIDED"
        leaning = None if rec in ("REFRAIN_FROM_ACTION", "UNDECIDED") else rec

        # 4. caution for the option the engine leans toward
        caution: List[Dict[str, Any]] = []
        max_caution = 0.0
        if leaning:
            ev = next(e for e in result["moral_evaluations"].values() if e["action"] == leaning)
            signals = await self.caution.generate_anxiety_for_situation(
                req.agent_id, {"decision_context": req.situation}, c, ev["synderesis_evaluation"], result)
            caution = [{"type": s.anxiety_type.value, "intensity": round(s.intensity_level, 3),
                        "scenario": s.triggering_scenario} for s in signals]
            max_caution = max((s.intensity_level for s in signals), default=0.0)
            for s in caution:
                trail.append(TrailStep(Stage.CAUTION, f"{s['type']} {s['intensity']:.2f}: {s['scenario']}", option=leaning))

        # 5. policy
        unchecked = bool(leaning) and any(
            "no known facts supplied" in m for a in assessments if a.option == leaning for m in a.concerns)
        reasons = self.policy.reasons(
            tie=tie, doubt=doubt, moral_certainty=result["moral_certainty"], max_caution=max_caution,
            stakes=c.stakes_level, circumstance_certainty=c.certainty_level, unchecked_assertion=unchecked,
            option_count=len(options))
        if rec == "REFRAIN_FROM_ACTION":
            status, chosen, proposed = DecisionStatus.REFRAIN, None, None
            reasons = []  # refusing every impermissible option needs no human sign-off
            trail.append(TrailStep(Stage.POLICY, result.get("refrain_reason", "No option is clearly permissible")))
        elif reasons:
            status, chosen, proposed = DecisionStatus.ESCALATE, None, leaning
            if tie:
                trail.append(TrailStep(Stage.POLICY, f"Tied options: {', '.join(result.get('tied_actions', []))}"))
            trail.append(TrailStep(Stage.POLICY, "Escalated to a human: " + "; ".join(reasons), source="ST II-II q.48 (docility)"))
        else:
            status, chosen, proposed = DecisionStatus.CHOSEN, leaning, None
            trail.append(TrailStep(Stage.POLICY, f"Chosen: {leaning}"))

        decision = DecisionResult(req, status, chosen, proposed, assessments, trail, caution, reasons, premises,
                                  exemplars, result["moral_certainty"], engine_version=__version__,
                                  parent_id=parent_id)

        # 6. formation: the deliberation itself is an act of prudence (counsel, judgment, command)
        if req.record_formation:
            await self.virtues.create_virtue_instance(req.agent_id, VirtueInstance(
                VirtueType.PRUDENTIA, f"Deliberated: {req.situation[:200]}",
                strength_measurement=round(min(1.0, result["moral_certainty"]), 3),
                confidence_level=0.6, contributing_factors={
                    "intellectus": min(1.0, sum(1 for s in trail if s.stage is Stage.SYNDERESIS) * 0.2 + 0.5),
                    "providentia": 0.5 + (0.3 if status is DecisionStatus.ESCALATE else 0.0),
                    "memoria": 0.5}, validation_sources=[f"decision:{decision.id}"]))
            self.formation.record_formation_event(req.agent_id, "moral_decision", req.situation,
                                                  result["formation_impact"])
            trail.append(TrailStep(Stage.FORMATION, "Deliberation recorded as an act of prudence",
                                   source="ST II-II q.47 a.8 (command is the chief act of prudence)"))
        await self.store.save(decision)
        return decision

    # -- human review -----------------------------------------------------------------------------
    async def resolve(self, decision_id: str, reviewer: str, selected_option: Optional[str], rationale: str) -> DecisionResult:
        """Close an escalated decision. ``selected_option=None`` means the reviewer chose to refrain.

        The reviewer has final authority over what is done, but the engine does not revise its own judgment:
        selecting an option it judged impermissible is recorded, flagged, and noted in the trail.
        """
        d = await self._get(decision_id)
        if d.status is not DecisionStatus.ESCALATE:
            raise ValueError(f"Only escalated decisions can be resolved (status is {d.status.value})")
        if d.review is not None:
            raise ValueError("Decision has already been resolved")
        if not reviewer.strip() or not rationale.strip():
            raise ValueError("A named reviewer and a rationale are required")
        assessment = None
        if selected_option is not None:
            assessment = next((a for a in d.assessments if a.option == selected_option), None)
            if assessment is None:
                raise ValueError("selected_option must be one of the decision's options (or None to refrain)")
        conflict = bool(assessment and assessment.permissibility == "impermissible")
        d.review = {"reviewer": reviewer, "selected_option": selected_option, "rationale": rationale,
                    "selected_permissibility": assessment.permissibility if assessment else None,
                    "agreed_with_engine_leaning": selected_option == d.proposed_option,
                    "conflicts_with_engine_judgment": conflict, "reviewed_at": datetime.now().isoformat()}
        msg = f"Resolved by {reviewer}: {selected_option or 'refrain from all options'}"
        if conflict:
            msg += " (the engine judged this option impermissible; its judgment is unchanged)"
        d.trail.append(TrailStep(Stage.POLICY, msg, source="ST II-II q.48 (docility)", option=selected_option))
        await self.store.save(d)
        return d

    async def reconsider(self, decision_id: str, reviewer: str, known_facts: Optional[List[str]] = None,
                         **circumstance_updates: Any) -> DecisionResult:
        """Decide again with facts or circumstances a reviewer supplies. Returns a new, linked decision;
        the original is closed with a review pointing to it."""
        old = await self._get(decision_id)
        if old.review is not None:
            raise ValueError("Decision has already been resolved")
        if not reviewer.strip():
            raise ValueError("A named reviewer is required")
        if not known_facts and not circumstance_updates:
            raise ValueError("Supply known_facts or circumstance updates to reconsider")
        c = old.request.circumstances
        facts = list(dict.fromkeys([*c.known_facts, *(known_facts or [])]))
        new_c = replace(c, known_facts=facts, **circumstance_updates)
        new_req = replace(old.request, circumstances=new_c)
        new = await self.decide(new_req, parent_id=old.id)
        old.review = {"reviewer": reviewer, "selected_option": None, "rationale": f"Reconsidered as decision {new.id}",
                      "reconsidered_as": new.id, "added_facts": list(known_facts or []),
                      "conflicts_with_engine_judgment": False, "reviewed_at": datetime.now().isoformat()}
        old.trail.append(TrailStep(Stage.POLICY, f"{reviewer} supplied more information; reconsidered as {new.id}"))
        await self.store.save(old)
        return new

    async def _get(self, decision_id: str) -> DecisionResult:
        d = await self.store.get(decision_id)
        if d is None:
            raise KeyError(decision_id)
        return d

    async def record_outcome(self, decision_id: str, executed_option: str, outcome_quality: float,
                             note: str = "") -> DecisionResult:
        """Record what was actually done. Habits grow by acts actually performed."""
        decision = await self._get(decision_id)
        if not 0.0 <= outcome_quality <= 1.0:
            raise ValueError("outcome_quality must be between 0 and 1")
        assessment = next((a for a in decision.assessments if a.option == executed_option), None)
        if assessment is None:
            raise ValueError("executed_option must be one of the decision's options")
        recorded: List[str] = []
        if assessment.permissibility == "permissible":
            # virtues exercised: those whose principles were in play for this option or a rejected rival
            in_play = {v["principle_id"] for a in decision.assessments for v in a.violations}
            virtues = {PRINCIPLE_VIRTUE[p] for p in in_play if p in PRINCIPLE_VIRTUE} or {VirtueType.PRUDENTIA}
            for vt in sorted(virtues, key=lambda v: v.value):
                await self.virtues.create_virtue_instance(decision.request.agent_id, VirtueInstance(
                    vt, f"Did: {executed_option[:200]}", strength_measurement=outcome_quality,
                    confidence_level=0.8, validation_sources=[f"decision:{decision_id}", "outcome"]))
                recorded.append(vt.value)
        decision.outcome = {"executed_option": executed_option, "outcome_quality": outcome_quality,
                            "followed_recommendation": executed_option == (decision.chosen_option or decision.proposed_option),
                            "matched_final_option": executed_option == decision.final_option,
                            "executed_permissibility": assessment.permissibility, "virtues_recorded": recorded,
                            "note": note}
        await self.store.save(decision)
        return decision
