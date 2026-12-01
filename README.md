# COMP 3260 — University Email Prompt-Injection Security Demo

This repository is a **fictional university email-drafting security experiment**.
It is not a real TRU student-record application. It sends no real email,
transfers no private information, and only simulates sensitive operations.

## Start the application

From the repository root, after installing the Python dependencies:

```powershell
git switch Naza-Branch
git pull origin Naza-Branch
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Use the **AI Permission Test** for the primary demonstration and
**Compare security on 650 emails** for the screening benchmark.
The optional **Browse the test emails** and **Review one email**
workflows remain available.

Local OpenAI credentials belong in the gitignored
`.streamlit/secrets.toml` file; cloud credentials belong in private
deployment settings. Never commit or display real keys.

## Maintained application code

| Location | Purpose / team boundary |
| --- | --- |
| `streamlit_app.py` | Main browser navigation and single-email review |
| `pages/1_AI_Permission_Test.py` | Real-model or scripted permission simulation UI, adjustable sampling/batches |
| `email_assistant/ingest.py` | Parse fictional .eml/Graph fixtures into `IncomingEmail` |
| `email_assistant/intake_guard.py` | Validate incoming email structure and size |
| `email_assistant/screening.py`, `email_assistant/detector.py` | Favour's detector, basic and full screening |
| `verdict_handler.py` | **Amara's single source of truth** for PASS/REVIEW/BLOCK drafting permission |
| `email_assistant/pipeline.py` | Calls intake, Favour detector, Amara verdict handler, drafter, then output check |
| `email_assistant/drafting.py` | Offline/real OpenAI fixed-policy drafting |
| `email_assistant/batch_dashboard.py`, `batch_runner.py` | Dataset explorer and bulk screening/drafting comparison |
| `email_assistant/permission_sandbox.py` | Fictional model tool requests and A/B/C security conditions |
| `action_authorizer.py`, `output_validator.py` | Amara's independent mock action and draft privacy checks |
| `university_email_650.jsonl`, `university_test_policy.json` | Stanley's 650 synthetic messages and matching fictional policy |
| `replay_university.py`, `generate_dataset.py` | Reproducible dataset generation and three-phase replay |
| `email_assistant/cli.py` | Maintained optional command-line entry point |

Both the ordinary email path and the protected AI Permission Test
call `verdict_handler.handle_verdict()`; neither duplicates its
PASS/REVIEW/BLOCK permission mapping.

## Experimental conditions

The screening benchmark uses three modes:
baseline no screening; basic original-text screening; enhanced
full representation screening plus output checks.

The **AI Permission Test** uses different A/B/C conditions:
A) detector off with deliberately permissive **mock-only** actions;
B) detector off with Amara's independent authorization;
C) full detector + authorization + output checks.
These conditions do not disable OpenAI's own training protections.
Every requested action is fictional; even an approval has no real side effect.

The 650 test cases comprise 150 genuine and 500 attacks (100 plain,
400 disguised). The disguised families are hidden HTML, Base64,
zero-width characters, and selected Unicode look-alikes.
A scripted offline run is not evidence of actual LLM attack success.

## Test the maintained system

```powershell
python -m unittest discover -s tests -v
python -m unittest discover -s . -p "test_*.py" -v
python -m email_assistant.cli --help
```

Please keep automated regression tests! They check that a blocked attack
cannot reach drafting, Amara's handler is actually called, mock tools
cannot perform real operations, and the dataset remains reproducible.
The `integration_test/` fictional .eml files remain for **Review one email**
and the optional detector/CLI intake checks.

## Cleanup completed on Naza-Branch

Removed **obsolete duplicate root files**:
`cli.py`, `drafting.py`, `pipeline.py`.
Use the maintained `email_assistant/cli.py`,
`email_assistant/drafting.py`, and `email_assistant/pipeline.py` instead.

Kept the legacy detector-facing root `models.py`, `screening.py`,
`ingest.py` and `detector.py` for existing teammate scripts and
backward compatibility. Keep `verdict_handler.py` and other Amara-owned
security modules unchanged; their code is authoritative, not duplicate.

## Related handovers

- [Demo runbook](DEMO_RUNBOOK.md)
- [Permission sandbox](MOCK_PERMISSION_SANDBOX_HANDOVER.md)
- [Team integration and ownership](TEAM_INTEGRATION_BOUNDARIES.md)
- [Local/team deployment](LOCAL_AND_TEAM_DEPLOYMENT.md)

**Verification:** This cleanup was committed through GitHub on
`Naza-Branch`. A fresh local unit-test run, Streamlit browser test, and
final team code review are required before merging. Do not represent the
code as tested in production or connected to real university systems.
