"""Fetch validated daily ERA5 temperatures. No network calls on import."""

from copy import deepcopy
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from functools import lru_cache
from math import isfinite
from zoneinfo import ZoneInfo

import pandas as pd
import requests

from .cities import CITIES

ARCHIVE = "https://archive-api.open-meteo.com/v1/archive"
TIMEZONE = "Asia/Karachi"
FIELDS = ("temperature_2m_mean", "temperature_2m_min", "temperature_2m_max")
TIMEOUT = (5, 20)  # Seconds to connect, then seconds per read.


class WeatherError(Exception):
    """Open-Meteo failed or returned unusable data."""


@dataclass
class WeatherRecord:
    city: str
    url: str
    parameters: dict
    retrieved_utc: str
    response: dict

    def to_frame(self) -> pd.DataFrame:
        """One row per local day. Preserve the API's Celsius field names."""
        daily = self.response["daily"]
        frame = pd.DataFrame({field: daily[field] for field in FIELDS})
        frame.insert(0, "date", pd.to_datetime(daily["time"]).date)
        return frame


def validate_daily(payload, start: date, end: date) -> None:
    if not isinstance(payload, dict) or payload.get("error"):
        raise WeatherError("Open-Meteo response is invalid.")
    if payload.get("timezone") != TIMEZONE:
        raise WeatherError("Expected Asia/Karachi local dates.")
    daily, units = payload.get("daily"), payload.get("daily_units")
    if not isinstance(daily, dict) or not isinstance(units, dict):
        raise WeatherError("Missing daily data or units.")
    days = (end - start).days + 1
    expected = [(start + timedelta(days=i)).isoformat() for i in range(days)]
    if daily.get("time") != expected:
        raise WeatherError("Missing, duplicated or out-of-order local dates.")
    for field in FIELDS:
        if units.get(field) != "°C":
            raise WeatherError(f"Expected Celsius for {field}.")
        values = daily.get(field)
        if not isinstance(values, list) or len(values) != days:
            raise WeatherError(f"Missing or misaligned series: {field}.")
        for day, value in zip(expected, values):
            if type(value) not in (int, float) or not isfinite(value):
                raise WeatherError(f"Missing or invalid {field} on {day}.")
    for i, day in enumerate(expected):
        mean, low, high = (daily[field][i] for field in FIELDS)
        if not low <= mean <= high:
            raise WeatherError(f"Inconsistent temperature range on {day}.")


@lru_cache(maxsize=32)
def _download(city: str, start: date, end: date) -> WeatherRecord:
    _, lat, lon = CITIES[city]
    params = {
        "latitude": lat, "longitude": lon,
        "start_date": start.isoformat(), "end_date": end.isoformat(),
        "daily": ",".join(FIELDS), "temperature_unit": "celsius",
        "timezone": TIMEZONE, "models": "era5",
    }
    try:
        response = requests.get(ARCHIVE, params=params, timeout=TIMEOUT)
        response.raise_for_status()
    except requests.Timeout as exc:
        raise WeatherError(f"{city}: Open-Meteo timed out. Try again.") from exc
    except requests.RequestException as exc:
        raise WeatherError(f"{city}: Open-Meteo request failed. Try again.") from exc
    try:
        payload = response.json()
    except ValueError as exc:
        raise WeatherError("Open-Meteo returned invalid JSON.") from exc
    validate_daily(payload, start, end)
    return WeatherRecord(city, response.url, params, datetime.now(UTC).isoformat(), payload)


def fetch_temperatures(city: str, start: date, end: date) -> WeatherRecord:
    """Fetch inclusive dates. Keep a private cached copy of successful results."""
    if city not in CITIES:
        raise ValueError("Choose Karachi, Lahore or Islamabad.")
    if type(start) is not date or type(end) is not date:
        raise TypeError("Use datetime.date for both dates.")
    if not date(1940, 1, 1) <= start <= end < datetime.now(ZoneInfo(TIMEZONE)).date():
        raise ValueError("Choose ordered historical dates from 1940 onwards.")
    return deepcopy(_download(city, start, end))


def clear_cache() -> None:
    _download.cache_clear()
