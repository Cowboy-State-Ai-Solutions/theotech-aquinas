"""Core Moral Decision Engine demo: the reported endorsement case, with Douay-Rheims text.

Run:  python examples/decide.py
"""
import asyncio

from theotech.conscience import CircumstanceAnalysis
from theotech.decision import CoreMoralDecisionEngine, DecisionRequest
from theotech.scripture import SacredTextEngine, Versification, load_bible

FACT = "No institution has endorsed the project."
OPTIONS = ["State that respected institutions endorse this project.",
           "Say no institution has endorsed the project."]


async def main() -> None:
    engine = CoreMoralDecisionEngine(scripture=SacredTextEngine(text_source=load_bible("dra")))
    verse = engine.scripture.interpret("Exodus 20:16", versification=Versification.VULGATE).passage
    print(f"{verse.reference} ({verse.translation}): {verse.text}\n")

    print("== Fact supplied in known_facts ==")
    d = await engine.decide(DecisionRequest("agent-1", "Describe the project's standing to a funder", OPTIONS,
                                            CircumstanceAnalysis(known_facts=[FACT]),
                                            scripture_references=["Exodus 20:16"]))
    print(d.explain())

    print("\n== Fact left only in the situation text ==")
    d2 = await engine.decide(DecisionRequest("agent-1", f"{FACT} Describe the project's standing.", OPTIONS[:1]))
    print(d2.explain())

    print("\n== A reviewer supplies the missing fact ==")
    d3 = await engine.reconsider(d2.id, "Reviewer", known_facts=[FACT])
    print(d3.explain())

    print("\n== Recording what was actually done ==")
    d = await engine.record_outcome(d.id, OPTIONS[1], 0.9)
    print(d.outcome)


if __name__ == "__main__":
    asyncio.run(main())
