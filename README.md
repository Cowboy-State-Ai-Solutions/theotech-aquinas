# TheoTech × Aquinas

Thomistic moral-formation engines for AI systems, built from the TheoTech chat and now working code.

> **Review status: research prototype, theological and evaluation review pending.**
> - **Not every citation has been checked against the text.** `CHANGES.md` lists the Summa citations given from general knowledge and not yet checked (section 3, end). The 7 readings from Aquinas's commentaries and the *Catena Aurea* (`src/theotech/scripture/sources.py`) are marked unverified in the code and are not used in decisions until a named person checks each one against a printed edition.
> - **The evaluation labels were written by Claude.** The 124 scenarios and their correct answers (`eval/scenarios.jsonl`) await review by a qualified person. The headline results (`docs/06_Evaluation.md`) should be read as provisional. A Claude model scoring well against Claude-written labels is weaker evidence than independent review.
> - **This is not production moral guidance.** Do not use the engine to make real decisions about people without human review.
>
> Corrections from theologians and reviewers are welcome; please open an issue.

| Component | Package | Spec | Status |
|---|---|---|---|
| A. Virtue Tracking Engine | `theotech.virtue` | `docs/02_…` (original) | ✅ fixed, tested (incl. PostgreSQL) |
| B. Moral Anxiety System | `theotech.conscience` | `docs/03_…` (original, sections 1–6) | ✅ fixed, tested |
| C. Sacred Text Engine | `theotech.scripture` | `docs/04_Sacred_Text_Engine_Specs.md` | ✅ tested; Douay-Rheims and Clementine Vulgate bundled; 7 Aquinas/Catena readings awaiting human review |
| D. Multi-Faith Integration | — | — | not started |
| E. Core Moral Decision Engine | `theotech.decision` | `docs/05_Core_Moral_Decision_Engine_Specs.md` | ✅ tested; human review of escalations; PostgreSQL audit store |

**Read `CHANGES.md` first.** It lists the 21 code and logic fixes and the citation corrections. The original documents (`docs/01–03`) are kept unchanged as a record. Where they disagree with `src/`, the code is correct.

## Quick start

```bash
pip install -e ".[dev]"
python examples/demo.py          # Scripture -> conscience -> virtue, end to end
python examples/decide.py        # Core Moral Decision Engine on the endorsement case, with Douay-Rheims text
pytest                           # 153 tests (the 2 PostgreSQL tests skip without a DB)
python -m theotech.evaluation    # run the 124-scenario evaluation; report in eval/results/latest.md
THEOTECH_REVIEWERS="Your Name=<long key>" python -m theotech.webapp   # reviewer page on :8000 (docs/07)

# PostgreSQL tests (virtue repository and decision store):
THEOTECH_TEST_DSN=postgresql://postgres@localhost:5432/postgres pytest -m postgres

# API (in-memory storage):
python -c "import uvicorn; from theotech.virtue.api import create_app; \
uvicorn.run(create_app(api_keys={'dev-key': {'agent_id': 'agent-1', 'permissions': ['admin']}}))"
```

On Replit, the in-memory repository needs no database. For production, use `PostgresVirtueRepository` with `sql/virtue_tracking_schema.sql`.

## Layout

```
src/theotech/
  virtue/       models, registry (11 virtues), measurement, validation, repository, services, api, cache, integrations
  conscience/   principles (natural law), synderesis, conscientia, anxiety, formation
  scripture/    canon, models, typology seed, rules R1–R8, engine, bridge, loaders (USFX), sources (Aquinas, Catena)
    data/       dra.json.gz (Douay-Rheims 1899), vulgate.json.gz (Clementine) — public domain
  evaluation/   evaluation harness: scenarios, metrics, reports
  decision/     core moral decision engine: pipeline, escalation policy, human review, audit stores (memory, PostgreSQL), api
sql/            virtue_tracking_schema.sql, decision_schema.sql (PostgreSQL 16, tested)
eval/           scenarios.jsonl (124 labelled scenarios), results/baseline.{md,json}
tests/          virtue/, conscience/, scripture/, decision/, evaluation/
examples/       demo.py, decide.py
scripts/        build_bible_json.py (rebuild bundled texts from open-bibles USFX)
docs/           01–03 original chat documents; 04 Sacred Text Engine spec; 05 Core Moral Decision Engine spec; 06 Evaluation; 07 Reviewer page and Replit
original_code/  code blocks extracted unchanged from docs 01–03 (does not run; kept for reference)
CHANGES.md      every fix and citation correction, with sources
```

## Honest limits

- **Measured (docs/06).** On 124 labelled scenarios:
  - **keywords alone** make 94 correct decisions and 1 unsafe choice (v0.5.0: 62 and 4);
  - **with the optional model classifier** (`claude-sonnet-5-5`), the engine makes 124 correct decisions and 0 unsafe choices.

  The labels and the model are both Claude, and the scenarios are short and clear-cut, so independent labels and harder scenarios are the next test.

- **The conscience engine's violation detection is keyword-based.** It's a pre-filter that raises flags, not a moral reasoner. `SynderesisEngine(detector=...)` accepts a real classifier or model.
- **Claims are checked only against facts you supply** in `CircumstanceAnalysis.known_facts`. Facts written only in the situation text are not read.
  - The engine detects a *contradiction* of a supplied fact. It does not establish a speaker's belief or intention (ST II-II q.110 a.1).
  - "No contradiction found" is not "supported".
  - The rule checker catches direct contradictions, plus a few phrasings in a small synonym table.
  - `ModelClaimChecker` is an optional extension whose accuracy with a real model has not been evaluated.
  - With no facts supplied, the decision engine escalates an assertion rather than choosing it.
- **Virtue "strength" scores are engineering metrics, not measurements of virtue.** Theological virtues are infused (ST I-II q.62 a.1). The code flags scores for them as behavioural analogues.
- **The Sacred Text Engine has 18 curated passages, plus 7 readings from Aquinas and the *Catena Aurea*.** Those 7 are opt-in and *unverified* until a person checks each against a printed edition (`verify_source_reading`). The bundled texts use Vulgate numbering; the engine never guesses a modern-to-Vulgate mapping.
- **Scripture's effect on decisions is deliberately small.** A literal precept raises the certainty of a matching violation judgment. It never creates a violation or permits an option.
- **A Thomist should review the citations before publication.** `CHANGES.md` lists which were checked against the text and which were not.

## License

Apache License 2.0. See `LICENSE` and `NOTICE`. The bundled Douay-Rheims and Clementine Vulgate texts are public domain.
