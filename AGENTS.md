# GeoLens AI

- Use Python 3.12 in .venv and run python -m pytest -q from the project root.
- V1 covers historical temperatures in Karachi, Lahore and Islamabad. Rainfall and CSV are optional.
- Validate Gemini query fields with Pydantic. Calculate temperatures in Pandas from Open-Meteo data using Asia/Karachi calendar dates and Celsius. Flag missing dates and values.
- Keep tests offline. Run live bilingual evaluation separately using evals/golden.json only when requested.
- Keep real credentials in local .env or Streamlit secrets. Never log or commit them. Keep .env.example blank after the equals sign.
