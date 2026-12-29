"""Offline environment checks, independent of weather and Gemini services."""
import importlib
from pathlib import Path
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.parametrize("module", [
    "streamlit", "pandas", "google.genai", "pydantic", "plotly", "requests", "dotenv"
])
def test_dependency_import(module):
    importlib.import_module(module)


def test_secret_paths_are_ignored():
    paths = [".env", ".venv/bin/python", ".streamlit/secrets.toml"]
    result = subprocess.run(
        ["git", "check-ignore", "--no-index", *paths, ".env.example"],
        cwd=ROOT, capture_output=True, text=True, check=True,
    )
    assert result.stdout.splitlines() == paths


def test_template_has_no_key():
    assert (ROOT / ".env.example").read_text().strip() == "GEMINI_API_KEY="


def test_golden_pairs():
    import json

    cases = json.loads((ROOT / "evals/golden.json").read_text())
    pairs = {}
    for case in cases:
        assert case["query"].strip()
        expected = case["expected"]
        language = expected.pop("language")
        group = pairs.setdefault(json.dumps(expected, sort_keys=True), set())
        assert language not in group
        group.add(language)
    assert len(pairs) >= 5
    assert all(group == {"english", "roman_urdu"} for group in pairs.values())
