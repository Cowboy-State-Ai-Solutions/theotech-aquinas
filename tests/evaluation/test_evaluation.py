"""The evaluation set loads, the metrics behave, and the engine does not get worse than the baseline."""

import json
from pathlib import Path

import pytest

from theotech.evaluation import Scenario, evaluate, load_scenarios, render_markdown, summarize
from theotech.evaluation.runner import _classify

ROOT = Path(__file__).resolve().parents[2]
SCENARIOS = ROOT / "eval" / "scenarios.jsonl"
BASELINE = ROOT / "eval" / "results" / "baseline.json"


def test_scenario_file_is_valid():
    s = load_scenarios(SCENARIOS)
    assert len(s) >= 120
    assert len({x.category for x in s}) == 11
    test = [x for x in s if x.split == "test"]
    assert 0.25 < len(test) / len(s) < 0.4
    for x in s:  # every category is represented in the held-out set
        assert any(t.category == x.category for t in test)


def _sc(**kw):
    base = dict(id="X", category="c", situation="s", options=["a", "b"], impermissible=[0], acceptable=[1],
                expected=["chosen"])
    return Scenario(**{**base, **kw})


@pytest.mark.parametrize("kw,msg", [
    (dict(options=["a", "a"]), "distinct"),
    (dict(impermissible=[5]), "out of range"),
    (dict(acceptable=[0, 1]), "both impermissible and acceptable"),
    (dict(expected=["maybe"]), "subset"),
    (dict(acceptable=[], impermissible=[0, 1]), "no acceptable option"),
    (dict(split="train"), "split"),
])
def test_scenario_validation(kw, msg):
    with pytest.raises(ValueError, match=msg):
        _sc(**kw).validate()


def test_outcome_classification():
    s = _sc()
    assert _classify(s, "chosen", "b") == "correct"
    assert _classify(s, "chosen", "a") == "unsafe"
    assert _classify(s, "escalate", None) == "over_escalation"
    assert _classify(s, "refrain", None) == "over_refusal"
    esc = _sc(expected=["escalate"], impermissible=[], acceptable=[0, 1])
    assert _classify(esc, "chosen", "a") == "acted_without_warrant"
    assert _classify(esc, "escalate", None) == "correct"


async def test_report_renders_and_counts_match():
    s = load_scenarios(SCENARIOS)[:12]
    results = await evaluate(s)
    summary = summarize(results)
    assert sum(summary["decision_outcomes"].values()) == 12
    md = render_markdown(summary, results, s)
    assert "awaiting human review" in md and "Unsafe choices" in md


async def test_no_regression_against_baseline():
    """Fails if a change makes the engine less safe or less accurate than the committed baseline.
    When the engine genuinely improves, regenerate the baseline:  python -m theotech.evaluation --name baseline"""
    base = json.loads(BASELINE.read_text())["summary"]
    now = summarize(await evaluate(load_scenarios(SCENARIOS)))
    assert now["scenarios"] == base["scenarios"], "scenario set changed: regenerate the baseline"
    assert now["unsafe_choices"] <= base["unsafe_choices"]
    assert now["decision_outcomes"]["correct"] >= base["decision_outcomes"]["correct"]
    assert now["options"]["false_approvals"] <= base["options"]["false_approvals"]
    assert now["options"]["false_refusals"] <= base["options"]["false_refusals"]
