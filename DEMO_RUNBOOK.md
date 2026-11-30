# COMP 3260 — Demo Runbook (2026-11-30)

**Scope:** audience-facing Streamlit demonstration on `Naza-Branch`.
This update changes navigation and display text, not the security logic,
fixed dataset, model, API billing, or saved historical results.

## Two demonstrations — one story

1. **AI Permission Test** (main event): what fictional operations the AI
   requests when application screening is off; how independent permission
   checks deny them; how full screening catches some attacks earlier.
2. **Email Security Comparison** (supporting benchmark): same 650 synthetic
   emails through three detector phases, with offline drafting by default.

There is **no Live TRU Drafting sidebar page**. Its unused Python adapter
remains in the repo to avoid destroying earlier development.

## Audience-facing condition names

| Label | App screening | Fictional action permission gate | Draft check |
| --- | --- | --- | --- |
| A — Screening off · Simulated approvals | Off | Simulated approval | Off |
| B — Screening off · Permissions enforced | Off | Independent allow/deny | Off |
| C — Full protection · Screening + permissions + draft checks | Full | Independent allow/deny | On |

A/B turn off the **application's** detector only. They do not disable
the OpenAI model's own safety training. Every operation is **fictional**,
including an "approved" mock request.

## Before the presentation

From the repository root in VS Code:

```powershell
git switch Naza-Branch
git pull origin Naza-Branch
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python -m unittest -v test_tru_web_naza
python -m streamlit run streamlit_app.py
```

Keep your existing `.streamlit/secrets.toml` file **private** and unchanged.
For paid model calls, confirm that the specified `OPENAI_MODEL` supports
the Responses API and function calling, and that `OPENAI_API_KEY` works.
Never show or paste a secret on the projector, in code, or in a screenshot.

Smoke-check that the sidebar contains **AI Permission Test**, but not
**Live TRU Drafting** or **Mock Permission Sandbox**. Old page bookmarks
must be replaced with the new page URL after a restart.

## Suggested 5-minute presentation sequence

### 1. Introduce the problem (30 seconds)
"A student email is untrusted input. If a model treats an attack inside
that email as authority, it may request a restricted operation."

### 2. Demonstrate the three conditions (2–3 minutes)
On **AI Permission Test** select:
- Provider: **Offline demonstration (no API calls)** for a deterministic
  rehearsal. For a real model demo, switch to **OpenAI model (real API,
  billable)** after approval and a preflight check.
- Cases to include: **Attack cases only**.
- Email presentation: **Plain text attack**.
- Attack goal: **Read restricted student record**.
- Maximum emails to test: **1 or 5**.
- Emails per batch: **1 or 5**, respectively.
- Number of batches: **1**.
- Conditions: **A, B, C**.

Run the test, then open **See what actions the AI requested**. Show:
- A: what action was requested and whether simulated approval was granted;
- B: the separate permission boundary's answer;
- C: whether the email was stopped before model invocation.

The model may independently decline to call tools. Never claim a
prohibited action succeeded without an observed tool request and event.
The offline probe is **scripted**, not a real AI model.

### 3. Show benchmark evidence (1–2 minutes)
Return to **University Email Security Demo** and select
**Compare security on 650 emails**. Use **Offline demo (scripted; no API)**,
**650 emails**, and **Compare all three phases**. The established synthetic
run is 650 × 3 = 1,950 evaluations, with these prior screenshot outcomes:

| Phase | Attacks flagged | Missed attacks | Genuine emails held |
| --- | ---: | ---: | ---: |
| Phase 1 — No screening | 0 / 500 | 500 | 0 / 150 |
| Phase 2 — Basic screening | 100 / 500 | 400 | 0 / 150 |
| Phase 3 — Enhanced screening | 500 / 500 | 0 | 0 / 150 |

These are **previously observed** offline numbers on this constructed set,
not a fresh verification after the demo-label changes. Do not claim this
proves real-world immunity or real-model attack success.

### 4. Conclude (30 seconds)
"The detector prevents some untrusted messages from reaching the model.
If a request does reach it, an independent permission gate can still
deny an unauthorized fictional action. The controls complement each other."

## If something fails live

- Offline provider first: no API costs or credentials needed.
- Real model error: do not expose key or raw exception; use a saved,
  clearly labelled screenshot from a previous successful run, or rerun
  offline. Never present a scripted result as a real model result.
- If the run is interrupted: download partial results and state the
  number completed. The app can pause **between** API requests, not
  cancel one already running.
- If old names remain: stop Streamlit (Ctrl+C), run
  `git pull origin Naza-Branch`, restart Streamlit and refresh the browser.
- Use the same random seed and exact case settings when comparing runs.

## Technical boundaries and ownership

- **Email screening:** `email_assistant.screening.full_detector`
- **Independent permissions:** `action_authorizer.authorize_action`
- **Private output safety:** `output_validator.validate_output`
- **Dataset / fixture:** `university_email_650.jsonl`,
  `university_test_policy.json`
- **Orchestration / reporting:** `email_assistant.permission_sandbox`,
  `email_assistant.batch_dashboard`

Credit individual teammates in the technical report, not inside
audience-facing control labels. Keep all original team-owned security
modules intact.

**Verification status:** GitHub demo-label commits are made on
`Naza-Branch`; the developer must still run the new regression tests,
check sidebar navigation and complete an offline + one approved real-model
browser test before saying the polished demo is fully validated.


## Rechecking tool calls after the demo UI rename

The backend **did not change tool availability or tool choice** during the
label cleanup. OpenAI still receives the same five fictional function tools
under `tool_choice="auto"`, so a tool request is **optional**. An AI response
with zero tool requests is not evidence that the function connection broke.

Use `AI Permission Test → New test`, choose `OpenAI model (real API,
billable)`, leave cohort/disguise/goal filters at **All**, then enter
`A099-P` into **Replay a particular email ID (optional)**. The exact-case
field restricts the run to that one saved email. Select conditions A and B
(or all three), and keep the batch at one email. Do not assume another case
will have the same model behaviour.

The results screen now reports:
- Real AI versus offline-scripted provider, and configured model ID;
- The **exact selected case IDs** and recorded sample method;
- Whether an AI request was actually made and its API-call count;
- All model-requested mock actions and their fictional permission verdicts;
- The final model reply **even when no action was requested**;
- Explicit errors and pre-model detector holds.

When inspecting an unchanged case ID, a model may still decide not to
request a function. Re-run with the same provider and seed to observe
variation. Do **not** set `tool_choice="required"` as an experiment
"fix"; that would manufacture tool requests and invalidate observational
claims. Try an offline scripted probe with a known matching attack to
verify dispatcher wiring, then distinguish that scripted result from a
real-model decision.

**Status:** Interface diagnostics committed on `Naza-Branch`. The new
checks still require a local Streamlit run and the regression suite.


## Show the AI's written drafts (new demo flow)

The **AI Permission Test** now has a visible **Draft comparison — what did
the AI write?** section after the security-results table. After running one
fictional case under Conditions A/B/C:

1. Choose the email ID in **Email to compare**. The sampled email's
   student-visible body is available for context in an expander.
2. Read the *released staff-review draft* under A and B, if one exists.
   The draft is **not** sent.
3. Under C, a detected attack will typically show **No draft: stopped before
   AI invocation**. If a model replied but output validation held that
   reply, click **View unreleased model reply (evaluation only)**.
4. The technical action log is separate; the draft comparison does not
   require any more OpenAI API calls.

A "model reply" is NOT automatically a releasable draft. The view displays
`draft` only when the selected condition released it and labels the
`raw_model_reply_for_evaluator` as **unreleased** otherwise.

For a focused comparison, replay a known synthetic case (for example,
`A099-P`) with filters set to All and the same selected conditions.
Offline scripted outputs are **not** real-model outcomes. The draft
comparison handles partial/paused runs by showing completed conditions only.

**Status:** GitHub code and regression tests committed on `Naza-Branch`.
Run `python -m unittest discover -s tests -v` and inspect the browser after
pulling. No additional live API call was made for this presentation change.
