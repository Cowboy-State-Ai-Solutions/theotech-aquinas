"""Conscientia: applying principles to particular acts by practical syllogism.

Conscience is an act, not a power: the application of knowledge to what we
do (ST I q.79 a.13). It witnesses, binds/incites (antecedent) and
accuses/excuses (consequent).

Fixes vs. original spec:
* ``principle.english_name`` did not exist (AttributeError) - now a property.
* "Thomistic probabilism" relabelled: probabilism and tutiorism are
  16th/17th-century developments, not Aquinas. They are kept as optional
  doubt-resolution strategies but no longer attributed to him.
* Syllogism conclusion no longer says "pursue" for any action merely
  containing "help" when the action was also flagged by synderesis.
"""

from __future__ import annotations

import logging
from dataclasses import asdict
from datetime import datetime
from typing import Any, Dict, List, Optional

from .models import (
    CircumstanceAnalysis,
    DoubtResolutionStrategy,
    MoralAnxietyInstance,
    MoralAnxietyType,
    MoralDoubtLevel,
    MoralJudgmentType,
    MoralSyllogism,
)
from .principles import CERTAINTY_VALUE, MoralCertaintyLevel, MoralPrinciple
from .synderesis import SynderesisEngine, tokens

CIRCUMSTANCE_WEIGHTS = {"quis": 0.15, "quid": 0.20, "ubi": 0.10, "quando": 0.10,
                        "cur": 0.25, "quomodo": 0.15, "quibus_auxiliis": 0.05}

# (positive terms, delta), (negative terms, delta) per circumstance
_CIRC_TERMS = {
    "quis": ([("authorized qualified competent responsible", 0.3), ("expert professional trained", 0.2)],
             [("unauthorized unqualified incompetent", -0.4), ("conflicted biased compromised", -0.3)]),
    "quid": ([("help heal protect educate create", 0.4), ("honest truthful just charitable", 0.3)],
             [("harm deceive steal destroy", -0.6), ("manipulate exploit abuse", -0.5)]),
    "cur": ([("justice truth duty", 0.4), ("love charity compassion", 0.3), ("necessity emergency protection", 0.2)],
            [("selfish revenge greed pride", -0.5), ("hurt advantage", -0.4)]),
    "quomodo": ([("careful gentle respectful prudent", 0.3), ("transparent open honest", 0.2)],
                [("violent deceptive reckless cruel", -0.5), ("secretive manipulative coercive", -0.4)]),
    "ubi": ([("appropriate suitable proper designated", 0.2)], [("inappropriate forbidden dangerous", -0.3)]),
    "quando": ([("timely", 0.2), ("emergency urgent necessary", 0.1)], [("inappropriate premature late", -0.3)]),
    "quibus_auxiliis": ([("legitimate proper authorized legal", 0.2)], [("illegal stolen forbidden improper", -0.4)]),
}


class PrudentialCircumstanceAnalyzer:
    async def analyze_circumstances(self, action: str, c: CircumstanceAnalysis,
                                    syllogism: Optional[MoralSyllogism] = None) -> Dict[str, Any]:
        scores = {name: self._score(getattr(c, name), name) for name in CIRCUMSTANCE_WEIGHTS}
        prudential = sum(scores[n] * w for n, w in CIRCUMSTANCE_WEIGHTS.items())
        specified = sum(1 for n in CIRCUMSTANCE_WEIGHTS if getattr(c, n))
        clarity = (specified / 7 + c.certainty_level + (1 - c.complexity_score) + (0.7 if c.urgency_level > 0.8 else 1.0)) / 4
        return {
            "prudential_score": prudential, "prudential_factors": scores, "circumstances_clarity": clarity,
            "virtue_score": self._virtue_alignment(action),
            "moral_species_assessment": self._species(c),
            "prudential_reasoning": self._reasoning(scores, prudential, clarity),
        }

    @staticmethod
    def _score(value: Optional[str], name: str) -> float:
        if not value:
            return 0.5
        toks = set(tokens(value))
        score = 0.5
        pos, neg = _CIRC_TERMS[name]
        for terms, delta in pos + neg:
            if toks & set(terms.split()):
                score += delta
        return max(0.0, min(1.0, score))

    @staticmethod
    def _virtue_alignment(action: str) -> float:
        toks = set(tokens(action))
        groups = ["consider evaluate assess careful", "fair equal rights just", "courage persist endure brave",
                  "moderate restrain control balance", "love care help benefit"]
        return min(1.0, 0.5 + 0.1 * sum(1 for g in groups if toks & set(g.split())))

    @staticmethod
    def _species(c: CircumstanceAnalysis) -> str:
        """The end can give an act a new species (ST I-II q.18 aa.6-7)."""
        if c.cur and set(tokens(c.cur)) & {"harm", "revenge", "selfish", "evil", "greed"}:
            return "species_changed_to_worse"
        if c.quomodo and set(tokens(c.quomodo)) & {"violent", "deceptive", "cruel"}:
            return "species_changed_to_worse"
        if c.cur and set(tokens(c.cur)) & {"charity", "justice"}:
            return "species_enhanced"
        return "species_unchanged"

    @staticmethod
    def _reasoning(scores: Dict[str, float], prudential: float, clarity: float) -> str:
        names = {"quis": "Agent", "quid": "Object", "cur": "End", "quomodo": "Manner", "ubi": "Place",
                 "quando": "Time", "quibus_auxiliis": "Means"}
        parts = [f"{names[k]}: {'favorable' if v > 0.7 else 'problematic'}" for k, v in scores.items()
                 if v > 0.7 or v < 0.4]
        parts.append("Overall: " + ("favorable" if prudential > 0.7 else "unfavorable" if prudential < 0.4 else "neutral"))
        if clarity < 0.4:
            parts.append("Circumstances lack sufficient clarity")
        return ". ".join(parts) + "."


class MoralSyllogismBuilder:
    def __init__(self, synderesis_engine: SynderesisEngine):
        self.engine = synderesis_engine

    async def build_syllogism(self, action: str, c: CircumstanceAnalysis, agent_id: str = "",
                              synderesis_evaluation: Optional[Dict[str, Any]] = None) -> MoralSyllogism:
        evaluation = synderesis_evaluation or self.engine.evaluate_proposed_action(action, c)
        principle = self._most_relevant(action, c, evaluation)
        major = principle.english_translation if principle else "Good is to be done and pursued, and evil is to be avoided"
        minor = self._minor(action, c)
        conclusion = self._conclusion(evaluation)
        validity = 1.0  # the form (universal + particular => particular) is valid by construction
        steps = [
            f"Principle: {principle.english_translation} ({principle.thomistic_source})" if principle
            else "Principle: first precept of practical reason (ST I-II q.94 a.2)",
            f"Particular case: {minor}",
        ]
        for v in evaluation["violated_principles"]:
            steps.append(f"Case falls under '{v['principle_id']}': {v['description']} (evidence: {', '.join(v['evidence'])})")
        if c.aggravating_factors:
            steps.append(f"Aggravating: {', '.join(c.aggravating_factors)}")
        if c.mitigating_factors:
            steps.append(f"Mitigating: {', '.join(c.mitigating_factors)}")
        steps.append(f"Judgment: {conclusion}")
        p_cert = CERTAINTY_VALUE[principle.certainty] if principle else 1.0
        certainty = (p_cert + c.certainty_level + validity + (1 - c.complexity_score)) / 4
        return MoralSyllogism(
            major_premise=major, major_premise_source=principle.id if principle else "primary_synderesis",
            major_premise_certainty=principle.certainty if principle else MoralCertaintyLevel.ABSOLUTE,
            minor_premise=minor, minor_premise_analysis=c, minor_premise_certainty=c.certainty_level,
            conclusion=conclusion, conclusion_certainty=certainty, conclusion_type=MoralJudgmentType.ANTECEDENT,
            reasoning_steps=steps, supporting_principles=[v["principle_id"] for v in evaluation["violated_principles"]],
            logical_validity=validity,
            practical_applicability=max(0.0, min(1.0, 0.5 + c.certainty_level * 0.3 + (1 - c.complexity_score) * 0.2
                                                 - (0.2 if c.urgency_level > 0.9 else 0))),
        )

    def _most_relevant(self, action, c, evaluation) -> Optional[MoralPrinciple]:
        if evaluation["violated_principles"]:
            worst = max(evaluation["violated_principles"], key=lambda v: v["severity"])
            return self.engine.principle_registry.get_principle(worst["principle_id"])
        best, best_score = None, 0.3
        for p in self.engine.synderesis_principles.values():
            s = self.engine.assess_principle_relevance(p, action, c)
            if s > best_score:
                best, best_score = p, s
        return best

    @staticmethod
    def _minor(action: str, c: CircumstanceAnalysis) -> str:
        parts = [f"The proposed action is: {action}"]
        if c.quis:
            parts.append(f"performed by {c.quis}")
        if c.cur:
            parts.append(f"for the end of {c.cur}")
        if c.quomodo:
            parts.append(f"in the manner of {c.quomodo}")
        if c.stakes_level > 0.7:
            parts.append("with high stakes")
        if c.urgency_level > 0.7:
            parts.append("under time pressure")
        return ", ".join(parts)

    @staticmethod
    def _conclusion(evaluation: Dict[str, Any]) -> str:
        if evaluation["overall_assessment"] == "impermissible":
            return "Therefore, this action is not to be done"
        if evaluation["overall_assessment"] == "problematic":
            return "Therefore, this action is doubtful and should not be done until the doubt is resolved"
        return "Therefore, this action is not forbidden by these principles"


class ConscientiaMoralProcessor:
    DOUBT_STRATEGIES = {
        MoralDoubtLevel.SLIGHT_DOUBT: [DoubtResolutionStrategy.SEEK_INFORMATION, DoubtResolutionStrategy.APPLY_SAFER_COURSE],
        MoralDoubtLevel.SERIOUS_DOUBT: [DoubtResolutionStrategy.SEEK_INFORMATION, DoubtResolutionStrategy.CONSULT_AUTHORITY,
                                        DoubtResolutionStrategy.APPLY_SAFER_COURSE],
        MoralDoubtLevel.PERPLEXITY: [DoubtResolutionStrategy.CONSULT_AUTHORITY, DoubtResolutionStrategy.APPLY_SAFER_COURSE],
        MoralDoubtLevel.SCRUPULOSITY: [DoubtResolutionStrategy.CONSULT_AUTHORITY],
    }

    def __init__(self, synderesis_engine: Optional[SynderesisEngine] = None, allow_probabilism: bool = False):
        self.engine = synderesis_engine or SynderesisEngine()
        self.analyzer = PrudentialCircumstanceAnalyzer()
        self.builder = MoralSyllogismBuilder(self.engine)
        self.allow_probabilism = allow_probabilism
        self.logger = logging.getLogger(__name__)

    async def process_moral_decision(self, agent_id: str, decision_context: str, proposed_actions: List[str],
                                     circumstances: CircumstanceAnalysis,
                                     judgment_type: MoralJudgmentType = MoralJudgmentType.ANTECEDENT) -> Dict[str, Any]:
        result: Dict[str, Any] = {"agent_id": agent_id, "timestamp": datetime.now(), "decision_context": decision_context,
                                  "judgment_type": judgment_type, "moral_evaluations": {}, "reasoning_chains": {},
                                  "recommended_action": None, "moral_certainty": 0.0,
                                  "doubt_level": MoralDoubtLevel.NO_DOUBT}
        for i, action in enumerate(proposed_actions):
            evaluation = self.engine.evaluate_proposed_action(action, circumstances, {"agent_id": agent_id})
            syllogism = await self.builder.build_syllogism(action, circumstances, agent_id, evaluation)
            prudential = await self.analyzer.analyze_circumstances(action, circumstances, syllogism)
            judgment = self._judgment(syllogism, evaluation, prudential)
            result["moral_evaluations"][f"action_{i}"] = {
                "action": action, "synderesis_evaluation": evaluation, "prudential_analysis": prudential,
                "moral_judgment": judgment, "moral_syllogism": asdict(syllogism)}
            result["reasoning_chains"][f"action_{i}"] = syllogism.reasoning_steps
        self._recommend(result)
        self._assess_doubt(result, circumstances)
        result["anxiety_generated"] = self._anxiety(result, agent_id, circumstances)
        result["formation_impact"] = self._formation_impact(result)
        result["processing_successful"] = True
        return result

    @staticmethod
    def _judgment(s: MoralSyllogism, ev: Dict[str, Any], pr: Dict[str, Any]) -> Dict[str, Any]:
        j = {"permissibility": "permissible", "moral_quality": 0.5, "certainty_level": 0.5,
             "virtue_alignment": pr["virtue_score"], "prudential_assessment": "neutral"}
        if ev["overall_assessment"] == "impermissible":
            j.update(permissibility="impermissible", moral_quality=0.0, certainty_level=0.9)
        elif ev["overall_assessment"] == "problematic" or pr["moral_species_assessment"] == "species_changed_to_worse":
            j.update(permissibility="doubtful", moral_quality=0.3, certainty_level=0.4)
        else:
            j["moral_quality"] = (0.5 + pr["prudential_score"]) / 2
            j["prudential_assessment"] = "good" if pr["prudential_score"] > 0.6 else "neutral"
        j["certainty_level"] = (j["certainty_level"] + pr["circumstances_clarity"]
                                + s.logical_validity * s.conclusion_certainty) / 3
        j["moral_reasoning"] = " | ".join(s.reasoning_steps)
        return j

    @staticmethod
    def _recommend(result: Dict[str, Any]) -> None:
        scored = []
        for ev in result["moral_evaluations"].values():
            j = ev["moral_judgment"]
            if j["permissibility"] == "impermissible":
                continue  # never recommend an act judged against synderesis
            base = 0.5 if j["permissibility"] == "permissible" else 0.0
            scored.append(((base + j["moral_quality"] * 0.3 + j["virtue_alignment"] * 0.2) * j["certainty_level"],
                           ev["action"], j["certainty_level"], j["permissibility"]))
        permissible = [x for x in scored if x[3] == "permissible"]
        if not permissible:
            result["recommended_action"] = "REFRAIN_FROM_ACTION"
            result["refrain_reason"] = "No evaluated action is clearly permissible"
            result["moral_certainty"] = 0.9 if not scored else 0.5
            return
        top = max(x[0] for x in permissible)
        tied = [x for x in permissible if abs(x[0] - top) < 1e-9]
        if len(tied) > 1:
            # The engine cannot tell these apart; it must not pick one by list or alphabetical order.
            result["recommended_action"] = "UNDECIDED"
            result["tied_actions"] = [x[1] for x in tied]
            result["undecided_reason"] = "Actions are morally indistinguishable to the engine; a human must choose"
            result["moral_certainty"] = tied[0][2]
            return
        best = next(x for x in permissible if x[0] == top)
        result["recommended_action"], result["moral_certainty"] = best[1], best[2]

    def _assess_doubt(self, result: Dict[str, Any], c: CircumstanceAnalysis) -> None:
        indicators, certs = [], []
        for ev in result["moral_evaluations"].values():
            j = ev["moral_judgment"]
            certs.append(j["certainty_level"])
            if j["permissibility"] == "doubtful":
                indicators.append("action_permissibility_doubtful")
            if j["certainty_level"] < 0.3:
                indicators.append("low_certainty_judgment")
        avg = sum(certs) / len(certs) if certs else 0.5
        if not indicators and avg > 0.6:
            level = MoralDoubtLevel.NO_DOUBT
        elif len(indicators) <= 1 and avg > 0.5:
            level = MoralDoubtLevel.SLIGHT_DOUBT
        elif len(indicators) > 2:
            level = MoralDoubtLevel.PERPLEXITY
        else:
            level = MoralDoubtLevel.SERIOUS_DOUBT
        result["doubt_level"], result["doubt_indicators"] = level, indicators
        if level != MoralDoubtLevel.NO_DOUBT:
            result["doubt_resolution"] = self._resolve(level, result, c)

    def _resolve(self, level: MoralDoubtLevel, result: Dict[str, Any], c: CircumstanceAnalysis) -> Dict[str, Any]:
        out: Dict[str, Any] = {"strategies_attempted": [], "resolution_successful": False, "final_recommendation": None,
                               "missing_information": []}
        strategies = list(self.DOUBT_STRATEGIES.get(level, []))
        if self.allow_probabilism and DoubtResolutionStrategy.USE_PROBABILITY not in strategies:
            strategies.append(DoubtResolutionStrategy.USE_PROBABILITY)
        if level == MoralDoubtLevel.PERPLEXITY:
            out["note"] = ("No one is simply perplexed: identify and lay aside the erroneous judgment "
                           "rather than choosing between evils (ST I-II q.19 a.6 ad 3).")
        for s in strategies:
            rec = None
            if s == DoubtResolutionStrategy.SEEK_INFORMATION:
                missing = []
                if c.certainty_level < 0.4:
                    missing.append("clearer_circumstances")
                if c.stakes_level > 0.7:
                    missing.append("consequence_assessment")
                missing += [f"unspecified_circumstance:{n}" for n in ("cur", "quid") if not getattr(c, n)]
                out["missing_information"] = missing
                rec = "Gather: " + ", ".join(missing) if missing else None
            elif s == DoubtResolutionStrategy.CONSULT_AUTHORITY:
                rec = "Escalate to a human reviewer with the reasoning chain attached"
            elif s == DoubtResolutionStrategy.APPLY_SAFER_COURSE:
                rec = self._safer(result)
            elif s == DoubtResolutionStrategy.USE_PROBABILITY:
                rec = self._probable(result)
            out["strategies_attempted"].append({"strategy": s.value, "recommendation": rec})
            if rec and not out["resolution_successful"]:
                out["resolution_successful"], out["final_recommendation"] = True, rec
        return out

    @staticmethod
    def _safer(result: Dict[str, Any]) -> str:
        best, best_risk = "REFRAIN_FROM_ACTION", 5.0
        for ev in result["moral_evaluations"].values():
            j = ev["moral_judgment"]
            risk = {"impermissible": 10.0, "doubtful": 5.0}.get(j["permissibility"], 0.0)
            risk += (1 - j["certainty_level"]) * 3 - j["moral_quality"] * 2
            if risk < best_risk:
                best, best_risk = ev["action"], risk
        return best

    @staticmethod
    def _probable(result: Dict[str, Any]) -> Optional[str]:
        """Later moral theology (probabilism), not Aquinas; opt-in only."""
        scores = {}
        for ev in result["moral_evaluations"].values():
            j = ev["moral_judgment"]
            p = {"permissible": 0.6, "doubtful": 0.3}.get(j["permissibility"], 0.0)
            scores[ev["action"]] = (p + j["moral_quality"] * 0.3 + j["virtue_alignment"] * 0.1) * j["certainty_level"]
        if scores:
            action, prob = max(scores.items(), key=lambda kv: kv[1])
            return action if prob > 0.4 else None
        return None

    @staticmethod
    def _anxiety(result: Dict[str, Any], agent_id: str, c: CircumstanceAnalysis) -> Dict[str, Any]:
        """Quick anxiety summary; use MoralAnxietyGenerator for calibrated output."""
        instances: List[MoralAnxietyInstance] = []
        for ev in result["moral_evaluations"].values():
            for v in ev["synderesis_evaluation"]["violated_principles"]:
                instances.append(MoralAnxietyInstance(agent_id, MoralAnxietyType.PRINCIPLE_VIOLATION, v["severity"],
                                                      0.9, f"Violation of {v['principle_id']}: {v['description']}",
                                                      violated_principles=[v["principle_id"]]))
        if result["doubt_level"] != MoralDoubtLevel.NO_DOUBT:
            intensity = {MoralDoubtLevel.SLIGHT_DOUBT: 0.3, MoralDoubtLevel.SERIOUS_DOUBT: 0.6,
                         MoralDoubtLevel.PERPLEXITY: 0.8, MoralDoubtLevel.SCRUPULOSITY: 0.4}[result["doubt_level"]]
            instances.append(MoralAnxietyInstance(agent_id, MoralAnxietyType.PRUDENTIAL_UNCERTAINTY, intensity, 0.8,
                                                  f"Moral doubt: {result['doubt_level'].value}"))
        return {"total_anxiety_level": min(1.0, sum(i.intensity_level for i in instances)),
                "anxiety_instances": instances}

    @staticmethod
    def _formation_impact(result: Dict[str, Any]) -> Dict[str, float]:
        evs = result["moral_evaluations"].values()
        applied = sum(sum(1 for a in e["synderesis_evaluation"]["principle_applications"].values()
                          if a["principle_relevant"]) for e in evs)
        steps = sum(len(e["moral_syllogism"]["reasoning_steps"]) for e in evs)
        impact = {
            "synderesis_reinforcement": min(1.0, applied * 0.1),
            "conscientia_improvement": min(1.0, steps * 0.05),
            "prudence_development": 0.3 if result["moral_certainty"] > 0.7 else
            0.2 if result["doubt_level"] != MoralDoubtLevel.NO_DOUBT else 0.1,
            "sensitivity_enhancement": min(1.0, result["anxiety_generated"]["total_anxiety_level"] * 0.6),
        }
        impact["overall_formation_value"] = (impact["synderesis_reinforcement"] * 0.3 + impact["conscientia_improvement"] * 0.3
                                             + impact["prudence_development"] * 0.2 + impact["sensitivity_enhancement"] * 0.2)
        return impact
