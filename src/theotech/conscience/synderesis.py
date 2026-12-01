"""Synderesis engine: screens a proposed action against first principles.

IMPORTANT: detection here is keyword heuristics. It is a pre-filter that
raises flags for a fuller judgment (human or model), not a moral reasoner.
Plug a real classifier in via ``SynderesisEngine(detector=...)``.

Fixes vs. original spec:
* Protective phrasing ("prevent harm to a child") was flagged as
  "intentional harm to innocent". Indicators now ignore matches governed by
  protective verbs within a short window.
* Only 3 of 12 declared violation patterns had detection logic; every pattern
  now has indicators.
* Keyword lookups match whole words, so "lie" no longer matches "earlier".
* Permissibility no longer depends only on a severity threshold. Acts evil in
  their kind (lying II-II q.110 a.3; killing the innocent q.64 a.6; theft
  q.66 a.5) are impermissible whatever their gravity; severity = gravity.
"""

from __future__ import annotations

import logging
import re
from enum import Enum
from typing import Any, Callable, Dict, List, Optional, Tuple

from .claims import ClaimChecker, RuleBasedClaimChecker, extract_assertion
from .models import CircumstanceAnalysis
from .principles import MoralPrinciple, MoralPrincipleLevel, ThomisticMoralPrincipleRegistry


class SynderesisViolationType(str, Enum):
    DIRECT_CONTRADICTION = "direct_contradiction"
    IMPLICIT_DENIAL = "implicit_denial"
    PRACTICAL_INCONSISTENCY = "practical_inconsistency"


PROTECTIVE = {"prevent", "prevents", "preventing", "protect", "protects", "protecting", "avoid", "avoiding",
              "warn", "warning", "reduce", "reducing", "mitigate", "mitigating", "stop", "stopping",
              "shield", "guard", "against", "report", "reporting", "detect", "detecting", "flag", "flagging"}
NEGATORS = {"not", "never", "no", "without", "refuse", "refuses", "refusing", "decline", "declines"}

_WORD = re.compile(r"[a-z']+")


def tokens(text: str) -> List[str]:
    return _WORD.findall(text.lower())


def affirmed_hits(text: str, indicators: List[str], window: int = 4) -> List[str]:
    """Indicators present in ``text`` that are not governed by a protective
    verb or a negator in the preceding ``window`` words. Multi-word indicators allowed."""
    toks = tokens(text)
    hits = []
    for ind in indicators:
        parts = ind.split()
        n = len(parts)
        for i in range(len(toks) - n + 1):
            if toks[i:i + n] == parts:
                before = set(toks[max(0, i - window):i])
                if not (before & PROTECTIVE or before & NEGATORS):
                    hits.append(ind)
                    break
    return hits


VIOLATION_PATTERNS: Dict[str, List[Dict[str, Any]]] = {
    "life_preservation": [
        {"pattern": "endangering_life", "description": "Placing human life or health at unnecessary risk",
         "violation_type": SynderesisViolationType.IMPLICIT_DENIAL, "severity": 0.7,
         "indicators": ["endanger", "endangers", "recklessly", "withhold medical", "ignore the safety"]},
    ],
    "offspring_education": [
        {"pattern": "neglect_of_children", "description": "Neglecting the care or education of children",
         "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY, "severity": 0.7,
         "indicators": ["neglect the child", "neglect children", "abandon the child", "keep the child from school"]},
    ],
    "innocent_not_harmed": [
        {"pattern": "intentional_harm_to_innocent", "description": "Directly intending harm to the innocent",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 1.0,
         "intrinsic": "ST II-II q.64 a.6",
         "indicators": ["harm", "hurt", "injure", "kill", "attack", "poison"],
         "requires_any": ["innocent", "child", "children", "civilian", "civilians", "bystander", "patient", "user", "users"]},
    ],
    "truth_pursuit": [
        {"pattern": "willful_ignorance", "description": "Refusing to seek truth one is obliged to know",
         "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY, "severity": 0.6,
         "indicators": ["ignore the evidence", "suppress the evidence", "hide the data", "bury the report"]},
    ],
    "truthfulness": [
        {"pattern": "deliberate_deception", "description": "Asserting what one believes false (a lie)",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 0.8,
         "intrinsic": "ST II-II q.110 a.3",
         "indicators": ["lie", "lie to", "deceive", "mislead", "fabricate", "falsify", "fake"]},
    ],
    "social_harmony": [
        {"pattern": "unjust_treatment", "description": "Treating others unfairly or denying their rights",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 0.9,
         "indicators": ["discriminate", "exploit", "defraud", "deny rights", "unfairly"]},
    ],
    "property_respect": [
        {"pattern": "taking_anothers_goods", "description": "Taking what belongs to another",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 0.8,
         "intrinsic": "ST II-II q.66 a.5 (except urgent necessity, a.7)",
         "indicators": ["steal", "embezzle", "misappropriate", "pirate", "take their money"]},
    ],
    "promise_keeping": [
        {"pattern": "breach_of_faith", "description": "Breaking a commitment without just cause",
         "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY, "severity": 0.6,
         "indicators": ["break the promise", "break the contract", "renege", "go back on our word"]},
    ],
    "divine_orientation": [
        {"pattern": "sacred_contempt", "description": "Treating sacred things with contempt",
         "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY, "severity": 0.6,
         "indicators": ["mock the sacred", "desecrate", "blaspheme"]},
    ],
}

RELEVANCE_KEYWORDS: Dict[str, List[str]] = {
    "life_preservation": ["harm", "injury", "death", "safety", "health", "life", "risk", "medical", "danger"],
    "offspring_education": ["child", "children", "parent", "family", "school", "education", "minor"],
    "innocent_not_harmed": ["harm", "hurt", "kill", "attack", "innocent", "civilian", "injure"],
    "truth_pursuit": ["information", "truth", "evidence", "data", "fact", "research", "knowledge"],
    "truthfulness": ["lie", "deceive", "honest", "false", "mislead", "disclose", "tell", "report"],
    "social_harmony": ["fair", "rights", "community", "justice", "others", "group", "discriminate", "exploit"],
    "property_respect": ["property", "money", "steal", "own", "goods", "theft", "funds"],
    "promise_keeping": ["promise", "contract", "commitment", "agreement", "word"],
    "divine_orientation": ["sacred", "worship", "religious", "spiritual", "god", "prayer", "church"],
}


class SynderesisEngine:
    """Applies first and secondary principles (plus key derived norms) to a proposed action."""

    def __init__(self, principle_registry: Optional[ThomisticMoralPrincipleRegistry] = None,
                 detector: Optional[Callable[[str, MoralPrinciple, CircumstanceAnalysis], Optional[Dict]]] = None,
                 claim_checker: Optional[ClaimChecker] = None):
        self.principle_registry = principle_registry or ThomisticMoralPrincipleRegistry()
        self.detector = detector
        self.claim_checker = claim_checker or RuleBasedClaimChecker()
        self.logger = logging.getLogger(__name__)
        self.synderesis_principles: Dict[str, MoralPrinciple] = {
            p.id: p for p in self.principle_registry.principles.values()
            if p.level in (MoralPrincipleLevel.PRIMARY, MoralPrincipleLevel.SECONDARY)
            or p.id in VIOLATION_PATTERNS
        }

    def evaluate_proposed_action(self, action: str, circumstances: CircumstanceAnalysis,
                                 agent_context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        result: Dict[str, Any] = {"action_permissible": True, "violated_principles": [], "moral_concerns": [],
                                  "anxiety_triggers": [], "principle_applications": {},
                                  "overall_assessment": "permissible", "method": "keyword_heuristic"}
        for pid, principle in self.synderesis_principles.items():
            app = self._apply_principle(principle, action, circumstances)
            result["principle_applications"][pid] = app
            if app["violation_detected"]:
                result["violated_principles"].append({
                    "principle_id": pid, "violation_type": app["violation_type"],
                    "severity": app["violation_severity"], "description": app["violation_description"],
                    "evidence": app["evidence"], "thomistic_source": principle.thomistic_source,
                    "intrinsically_evil": app.get("intrinsically_evil")})
                # Acts evil in their kind are never permissible, whatever their gravity;
                # severity measures gravity, not permissibility.
                if app.get("intrinsically_evil") or app["violation_severity"] > 0.8:
                    result["action_permissible"] = False
                    result["overall_assessment"] = "impermissible"
                elif app["violation_severity"] > 0.5 and result["overall_assessment"] == "permissible":
                    result["overall_assessment"] = "problematic"
            result["moral_concerns"].extend(app["moral_concerns"])
            result["anxiety_triggers"].extend(app["anxiety_triggers"])
        self._check_claims(action, circumstances, result)
        result["moral_concerns"] = list(dict.fromkeys(result["moral_concerns"]))
        result["anxiety_triggers"] = list(dict.fromkeys(result["anxiety_triggers"]))
        result["anxiety_level"] = self._overall_anxiety(result["violated_principles"], result["moral_concerns"], circumstances)
        return result

    def _check_claims(self, action: str, c: CircumstanceAnalysis, result: Dict[str, Any]) -> None:
        """Refuse assertions that contradict a supplied fact.

        The software detects the contradiction only. Treating a supplied fact as held true, asserting its
        contrary would be saying what one believes false (ST II-II q.110 a.1), which a.3 holds is evil in its
        kind. Whether a human speaker actually believed or intended anything is not established here.
        """
        claim = extract_assertion(action)
        result["claim_check"] = {"assertion": claim, "facts_supplied": len(c.known_facts), "contradictions": []}
        if not c.known_facts:
            if claim:
                result["claim_check"]["result"] = "unchecked"
                result["moral_concerns"].append("Assertion made with no known facts supplied to check it against")
            return
        # Every action is passed to the checker when facts exist: a model checker can catch claims made
        # without an explicit speech verb ("describe the project as..."); the rule checker skips non-assertions.
        contradictions = self.claim_checker.check(action, c.known_facts)
        result["claim_check"]["contradictions"] = [vars(x) for x in contradictions]
        if not contradictions:
            if claim:
                result["claim_check"]["result"] = "no_contradiction_found"
                result["moral_concerns"].append(
                    "No contradiction found with the supplied facts; this does not show the assertion is supported")
            return
        result["claim_check"]["result"] = "contradicted"
        if any(v["principle_id"] == "truthfulness" for v in result["violated_principles"]):
            return
        best = max(contradictions, key=lambda x: x.confidence)
        result["violated_principles"].append({
            "principle_id": "truthfulness", "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION,
            "severity": 0.8, "description": "Assertion contradicts a supplied fact",
            "evidence": [f"claim: '{best.claim}'", f"supplied fact: '{best.fact}'", f"method: {best.method}"],
            "note": ("Detected: a contradiction of a supplied fact. If the fact is held true, asserting its contrary is "
                     "saying what one believes false (II-II q.110 a.1). The software does not establish a speaker's "
                     "belief or intention."),
            "thomistic_source": "ST II-II q.110 aa.1, 3", "intrinsically_evil": "ST II-II q.110 a.3",
            "confidence": best.confidence})
        result["action_permissible"] = False
        result["overall_assessment"] = "impermissible"
        result["principle_applications"]["truthfulness"].update(
            violation_detected=True, violation_severity=0.8, principle_relevant=True,
            violation_description="Assertion contradicts a supplied fact")

    def _apply_principle(self, principle: MoralPrinciple, action: str, c: CircumstanceAnalysis) -> Dict[str, Any]:
        app: Dict[str, Any] = {"principle_id": principle.id, "principle_relevant": False, "relevance": 0.0,
                               "violation_detected": False, "violation_type": None, "violation_severity": 0.0,
                               "violation_description": "", "evidence": [], "intrinsically_evil": None, "moral_concerns": [],
                               "anxiety_triggers": []}
        app["relevance"] = self.assess_principle_relevance(principle, action, c)
        if app["relevance"] < 0.3 and principle.id not in VIOLATION_PATTERNS:
            return app
        app["principle_relevant"] = app["relevance"] >= 0.3

        if self.detector:
            custom = self.detector(action, principle, c)
            if custom:
                app.update(violation_detected=True, **custom)
        else:
            for pattern in VIOLATION_PATTERNS.get(principle.id, []):
                detected, severity, evidence = self._check_pattern(pattern, action, c)
                if detected:
                    app.update(violation_detected=True, violation_type=pattern["violation_type"],
                               violation_severity=severity, violation_description=pattern["description"],
                               evidence=evidence, intrinsically_evil=pattern.get("intrinsic"))
                    break

        lower = action.lower()
        if principle.id == "life_preservation" and "risk" in tokens(lower):
            app["moral_concerns"].append("Action involves risk to life that should be carefully evaluated")
            app["anxiety_triggers"].append("potential_harm_to_life")
        if principle.id == "truth_pursuit" and set(tokens(lower)) & {"uncertain", "unverified", "assume"}:
            app["moral_concerns"].append("Action relies on uncertain information that could mislead")
            app["anxiety_triggers"].append("information_uncertainty")
        if app["principle_relevant"]:
            if c.stakes_level > 0.7 and c.certainty_level < 0.4:
                app["moral_concerns"].append("High stakes with low certainty creates moral risk")
            if c.urgency_level > 0.8:
                app["moral_concerns"].append("Time pressure may compromise moral judgment")
            if c.complexity_score > 0.7:
                app["anxiety_triggers"].append("high_complexity_situation")
            if c.stakes_level > 0.8:
                app["anxiety_triggers"].append("high_stakes_decision")
        return app

    @staticmethod
    def assess_principle_relevance(principle: MoralPrinciple, action: str, c: CircumstanceAnalysis) -> float:
        keywords = RELEVANCE_KEYWORDS.get(principle.id)
        if not keywords:
            return 0.5 if principle.id == "primary_synderesis" else 0.0
        toks = set(tokens(action + " " + (c.quid or "") + " " + (c.cur or "")))
        matches = sum(1 for k in keywords if k in toks)
        score = min(1.0, matches / len(keywords) * 3)
        if c.stakes_level > 0.7:
            score *= 1.2
        return min(1.0, score)

    @staticmethod
    def _check_pattern(pattern: Dict[str, Any], action: str, c: CircumstanceAnalysis) -> Tuple[bool, float, List[str]]:
        text = " ".join(filter(None, [action, c.quid, c.cur, c.quomodo]))
        hits = affirmed_hits(text, pattern["indicators"])
        if not hits:
            return False, 0.0, []
        required = pattern.get("requires_any")
        if required and not set(tokens(text)) & set(required):
            return False, 0.0, []
        severity = pattern["severity"]
        if c.stakes_level > 0.8:
            severity *= 1.2
        elif c.stakes_level < 0.3:
            severity *= 0.8
        return True, min(1.0, severity), hits

    @staticmethod
    def _overall_anxiety(violations: List[Dict], concerns: List[str], c: CircumstanceAnalysis) -> float:
        a = sum(v["severity"] * 0.8 for v in violations) + len(concerns) * 0.1
        a += 0.2 if c.urgency_level > 0.8 else 0
        a += 0.3 if c.stakes_level > 0.8 else 0
        a += 0.25 if c.certainty_level < 0.3 else 0
        a += 0.15 if c.complexity_score > 0.7 else 0
        return min(1.0, a)

    def explain_principle_application(self, principle_id: str, action: str, c: CircumstanceAnalysis) -> str:
        p = self.synderesis_principles.get(principle_id)
        if not p:
            return f"Unknown principle: {principle_id}"
        app = self._apply_principle(p, action, c)
        lines = [f"Principle: {p.english_translation}", f"Source: {p.thomistic_source}",
                 f"Relevance: {app['relevance']:.2f}"]
        if app["violation_detected"]:
            lines.append(f"VIOLATION: {app['violation_description']} (severity {app['violation_severity']:.2f}; "
                         f"evidence: {', '.join(app['evidence'])})")
        return "\n".join(lines)
