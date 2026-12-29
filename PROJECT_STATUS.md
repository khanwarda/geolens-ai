# GeoLens AI · v1.0

GeoLens AI analyzes historical temperatures for Karachi, Lahore and Islamabad.
The manual Streamlit dashboard works without an API key. Ask GeoLens requires
an independently configured Gemini credential. See [README.md](README.md)
for setup and [the readiness report](PHASE7_READINESS.md) for the evaluation.

## Local verification

Use Python 3.12 and install the packages in requirements-dev.txt in a fresh
virtual environment. Run commands from the folder containing app.py.

```bash
python -m pip check
python -m streamlit run app.py
```

The ZIP contains no Git metadata. The app runs without a Git repository.
One test uses git check-ignore and requires a local Git repository. If using
the ZIP, run git init in the extracted project before the full test suite.
This creates only local metadata and requires no GitHub account.

```bash
python -m pytest -q
sha256sum -c evals/phase6.sha256
```

## Data, AI and security

- `src/weather_service.py`, `src/snapshot.py` and `src/calculations.py` provide validated ERA5 data and deterministic calculations. Dashboard defaults to the saved June 2024 record. Other dashboard periods require the Open-Meteo archive.
- `src/gemini_service.py` uses the official SDK with default model `gemini-3.1-flash-lite`. `src/schemas.py` validates intent, `src/answers.py` computes and formats results, and `src/ask_ui.py` preserves manual mode. Gemini can retry twice after transient connection failures or HTTP 504. A shared process counter paces requests. Quota or authentication errors stop retries.
## Evidence to preserve

- Original [Phase 6 live results](evals/live_phase6.json) scored 15/18, including three transport errors. English 7/9 and Roman Urdu 8/9. The smoke test was separate. Preserve the six files listed in [the checksum manifest](evals/phase6.sha256).
- [Phase 7 follow-up](evals/phase7_followup.json) tested only 04, 05 and 17. All passed on their first attempt. Retry behavior was verified offline. Do not merge scores, replace the original report or rerun the smoke test.
- `scripts/retest_phase7.py` refuses to overwrite the follow-up. The historical live evaluation CLI uses single attempts. The offline CLI writes a separate replay file. The ordinary test suite needs no API key.
- Known limits include shared quota across users, per-process counters resetting on restart, possible network errors, ERA5 data lag and limited bilingual coverage. Hosted compatibility still requires a real authorized deployment check.
