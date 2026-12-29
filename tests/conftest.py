"""Mocked requests must not use real quota or delay the test suite."""
import pytest

from src import gemini_service


@pytest.fixture(autouse=True)
def no_real_pacing(monkeypatch):
    monkeypatch.setattr(gemini_service.PACER, "reserve", lambda: None)
