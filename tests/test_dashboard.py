"""Streamlit UI checks. Only the bundled June record can supply temperatures."""

import json
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests
from streamlit.testing.v1 import AppTest

from src import snapshot, weather_service

APP = Path(__file__).resolve().parents[1] / "app.py"


@pytest.fixture
def dashboard(monkeypatch):
    monkeypatch.delattr(requests.sessions.Session, "request")
    monkeypatch.setattr("src.ask_ui.settings", lambda secrets=None: ("", "offline"))
    return AppTest.from_file(str(APP), default_timeout=15)


def html(app):
    assert not app.exception
    return "\n".join(e.proto.body for e in app.get("html"))


def test_default_saved_dashboard(dashboard):
    app = dashboard.run()
    assert not app.error
    assert app.selectbox[0].value == "Karachi"
    assert [d.value for d in app.date_input] == [snapshot.START, snapshot.END]
    assert "Saved data" in html(app)
    assert "32.00" in html(app) and "07 Jun 2024, 08 Jun 2024" in html(app)
    assert "Selected city: Karachi" in html(app)
    assert app.dataframe[0].value.shape == (30, 4)
    trend, comparison = [json.loads(e.proto.spec) for e in app.get("plotly_chart")]
    assert len(trend["data"]) == 3
    assert len(trend["data"][0]["x"]) == 30
    assert comparison["data"][0]["y"] == ["Lahore", "Islamabad", "Karachi"]
    assert comparison["data"][0]["text"] == ["34.81 °C", "32.81 °C", "32.00 °C"]


def test_select_city_single_day_and_reset(dashboard):
    app = dashboard.run()
    app.selectbox[0].select("Lahore").run()
    assert "34.81" in html(app)
    app.date_input[1].set_value(snapshot.START).run()
    assert "35.90" in html(app)
    assert "Selected city: Lahore" in html(app)
    assert app.dataframe[0].value.shape == (1, 4)
    assert app.dataframe[0].value.iloc[0].tolist()[1:] == [28.2, 35.9, 44.4]
    app.button[0].click().run()
    assert app.selectbox[0].value == "Karachi"
    assert len(app.dataframe[0].value) == 30


def test_early_end_clears_results(dashboard):
    app = dashboard.run()
    app.date_input[1].set_value(date(2024, 5, 31)).run()
    assert app.warning and not app.exception
    assert not app.dataframe and not app.get("plotly_chart")


def test_live_timeout_does_not_substitute_saved_values(dashboard, monkeypatch):
    fetch = Mock(side_effect=weather_service.WeatherError("timeout"))
    monkeypatch.setattr(weather_service, "fetch_temperatures", fetch)
    app = dashboard.run()
    fetch.assert_not_called()
    app.date_input[1].set_value(date(2024, 7, 1)).run()
    fetch.assert_called_once_with("Karachi", snapshot.START, date(2024, 7, 1))
    assert "Live API" in html(app)
    assert app.error and not app.dataframe and not app.get("plotly_chart")
    assert app.button[1].label == "Retry"
    app.button[1].click().run()
    assert fetch.call_count == 2
    app.button[0].click().run()
    assert not app.error and "Saved data" in html(app)


def test_corrupt_snapshot_never_triggers_live_request(dashboard, monkeypatch, tmp_path):
    bad = tmp_path / "broken.json"
    bad.write_text("{}")
    monkeypatch.setattr(snapshot, "SNAPSHOT", bad)
    app = dashboard.run()
    assert "saved June" in app.error[0].value
    assert not app.exception and not app.dataframe
