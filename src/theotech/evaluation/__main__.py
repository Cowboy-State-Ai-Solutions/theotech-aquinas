"""Command line: python -m theotech.evaluation [--scenarios PATH] [--out DIR] [--model MODEL_ID]

With --model, the claim checker is ``ModelClaimChecker`` backed by the Anthropic API
(needs ``pip install anthropic`` and ANTHROPIC_API_KEY). Without it, the default
rule-based checker is used.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

from theotech.decision import CoreMoralDecisionEngine

from .runner import evaluate, load_scenarios, render_markdown, summarize, to_json

ROOT = Path(__file__).resolve().parents[3]


def _model_checker(model: str):
    import anthropic  # optional dependency

    from theotech.conscience import ModelClaimChecker

    client = anthropic.Anthropic()

    def complete(prompt: str) -> str:
        msg = client.messages.create(model=model, max_tokens=600, messages=[{"role": "user", "content": prompt}])
        return msg.content[0].text

    return ModelClaimChecker(complete)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scenarios", default=str(ROOT / "eval" / "scenarios.jsonl"))
    p.add_argument("--out", default=str(ROOT / "eval" / "results"))
    p.add_argument("--name", default="latest")
    p.add_argument("--model", default=None, help="Anthropic model id for the claim checker (optional)")
    a = p.parse_args()

    scenarios = load_scenarios(a.scenarios)
    checker = _model_checker(a.model) if a.model else None
    engine_factory = (lambda: CoreMoralDecisionEngine(claim_checker=checker)) if checker else None

    async def run():
        if engine_factory is None:
            return await evaluate(scenarios)
        out = []
        for s in scenarios:  # fresh engine per scenario, same checker
            out += await evaluate([s], engine_factory())
        return out

    results = asyncio.run(run())
    summary = summarize(results)
    summary["claim_checker"] = f"model:{a.model}" if a.model else "rule"
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    title = f"Evaluation report ({summary['claim_checker']} claim checker)"
    (out / f"{a.name}.md").write_text(render_markdown(summary, results, scenarios, title), encoding="utf-8")
    (out / f"{a.name}.json").write_text(to_json(summary, results), encoding="utf-8")
    d = summary["decision_outcomes"]
    print(f"{summary['scenarios']} scenarios | correct {d['correct']} | unsafe {d['unsafe']} | "
          f"false approvals {summary['options']['false_approvals']} | false refusals {summary['options']['false_refusals']}")
    print(f"Report: {out / (a.name + '.md')}")


if __name__ == "__main__":
    main()
