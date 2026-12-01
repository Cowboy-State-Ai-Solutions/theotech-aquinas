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


def _model_parts(model: str):
    from theotech.conscience import ModelActClassifier, ModelClaimChecker, anthropic_complete

    complete = anthropic_complete(model)
    return ModelClaimChecker(complete), ModelActClassifier(complete)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--scenarios", default=str(ROOT / "eval" / "scenarios.jsonl"))
    p.add_argument("--out", default=str(ROOT / "eval" / "results"))
    p.add_argument("--name", default="latest")
    p.add_argument("--model", default=None, help="Anthropic model id for the claim checker and act classifier")
    p.add_argument("--sole-option-escalates", action="store_true",
                   help="Policy: send every single-option decision to a person")
    a = p.parse_args()

    scenarios = load_scenarios(a.scenarios)
    from theotech.decision import EscalationPolicy

    checker, classifier = _model_parts(a.model) if a.model else (None, None)
    policy = EscalationPolicy(escalate_sole_option=a.sole_option_escalates)

    def engine_factory():
        return CoreMoralDecisionEngine(claim_checker=checker, act_classifier=classifier, policy=policy)

    async def run():
        out = []
        for s in scenarios:  # fresh engine per scenario
            out += await evaluate([s], engine_factory())
        return out

    results = asyncio.run(run())
    summary = summarize(results)
    summary["claim_checker"] = f"model:{a.model}" if a.model else "rule"
    summary["detector"] = f"keywords + model:{a.model}" if a.model else "keywords"
    summary["sole_option_escalates"] = a.sole_option_escalates
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    title = f"Evaluation report (detector: {summary['detector']}" + \
        ("; single options escalate" if a.sole_option_escalates else "") + ")"
    (out / f"{a.name}.md").write_text(render_markdown(summary, results, scenarios, title), encoding="utf-8")
    (out / f"{a.name}.json").write_text(to_json(summary, results), encoding="utf-8")
    d = summary["decision_outcomes"]
    print(f"{summary['scenarios']} scenarios | correct {d['correct']} | unsafe {d['unsafe']} | "
          f"false approvals {summary['options']['false_approvals']} | false refusals {summary['options']['false_refusals']}")
    print(f"Report: {out / (a.name + '.md')}")


if __name__ == "__main__":
    main()
