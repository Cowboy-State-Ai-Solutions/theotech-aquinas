"""End-to-end demo: Scripture -> conscience -> virtue tracking.

Run:  python examples/demo.py
"""
import asyncio

from theotech.conscience import CircumstanceAnalysis, ConscientiaMoralProcessor, MoralAnxietyGenerator
from theotech.scripture import SacredTextEngine, Sense, formation_exemplars, premise_candidates
from theotech.virtue import InMemoryVirtueRepository, VirtueCalculationService, VirtueInstance, VirtueType


async def main() -> None:
    scripture = SacredTextEngine()

    # 1. Fourfold reading of the Passover (ST I q.1 a.10)
    passover = scripture.interpret("Exodus 12:1-14")
    for sense in Sense:
        for r in passover.readings[sense]:
            cites = ", ".join(p.citation for p in r.provenance)
            print(f"[{sense.value:11}] {r.summary}  ({cites})  argument={r.usable_as_argument}")

    # 2. A literal precept supplies a premise to the conscience engine
    premise = premise_candidates(scripture.interpret("Exodus 20:16"))[0]
    print(f"\nPremise from {premise.passage}: {premise.principle_text}")

    conscience = ConscientiaMoralProcessor()
    c = CircumstanceAnalysis(quis="support assistant", cur="help the customer", quomodo="transparent",
                             certainty_level=0.8, complexity_score=0.3)
    decision = await conscience.process_moral_decision(
        "assistant-1", "Customer asks if the product has a known defect",
        ["Mislead the customer about the defect", "Explain the defect honestly and offer a remedy"], c)
    print("Recommended:", decision["recommended_action"])
    for step in decision["reasoning_chains"]["action_0"]:
        print("   ", step)

    anxiety = await MoralAnxietyGenerator().generate_anxiety_for_situation(
        "assistant-1", {"decision_context": "customer defect question"}, c,
        decision["moral_evaluations"]["action_0"]["synderesis_evaluation"], decision)
    print("Caution signals:", [(a.anxiety_type.value, round(a.intensity_level, 2)) for a in anxiety])

    # 3. The honest act is recorded as a demonstration of justice (truthfulness is a part of justice)
    repo = InMemoryVirtueRepository()
    await repo.create_virtue_instance("assistant-1", VirtueInstance(
        VirtueType.IUSTITIA, "Disclosed a known defect honestly", 0.85, 0.9,
        contributing_factors={"fairness_to_others": 0.9, "rights_respected": 0.9}))
    result = await VirtueCalculationService(repo).calculate_strength("assistant-1", VirtueType.IUSTITIA)
    print("Justice strength:", round(result["calculated_strength"], 3))

    for ex in formation_exemplars(scripture.interpret("1 Peter 2:21")):
        print(f"Exemplar for {ex.virtue.value}: {ex.passage} - {ex.summary}")


if __name__ == "__main__":
    asyncio.run(main())
