"""Run separately from pytest: python -m scripts.verify_weather"""

import json
from dataclasses import asdict
from datetime import date
from pathlib import Path

import requests

from src.cities import CITIES
from src.weather_service import TIMEOUT, TIMEZONE, clear_cache, fetch_temperatures

GEOCODING = "https://geocoding-api.open-meteo.com/v1/search"
START, END = date(2024, 6, 1), date(2024, 6, 30)


def verify():
    clear_cache()
    records = {}
    for city, point in CITIES.items():
        lookup = requests.get(
            GEOCODING, params={"name": city, "count": 1, "countryCode": "PK"},
            timeout=TIMEOUT,
        )
        lookup.raise_for_status()
        location = lookup.json()["results"][0]
        if (
            location["country_code"] != "PK" or location["name"] != city
            or location["timezone"] != TIMEZONE
            or (location["id"], location["latitude"], location["longitude"]) != point
        ):
            raise ValueError(f"Check coordinates for {city} before updating the snapshot.")
        record = fetch_temperatures(city, START, END)
        frame = record.to_frame()
        print(city, len(frame), "days. First day:", frame.iloc[0].to_dict())
        records[city] = {
            "geocoding_url": lookup.url, "location": location, **asdict(record)
        }
    return records


if __name__ == "__main__":
    results = verify()
    path = Path(__file__).resolve().parents[1] / "data" / "era5_2024-06.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(results, indent=2, ensure_ascii=False, allow_nan=False)
                    + "\n", encoding="utf-8")
    print("Saved", path)
