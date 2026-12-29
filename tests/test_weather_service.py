"""Replay the saved Open-Meteo responses offline. Corrupt copies only for error tests."""

import json
from datetime import date
from pathlib import Path
from unittest.mock import Mock

import pytest
import requests

from src.weather_service import WeatherError, clear_cache, fetch_temperatures

SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "era5_2024-06.json"
START = date(2024, 6, 1)
END = date(2024, 6, 30)


@pytest.fixture
def records():
    return json.loads(SNAPSHOT.read_text(encoding="utf-8"))


@pytest.fixture(autouse=True)
def get(monkeypatch, records):
    clear_cache()
    monkeypatch.delattr(requests.sessions.Session, "request")
    mock = Mock()
    mock.return_value.url = records["Karachi"]["url"]
    mock.return_value.json.return_value = records["Karachi"]["response"]
    monkeypatch.setattr("src.weather_service.requests.get", mock)
    yield mock
    clear_cache()


@pytest.mark.parametrize("city", ["Karachi", "Lahore", "Islamabad"])
def test_era5_request_and_frame(city, records, get):
    saved = records[city]
    get.return_value.url = saved["url"]
    get.return_value.json.return_value = saved["response"]
    frame = fetch_temperatures(city, START, END).to_frame()
    location = saved["location"]
    assert location["country_code"] == "PK"
    get.assert_called_once_with(
        "https://archive-api.open-meteo.com/v1/archive",
        params={
            "latitude": location["latitude"], "longitude": location["longitude"],
            "start_date": "2024-06-01", "end_date": "2024-06-30",
            "daily": "temperature_2m_mean,temperature_2m_min,temperature_2m_max",
            "temperature_unit": "celsius", "timezone": "Asia/Karachi", "models": "era5",
        },
        timeout=(5, 20),
    )
    assert frame.shape == (30, 4)
    assert frame.date.tolist() == [date(2024, 6, i) for i in range(1, 31)]
    for field in frame.columns[1:]:
        assert frame[field].tolist() == saved["response"]["daily"][field]


def test_cache_is_private_and_keyed_by_city_and_dates(get, records):
    first = fetch_temperatures("Karachi", START, END)
    first.response["daily"].clear()
    assert len(fetch_temperatures("Karachi", START, END).to_frame()) == 30
    assert get.call_count == 1
    payload = records["Lahore"]["response"]
    get.return_value.json.return_value = payload
    fetch_temperatures("Lahore", START, END)
    payload["daily"] = {k: v[:1] for k, v in payload["daily"].items()}
    assert len(fetch_temperatures("Lahore", START, START).to_frame()) == 1
    assert get.call_count == 3


@pytest.mark.parametrize("bad", [None, float("nan"), float("inf"), True, ""])
def test_bad_value_is_rejected_and_not_cached(records, get, bad):
    series = records["Karachi"]["response"]["daily"]["temperature_2m_min"]
    original = series[9]
    series[9] = bad
    with pytest.raises(WeatherError, match="2024-06-10"):
        fetch_temperatures("Karachi", START, END)
    series[9] = original
    fetch_temperatures("Karachi", START, END)
    assert get.call_count == 2


@pytest.mark.parametrize("damage", [
    lambda p: p["daily"]["time"].pop(),
    lambda p: p["daily"]["time"].__setitem__(1, "2024-06-01"),
    lambda p: p["daily"].pop("temperature_2m_max"),
    lambda p: p["daily"]["temperature_2m_mean"].pop(),
    lambda p: p["daily_units"].update(temperature_2m_mean="°F"),
    lambda p: p.update(timezone="UTC"),
    lambda p: p["daily"].update(temperature_2m_min=p["daily"]["temperature_2m_max"]),
    lambda p: p.clear(),
])
def test_incomplete_or_inconsistent_response(records, damage):
    damage(records["Karachi"]["response"])
    with pytest.raises(WeatherError):
        fetch_temperatures("Karachi", START, END)


def test_timeout_allows_retry(get):
    get.side_effect = [requests.Timeout(), get.return_value]
    with pytest.raises(WeatherError, match="timed out"):
        fetch_temperatures("Karachi", START, END)
    fetch_temperatures("Karachi", START, END)
    assert get.call_count == 2


def test_http_failure(get):
    get.return_value.raise_for_status.side_effect = requests.HTTPError()
    with pytest.raises(WeatherError, match="request failed"):
        fetch_temperatures("Karachi", START, END)
    get.return_value.json.assert_not_called()


def test_non_json(get):
    get.return_value.json.side_effect = ValueError()
    with pytest.raises(WeatherError, match="JSON"):
        fetch_temperatures("Karachi", START, END)


@pytest.mark.parametrize("args", [
    ("Multan", START, END), ("Lahore", END, START), ("Karachi", START, date.max),
])
def test_bad_inputs_never_reach_network(args, get):
    with pytest.raises(ValueError):
        fetch_temperatures(*args)
    get.assert_not_called()
