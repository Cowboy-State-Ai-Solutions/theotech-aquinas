"""Hermeneutical rules, each tied to its source, enforced on every interpretation."""

from __future__ import annotations

from typing import Iterable, List, Optional, Set

from .canon import Testament
from .models import FourfoldInterpretation, ProvenanceKind, Reading, RuleViolation, Sense

CHRISTIAN_TRADITIONS = {"catholic", "christian", "orthodox", "protestant"}

RULES = {
    "R1_founded_on_literal": "All the senses are founded on the literal (ST I q.1 a.10 ad 1).",
    "R2_allegory_old_to_new": "Allegory: things of the Old Law signify things of the New Law (ST I q.1 a.10).",
    "R3_argument_only_from_literal": "Argument may be drawn only from the literal sense (ST I q.1 a.10 ad 1).",
    "R4_provenance_required": "Every reading must name its source.",
    "R5_model_output_is_proposal": "AI-generated readings are proposals, never presented as teaching.",
    "R6_tradition_scope": "The fourfold sense is a Christian hermeneutic; texts of other traditions are read "
                          "literally on their own terms and are not given Christological spiritual senses.",
    "R7_known_identifiers": "Virtues and principles attached to readings must exist in the engines' registries.",
    "R8_consistent_versification": "References in one interpretation must use one versification.",
}


def validate(interp: FourfoldInterpretation, known_virtues: Optional[Set[str]] = None,
             known_principles: Optional[Set[str]] = None) -> List[RuleViolation]:
    v: List[RuleViolation] = []
    all_readings: List[Reading] = [r for rs in interp.readings.values() for r in rs]
    literal_ids = {r.id for r in interp.readings.get(Sense.LITERAL, [])}
    christian = interp.passage.tradition.lower() in CHRISTIAN_TRADITIONS

    for r in all_readings:
        if not r.provenance:
            v.append(RuleViolation("R4_provenance_required", r.id, "Reading has no provenance"))
        if r.sense.is_spiritual:
            if not christian:
                v.append(RuleViolation("R6_tradition_scope", r.id,
                                       f"{r.sense.value} sense applied to a text of tradition '{interp.passage.tradition}'"))
            if r.founded_on not in literal_ids:
                v.append(RuleViolation("R1_founded_on_literal", r.id,
                                       f"{r.sense.value} reading is not founded on a literal reading of this passage"))
            if r.principles:
                v.append(RuleViolation("R3_argument_only_from_literal", r.id,
                                       "Principles attached to a spiritual reading may inform formation but cannot "
                                       "serve as an argument's premise", severity="warning"))
        if r.sense is Sense.ALLEGORICAL:
            if r.passage.testament is not Testament.OLD:
                v.append(RuleViolation("R2_allegory_old_to_new", r.id, "Allegorical reading of a New Testament passage"))
            if not r.fulfilled_in or any(f.testament is not Testament.NEW for f in r.fulfilled_in):
                v.append(RuleViolation("R2_allegory_old_to_new", r.id, "Allegory must point to New Testament realities"))
        if any(p.kind is ProvenanceKind.MODEL_GENERATED for p in r.provenance) and not r.trusted:
            v.append(RuleViolation("R5_model_output_is_proposal", r.id, "Unverified AI-generated reading",
                                   severity="warning"))
        if known_virtues is not None:
            for name in set(r.virtues) - known_virtues:
                v.append(RuleViolation("R7_known_identifiers", r.id, f"Unknown virtue '{name}'"))
        if known_principles is not None:
            for name in set(r.principles) - known_principles:
                v.append(RuleViolation("R7_known_identifiers", r.id, f"Unknown principle '{name}'"))

    systems = {interp.passage.reference.versification} | {r.passage.versification for r in all_readings}
    if len(systems) > 1:
        v.append(RuleViolation("R8_consistent_versification", "*", f"Mixed versification: {sorted(s.value for s in systems)}",
                               severity="warning"))
    return v


def describe(rule_ids: Iterable[str]) -> List[str]:
    return [f"{r}: {RULES[r]}" for r in rule_ids]
