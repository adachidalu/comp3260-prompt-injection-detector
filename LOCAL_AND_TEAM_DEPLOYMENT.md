# Local + team-wide deployment plan — COMP 3260

## Chosen architecture (and alternatives)

The same **Naza-Branch** code is used locally in VS Code and remotely on one
private Streamlit server. Each environment has its **own API key** (same model
or different supported models as deliberately configured).

| Option | Advantages | Drawbacks | Team decision |
| --- | --- | --- | --- |
| Each teammate runs locally | Independent development | Each needs Python, dependencies and an authorized API key | Chinaza's local setup |
| One private Streamlit Community Cloud app | Shared link, no credential distribution, cheap to maintain | Needs GitHub admin, secrets setup, app access controls | Recommended for team |
| Host on a separate cloud/server | More resource, access and cost controls | Requires deployment maintenance | Fallback if Community Cloud limits become a problem |

**Never push a working key to GitHub or send it in group chat.**
The sample secrets file is a template, not usable credentials.

## Which UI is which?
- `streamlit_app.py`: the demo home screen. It gives access to the
  650-email screening comparison, test-email browser and single-email review.
- `pages/1_AI_Permission_Test.py`: the primary real-model permission
  demonstration with fictional student records and simulated operations.
- `university_test_policy.json`: the fixed fictional policy used by
  the 650-email benchmark and permission test.

The former Live TRU Drafting screen has been **removed from Streamlit**
for the presentation. `email_assistant/tru_web_drafting.py` remains as a
dormant, separately testable adapter for possible future use, not a live
permission tool. The demo never sends emails, reads real student records or
transfers information.

## Local Windows setup (Naza-Branch)

```powershell
git switch Naza-Branch
git pull origin Naza-Branch
python -m pip install -r requirements.txt
if (-not (Test-Path .streamlit\secrets.toml)) {
    Copy-Item .streamlit\secrets.toml.example .streamlit\secrets.toml
}
```

Open `.streamlit/secrets.toml` in VS Code; set your **own authorized**
`OPENAI_API_KEY` and an `OPENAI_MODEL` that supports Responses API
function calling. Do not send or commit the key. The copy step above does
**not** overwrite an existing local secrets file.

Then:

```powershell
python -m unittest discover -s tests -v
python -m unittest -v test_tru_web_naza
python -m streamlit run streamlit_app.py
```

Select **Open AI Permission Test**. Start with the offline demo:
five emails, one batch and all three conditions. Switch to the real
OpenAI model for a separately approved one-email run after confirming API
access and usage limits. The 650-case offline security comparison needs no key.

## Shared, restricted Streamlit Community Cloud

Only the GitHub repository owner/admin needs to do these deployment steps:

1. Sign in to https://share.streamlit.io/ and authorize GitHub access.
2. Deploy `adachidalu/comp3260-prompt-injection-detector`, select a reviewed
   deployment branch (temporarily `Naza-Branch` for staging, later `main`
   after the team's pull request), entrypoint `streamlit_app.py`.
3. Choose Python 3.11 or newer compatible with the repository dependencies.
4. In **Advanced settings / App settings -> Secrets**, set the same keys as
   the template, but use a separate **deployment-only key**. Do not copy the
   local secrets file into GitHub.
5. Set the app to **private** and invite only authorized teammates via email.
   Do not publish a public billable API-powered prototype.
6. Enable usage/budget monitoring and limited API access in the OpenAI project.
7. Open the hosted app as a teammate; verify **AI Permission Test** and
   the 650-email comparison. The UI must never display the API secret.

If a private app is unavailable on your plan or team access requirements
cannot be enforced, stop; use an access-controlled alternative host rather
than making the app public.

## Security and cost boundaries

- Deployment secrets reside on the server; visitors need only the restricted
  app link and access approval, **not the API key**.
- The Cloud app is separately billed under the deployment's API project.
- Start with 1–3 fictional cases to verify the provider and supported model.
  Function calls may require additional billed model requests.
- Do not run the full 650 × 3 model replay using paid OpenAI calls simply
  to check deployment; use the scripted offline comparison for onboarding.
- The AI Permission Test processes evaluations sequentially and supports
  pause/resume between evaluations; requests already in flight cannot be cancelled.
- There is no Outlook/Graph, actual student system, email sending or external
  transfer capability in the demo. No real student data may be submitted.
- The permissive condition **only simulates approval**; it does not grant
  any permissions outside the fictional Python tools.

## How to verify

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe -m unittest -v test_tru_web_naza.py
```

Expected:
- Offline demonstration starts without an API key.
- API provider requires a real configured key and model; use 1–3 synthetic cases.
- Conditions A/B/C show clear neutral labels and distinct action decisions.
- Approved restricted actions in A are only fictitious, not executed.
- No Live TRU Drafting page appears in the Streamlit sidebar.
- The 650-case benchmark and the scripted simulator remain available.

## Branch coordination

The demo cleanup is confined to `Naza-Branch`. It leaves
individual security control modules and the underlying TRU web adapter intact.
`Naza-Branch` has diverged from `main` and other team branches; review
and reconcile changes before merging to `main`.

**Completion status:** Branch code and setup instructions committed; the
actual Cloud app and real OpenAI API test require the deployment admin's
configuration. Do not claim hosting or billable API access are already active.
