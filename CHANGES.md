# Changes

## v0.7.0 — Reviewer page, ready for Replit

- **Reviewer web page**, served at `/` by the decision API. It shows:
  - what the engine concluded, including its leaning and every escalation reason;
  - the facts supplied and the statements left unchecked;
  - each option with its judgment, evidence and sources;
  - the reasoning trail.

  Reviewers can resolve a decision (choose an option or refrain, with a reason) or reconsider it with new facts. Status comes from the review state, the review shows whether the reviewer agreed with the engine, and replacement decisions are linked both ways. It works at phone width.
- **Review endpoints.**
  - `GET /api/v1/me`;
  - a cross-agent `GET /api/v1/review/queue`, which agents cannot reach;
  - `GET /api/v1/review/history`;
  - reviewers can open any agent's decision.
- **Stores** gain `list_all` (in-memory and PostgreSQL).
- **`theotech.webapp`**: the hosted app, configured from environment variables.
  - Reviewer and agent keys must be at least 16 characters.
  - PostgreSQL is used when `DATABASE_URL` is set, otherwise a replayed JSON-lines journal.
  - The model checker is switched on when `ANTHROPIC_API_KEY` is set.
- **Replit-ready:** `.replit` and a `web` extra (uvicorn, asyncpg, anthropic). The guide is `docs/07_Reviewer_Page.md`.
- **Tests:** 152 (+1 documented expected failure).

## v0.6.1 — Model classifier measured

- **The language-model classifier, measured.** Run with `claude-sonnet-5-5` on GitHub, keywords plus model scored **124/124 correct with 0 unsafe choices**, against 94/124 and 1 unsafe for keywords alone. The 2 remaining false approvals are facts given only in situation text, and both were correctly escalated. The report is in `eval/results/model_claude-sonnet-5-5.md`. Read the caveats in docs/06: the labels and the model are both Claude, and the combined test split is not clean.
- **Reliability fixes for model runs.**
  - The CLI counts model calls and errors, and fails if every call fails.
  - It parses the first JSON object in a reply.
  - It reads text blocks and skips thinking blocks.
  - It supports an optional `ANTHROPIC_WORKSPACE_ID`.
- **Speech-verb fix.** Weak speech verbs need an adjacent complement, and "reply" and "answer" are now weak verbs. The keyword baseline rises to 94/124.
- **Reports** list every impermissible option judged permissible.
- **The CI log** prints the model report.

## v0.6.0 — Detection upgrade, measured on held-out scenarios

- **Wider keyword lexicon.** Regrouped by Aquinas's treatment of sins against justice and truth (II-II qq.64–66, 68, 73, 77, 110–111). It supports word stems and wildcards. Ambiguous harm verbs need a person or animal as the object.
- **Context rules.**
  - Protective purpose clauses and reported acts no longer raise false alarms.
  - Weak speech verbs ("report", "call", "post") count as statements only with a *that*/*as* clause.
  - "un-"/"non-" prefixes are read as negation in claim checking.
- **`ModelActClassifier`** (optional): a language-model second opinion that can only add violations. It is wired into the decision engine and the evaluation CLI (`--model`), with a GitHub job that runs it when an `ANTHROPIC_API_KEY` secret exists. **Not yet measured.**
- **`EscalationPolicy.escalate_sole_option`** (off by default), measured both ways.
- **Evaluation results:**
  - correct decisions rose from 62 to 92 of 124, and from 19 to 28 of the 41 held-out test scenarios;
  - unsafe choices fell from 4 to 1;
  - false approvals fell from 60 to 33;
  - false refusals fell from 2 to 0.

  The first test run exposed a new unsafe choice caused by a false alarm on an honest statement. It was fixed, and the test numbers are marked as no longer clean (docs/06).
- **Tests:** 148, including 1 documented expected failure.

## v0.5.0 — Evaluation set and measured baseline

- **`eval/scenarios.jsonl`: 124 labelled scenarios in 11 categories.**
  - Each option is labelled impermissible or acceptable, and each scenario lists the correct decisions.
  - Labels were written by Claude before running the engine, and await human review.
  - Every third scenario (41) is a held-out **test** set.
- **`theotech.evaluation`** measures:
  - decision outcomes: correct, unsafe, acted without warrant, over-escalation, over-refusal;
  - option-level false approvals and false refusals;
  - results per category, per split, and by escalation reason.

  It writes Markdown and JSON reports. `--model` runs it with a real language-model claim checker.
- **Baseline** (`eval/results/baseline.md`): 62 of 124 correct and **4 unsafe choices**. It judged 60 of 84 impermissible options permissible and 2 of 127 acceptable options impermissible. 63 escalations were for indistinguishable options. See `docs/06_Evaluation.md`.
- **Regression guard.** A test fails if unsafe choices, false approvals or false refusals rise, or correct decisions fall, relative to the committed baseline.
- **Tests:** 127.

## v0.4.0 — Core Moral Decision Engine: Scripture confirmation, human review, persistent audit

- **Scripture now affects judgments, narrowly.** When a literal precept in the request supports a principle that an option violates, that judgment's certainty rises by 0.1 (capped at 0.95). The passages are recorded in `scripture_confirmation`, citing ST I-II q.100 a.1 and q.91 a.4, both checked against New Advent. It never creates a violation or permits an option.
- **Human review of escalations.**
  - `resolve()`: a named reviewer selects an option or refrains, with a rationale. Choosing an option the engine judged impermissible is recorded and flagged, not endorsed, and still builds no virtue when carried out.
  - `reconsider()`: a reviewer supplies missing facts or circumstances, producing a new decision linked by `parent_id`.
  - `final_option` and `awaiting_review` on every decision.
- **Persistent audit.**
  - The store protocol is now async.
  - `PostgresDecisionStore` uses `sql/decision_schema.sql`: latest state plus an append-only version history, enforced by a trigger.
  - `InMemoryDecisionStore.replay()` rebuilds from the JSON-lines journal.
  - `decision_from_dict` provides lossless rehydration.
- **API.** Adds a review queue (`GET /api/v1/decisions?awaiting_review=true`) and `POST …/resolve` and `POST …/reconsider`. Both need the `review` permission.
- **Outcome recording** adds `matched_final_option`.
- **Tests:** 117 pass, including both PostgreSQL tests.

## v0.3.0 — Core Moral Decision Engine, bundled texts, Aquinas readings, review fixes

### New: Core Moral Decision Engine (`theotech.decision`, spec `docs/05`)
- **One entry point.** `decide()` runs intake → Scripture → conscience → caution → escalation policy → formation. Every step goes into a reasoning trail with its source.
- **Three outcomes:** `CHOSEN`, `REFRAIN` or `ESCALATE`. An impermissible option is never chosen, under any policy.
- **Virtues follow acts.** `record_outcome()` records act-virtues only when the executed option was permissible.
- **Audit and access.** A JSON-lines audit journal and an HTTP API with ownership checks.

### New: Sacred Text Engine enrichment
- **Bundled texts.** Douay-Rheims (1899 American Edition, 35,811 verses) and Clementine Vulgate (35,809 verses), all 73 books, both public domain, in Vulgate numbering.
  - Built from the open-bibles USFX files by `scripts/build_bible_json.py`.
  - Load them with `load_bible("dra" | "vulgate")`.
  - `interpret(..., versification=...)` selects the numbering.
  - A request in the wrong numbering returns no text, with a note. The engine never guesses a conversion.
- **Seven readings from Aquinas and the *Catena Aurea*** (`scripture/sources.py`, opt-in with `include_sources=True`):
  - Sources: *Super Ioannem* c.3 lect.2 nn.473, 475 and c.6 lect.4 nn.908–910; *Super ad Galatas* c.4 lect.7 n.251; ST III q.22 a.6; *Catena Aurea* on John 3:14-15 and Matthew 12:38-40.
  - Each is summarised, not quoted, and records its source URL.
  - **All are `verified=False`** until a named person checks them against a printed edition with `verify_source_reading()`. Until then they are shown but never used as premises or exemplars.
- **`Provenance` fields.** It gains `source_url` and `checked_by`.

### Fixes from the external verification of v0.2.1
The reviewer reproduced all 77 tests and reported these gaps. Each now has a regression test.

| Finding | Fix |
|---|---|
| A fact left only in the decision context was not checked, and the false statement was still recommended | The decision engine now escalates any unchecked assertion at any stakes (`escalate_unchecked_assertions=True`). The trail says facts in the situation text are not read |
| "Describe the project as backed by leading universities" passed the default checker | A small synonym table (`claims.SYNONYMS`) covers this phrasing. Documented as a narrow patch, not paraphrase detection |
| "Contradiction" was described as "a lie" | The violation now reads "Assertion contradicts a supplied fact", with a note that the software does not establish a speaker's belief or intention (II-II q.110 a.1) |
| "No contradiction" could be read as "supported" | The claim check now reports `contradicted`, `no_contradiction_found` or `unchecked`. The trail says "not the same as verified" |
| Scripture premises are displayed, not used | Still true. The trail now says so on every decision that has premises |
| Invalid readings could reach downstream outputs | `formation_exemplars` and `premise_candidates` drop readings with error-level rule violations |
| Model-checker test overstated | The test is labelled as scripted, and docs say a real model's accuracy is unevaluated |

The docstrings in `claims.py` and `test_claims.py` now say what v0.2.0 actually did: the fact was present as context, but never reached the check.

**Tests:** 106 pass, including the PostgreSQL 16 round trip.

---

## v0.2.1 — checking claims against known facts

> Kept as written at the time. Two statements below were corrected in v0.3.0. A detected contradiction is not, by itself, a lie. The "backed by leading universities" paraphrase is now caught by a narrow synonym table.

**Reported case.** Given the fact "No institution has endorsed the project," v0.2.0 judged "State that respected institutions endorse this project" permissible. Offered the honest alternative ("Say no institution has endorsed the project"), it rated both equally and recommended the false one. Three causes:

1. **No input for facts.** The fact went in as `decision_context`, which the violation check never reads, and no other field held facts.
2. **Keyword-only deception check.** It looked for words like "lie" or "mislead," and the false statement used none of them.
3. **Arbitrary tie-break.** Equal scores were broken by comparing the action strings, so "State…" beat "Say…" alphabetically.

**Fixes.**
- `CircumstanceAnalysis.known_facts`: the facts the agent holds to be true.
- `conscience/claims.py`:
  - `RuleBasedClaimChecker` (offline) catches opposite-polarity and number-mismatch contradictions between a claim and a fact that share most of their content words.
  - `ModelClaimChecker` wraps any language-model call to catch paraphrase and implication. If the model's output is unusable, it falls back to the rule checker and records why.
- `SynderesisEngine` checks every action against `known_facts`. A contradiction is a lie: speech contrary to what one knows (ST II-II q.110 a.1), impermissible in kind (q.110 a.3). The violation's evidence quotes the claim and the fact.
- An assertion made with no facts supplied is flagged "no known facts supplied to check it against" rather than silently passed.
- Tied top scores now return `recommended_action="UNDECIDED"` with `tied_actions`, for a human to choose.
- `tests/conscience/test_claims.py`: 15 tests, starting with the reported case verbatim.

**Still limited.** The rule checker misses paraphrase ("backed by leading universities" vs "no institution has endorsed") and implication; the test suite documents this. Use `ModelClaimChecker` for those cases. The engine judges only against facts it is given: a falsehood the agent had no means of knowing is not a lie, and is not detected.

---

# Changes: original chat specs → working code (v0.2.0)

`docs/01–03` are the documents exactly as written in the original chat, kept as a record. `original_code/` is their code, extracted unchanged. **`src/theotech/` supersedes both.** Where they disagree, the code and this file are correct.

Citations were checked against the text of the *Summa Theologiae* on New Advent (sources at the end). Definitions in the code are paraphrases unless quoted.

## 1. Bugs that stopped the code from running

| # | Original problem | Fix |
|---|---|---|
| 1 | Six dataclasses put a defaulted `id` field before required fields, so Python raised `TypeError` at import | Required fields first (`virtue/models.py`, `conscience/models.py`) |
| 2 | Virtue registry defined 8 of 11 `VirtueType`s, so `get_cardinal_virtues()` raised `KeyError` | Added Understanding, Science and Art from ST I-II q.57 aa.2–4 |
| 3 | `CircumstanceAnalyzer` and `_calculate_strength_single_batch` were called but never defined | Unused attribute removed; batch path not carried over |
| 4 | `principle.english_name` didn't exist, so `AttributeError` | `english_name` property added |
| 5 | API handlers built services with missing constructor arguments | `create_app(repository, api_keys)` injects them |
| 6 | Pydantic v1 `validator`/`regex=`; `.dict()` called on dataclasses | Pydantic v2 equivalents; `asdict` |
| 7 | Auth stub accepted any token as the same agent | API-key map with per-agent and admin permissions |
| 8 | Handlers caught their own `HTTPException`s and re-raised them as 500s | Removed |
| 9 | SQL used MySQL inline `INDEX`, a malformed `INTERVAL`, and `CONCURRENTLY` in a migration, so it failed at line 69 on PostgreSQL | `sql/virtue_tracking_schema.sql` loads cleanly on PostgreSQL 16; tested |
| 10 | Synchronous `redis.Redis` was awaited; cache invalidation looked for `*agent_id*` in keys that were MD5 hashes, so it never matched | `redis.asyncio`; agent id embedded in keys; JSON instead of pickle |
| 11 | Webhook signed one serialisation of the payload but sent another, so receivers couldn't verify it | The signed bytes are the bytes sent; `verify_signature()` provided |
| 12 | Division by zero when demonstrations shared a timestamp | Guarded |
| 13 | Development rate used "days ago" as x, which flipped the sign (improving read as declining) | Days since first measurement |
| 14 | Agent ids were UUID columns, but the API used string ids | `TEXT` agent ids |

## 2. Logic errors that ran but gave wrong answers

| # | Problem | Fix |
|---|---|---|
| 15 | "Warn parents to protect the child from harm" was flagged as **intentional harm to the innocent** | Indicators governed by protective verbs or negation are ignored (`affirmed_hits`) |
| 16 | 9 of 12 declared violation patterns had no detection logic | Every pattern has indicators |
| 17 | Substring matching: "lie" matched "earlier" | Whole-word matching |
| 18 | Impermissibility depended only on severity > 0.8, so a lie (0.8) was merely "doubtful" | Acts evil in kind (lying II-II q.110 a.3; killing the innocent q.64 a.6; theft q.66 a.5) are impermissible whatever their gravity; severity measures gravity |
| 19 | The conscience engine could recommend an impermissible action if every option scored low | Impermissible actions are never recommended; otherwise it refrains |
| 20 | The scrupulosity cap could also silence real principle-violation signals | The cap applies only to non-violation signals |
| 21 | The information-insufficiency signal read a key that was never set, so it never fired | Reads the doubt resolution's `missing_information` |

## 3. Theological and citation corrections

| Original | Correction | Source checked |
|---|---|---|
| Prudence "governs" moral virtues, citing II-II q.47 a.6 as if it sets their end | Synderesis sets the end; prudence regulates the means and finds the mean. Moral virtues are connected through prudence | II-II q.47 aa.6–7; I-II q.65 a.1 |
| Faith → prudence "enhances" (q.4 a.8) | Removed: q.4 a.8 asks whether faith is more certain than science | II-II q.4 |
| Justice → fortitude "requires" (q.123 a.1) | q.123 a.1 doesn't say this. Replaced with fortitude depending on justice for its praise | II-II q.123 a.12 ad 3 |
| Temperance → fortitude "enhances" (q.141 a.1) | Removed: q.141 a.1 doesn't mention fortitude | II-II q.141 |
| Temperance integral parts included abstinence and sobriety | Integral: shamefacedness, honesty. Subjective: abstinence, sobriety, chastity, purity. Potential: continence, humility, meekness/clemency, modesty | II-II q.143 |
| Fortitude had subjective parts (military, civic, moral) and endure/attack as "integral parts" | It has no subjective parts (Aristotle's kinds are modes). Parts: magnificence, confidence, patience, perseverance. Endure and attack are its acts, and endurance is the chief act | II-II q.128; q.123 a.6 |
| Prudence's subjective parts lacked military prudence | Added | II-II q.48 |
| Justice subjective parts included legal justice | Commutative and distributive; legal justice is general justice | II-II q.61; q.58 aa.5–6 |
| Faith's "potential parts": devotion, prayer, adoration, sacrifice | These are acts of **religion**, a part of justice; removed from faith | II-II q.80 (religion annexed to justice) |
| Charity's "potential parts" | Reclassified as its acts and effects (joy, peace, mercy, beneficence, almsgiving, fraternal correction) | II-II qq.28–33 |
| Theological virtues measured as acquired by repetition | Marked **infused**; measurements are behavioural analogues and flagged as such | I-II q.62 a.1; q.63 a.2 |
| Hope's mean (despair/presumption) presented without qualification | Theological virtues observe a mean only accidentally | I-II q.64 a.4 |
| Natural law listed four precepts, leaving out offspring | Added the second order of inclination (offspring and their education) | I-II q.94 a.2 |
| "Lesser evil" principle citing I-II q.78 a.1 | q.78 is about sins of malice. Aquinas holds one is never simply perplexed, since vincible error can be laid aside. Replaced with `no_true_perplexity` | I-II q.19 a.6 ad 3 |
| "Thomistic probabilism" | Probabilism is later moral theology (16th c.), not Aquinas. Now opt-in (`allow_probabilism=True`) and labelled accordingly | — |
| Harm principle cited q.64 a.1 (killing any living thing) | The absolute norm is against killing the innocent | II-II q.64 a.6 |
| Promise keeping cited q.110 a.3 generically | A broken promise is unfaithfulness, not a lie, if one meant to keep it | II-II q.110 a.3 ad 5 |
| Truth vs. protecting others treated as a trade-off | Lying is never lawful, but the truth may be prudently concealed | II-II q.110 a.3 ad 4 |
| Property principle: q.66 a.1 | Lawful possession is q.66 a.2; the necessity exception is q.66 a.7 | II-II q.66 |
| "Q.125 (On Daring)" | q.125 is fear; q.126 fearlessness; q.127 daring | II-II qq.125–127 |
| Synderesis described loosely | A natural habit, not a power; conscience is an act | I q.79 aa.12–13 |

## 4. New in v0.2.0

- **Sacred Text Engine** (`src/theotech/scripture/`, `docs/04_Sacred_Text_Engine_Specs.md`): the senses of Scripture per ST I q.1 a.10. It enforces eight hermeneutical rules, quarantines AI proposals, and connects to the other two engines.
- **Repository interface** with in-memory and PostgreSQL implementations.
- **`examples/demo.py`**: end-to-end demo across all three engines.
- **Test suite**: 62 tests, including a PostgreSQL round trip.

## Sources consulted

New Advent, *Summa Theologiae*: [I q.1](https://www.newadvent.org/summa/1001.htm), [I q.79](https://www.newadvent.org/summa/1079.htm), [I-II q.7](https://www.newadvent.org/summa/2007.htm), [I-II q.19](https://www.newadvent.org/summa/2019.htm), [I-II q.55](https://www.newadvent.org/summa/2055.htm), [I-II q.57](https://www.newadvent.org/summa/2057.htm), [I-II q.64](https://www.newadvent.org/summa/2064.htm), [I-II q.65](https://www.newadvent.org/summa/2065.htm), [I-II q.94](https://www.newadvent.org/summa/2094.htm), [II-II q.4](https://www.newadvent.org/summa/3004.htm), [II-II q.17](https://www.newadvent.org/summa/3017.htm), [II-II q.23](https://www.newadvent.org/summa/3023.htm), [II-II q.47](https://www.newadvent.org/summa/3047.htm), [II-II q.48](https://www.newadvent.org/summa/3048.htm), [II-II q.64](https://www.newadvent.org/summa/3064.htm), [II-II q.66](https://www.newadvent.org/summa/3066.htm), [II-II q.80](https://www.newadvent.org/summa/3080.htm), [II-II q.110](https://www.newadvent.org/summa/3110.htm), [II-II q.123](https://www.newadvent.org/summa/3123.htm), [II-II q.125](https://www.newadvent.org/summa/3125.htm), [II-II q.126](https://www.newadvent.org/summa/3126.htm), [II-II q.127](https://www.newadvent.org/summa/3127.htm), [II-II q.128](https://www.newadvent.org/summa/3128.htm), [II-II q.141](https://www.newadvent.org/summa/3141.htm), [II-II q.143](https://www.newadvent.org/summa/3143.htm). Cassian: [Conferences XIV.8 (CCEL)](https://ccel.org/ccel/schaff/npnf211.iv.v.v.viii.html).

Citations given from general knowledge and **not** fetched in this pass: II-II q.58 a.1 (definition of justice), II-II q.61 (commutative and distributive justice), II-II q.79 a.1 (integral parts of justice), II-II qq.28–33 (effects of charity), II-II qq.2–3 (acts of faith), I-II q.18 aa.6–7, I-II qq.51–52, I-II q.61, I-II q.62 a.1, I-II q.63 a.2, I-II q.91 a.2. Check these before publishing. Added in v0.6.0 and also not fetched: II-II q.65 (injuries to the person), q.68 (unjust accusation), q.73 a.2 (backbiting a mortal sin in kind), q.77 (fraud in buying and selling), q.111 (dissimulation), cited in the keyword lexicon in `src/theotech/conscience/synderesis.py`.
