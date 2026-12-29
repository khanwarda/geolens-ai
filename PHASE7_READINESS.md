# GeoLens AI · Phase 7 readiness report

**Local checks passed. Publication is pending.** The working copy contains the app, but only README.md and .gitignore are currently tracked. The hosted service has not been tested. No push or deployment was performed.

## Targeted live follow-up

The [original evaluation](evals/phase6_report.md) remains **15/18 (83.33%)**. English scored 7/9 and Roman Urdu 8/9. The three unavailable responses remain errors in that evaluation. All six original evaluation files passed [checksum verification](evals/phase6.sha256) before and after the follow-up.

Only the three previously failed prompts were sent to `gemini-3.1-flash-lite`. Python evaluated the live structured intents against the same fixed Open-Meteo ERA5 records. The smoke test and the 15 successful questions were excluded.

| Case | Language and measure | Original error | Expected | Actual | SDK time | Input / output tokens | Result |
|---|---|---|---:|---:|---:|---:|---|
| 04 | Roman Urdu · Lahore maximum, April 2024 | HTTP 504 | 37.20 °C | 37.20 °C | 886.18 ms | 328 / 93 | Pass |
| 05 | English · Islamabad minimum, September 2024 | HTTP 504 | 23.00 °C | 23.00 °C | 789.76 ms | 325 / 91 | Pass |
| 17 | English · Karachi daily mean above 32 °C, June 2024 | Connection error | 11 days | 11 days | 9,381.07 ms | 333 / 97 | Pass |

All three matched intent, numerical result and response language on the first attempt. The [separate record](evals/phase7_followup.json) contains questions, expected and actual answers, UTC timestamps, per-attempt timing and token counts. Total reported usage was 1,267 tokens across three requests. The set was selected for prior failures. It cannot establish a new general accuracy score or a causal benefit from retries.

## Reliability

- Ask GeoLens allows one initial attempt and two retries for transient transport failures or HTTP 504. Backoff is 5 then 10 seconds. The SDK's automatic retries are disabled. Each attempt has a 15-second timeout setting. Network delays and queueing may increase the time a user waits.
- No automatic retry on quota, authentication, invalid intent or malformed output. Error messages omit raw exceptions. The dashboard remains usable after retry exhaustion. The historical Phase 6 runner retains single-attempt scoring.
- The app limits request starts per process to one every five seconds and 500 per rolling 24 hours. The question length is limited to 500 characters and generation to 384 tokens. The reported free limits were 15 RPM, 250,000 TPM and 500 RPD. There is no project-wide accounting or per-user access control. Other workloads and restarts affect remaining quota.
- **154 offline tests passed.** Simulated failures covered recovery, retry exhaustion, delays, quota stops, redaction, UI fallback and protection against duplicate follow-up runs. Only the three cases above used live Gemini during this phase.

## Deployment checks

| Check | Evidence |
|---|---|
| Runtime | Python 3.12.14, Streamlit 1.69.0, root entry point `app.py`. Python 3.12 is supported in the [Community Cloud settings](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy). |
| Dependencies | Clean Linux virtual environment installed root `requirements.txt`. Both environments passed `pip check`. Direct HTTP transport dependency httpx2 is pinned. Transitive dependencies may change. |
| App startup | Streamlit AppTest loaded the app from a clean copy containing only runtime files. All three configurations loaded the 30 June rows and both charts. |
| Credentials | Tested no secret, environment variable and Streamlit Secrets separately using dummy values without submitting a query. The live follow-up used the Cloud network binding. Community Cloud will need its own secret if AI mode is enabled. |

## Pre-publication audit

The audit covered tracked and untracked publication candidates, the Git index, the single local commit, JSON data and evaluation artifacts, PDF text, metadata and links. It checked common credential formats, key assignments, private locations, email and phone patterns. Evaluation queries matched the fixed golden set. Weather URLs used the public Open-Meteo hosts and expected query parameters. No exposed credentials or personal information were identified in the reviewed files.

The example key field is empty. Git ignores local environment files, virtual environments, Streamlit secrets, backups and common private-key files. No ignored file is tracked. Browser tracebacks are disabled. These checks cannot guarantee that future changes or external logs are free of sensitive data. Review the final staged files before any authorized publication.

[Project checkpoint](PROJECT_STATUS.md) · [README](README.md) · [Original live JSON](evals/live_phase6.json)
