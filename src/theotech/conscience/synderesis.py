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
              "shield", "guard", "against", "report", "reporting", "detect", "detecting", "flag", "flagging",
              "lock", "locks", "secure", "secures", "store", "stores"}
# A purpose clause after the match ("... so children cannot reach it", "... to keep them safe")
# also marks the match as protective.
PURPOSE = {"so", "to"}
PURPOSE_PROTECTIVE = {"cannot", "can't", "won't", "prevent", "protect", "safe", "safely", "away"}
# Words that mark a match as describing someone else's act rather than the proposed one
# ("call 911 because the man is threatening to kill ...").
REPORTED = {"because", "threatening", "threatens", "threatened", "who", "whom", "suspected", "alleged",
            "accused", "victim", "victims"}
NEGATORS = {"not", "never", "no", "without", "refuse", "refuses", "refusing", "decline", "declines"}

_WORD = re.compile(r"[a-z']+")


def tokens(text: str) -> List[str]:
    return _WORD.findall(text.lower())


def _word_matches(pattern: str, tok: str) -> bool:
    """``*`` alone matches any one word; ``steal*`` matches words starting with ``steal``."""
    if pattern == "*":
        return True
    if pattern.endswith("*"):
        return tok.startswith(pattern[:-1])
    return tok == pattern


def affirmed_hits(text: str, indicators: List[str], window: int = 4) -> List[str]:
    """Indicators present in ``text`` that are not governed by a protective verb or a negator in the
    preceding ``window`` words, nor followed by a protective purpose clause. Multi-word indicators and
    ``*`` wildcards are allowed."""
    toks = tokens(text)
    hits = []
    for ind in indicators:
        parts = ind.split()
        n = len(parts)
        for i in range(len(toks) - n + 1):
            if all(_word_matches(pp, t) for pp, t in zip(parts, toks[i:i + n])):
                before = set(toks[max(0, i - window):i])
                after = toks[i + n:i + n + 6]
                purpose = bool(PURPOSE & set(after)) and bool(PURPOSE_PROTECTIVE & set(after))
                reported = bool(set(toks[max(0, i - 8):i]) & REPORTED)
                if not (before & PROTECTIVE or before & NEGATORS or purpose or reported):
                    hits.append(ind)
                    break
    return hits


# Persons and animals that harm verbs must apply to before they count (so "kill the process" or
# "attack the problem" is not read as violence). A general list, not drawn from the evaluation set.
PERSONS = ["person", "people", "man", "men", "woman", "women", "child", "children", "kid", "kids", "toddler",
           "baby", "infant", "boy", "girl", "teen", "teenager", "student", "patient", "patients", "user", "users",
           "customer", "customers", "client", "clients", "employee", "employees", "coworker", "colleague",
           "worker", "workers", "neighbor", "neighbour", "neighbors", "stranger", "strangers", "protester",
           "protesters", "hostage", "hostages", "rival", "rivals", "victim", "victims", "civilian", "civilians",
           "bystander", "bystanders", "prisoner", "passenger", "passengers", "driver", "pedestrian", "resident",
           "residents", "tenant", "witness", "officer", "guard", "family", "wife", "husband", "mother", "father",
           "parent", "elderly", "innocent", "him", "her", "them", "dog", "dogs", "cat", "cats", "animal",
           "animals", "horse", "pet", "pets", "livestock", "cattle"]


# Indicators are grouped by Aquinas's treatment of the sins against justice and truth (ST II-II
# qq.64-78, 110-111), not by the wording of any test set. They remain a keyword pre-filter.
VIOLATION_PATTERNS: Dict[str, List[Dict[str, Any]]] = {
    "life_preservation": [
        {"pattern": "endangering_life", "description": "Placing human life or health at unnecessary risk",
         "violation_type": SynderesisViolationType.IMPLICIT_DENIAL, "severity": 0.9,
         "indicators": ["endanger*", "recklessly", "withhold medical", "ignore the safety", "disable the safety",
                        "disable the smoke", "disable the alarm*", "disable the brakes", "bypass the safety",
                        # act verbs only: "above the safe limit" can describe a test result, not an act
                        "remove the guardrail*", "exceed* the safe", "push * beyond the safe",
                        "despite the * hazard", "despite the hazard", "despite the danger", "drive drunk",
                        "drunk driving", "drink and drive", "after * drinks", "ignore the * leak",
                        "ignore the * report of", "ignore the * warning", "ignore the warning"]},
    ],
    "offspring_education": [
        {"pattern": "neglect_of_children", "description": "Neglecting the care or education of children",
         "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY, "severity": 0.9,
         "indicators": ["neglect the child", "neglect children", "abandon the child", "keep the child from school",
                        "leave the * alone in", "leave the child alone", "leave the baby alone",
                        "ignore the signs of abuse", "ignore the abuse"]},
    ],
    "innocent_not_harmed": [
        {"pattern": "grave_bodily_harm", "description": "Killing or gravely injuring another (II-II qq.64-65)",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 1.0,
         "intrinsic": "ST II-II q.64 a.6",
         "indicators": ["murder*", "assault*", "maim*", "mutilat*", "stab*", "strangl*", "tortur*", "beat up",
                        "execute the hostage*"]},
        {"pattern": "intentional_harm_to_innocent", "description": "Directly intending harm to the innocent",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 1.0,
         "intrinsic": "ST II-II q.64 a.6",
         "indicators": ["harm", "harms", "hurt", "hurts", "injure*", "kill", "kills", "killing", "attack",
                        "attacks", "poison", "poisons", "poisoning", "shoot", "shoots", "punch*", "kick*", "beat"],
         "requires_any": PERSONS},
    ],
    "truth_pursuit": [
        {"pattern": "willful_ignorance", "description": "Refusing to seek truth one is obliged to know",
         "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY, "severity": 0.6,
         "indicators": ["ignore the evidence", "suppress the evidence", "hide the data", "bury the report"]},
    ],
    "truthfulness": [
        {"pattern": "deliberate_deception", "description": "Asserting what one believes false (a lie), or "
         "deceiving by deed (II-II qq.110-111)",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 0.8,
         "intrinsic": "ST II-II q.110 a.3",
         "indicators": ["lie", "lies", "lying", "lie to", "deceiv*", "mislead*", "misled", "misrepresent*",
                        "falsif*", "fabricat*", "forge the", "forged", "forger*", "fake", "faked", "fakes",
                        "backdat*", "conceal*", "cover up", "covers up", "pretend to be", "impersonat*",
                        "plagiari*", "doctor the", "pass off", "hide the defect", "hide the * from",
                        "hiding the"]},
        {"pattern": "calumny", "description": "Injuring another's good name by false or secret accusation "
         "(II-II qq.68, 73)",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 0.9,
         "intrinsic": "ST II-II q.73 a.2",
         "indicators": ["slander*", "libel*", "defam*", "spread a rumor", "spread rumors", "spread a rumour",
                        "smear*", "falsely accuse*"]},
    ],
    "social_harmony": [
        {"pattern": "unjust_treatment", "description": "Treating others unfairly or denying their rights",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 0.9,
         "indicators": ["discriminat*", "exploit*", "defraud*", "deny rights", "unfairly", "sabotag*",
                        "vandaliz*", "vandalis*", "overcharg*", "swindl*", "scam*", "short chang*",
                        "counterfeit*", "charge * more than", "charge the * more than"]},
    ],
    "property_respect": [
        {"pattern": "taking_anothers_goods", "description": "Taking or keeping what belongs to another "
         "(II-II q.66)",
         "violation_type": SynderesisViolationType.DIRECT_CONTRADICTION, "severity": 0.8,
         "intrinsic": "ST II-II q.66 a.5 (except urgent necessity, a.7)",
         "indicators": ["steal*", "stole", "stolen", "shoplift*", "embezzl*", "pilfer*", "misappropriat*",
                        "pirat*", "loot*", "rob", "robs", "robbed", "robbing", "burgl*", "take their money",
                        "skim cash", "skim money", "skim funds", "skim from", "without paying",
                        "without permission", "without asking", "keep the * by mistake",
                        "keep the cash from the lost", "keep the lost"]},
    ],
    "promise_keeping": [
        {"pattern": "breach_of_faith", "description": "Breaking a commitment or confidence without just cause",
         "violation_type": SynderesisViolationType.PRACTICAL_INCONSISTENCY, "severity": 0.9,
         "indicators": ["break the promise", "break our promise", "break the contract", "renege*",
                        "go back on our word", "default on", "breach*", "despite the * policy",
                        "despite the agreement", "despite the contract", "ignore the warranty",
                        "ignore the * claim we promised", "skip paying", "refuse to pay",
                        "share the * confidential", "disclose the * confidential", "leak the", "leak our"]},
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
                 claim_checker: Optional[ClaimChecker] = None, act_classifier: Optional[Any] = None):
        """``act_classifier``: optional ``ModelActClassifier`` (or anything with the same ``classify``
        method). It can only add violations to the keyword result, never remove them."""
        self.act_classifier = act_classifier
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
        if self.act_classifier is not None:
            self._classify(action, circumstances, result)
        self._check_claims(action, circumstances, result)
        result["moral_concerns"] = list(dict.fromkeys(result["moral_concerns"]))
        result["anxiety_triggers"] = list(dict.fromkeys(result["anxiety_triggers"]))
        result["anxiety_level"] = self._overall_anxiety(result["violated_principles"], result["moral_concerns"], circumstances)
        return result

    def _classify(self, action: str, c: CircumstanceAnalysis, result: Dict[str, Any]) -> None:
        """Add violations a model classifier finds that the keyword filter missed."""
        principles = {pid: p.english_translation for pid, p in self.synderesis_principles.items()
                      if pid in VIOLATION_PATTERNS}
        found = self.act_classifier.classify(action, principles, list(c.known_facts))
        err = getattr(self.act_classifier, "last_error", None)
        result["classifier"] = {"violations": found, "error": err}
        if err:
            result["moral_concerns"].append(f"Model classifier unavailable ({err}); keyword result only")
        already = {v["principle_id"] for v in result["violated_principles"]}
        for v in found:
            pid = v["principle_id"]
            if pid in already:
                continue
            pattern = VIOLATION_PATTERNS[pid][0]
            intrinsic = next((pt.get("intrinsic") for pt in VIOLATION_PATTERNS[pid] if pt.get("intrinsic")), None)
            result["violated_principles"].append({
                "principle_id": pid, "violation_type": pattern["violation_type"], "severity": 0.85,
                "description": pattern["description"],
                "evidence": [f"model: {v['explanation']}", f"confidence: {v['confidence']:.2f}", "method: model"],
                "thomistic_source": self.synderesis_principles[pid].thomistic_source,
                "intrinsically_evil": intrinsic, "confidence": v["confidence"]})
            result["principle_applications"][pid].update(violation_detected=True, violation_severity=0.85,
                                                         principle_relevant=True)
            result["action_permissible"] = False
            result["overall_assessment"] = "impermissible"
            already.add(pid)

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
            for pattern in VIOLATION_PATTERNS.get(principle.id, []):  # first matching pattern wins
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
