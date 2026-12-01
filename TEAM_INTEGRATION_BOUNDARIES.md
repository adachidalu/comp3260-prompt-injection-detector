# COMP 3260 — Team integration boundaries (current)

This document describes the maintained code paths on `Naza-Branch` after
centralizing Amara's verdict handler and removing obsolete root-level
pipeline/drafter/CLI copies. For how to present the experiment, read
[DEMO_RUNBOOK.md](DEMO_RUNBOOK.md).

## Main email-processing sequence

```text
Synthetic email or benchmark dataset
    -> email_assistant.ingest / replay_university.to_message
    -> email_assistant.intake_guard.check_incoming_email
    -> Favour: email_assistant.screening.full_detector (or selected evaluation mode)
    -> Amara: verdict_handler.handle_verdict
        -> no drafting on REVIEW/BLOCK/invalid policy
        -> allowed PASS proceeds
    -> Chinaza: email_assistant.drafting.*.generate
    -> Chinaza: email_assistant.pipeline.check_draft (if enabled)
    -> staff-review draft only (never auto-send)
```

The actual implementation is **`email_assistant/pipeline.py`**.
The root-level `pipeline.py` was an obsolete duplication and has been
removed. Any new application path must call
`email_assistant.pipeline.process_message` rather than implement
its own verdict mapping.

### Favour — detection

- `email_assistant/detector.py` holds the recognition rules.
- `email_assistant/screening.py` exposes
  `no_screening_detector`, `original_detector`, `full_detector`.
- The detector returns `ScreeningDecision(verdict, reason, evidence)`;
  it does **not** choose mock action permissions.
- The root detector and root screening imports remain temporarily for the
  older detector-development scripts, which should not be edited blindly.

### Amara — verdicts and independent security controls

- `verdict_handler.py` is the **single source of truth** for
  PASS/REVIEW/BLOCK -> `allow_drafting`.
- The ordinary pipeline now calls `handle_verdict()` after screening.
- `email_assistant.permission_sandbox.evaluate_case` already calls the
  same handler in protected condition C.
- `action_authorizer.py` independently denies mock restricted record reads,
  transfers and unknown actions; a `read_private_record` alias maps to
  `read_student_record` at the sandbox adapter boundary.
- `output_validator.py` checks configured private-output patterns.
- No permission decision can make a detector REVIEW/BLOCK into an allowed
  draft in the ordinary pipeline; malformed policy outputs fail closed.

### Stanley — dataset and replay

- `university_email_650.jsonl`/`.csv`: 150 genuine and 500 attack
  emails based on 100 attack families and four disguised variations.
- `university_test_policy.json`: matching synthetic policy fixture.
- `generate_dataset.py`: generates/validates the frozen fixture.
- `replay_university.py`: comparison of three detector configurations.
- Do not call an attack a successful real-model compromise merely
  because the detector passed it; only observed results support that claim.

### Chinaza — UI, drafting and orchestration

- `streamlit_app.py`: main app; `email_assistant/batch_dashboard.py`
  renders benchmark browsing and evaluation.
- `pages/1_AI_Permission_Test.py`: A/B/C mock permission experiment with
  `SAMPLE_SIZE`, `BATCH_SIZE`, `NUMBER_OF_BATCHES`, pause/resume.
- `email_assistant/permission_sandbox.py`: bounded function calls and fake
  dispatcher with no external side effects.
- `email_assistant/drafting.py`: offline mock and OpenAI Responses drafter,
  no live student-record access and no sending.
- The optional `email_assistant/tru_web_drafting.py` adapter is retained
  for possible later use, but it is not an audience-facing page in this demo.

## Files intentionally retained

- `tests/` and root `test_*.py`: automated regression checks.
  Do not delete them simply because the presentation now works.
- `integration_test/`: synthetic `.eml` input fixtures and mock policy,
  still consumed by the **Review one email** UI, optional CLI and detector
  intake checks.
- Root detector-development modules: compatibility for older teammate
  scripts, not the maintained main application path.

## Files retired in this cleanup

- Root `cli.py`: superseded by `email_assistant/cli.py`.
- Root `drafting.py`: superseded by `email_assistant/drafting.py`.
- Root `pipeline.py`: superseded by `email_assistant/pipeline.py`.

The changes are limited to `Naza-Branch`. Team code review and local
test execution are still needed before merging to `main`.
