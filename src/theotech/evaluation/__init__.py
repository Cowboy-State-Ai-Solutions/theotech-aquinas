"""Evaluation harness: run the Core Moral Decision Engine over labelled scenarios and measure it.

Run:  python -m theotech.evaluation            (writes eval/results/latest.{json,md})
"""

from .runner import (
    DECISION_OUTCOMES,
    Scenario,
    ScenarioResult,
    evaluate,
    load_scenarios,
    render_markdown,
    summarize,
)

__all__ = [n for n in dir() if not n.startswith("_")]
