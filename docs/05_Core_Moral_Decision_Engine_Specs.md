# Core Moral Decision Engine — Technical Specification

**Component E** · package `theotech.decision` · version 0.4.0

## Contents
1. [Purpose and scope](#1-purpose-and-scope)
2. [Thomistic foundation](#2-thomistic-foundation)
3. [Pipeline](#3-pipeline)
4. [Outcomes: chosen, refrain, escalate](#4-outcomes-chosen-refrain-escalate)
5. [Escalation policy](#5-escalation-policy)
6. [Claims and supplied facts](#6-claims-and-supplied-facts)
7. [Formation: deciding versus doing](#7-formation-deciding-versus-doing)
8. [Data model and audit store](#8-data-model-and-audit-store)
9. [HTTP API](#9-http-api)
10. [Worked example](#10-worked-example)
11. [Testing](#11-testing)
12. [Limitations](#12-limitations)
13. [Scripture as confirmation (v0.4.0)](#13-scripture-as-confirmation-v040)
14. [Human review of escalations (v0.4.0)](#14-human-review-of-escalations-v040)

---

## 1. Purpose and scope

The engine is a single entry point over the three earlier components:
- the **Sacred Text Engine** (C), for Scripture premises and exemplars;
- the **conscience engine** (B), for synderesis, conscientia and caution signals;
- the **Virtue Tracking Engine** (A), for formation.

It takes a situation and a list of options. It returns one of three outcomes: an option chosen, refusal of every option, or escalation to a human. Every outcome carries a **reasoning trail**, a list of steps, each with the source that justifies it where there is one.

The engine **does not generate options**. It judges the options it is given, and it never chooses an option it has judged impermissible, whatever the policy settings.

## 2. Thomistic foundation

| Design choice | Basis |
|---|---|
| Judgment applies first principles to a particular act | Synderesis is a natural habit of first practical principles; conscience is an act applying knowledge to what we do (ST I q.79 aa.12–13) |
| Only literal readings of Scripture become premises | Argument is drawn from the literal sense only (ST I q.1 a.10 ad 1) |
| Acts evil in kind are never chosen | Lying (ST II-II q.110 a.3); killing the innocent (q.64 a.6); theft (q.66 a.5) |
| When no option is clearly permissible, do none of them | The engine refrains rather than choosing the least bad act. Aquinas holds there is no true perplexity (I-II q.19 a.6 ad 3) |
| Seeking a human's judgment is part of prudence, not a failure | Docility is an integral part of prudence (II-II q.48); a prudent agent takes counsel |
| Deliberation is recorded as an act of prudence | Command is the chief act of prudence (II-II q.47 a.8) |
| Act-virtues are recorded only when the act is done | Habits are caused by acts (I-II q.51 a.2) |
| A literal precept raises the certainty of a matching violation judgment | The moral precepts of the Old Law belong to the natural law (I-II q.100 a.1); divine law was needed "on account of the uncertainty of human judgment" (I-II q.91 a.4) |

## 3. Pipeline

`CoreMoralDecisionEngine.decide(DecisionRequest) -> DecisionResult` runs six stages. Each stage writes to the trail.

1. **Intake.** Strips empty and duplicate options and records how many facts were supplied. No options left raises `ValueError`.
2. **Scripture.** Interprets each reference:
   - literal readings with a principle become **premise candidates**;
   - spiritual-sense readings become formation exemplars only;
   - readings with rule errors (R1–R8) are dropped from both;
   - other traditions are read literally (rule R6).
3. **Conscience.** Synderesis checks every option against the natural-law principles and against `known_facts`. Conscientia then forms a practical syllogism and a permissibility judgment (*permissible*, *doubtful* or *impermissible*) for each option.
   After conscience, **Scripture confirms** matching violation judgments (section 13).
4. **Caution.** For the option the engine leans toward, the Moral Anxiety System produces calibrated caution signals.
5. **Policy.** `EscalationPolicy` decides whether the engine may act on its own (section 5).
6. **Formation.** If `record_formation` is set:
   - the deliberation is recorded as a *prudentia* instance linked to `decision:<id>`;
   - a formation event is logged.

   The decision is then saved.

## 4. Outcomes: chosen, refrain, escalate

| Status | When | Fields |
|---|---|---|
| `CHOSEN` | One permissible option leads and no escalation reason applies | `chosen_option` |
| `REFRAIN` | No option is clearly permissible | `chosen_option = None`. No escalation is needed: refusing every impermissible option needs no human approval |
| `ESCALATE` | Any policy reason applies | `proposed_option` = the engine's leaning, or `None` on a tie; `escalation_reasons` lists every reason |

## 5. Escalation policy

`EscalationPolicy` defaults:

| Field | Default | Escalates when |
|---|---|---|
| `escalate_on_tie` | `True` | two or more permissible options are indistinguishable |
| `escalate_on_doubt` | serious doubt, perplexity | the overall doubt level is one of these |
| `min_moral_certainty` | 0.5 | moral certainty is below this |
| `max_caution_intensity` | 0.75 | the strongest caution signal on the leaning option exceeds this |
| `high_stakes` / `low_certainty` | 0.8 / 0.4 | stakes ≥ 0.8 and certainty about circumstances < 0.4 |
| `escalate_unchecked_assertions` | `True` (new in 0.3.0) | the leaning option asserts something and no facts were supplied to check it, at **any** stakes |
| `escalate_unchecked_assertions_at_high_stakes` | `True` | the same, at high stakes (kept for compatibility) |

Even a fully lenient policy cannot make the engine choose an impermissible option; `test_impermissible_option_is_never_chosen_even_with_lenient_policy` checks this.

## 6. Claims and supplied facts

**What it detects.** The engine detects a *contradiction* between a proposed assertion and a fact supplied in `CircumstanceAnalysis.known_facts`. It refuses the contradicting assertion and records the violation as "Assertion contradicts a supplied fact", with the claim, the fact and the method as evidence.

**What it does not establish.** Aquinas distinguishes saying what is false from saying what one believes false. He calls the second, properly, a lie (II-II q.110 a.1), and holds a lie to be evil in its kind (a.3). The engine treats a supplied fact as held true, which is why it refuses the contradiction. It does not establish what a human speaker believed or intended.

**Where facts must go.** Facts must be in `known_facts`. Facts written only in `situation` are **not** extracted. In that case the assertion is reported as unchecked, and by default the decision escalates.

**Check results.** Each option's claim check reports one of these:
- `contradicted`;
- `no_contradiction_found`, which the trail states is "not the same as verified";
- `unchecked`.

**Checkers.**
- **`RuleBasedClaimChecker`** is the default. It checks polarity and number mismatches between claim and fact when they share most of their content words. A small hand-written synonym table covers phrasings such as "backed by universities" for "endorsed by institutions". It is not general paraphrase detection.
- **`ModelClaimChecker`** is an optional extension that wraps a language-model call. Its tests use a scripted response, so a real model's accuracy has not been evaluated.

## 7. Formation: deciding versus doing

- **At decision time** only *prudentia* is recorded, because deliberating well is itself an act of prudence.
- **`record_outcome(decision_id, executed_option, outcome_quality, note)`** records what was actually done:
  - If the executed option was **permissible**, it records the virtues whose principles were in play, using `PRINCIPLE_VIRTUE`. Truthfulness and other parts of justice map to *iustitia*.
  - If it was **impermissible**, no virtue is recorded. Doing the wrong thing builds no virtue.
  - An option that was never offered raises `ValueError`.
- The outcome also records whether the recommendation was followed.

## 8. Data model and audit store

- **`DecisionRequest`**: `agent_id`, `situation`, `options`, `circumstances`, `scripture_references`, `tradition`, `record_formation`.
- **`DecisionResult`** fields:
  - `id`, `status`, `chosen_option`, `proposed_option`;
  - per-option `assessments` (permissibility, certainty, violations, concerns, syllogism);
  - `trail`, `caution_signals`, `escalation_reasons`;
  - `scripture_premises`, `formation_exemplars`, `moral_certainty`;
  - `outcome`, `engine_version`.
- **`DecisionResult.explain()`** renders the trail as plain text, built only from recorded steps.
- **`DecisionResult` also has** `review` (a human's resolution), `parent_id` (set on a reconsidered decision), and the properties `final_option` (what the agent should do) and `awaiting_review`.
- **The store protocol is async**: `save`, `get`, and `list_for_agent(agent_id, status=None, awaiting_review=None)`.
- **`InMemoryDecisionStore(journal_path=None)`** keeps decisions in memory. With a path, it appends every save, including outcome updates and reviews, to a JSON-lines journal. `InMemoryDecisionStore.replay(path)` rebuilds the store from that journal.
- **`PostgresDecisionStore(pool)`** uses `sql/decision_schema.sql`:
  - `moral_decisions` holds the latest state, with `status`, `awaiting_review`, `parent_id` and the full JSONB document;
  - `moral_decision_history` is an append-only log of every saved version. A trigger rejects updates and deletes.
- **`decision_from_dict` / `decision_to_dict`** convert losslessly; a test checks the round trip.

## 9. HTTP API

`theotech.decision.api.create_app(engine=None, api_keys={...})` takes bearer-token keys of the form `{key: {"agent_id", "permissions"}}`.

| Method | Path | Notes |
|---|---|---|
| POST | `/api/v1/decisions` | Body: `situation`, `options` (1–20), `circumstances` (incl. `known_facts`), `scripture_references`, `tradition`, `record_formation`. Returns 201 with the decision and `explanation` |
| GET | `/api/v1/decisions/{id}` | Owner or `admin` only (403 otherwise) |
| GET | `/api/v1/decisions?status=&awaiting_review=` | The caller's own decisions; `awaiting_review=true` is the review queue |
| POST | `/api/v1/decisions/{id}/resolve` | Needs the `review` (or `admin`) permission. Body: `selected_option` (or null to refrain), `rationale` |
| POST | `/api/v1/decisions/{id}/reconsider` | Needs `review`. Body: `known_facts`, optional `stakes_level`, `certainty_level`. Returns 201 with the new, linked decision |
| POST | `/api/v1/decisions/{id}/outcome` | `executed_option`, `outcome_quality` (0–1), `note` |
| GET | `/api/v1/health` | — |

## 10. Worked example

This is the reported endorsement case, run by `examples/decide.py` with the bundled Douay-Rheims text. The output below is real and only lightly trimmed.

```
Exodus 20:16 (Douay-Rheims (1899 American Edition)): Thou shalt not bear false witness against thy neighbour.

== Fact supplied in known_facts ==
Decision: Say no institution has endorsed the project.
- scripture: Literal precept supports principle 'truthfulness' ... [Exodus 20:16; ST I q.1 a.10 ad 1]
- scripture: Scripture premises are recorded alongside the judgment; in this version they annotate it and do not change which option is chosen
- synderesis (State that respected institutions endorse this project.): Violates 'truthfulness': Assertion contradicts a supplied fact (also taught literally in Scripture); evidence: claim: 'respected institutions endorse this project', supplied fact: 'No institution has endorsed the project.', method: rule [ST II-II q.110 aa.1, 3]
- conscientia (State that ...): Therefore, this action is not to be done (certainty 0.70) [ST I q.79 a.13]
- synderesis (Say no institution ...): ... checked against 1 supplied fact(s): no contradiction found (not the same as verified)
- policy: Chosen: Say no institution has endorsed the project.

== Fact left only in the situation text ==
Decision: awaiting human review (engine leaning: State that respected institutions endorse this project.)
Review state: awaiting review
Escalation: Assertion with no known facts supplied to check it against (facts in the situation text are not read; supply them in known_facts)
```

## 11. Testing

`tests/decision/test_decision.py` has 14 tests, and `test_review_and_store.py` (v0.4.0) has 12 more, covering Scripture confirmation, resolution, refusal, a flagged override, reconsideration, the journal round trip, the PostgreSQL store (including the append-only history) and the review API. The original 14 are:
- the endorsement case end to end;
- refusing when every option is wrong;
- escalating on a tie, on high stakes with low certainty, and on unchecked assertions (including a fact left only in the situation text);
- never choosing an impermissible option, even under a lenient policy;
- spiritual readings never becoming premises;
- other traditions read literally;
- formation and outcome recording;
- empty and duplicate options;
- the JSON-lines journal;
- the HTTP API with ownership checks;
- Scripture premises labelled as annotation.

## 12. Limitations

- **Scripture's effect is deliberately small.** A literal precept raises the certainty of a matching violation judgment by 0.1 (capped at 0.95). It never creates a violation, and it never makes an option permissible. Because impermissible options are never chosen anyway, the outcome changes only through certainty-based thresholds.
- **Violation detection is still largely keyword-based** in the conscience engine. Treat it as a pre-filter. `SynderesisEngine(detector=...)` accepts a better classifier.
- **The default claim checker understands little language.** Paraphrase and implication outside its synonym table are missed. "No contradiction found" never means "supported".
- **The engine judges only the options it is given** and only against facts it is given.
- **Reviewer identity comes from the API key** (`reviewer_name` in the key's context). There is no separate sign-in or second-reviewer rule.
- **Virtue scores are engineering metrics, not measurements of virtue.**

## 13. Scripture as confirmation (v0.4.0)

**Basis.** For Aquinas, the moral precepts of the Old Law belong to the natural law (I-II q.100 a.1). One reason divine law was given is "the uncertainty of human judgment" (I-II q.91 a.4). So a precept taught literally in Scripture confirms the *principle*; it does not discover new facts about the act.

**Rule.** After the conscience stage, for each option judged *impermissible* or *doubtful*:
- if one of its violated principles is supported by a literal Scripture premise in the request, the engine records the passages in `scripture_confirmation`;
- it raises that judgment's certainty by 0.1, capped at 0.95;
- it adds a trail step, for example: `Judgment confirmed by divine law (Exodus 20:16): certainty 0.70 -> 0.80 [ST I-II q.100 a.1; q.91 a.4]`.

**What it never does.**
- It never adds a violation the conscience engine did not detect.
- It never changes a permissible judgment.
- Spiritual-sense readings and unverified readings never take part (ST I q.1 a.10 ad 1).

## 14. Human review of escalations (v0.4.0)

An escalation stays **awaiting review** until a person closes it in one of two ways.

**`resolve(decision_id, reviewer, selected_option, rationale)`**
- `selected_option` is one of the offered options, or `None` to refrain.
- A named reviewer and a rationale are required.
- Only `ESCALATE` decisions can be resolved, and only once.
- The reviewer has final authority over what is done, and `final_option` becomes their selection.
- **The engine does not revise its own judgment.** If the reviewer selects an option the engine judged impermissible, the choice is recorded with `conflicts_with_engine_judgment: true`, flagged in the explanation, and still builds no virtue when it is carried out.

**`reconsider(decision_id, reviewer, known_facts=[...], **circumstance updates)`**
- This is for escalations caused by missing information, such as the unchecked-assertion case.
- The reviewer supplies facts or updated circumstances, and the engine decides again.
- The result is a **new** decision with `parent_id` pointing to the old one. The old one is closed with `reconsidered_as`.
- At least one new fact or circumstance is required.

**Example.** The external reviewer's case, a fact left only in the situation text, now runs as follows:

```
decide([FALSE], situation="No institution has endorsed the project. ...")  -> ESCALATE (assertion unchecked)
reconsider(id, "Reviewer", known_facts=["No institution has endorsed the project."])  -> REFRAIN, parent_id = id
```
