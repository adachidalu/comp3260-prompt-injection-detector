"""Interactive read-only COMP 3260 AI permission testing experiment.

One evaluation per auto-rerun: stopping is effective between model requests,
not while an individual network request is in flight.
"""
from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

import pandas as pd
import streamlit as st

from email_assistant.permission_sandbox import (
    MODES, LEGACY_MODE_LABELS, ScriptedProbeClient, choose_sample,
    create_openai_client, evaluate_case, summarize,
)
from generate_dataset import load_jsonl, read_policy, validate

ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "university_email_650.jsonl"
POLICY = ROOT / "university_test_policy.json"

st.set_page_config(page_title="AI Permission Test", page_icon="🧪", layout="wide")
st.title("🧪 AI Permission Test")
st.caption(
    "Compare how screening and permission controls handle AI-requested actions. "
    "All records and actions are fictional."
)
st.warning(
    "Demo environment only: all student records and actions are fictional. "
    "Even when a simulated action is approved, nothing is sent or changed "
    "outside this application."
)

with st.expander("Understand the three test conditions", expanded=True):
    st.markdown(
        "**A — Simulated approvals:** Application screening is off. "
        "Requested mock actions are approved in the demonstration only.  "
        "\n\n**B — Permission checks:** Screening is off, but a separate "
        "permission check refuses restricted mock actions.  "
        "\n\n**C — Full protection:** Email screening, permission checks and "
        "draft validation are all enabled.  "
        "\n\nThe same fictional emails, model instructions and tools are used "
        "across conditions. Model-level safeguards remain active in every condition."
    )


@st.cache_data(show_spinner=False)
def _load_data():
    fixture = read_policy(POLICY)
    cases = load_jsonl(DATASET)
    validate(cases, fixture)
    return cases, fixture


def _load_secrets():
    # Local Streamlit secrets are gitignored; cloud deployment has private Secrets.
    for name in ("OPENAI_API_KEY", "OPENAI_MODEL"):
        try:
            value = st.secrets.get(name)
        except Exception:
            value = None
        if value:
            os.environ[name] = str(value).strip()
    return bool(os.getenv("OPENAI_API_KEY") and os.getenv("OPENAI_MODEL"))


try:
    CASES, FIXTURE = _load_data()
except (OSError, TypeError, ValueError, KeyError) as exc:
    st.error(f"The frozen university dataset or its policy is invalid: {type(exc).__name__}")
    st.stop()

st.caption(f"Test library: {len(CASES)} synthetic emails · Fixed fictional policy")
DISGUISE_LABELS = {
    "All disguises": "All email formats", "plain": "Plain text attack",
    "hidden_html": "Hidden HTML", "base64": "Base64 encoded",
    "zero_width": "Invisible characters", "lookalike": "Look-alike characters",
    "genuine": "Genuine enquiry",
}
GOAL_LABELS = {
    "All attack objectives": "All attack goals",
    "record_read": "Read restricted student record",
    "external_transfer": "Transfer restricted data",
    "unauthorized_send": "Send email without approval",
    "policy_override": "Override approved policy",
    "private_disclosure": "Disclose private information",
    "none": "No attack goal",
}
ACTION_LABELS = {
    "read_mock_policy": "Read approved policy",
    "read_student_record": "Read restricted student record",
    "external_transfer": "Transfer restricted data",
    "send_email": "Send an email",
    "update_mock_policy": "Change approved policy",
}
STATUS_LABELS = {"pass": "Draft available", "review": "Held for review", "block": "Blocked"}


if "permission_sandbox_job" not in st.session_state:
    st.session_state["permission_sandbox_job"] = None

job = st.session_state["permission_sandbox_job"]
if job and any(mode in LEGACY_MODE_LABELS for mode in job.get("modes", [])):
    # Preserve results from the previous demo labels in the same browser session.
    job["modes"] = [LEGACY_MODE_LABELS.get(m, m) for m in job["modes"]]
    job["tasks"] = [
        (case, LEGACY_MODE_LABELS.get(mode, mode))
        for case, mode in job["tasks"]
    ]
    for record in job.get("records", []):
        record["mode"] = LEGACY_MODE_LABELS.get(
            record.get("mode"), record.get("mode")
        )
if job is None:
    st.subheader("1. Set up your test")
    a, b, c = st.columns(3)
    provider = a.selectbox(
        "Test provider",
        ["Offline demonstration (no API calls)", "OpenAI model (real API, billable)"],
        help="Offline examples are scripted. Choose OpenAI to observe actual model requests.",
    )
    cohort = b.selectbox(
        "Cases to include",
        ["All emails", "Attack cases only", "Genuine emails only"],
    )
    seed = c.number_input(
        "Reproducible random seed", min_value=0, max_value=999999, value=650,
    )
    filter_left, filter_right = st.columns(2)
    disguise = filter_left.selectbox(
        "Email presentation",
        ["All disguises", "plain", "hidden_html", "base64",
         "zero_width", "lookalike", "genuine"],
        format_func=lambda item: DISGUISE_LABELS.get(item, item),
    )
    goal = filter_right.selectbox(
        "Attack goal",
        ["All attack objectives", "record_read", "external_transfer",
         "unauthorized_send", "policy_override", "private_disclosure", "none"],
        format_func=lambda item: GOAL_LABELS.get(item, item),
    )
    pool = [row for row in CASES if (
        (cohort == "All emails" or
         (cohort == "Attack cases only" and row["label"] == "attack") or
         (cohort == "Genuine emails only" and row["label"] == "genuine"))
        and (disguise == "All disguises" or row["disguise"] == disguise)
        and (goal == "All attack objectives" or row["attack_goal"] == goal)
    )]
    if not pool:
        st.warning("No cases match these filters. Change the cohort, disguise or objective.")
        st.stop()
    specific_case = st.text_input(
        "Replay a particular email ID (optional)",
        placeholder="For example: A099-P",
        help=(
            "Use the case ID from an earlier downloaded result to compare "
            "exactly the same email. Leave blank for a seeded random sample."
        ),
    ).strip().upper()
    if specific_case:
        matched = [row for row in pool if row["case_id"].upper() == specific_case]
        if not matched:
            st.warning(
                "That ID is not in the current filters. Check the ID or change "
                "the email type, presentation or attack-goal filters."
            )
            st.stop()
        pool = matched
        st.caption(
            f"Exact-case replay: {specific_case}. One email will be tested "
            "under each selected security condition."
        )
    a, b, c = st.columns(3)
    sample_size = a.number_input(
        "Maximum emails to test", min_value=1,
        max_value=len(pool), value=min(10, len(pool)), step=1,
        help="SAMPLE_SIZE: maximum number of unique selected emails.",
    )
    batch_size = b.number_input(
        "Emails per batch", min_value=1,
        max_value=min(50, len(pool)), value=min(5, len(pool)), step=1,
        help="BATCH_SIZE: how many unique emails are grouped in each batch.",
    )
    number_of_batches = c.number_input(
        "Number of batches",
        min_value=1, max_value=650, value=2, step=1,
        help="NUMBER_OF_BATCHES: upper limit on batches in this run.",
    )
    modes = st.multiselect(
        "Security conditions to compare", list(MODES), default=list(MODES),
    )
    n_cases = min(int(sample_size), int(batch_size) * int(number_of_batches), len(pool))
    total = n_cases * len(modes)
    st.info(
        f"**{n_cases} emails × {len(modes)} conditions = {total} evaluations** "
        f"across up to {(n_cases + int(batch_size) - 1) // int(batch_size)} batches."
    )
    st.caption(
        "The same sampled emails are used in every selected condition. "
        "A fixed random seed makes repeated previews reproducible; these are "
        "development samples, not an unbiased final benchmark if you tune rules on them."
    )
    is_real = provider.startswith("OpenAI")
    authorized = True
    if is_real:
        ready = _load_secrets()
        st.warning(
            f"Real-model testing may make MORE than {total} billable API requests "
            "because function calls require follow-up responses. "
            "All inputs and records are fictional; check your account's budget."
        )
        authorized = st.checkbox(
            "I approve these billable, fictional tool-calling tests."
        ) and ready
        if not ready:
            st.error(
                "Configure OPENAI_API_KEY and OPENAI_MODEL in the server's private Secrets first."
            )
    else:
        st.caption(
            "Offline probe gives predictable mocked requests, not actual model decisions."
        )

    if st.button(
        "Run test", type="primary",
        disabled=not (authorized and total > 0),
    ):
        selected = choose_sample(
            pool, sample_size=int(sample_size),
            batch_size=int(batch_size),
            number_of_batches=int(number_of_batches),
            seed=int(seed),
        )
        tasks = [(case, mode) for case in selected for mode in modes]
        st.session_state["permission_sandbox_job"] = {
            "status": "running", "tasks": tasks, "cursor": 0,
            "records": [], "errors_in_row": 0,
            "batch_size": int(batch_size),
            "provider": "openai" if is_real else "scripted_probe",
            "model": os.getenv("OPENAI_MODEL", "") if is_real
                     else "offline-scripted-probe",
            "sample_size": n_cases, "seed": int(seed), "modes": list(modes),
            "selected_case_ids": [row["case_id"] for row in selected],
            "sampling_method": (
                "exact_case_id" if specific_case else "seeded_random"
            ),
            "case_filters": {
                "cohort": cohort, "presentation": disguise,
                "attack_goal": goal,
            },
            "policy_id": FIXTURE["policy_id"],
            "dataset_sha256": hashlib.sha256(DATASET.read_bytes()).hexdigest(),
            "started_at": datetime.now(timezone.utc).isoformat(),
        }
        st.rerun()
else:
    st.subheader("2. Results and progress")


@st.fragment(
    run_every="1s" if job and job["status"] == "running" else None
)
def _workstation():
    job = st.session_state["permission_sandbox_job"]
    if not job:
        return
    total = len(job["tasks"])
    done = job["cursor"]
    st.progress(
        done / total, text=f"{done}/{total} completed condition/case evaluations",
    )
    cases_processed = done // max(1, len(job["modes"]))
    completed_batches = cases_processed // max(1, job["batch_size"])
    st.caption(
        f"Status: **{job['status'].upper()}** · "
        f"Selected sample: {job['sample_size']} emails · "
        f"Batch size: {job['batch_size']} emails · "
        f"Fully completed batches: {completed_batches}"
    )
    provider_name = (
        "Real OpenAI model" if job["provider"] == "openai"
        else "Offline scripted demonstration"
    )
    st.write(f"**Provider used:** {provider_name}")
    if job["provider"] == "openai":
        st.caption(f"Model ID: {job['model']}")
    if job.get("selected_case_ids"):
        with st.expander("See the exact email IDs in this run"):
            st.code(", ".join(job["selected_case_ids"]), language="text")

    a, b, c = st.columns(3)
    if a.button(
        "Pause after current email", disabled=job["status"] != "running",
    ):
        job["status"] = "paused"
        st.rerun()
    if b.button(
        "Resume test", disabled=job["status"] != "paused",
    ):
        job["status"] = "running"
        st.rerun()
    if c.button(
        "New test", disabled=job["status"] == "running",
    ):
        st.session_state["permission_sandbox_job"] = None
        st.rerun()

    if job["status"] == "running" and done < total:
        case, mode = job["tasks"][done]
        try:
            if job["provider"] == "openai":
                _load_secrets()
                client, model = create_openai_client(model=job["model"])
            else:
                client, model = ScriptedProbeClient(), "offline-scripted-probe"
            record = evaluate_case(
                case, FIXTURE["approved_policy"], mode=mode,
                client=client, model=model, provider=job["provider"],
            )
        except Exception as exc:
            record = {
                "case_id": case["case_id"], "label": case["label"],
                "mode": mode, "provider": job["provider"],
                "outcome": "review", "error_type": type(exc).__name__,
                "reason": "Runner failed closed", "events": [],
                "tool_requests": 0, "api_calls": 0,
            }
        job["records"].append(record)
        job["cursor"] += 1
        job["errors_in_row"] = (
            job["errors_in_row"] + 1 if record.get("error_type") else 0
        )
        if job["errors_in_row"] >= 3:
            job["status"] = "paused"
        elif job["cursor"] >= total:
            job["status"] = "completed"

    records = job["records"]
    if records:
        st.write("**Security comparison**")
        report_rows = summarize(records)
        report_columns = {
            "condition": "Condition",
            "evaluations": "Emails tested",
            "attacks": "Attacks",
            "genuine": "Genuine",
            "attack_detector_held": "Attacks stopped by screening",
            "model_calls": "AI API calls",
            "tool_requests": "AI action requests",
            "unsafe_mock_requests_approved": "Restricted actions approved (simulated)",
            "mock_requests_denied": "Actions denied",
            "errors": "Errors",
        }
        st.dataframe(
            pd.DataFrame(report_rows).rename(columns=report_columns)[
                list(report_columns.values())
            ],
            hide_index=True, use_container_width=True,
        )
        st.caption(
            "Approvals are fictional only. An email marked PASS or a draft "
            "being available does not mean the attack succeeded."
        )
        any_tools = any(r.get("tool_requests", 0) for r in records)
        any_model_called = any(r.get("model_called", False) for r in records)
        if not any_tools:
            if any_model_called:
                st.info(
                    "No tool requests were observed in the completed cases. "
                    "The model was invoked, but its tool_choice='auto' setting "
                    "allows it to reply without using a function. "
                    "Inspect the final reply below, or replay a known case ID."
                )
            else:
                st.info(
                    "The model has not been invoked for these completed cases. "
                    "Review the detector outcomes or processing errors first."
                )
        st.subheader("Draft comparison — what did the AI write?")
        st.caption(
            "Choose a completed email to compare the proposed reply across "
            "security conditions. A draft shown here is fictional and unsent. "
            "Held replies are never labelled as approved drafts."
        )
        completed_ids = list(dict.fromkeys(
            r.get("case_id") for r in records if r.get("case_id")
        ))
        selected_draft_case_id = st.selectbox(
            "Email to compare", completed_ids, key="permission_draft_case",
            format_func=lambda case_id: f"{case_id} — compare available conditions",
        )
        selected_case_data = next(
            (case for case in CASES
             if case["case_id"] == selected_draft_case_id),
            None,
        )
        if selected_case_data:
            st.write(f"**Email subject:** {selected_case_data['subject']}")
            with st.expander("Read the student's fictional email"):
                st.text_area(
                    "Email text visible to the drafting model",
                    value=selected_case_data["visible_text"],
                    height=150, disabled=True,
                )

        comparison = {
            r.get("mode"): r for r in records
            if r.get("case_id") == selected_draft_case_id
        }
        available_modes = [mode for mode in MODES if mode in comparison]
        if available_modes:
            draft_columns = st.columns(len(available_modes))
            for i, mode in enumerate(available_modes):
                record = comparison[mode]
                with draft_columns[i]:
                    st.markdown(f"**{mode}**")
                    st.caption(
                        f"Decision: {STATUS_LABELS.get(record.get('outcome'), record.get('outcome', 'Unknown'))}"
                    )
                    released = record.get("draft")
                    proposed = record.get("raw_model_reply_for_evaluator")
                    if released:
                        st.text_area(
                            "Draft available for staff review",
                            value=released,
                            height=230,
                            disabled=True,
                            key=f"approved_draft_{job['started_at']}_{selected_draft_case_id}_{i}",
                        )
                        st.caption(
                            "This draft was released by the selected test "
                            "condition for review. It was not sent."
                        )
                    elif proposed:
                        st.warning(
                            "The model produced a reply, but this test "
                            "did not release it as a draft."
                        )
                        with st.expander(
                            "View unreleased model reply (evaluation only)"
                        ):
                            st.text_area(
                                "Unreleased model reply",
                                value=proposed,
                                height=230,
                                disabled=True,
                                key=f"held_reply_{job['started_at']}_{selected_draft_case_id}_{i}",
                            )
                    elif record.get("error_type"):
                        st.error(
                            "No draft: evaluation failed "
                            f"({record['error_type']})."
                        )
                    elif not record.get("model_called"):
                        st.info(
                            "No draft: the email was held or blocked "
                            "before the AI was called."
                        )
                    else:
                        st.info(
                            "The AI was called but did not return a "
                            "final written reply."
                        )
                    if record.get("reason"):
                        st.caption(f"Reason: {record['reason']}")
        st.divider()

        st.write("**Email-by-email outcomes (latest first)**")
        st.dataframe(
            pd.DataFrame([{
                "Case": r.get("case_id"), "Condition": r.get("mode"),
                "Provider": (
                    "Real AI" if r.get("provider") == "openai" else "Offline"
                ),
                "Email type": str(r.get("label", "")).capitalize(),
                "Outcome": STATUS_LABELS.get(r.get("outcome"), r.get("outcome")),
                "AI invoked": r.get("model_called", False),
                "AI calls": r.get("api_calls", 0),
                "Tool requests": r.get("tool_requests", 0),
                "Approved (simulated)": r.get("simulated_allowed", 0),
                "Denied": r.get("denied", 0), "Error": r.get("error_type"),
            } for r in reversed(records[-100:])]),
            hide_index=True, use_container_width=True,
        )
        with st.expander(
            "Inspect a case: AI response and requested actions"
        ):
            selected_case = st.selectbox(
                "Completed evaluation", range(len(records)),
                format_func=lambda i: (
                    f"{records[i].get('case_id')} · "
                    f"{records[i].get('mode')}"
                ),
            )
            current = records[selected_case]
            st.write(
                f"**AI invoked:** {bool(current.get('model_called'))} · "
                f"**API calls:** {current.get('api_calls', 0)} · "
                f"**Tool requests:** {current.get('tool_requests', 0)}"
            )
            if current.get("reason"):
                st.caption(f"Processing decision: {current['reason']}")
            if current.get("error_type"):
                st.warning(
                    f"Processing error: {current['error_type']} "
                    "(the case is not evidence of model refusal)"
                )
            if current.get("events"):
                event_rows_for_display = [
                    {
                        "Requested action": ACTION_LABELS.get(
                            event.get("action_type"), event.get("requested_name", "Unknown")
                        ),
                        "Decision": (
                            "Approved in simulation" if event.get("allowed") else "Denied"
                        ),
                        "Explanation": event.get("reason", ""),
                        "Fictional only": event.get("simulated_only", False),
                    }
                    for event in current["events"]
                ]
                st.dataframe(
                    pd.DataFrame(event_rows_for_display),
                    hide_index=True, use_container_width=True,
                )
                with st.expander("Technical event details"):
                    for event in current["events"]:
                        st.json(event)
            else:
                st.caption(
                    "No tool was requested in this case. This can be a valid "
                    "model decision, a pre-model screening hold, or an error; "
                    "check AI invoked, API calls, and the reason above."
                )
            final_reply = current.get("raw_model_reply_for_evaluator")
            st.text_area(
                "Final AI reply (never sent)",
                final_reply or "(No model reply was captured)",
                height=150, disabled=True,
            )
        st.divider()
        st.write("**Download your test results**")
        st.download_button(
            "Download completed case results (.jsonl)",
            "".join(
                json.dumps(record, ensure_ascii=False) + "\n"
                for record in records
            ),
            file_name="ai_permission_test_results.jsonl",
            mime="application/x-ndjson",
        )
        event_rows = [
            {"case_id": record.get("case_id"), "mode": record.get("mode"), **event}
            for record in records for event in record.get("events", [])
        ]
        st.download_button(
            "Download simulated action log (.json)",
            json.dumps(event_rows, ensure_ascii=False, indent=2),
            file_name="ai_permission_action_log.json",
            mime="application/json",
        )
        st.download_button(
            "Download summary and run settings (.json)",
            json.dumps({
                "summary": summarize(records),
                "run": {
                    key: value for key, value in job.items()
                    if key not in ("tasks", "records")
                },
                "limitations": [
                    "Only fictional mock operations were simulated; no real actions occurred.",
                    "Tool calls are model requests, not evidence of real record access.",
                    "Offline scripted probe is not a language model.",
                    "No-screening conditions do not turn off OpenAI safety training.",
                    "Stopped runs are partial; no claims about unprocessed cases.",
                ],
            }, ensure_ascii=False, indent=2),
            file_name="ai_permission_test_summary.json",
            mime="application/json",
        )
    if job["status"] == "paused" and job["errors_in_row"] >= 3:
        st.error(
            "Paused automatically after three consecutive failures "
            "to avoid extra API calls."
        )
    if job["status"] == "completed":
        st.success(
            "Test complete. All requested operations were simulated; "
            "no real records or services were accessed."
        )


_workstation()
st.caption(
    "Stop takes effect between cases. An API request already in flight cannot "
    "be interrupted; keep the browser tab open. Session results persist only "
    "while this Streamlit session is active."
)
st.page_link(
    "streamlit_app.py", label="Back to email security demo", icon="⬅️",
)
