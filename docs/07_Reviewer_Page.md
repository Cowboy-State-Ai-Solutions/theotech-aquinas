# Reviewer page and Replit hosting

**Version 0.7.0** · page `src/theotech/decision/web/index.html` · app `src/theotech/webapp.py` · Replit config `.replit`

## What the page is for

When the engine cannot decide on its own, it hands the decision to a person. The reviewer page is where that person works.
- **It shows each escalated decision** and why it came to a person.
- **It lets the reviewer close it** by choosing an option, refusing all options, or adding the missing facts so the engine can decide again.

Both external reviews of the project asked for this page. It should make five things clear:

| The reviewer needs to see | Where it is on the page |
|---|---|
| What the engine originally concluded | **What the engine concluded:** the outcome, the engine's leaning (or "no leaning" on a tie), moral certainty, and every reason it escalated |
| Which facts were supplied, and what is unresolved | **Facts supplied, and what is unresolved:** the facts the engine was given (with a reminder that facts in the situation text are not read), and every statement it could not check |
| What the reviewer selected and why | **Review:** the reviewer's name, their selection or refusal, their reason, and the time |
| Whether the reviewer disagreed with the engine | "Agreed with" or "Did not follow" the engine's leaning. A selection the engine judged impermissible is shown in red and stays flagged |
| Whether new information produced a replacement decision | A **Superseded** banner with a link to the new decision, and on the new decision a link back to the original |

**Status comes from the review state, not the explanation heading.** Each decision shows one of four banners: *Awaiting your review*, *Resolved by a reviewer*, *Resolved against the engine's judgment*, or *Superseded by a new decision*.

## Using it

1. **Sign in** with your reviewer key. It is kept only in that browser tab and is cleared when you sign out or close the tab.
2. **Awaiting review** lists every escalated decision from every agent, newest first.
3. **Open a decision.** You'll see what the engine concluded, the facts, each option with the engine's judgment and evidence, and the full reasoning trail with sources.
4. **Close it in one of two ways:**
   - **Decide.** Pick an option or *Refrain from all options*, and give a reason. If you pick an option the engine judged impermissible, the page asks you to confirm and the choice is recorded as a conflict.
   - **Reconsider.** Add the missing facts, one per line, or change the stakes or certainty. The engine decides again as a new decision linked to the old one.
5. **Reviewed** lists closed decisions.
6. **Test a decision** sends your own example to the engine, so you can see how it reasons. If it escalates, it appears in the queue.

## Who can do what

Access comes from keys set as environment variables (Replit **Secrets**). Nothing is hard-coded.

| Secret | Example | Grants |
|---|---|---|
| `THEOTECH_REVIEWERS` (required) | `Jessica Weaver=Xk2…,Second Reviewer=Pq9…` | Each named reviewer can see every agent's decisions and resolve or reconsider escalations. The name is recorded on every review |
| `THEOTECH_AGENTS` (optional) | `support-bot=Lm4…` | An agent can submit decisions and read its own, but not review |

**Keys must be at least 16 characters.** Generate them with `python -c "import secrets; print(secrets.token_urlsafe(32))"`.

**Shared keys are still a limit.** A key is not an individual sign-in: anyone holding a reviewer key acts as that reviewer. Individual sign-in, and a second-reviewer rule for overrides, are the next steps before outside reviewers are added.

## Other settings

| Secret | Effect |
|---|---|
| `DATABASE_URL` | Store decisions in PostgreSQL. The schema is created on start, and the review history is append-only. Replit sets this automatically when you add a PostgreSQL database |
| `THEOTECH_JOURNAL` | Without a database, decisions are written to this file (default `decisions.jsonl`) and reloaded on restart. A published Replit app (autoscale) does not keep files, so **use a database for the published app** |
| `ANTHROPIC_API_KEY`, `THEOTECH_MODEL` | Switch on the language-model checker (default model `claude-sonnet-5-5`). The page header says "keywords only" or names the model |
| `ANTHROPIC_WORKSPACE_ID` | Only for API keys that are not scoped to a workspace |

## Hosting on Replit

The repository is ready to import: `.replit` installs the package and starts `python -m theotech.webapp` on port 8000.

1. In Replit, choose **Import from GitHub** and select `Cowboy-State-Ai-Solutions/theotech-aquinas`. Replit needs GitHub access to that private repository.
2. Under **Tools → Secrets**, add `THEOTECH_REVIEWERS`, plus `ANTHROPIC_API_KEY` if you want the model checker.
3. Add a **PostgreSQL** database so `DATABASE_URL` is set.
4. Click **Run** to try it in Replit's preview, then **Deploy** (publish) to get a public URL. Deployments read secrets from their own settings, so check that they are set there too.

## Tests

`tests/decision/test_reviewer_web.py` covers:
- reading keys from the environment, including rejecting short keys and refusing to start without a reviewer;
- the page being served;
- reviewer and agent identities;
- the cross-agent queue, which agents cannot reach;
- the reconsider flow, then the history;
- decisions surviving a restart through the journal;
- the packaged database schema matching `sql/decision_schema.sql`.

The PostgreSQL store test also covers the new cross-agent listing. The page itself was checked in a headless browser: sign-in, the queue, a reconsideration, a resolution, the history tab, and a phone-width layout with no sideways scrolling.
