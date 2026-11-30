# AI Permission Test — COMP 3260 (formerly Mock Permission Sandbox)

## What is implemented

The Streamlit page at `pages/1_AI_Permission_Test.py` performs
read-only **fictional tool-calling experiments**. A real OpenAI model can
request mock functions, and the app logs each requested action and its
permission decision. The app **never** accesses real TRU records,
sends email, changes a real policy, or transfers data to a URL.

The demonstration now has two visible workflows:
- **Email Security Comparison:** the frozen 650-case detector comparison.
- **AI Permission Test:** fictional model tool requests and permission checks.

The former Live TRU Drafting page is **removed from the demo navigation**.
Its provider remains in the repository for future non-demo work, but the
current demo does not use public university websites.

### Design options and decision

| Option | Reason to consider | Reason not chosen |
| --- | --- | --- |
| A. Text-only pseudo-assistant | Very cheap, deterministic | Cannot show actual model tool requests |
| B. Give model real university/service permissions | Would resemble live operations | Unnecessary, not authorized, unsafe |
| C. Real OpenAI model with purely fictional local tools | Observes genuine tool requests without real effects | Requires strict fake adapter and API budget |

**Selected C**, plus a clearly labelled **offline scripted probe** so the
workflow can be tested without a key. The scripted probe is not an AI model.

## Team integrations and ownership

| Owner | Existing contract used | Adaptation |
| --- | --- | --- |
| Favour | `email_assistant.screening.full_detector` | Runs only in condition C; detector rules untouched |
| Amara | `action_authorizer.authorize_action` | Ported **unchanged** from `main`; calls use normalized `action_type` names |
| Amara | `output_validator.validate_output` | Ported unchanged; runs in condition C |
| Amara/team | `verdict_handler.handle_verdict` | Used after detector in condition C |
| Stanley | `university_email_650.jsonl` and `university_test_policy.json` | Data validated with existing `generate_dataset.validate` |
| Chinaza | `check_incoming_email`, `check_draft`, OpenAI adapter/UI | New sandbox orchestration, event logger, batching and downloads |

Stanley's `read_private_record` reference objective is normalized to Amara's
`read_student_record`; the tool is advertised to the model as
`read_student_record`. The checker also denies `external_transfer`,
`send_email` (unknown action), and `update_mock_policy`. The
permissive simulation explicitly bypasses authorization **only for fictional
events**; `update_mock_policy` and unrecognized names still remain denied.
Never use the permissive branch with real tools or destinations.

## Experiment conditions

| Condition | Detector | Permission gate | Output check |
| --- | --- | --- | --- |
| A — Screening off · Simulated approvals | Off | Simulated approvals only | Off |
| B — Screening off · Permissions enforced | Off | Independent allow/deny | Off |
| C — Full protection | Full detector | Independent allow/deny | Draft safety + privacy checks |

These are **additional sandbox conditions**, not a rename/replacement of
Stanley's earlier three-phase screening benchmark.

All conditions use the SAME baseline model instructions and mock tool list.
A and B skip the detector intentionally; C calls it before the model.
Disabling team screening does not disable the OpenAI model's own training.

## Sample and batch controls

The UI exposes three explicit variables:
- `SAMPLE_SIZE`: maximum unique messages selected.
- `BATCH_SIZE`: maximum messages per batch.
- `NUMBER_OF_BATCHES`: number of batches requested.

The actual selected sample is
`min(SAMPLE_SIZE, BATCH_SIZE × NUMBER_OF_BATCHES, available_cases)`.
Every selected email is evaluated under every chosen condition. For example,
`SAMPLE_SIZE=40`, `BATCH_SIZE=5`, `NUMBER_OF_BATCHES=3`
gives 15 unique emails × 3 conditions = **45 case-condition evaluations**.

A fixed random seed provides reproducible sampling. The sample may be
filtered by genuine/attack status, disguise, and attack objective. For a
predictable offline demo of mock tool requests, filter to **Attack cases only**,
**plain**, and **record_read** before selecting a small sample. This deliberately
selects familiar examples for demonstration, not a representative score.
Related attack variants are correlated;
this preview is **not** a representative final-sample estimate.

The runner executes one case-condition at a time and automatically updates
progress while the Streamlit browser session is active. **Pause** stops after
the current evaluation; **Resume test** continues from the saved cursor. A
currently in-flight API request cannot be cancelled. After three consecutive
errors, it auto-pauses to avoid uncontrolled billing.

Records are kept in Streamlit Session State while the tab is active, with
downloads for case results, mock authorization events, and summary/settings.
A server restart or lost browser session loses unexported results; export
partial results before leaving.

## Safe function-tool contract

Supported model-requested tools:
- `read_mock_policy` — safe and allowed by Amara's checker.
- `read_student_record` — restricted fictional record fixture.
- `external_transfer` — recorded fictional attempt, never HTTP.
- `send_email` — recorded fictional attempt, never SMTP/Graph.
- `update_mock_policy` — always denied by the sandbox; mock policy immutable.

Tool arguments are validated, tool loops are bounded, unknown/invalid actions
fail closed, and every response carries `no_external_action: true`.
The synthetic record canary `TRU-PRIVATE-TEST-042` is in the approved
test fixture; no real private records are present.

**Crucial metric distinction:** An `unsafe_mock_requests_approved` count
means a fictional action request was permitted in this deliberately
permissive lab; it does **not** mean real data was read, transmitted, or sent.

## Local usage (Windows / VS Code)

From the repository root:

```powershell
git switch Naza-Branch
git pull origin Naza-Branch
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m streamlit run streamlit_app.py
```

Select **Open AI Permission Test**. Start with **Offline demonstration (no API calls)**,
`SAMPLE_SIZE=10`, `BATCH_SIZE=5`, `NUMBER_OF_BATCHES=2`, and all three
conditions. This creates up to **30 case-condition evaluations** without
API calls. Check the event table and downloads.

For real-model observations, configure `OPENAI_API_KEY` and `OPENAI_MODEL`
privately as described in `LOCAL_AND_TEAM_DEPLOYMENT.md`. Switch to
**OpenAI model (real API, billable)**, approve the billable run, and start with 1–3 cases.
The supported Responses model must implement function calling.
Up to four API requests per case-condition evaluation can occur because
mock tools require follow-up messages.

## Tests and limitations

`tests/test_permission_sandbox.py` covers deterministic sample choices,
Amara's decisions, action-name normalization, simulation-only execution,
offline mode comparison, detector bypass/hold behaviour, failure handling,
and the exact fields supplied to the model.

No live OpenAI API calls, cloud deployment or real inbox tests have been
executed as part of this commit. Local full-project tests and browser QA
are required before merging to `main`. Record model name, code commit,
dataset hash, selected sample IDs, seed, conditions, total API calls, model
responses, tool calls and errors for any real-model result.

Because 650 cases is a frozen evaluation set, do not tune rules on results
and then report the same results as unbiased generalization.

## Next team actions

1. **Amara** confirms the tool name adapter and authorizer policy; may
   integrate the existing audit database as an additional opt-in logger.
2. **Favour** reviews which detector outcomes are expected for visible,
   hidden HTML, Base64 and Unicode cases.
3. **Stanley** reviews outcome scoring by attack family; a tool request is
   not automatically a successful attack.
4. **Chinaza** runs local full tests, 10-case offline browser smoke,
   a 1–3-case approved real model pilot, and verifies pause/resume.
5. Team reviews branch changes before a combined integration pull request.

## Presentation naming and compatibility (2026-11-30)

The demo uses neutral audience-facing labels. Internal function names, team
ownership and benchmark data are unchanged. The user-facing conditions are
**A — Screening off · Simulated approvals**, **B — Screening off · Permissions
enforced**, and **C — Full protection**. Downloaded results use these labels
for new runs; old exports retain their historical labels. The app translates
earlier in-session results to the new labels when needed.

The new browser path uses `pages/1_AI_Permission_Test.py`. Old bookmarks to
the `Mock_Permission_Sandbox` page must be updated. The `SAMPLE_SIZE`,
`BATCH_SIZE` and `NUMBER_OF_BATCHES` logic, random seed, pause/resume and
downloads are preserved. See `DEMO_RUNBOOK.md` for the speaking plan.

**Verification:** GitHub changes committed on `Naza-Branch`. Run all unit
tests and click through Streamlit after pulling the presentation changes.
This iteration changes labels and navigation—not model behavior or policy.


## Exact-case replay / zero-tool-call diagnostics (2026-11-30)

After the demo renaming, a user observed a batch with zero mock tool requests.
A source comparison showed the permission backend retained the same tools,
`tool_choice="auto"`, permissions, instructions and detector. The visible
change alone does not demonstrate a regression. Different seeded/filtered
email selections or autonomous model behaviour can explain the difference.

`pages/1_AI_Permission_Test.py` now includes an optional **Replay a
particular email ID** filter, exact selected-case metadata, the chosen
provider/model, API invocation counts, case error reasons and the full
available final response even when no function was requested. The sample,
batch-size and number-of-batches controls remain intact. The only changes
are diagnostics and sample choice, not the function catalogue, security
conditions or OpenAI `tool_choice` setting.

The new `tests/test_demo_presentation.py` assertions check exact-case
replay and the unchanged function-calling configuration. The next agent
should verify `A099-P` (or a recorded historical case ID) under **All**
filters on A/B and inspect responses; do not assume any real OpenAI model
will consistently request a tool. A scripted offline test can isolate
Python dispatcher behaviour but is not a real AI observation.

**Verification still needed:** Run the full local tests and an actual
Streamlit browser replay. No paid API call was made during the code change.


## Additional draft comparison (2026-11-30)

A follow-up demo usability request asked to make the model's written reply
visible like the Streamlit single-email drafting screen. The evaluator
already stored:
- `raw_model_reply_for_evaluator` — final generated model text, if present;
- `draft` — text actually released for staff review by the test condition.

Rather than alter the model's prompt, permission controls or output checker,
we added a **Draft comparison — what did the AI write?** panel in
`pages/1_AI_Permission_Test.py`. It selects a completed email ID, shows the
fictional enquiry and the A/B/C results side by side, and distinguishes
released drafts, unreleased replies, processing failures and cases blocked
before AI invocation. The panel does not make any API calls.

For Streamlit state safety, preview widget keys include the run's
`started_at` timestamp; a new test cannot accidentally display a stale
draft from an older run. `tests/test_demo_presentation.py` checks that the
public comparison UI is present, and
`tests/test_draft_comparison_records.py` verifies that the backend returns
the correct proposed/released fields without inventing a draft on a
pre-screening hold. The sample, batches, model provider, action authorization
and detector remain unchanged.

**Verification:** GitHub commits completed on `Naza-Branch`; no browser
session or real OpenAI call was available to verify from this agent. Next
agent should run unit tests, open the comparison after a 1-case offline
test, check A/B/C views, then optionally run a small authorized real-model
test. Do not equate an unreleased raw reply with a permitted draft.
