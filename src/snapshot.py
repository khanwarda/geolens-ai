"""Validate and read the bundled ERA5 record without contacting Open-Meteo."""

import json
from datetime import date
from pathlib import Path

from src.cities import CITIES
from src.weather_service import TIMEZONE, WeatherRecord, validate_daily

SNAPSHOT = Path(__file__).resolve().parents[1] / "data" / "era5_2024-06.json"
START, END = date(2024, 6, 1), date(2024, 6, 30)


def saved_frames():
    records = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    frames = {}
    for city, (_, latitude, longitude) in CITIES.items():
        saved = records[city]
        params = saved["parameters"]
        response = saved["response"]
        expected = {
            "models": "era5", "timezone": TIMEZONE, "temperature_unit": "celsius",
            "start_date": START.isoformat(), "end_date": END.isoformat(),
            "latitude": latitude, "longitude": longitude,
        }
        if (saved["city"] != city or not expected.items() <= params.items()):
            raise ValueError(f"Unexpected source metadata for {city}.")
        validate_daily(response, START, END)
        record = WeatherRecord(city, saved["url"], params, saved["retrieved_utc"], response)
        frames[city] = record.to_frame()
    return frames
