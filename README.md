# GeoLens AI

**Bilingual historical temperature analysis for Pakistan**

GeoLens AI is an AI Engineering capstone project combining historical climate data, deterministic numerical analysis, and a bilingual natural-language interface. It allows users to explore daily temperatures in Karachi, Lahore, and Islamabad through a Streamlit dashboard or ask questions in English and Roman Urdu.

The language model identifies the requested operation rather than calculating the temperature itself. Python calculates the result from validated weather records, making the numerical workflow easier to inspect, test, and reproduce.

## Project objectives

- Make historical temperature records accessible through interactive charts, tables, and natural-language queries.
- Investigate a constrained approach to bilingual question interpretation using structured LLM output and deterministic calculations.
- Document data provenance, numerical validation, reliability, and evaluation limitations.

This is an exploratory academic capstone, not an operational forecasting system or a claim of general-purpose AI accuracy.

## Features

- Historical daily minimum, mean, and maximum temperatures for three Pakistani cities.
- Interactive date and city filters, temperature trends, summary cards, city comparison, and map.
- Saved June 2024 ERA5 dataset for an offline manual dashboard.
- Historical archive retrieval for other supported periods when network access and data are available.
- Optional **Ask GeoLens** interface supporting average, maximum, minimum, hottest and coldest dates, comparisons, and counts above a strict Celsius threshold.
- Pydantic validation of structured Gemini responses, bounded retries for transient errors, and a manual fallback when Gemini is unavailable.

## Architecture

```mermaid
flowchart TD
    A[Streamlit dashboard] --> B[Manual filters]
    A --> C[Bilingual question]
    C --> D[Gemini structured intent]
    D --> E[Pydantic validation]
    B --> F[Validated historical weather data]
    E --> F
    F --> G[Deterministic Python calculations]
    G --> H[Charts, tables and bilingual answers]
```

**Technology stack:** Python 3.12, Pandas, Streamlit, Plotly, Pydantic, Google Gemini SDK (`gemini-3.1-flash-lite` by default), and Open-Meteo Historical Weather API.

## Data sources and methodology

Historical air temperatures at 2 m above ground come from [Open-Meteo's Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api), using ECMWF ERA5 reanalysis. Data attribution: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). ERA5 provides gridded estimates, not direct measurements from individual weather stations.

| City | GeoNames ID | Latitude | Longitude | ERA5 grid point (lat, lon) |
|---|---:|---:|---:|---|
| Karachi | 1174872 | 24.8608 | 67.0104 | 25.0, 67.0 |
| Lahore | 1172451 | 31.5580 | 74.35071 | 31.5, 74.25 |
| Islamabad | 1176615 | 33.72148 | 73.04329 | 33.75, 73.0 |

City coordinates were obtained through [Open-Meteo Geocoding](https://open-meteo.com/en/docs/geocoding-api) (GeoNames). The bundled map uses generalized [Natural Earth](https://www.naturalearthdata.com/) boundaries.

The default [saved dataset](data/era5_2024-06.json) covers 1–30 June 2024. Separate [evaluation reference records](evals/era5_reference.json) include Lahore in April 2024 and Islamabad in September 2024. Each data file records source parameters and retrieval metadata.

- Dates are inclusive and use the `Asia/Karachi` time zone.
- All temperatures and thresholds use degrees Celsius.
- Averages use the daily mean values; maximum and minimum use the corresponding daily extrema.
- Threshold counts use strictly greater than (`>`), not greater than or equal to (`>=`). Tied extrema retain all matching dates.
- Missing, duplicated, misaligned, or inconsistent daily records are rejected. Numerical results are rounded only for display.

### Example: verified June 2024 results

| City | Average daily mean | Highest daily maximum | Lowest daily minimum | Days with maximum > 40°C |
|---|---:|---:|---:|---:|
| Karachi | 32.00°C | 39.30°C | 28.40°C | 0 |
| Lahore | 34.81°C | 44.40°C | 23.70°C | 20 |
| Islamabad | 32.81°C | 43.30°C | 21.80°C | 16 |

## Running locally

Use Python 3.12 and run these commands from the directory containing `app.py`.

```bash
python -m venv .venv
```

Activate the virtual environment:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS / Linux
source .venv/bin/activate
```

Install dependencies and start the dashboard:

```bash
python -m pip install -r requirements.txt
python -m pip check
python -m streamlit run app.py
```

The manual dashboard does not require an API key. To enable natural-language queries, configure `GEMINI_API_KEY` as an environment variable or in a private local `.streamlit/secrets.toml` file. `GEMINI_MODEL` is optional. The application does not automatically load `.env` files; `.env.example` is an empty template only.

Never commit credentials or enter them into the question field. For hosted deployment, use [Streamlit Community Cloud secrets management](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/secrets-management).

### Example questions

- What was Karachi's average temperature in June 2024?
- June 2024 mein Lahore mein kitne din 40°C se zyada garmi thi?
- Compare Karachi and Islamabad's average temperature in June 2024.

Roman Urdu examples are intentionally retained to demonstrate the bilingual interface.

## Evaluation and reliability

The evaluation uses 18 predefined golden cases: nine questions in English and their nine Roman Urdu counterparts. Gemini receives the question, instructions, and schema; Python calculates the answer from fixed ERA5 records.

### Phase 6 — Original live evaluation

| Language | Passed / attempted | End-to-end accuracy |
|---|---:|---:|
| English | 7/9 | 77.78% |
| Roman Urdu | 8/9 | 88.89% |
| **Overall** | **15/18** | **83.33%** |

All 15 successfully returned answers had correct numerical values and matched the intended language tag and template. Three requests failed (two HTTP 504 errors and one connection error), and are included in the denominator. The earlier smoke test passed separately and was not counted in the 18 cases. Median API latency was 0.90 seconds; mean API latency, including failed attempts, was 3.55 seconds. Reported usage was 6,257 tokens; failed requests had unavailable usage.

### Phase 7 — Targeted follow-up

Only the three failed cases were retested. All three passed on their first attempt. The original 83.33% score remains unchanged. This selected follow-up does not establish a new overall accuracy score or a causal improvement due to retries.

The app supports at most two retries (5 and 10 seconds) for transient connection failures and HTTP 504. Authentication and quota errors do not trigger retries. Offline simulated failure tests verify retry behavior. Requests are paced to one start per five seconds and a maximum of 500 attempts per rolling 24 hours per process; these limits are not a guarantee of available Google quota.

### Reproducibility and evidence

```bash
python -m pip install -r requirements-dev.txt
python -m pytest -q
# Linux/macOS or Git Bash: verify the original evaluation artifacts
sha256sum -c evals/phase6.sha256
```

The Phase 7 report records 154 passing offline automated tests. Offline replay verifies calculation and rendering using expected intents; it does not measure live model accuracy. The report's live results are preserved separately.

- [Academic evaluation report (PDF)](evals/GeoLens-Phase-6.pdf)
- [Detailed Phase 6 report](evals/phase6_report.md)
- [Original live evaluation results](evals/live_phase6.json)
- [Offline replay results](evals/offline_results.json)
- [Golden evaluation cases](evals/golden.json)
- [Phase 7 targeted retest results](evals/phase7_followup.json)
- [Reliability and deployment readiness report](PHASE7_READINESS.md)

The offline replay runner can be invoked with `python -m scripts.evaluate_gemini --offline`; it writes a separate replay file. Live evaluation is optional, uses API quota, and requires explicit confirmation of available free-tier limits. Review the runner's `--help` before using it. Existing experimental evidence should not be overwritten.

## Repository structure

```text
app.py                  Streamlit entry point
src/                    Weather, calculations, schema, Gemini, answers and charts
assets/                 Dashboard styling and local map
data/                   Saved June 2024 weather records
evals/                  Golden cases, reference records and evaluation reports
scripts/                Verification and evaluation utilities
tests/                  Automated offline test suite
.streamlit/config.toml  Dashboard theme and error-display configuration
requirements.txt        Runtime dependencies
requirements-dev.txt    Test dependencies
```

## Deployment

The application is designed for [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy). Select Python 3.12, branch `main`, and entry point `app.py`. The `requirements.txt` file is sufficient for the runtime. Configure `GEMINI_API_KEY` through the platform's secret settings if AI mode is enabled. Hosted verification is pending at this checkpoint.

## Limitations and future work

- The current scope is historical temperature analysis for Karachi, Lahore, and Islamabad; forecasts, rainfall, and other variables are outside scope.
- ERA5 spatial estimates may differ from station-level observations. The live archive can be delayed, incomplete, or unavailable.
- Gemini can misinterpret a query even when the response schema is valid. Users should verify the city, dates, and operation in answers.
- Eighteen paired cases form a small evaluation set, not a representative benchmark of conversational fluency or general model accuracy.
- Public AI traffic shares the configured project's quota. The per-process limiter resets on restart and does not provide global or per-user accounting. External service availability, billing, and [Google rate limits](https://ai.google.dev/gemini-api/docs/rate-limits) remain separate constraints.
- Future work could expand the evaluation dataset, improve intent verification, and investigate additional climate variables and locations with appropriate data validation.

## References

- [Open-Meteo Historical Weather API](https://open-meteo.com/en/docs/historical-weather-api)
- [Open-Meteo Geocoding API](https://open-meteo.com/en/docs/geocoding-api)
- [Natural Earth map data](https://www.naturalearthdata.com/)
- [Google Gemini API documentation](https://ai.google.dev/gemini-api/docs)
- [Streamlit documentation](https://docs.streamlit.io/)
- [Pydantic documentation](https://docs.pydantic.dev/)

## Live Demo

[Launch GeoLens AI](https://geolens-ai-warda.streamlit.app/)

GeoLens AI is deployed on Streamlit Community Cloud. The hosted dashboard and bilingual AI functionality have been successfully smoke-tested.

