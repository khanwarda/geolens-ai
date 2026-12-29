"""Turn validated intent into verified numbers and bilingual text, locally."""

from dataclasses import dataclass
from decimal import Decimal
from typing import Literal

from .calculations import analyze_temperatures, compare_cities, display_c
from .gemini_service import AskError
from .schemas import Intent
from .snapshot import END, START, saved_frames
from .weather_service import WeatherError, fetch_temperatures

MESSAGES = {
    "ambiguous": (
        "Specify the city, month and year, and measure. Include °C for a threshold.",
        "Shehar, mahina, saal aur paimana batayein. Had ke liye °C bhi likhein.",
    ),
    "unsupported": (
        "Choose one historical Celsius measure for Karachi, Lahore or Islamabad.",
        "Karachi, Lahore ya Islamabad ke purane temperature ka aik paimana °C mein poochhein.",
    ),
    "out_of_scope": (
        "I can help with historical temperature questions only.",
        "Main sirf purane temperature ke sawalon mein madad kar sakta hoon.",
    ),
}

# Explicit field selection. The model never supplies callable or attribute names.
MEASURES = {
    "average": ("Average temperature", "Ausat temperature", lambda r: r.average_c),
    "maximum": ("Highest temperature", "Sab se zyada temperature", lambda r: r.highest_c),
    "minimum": ("Lowest temperature", "Sab se kam temperature", lambda r: r.lowest_c),
    "hottest": ("Hottest dates", "Sab se garam din", lambda r: r.highest_c),
    "coldest": ("Coldest dates", "Sab se thanday din", lambda r: r.lowest_c),
    "days_above": ("Days above", "Had se zyada din", lambda r: r.days_above),
}


@dataclass(frozen=True)
class Answer:
    text: str
    source: Literal["saved", "archive"] | None = None
    outcome: dict | None = None


def _format_result(intent, summaries, leaders, saved):
    urdu = intent.language == "roman_urdu"
    op = intent.operation
    english, roman, measure = MEASURES[op]
    label = roman if urdu else english
    period = str(intent.start_date)
    if intent.end_date != intent.start_date:
        period += (" se " if urdu else " to ") + str(intent.end_date)
    if op == "days_above":
        metric = {"max": ("daily high", "rozana maximum"), "mean": ("daily mean", "rozana ausat"),
                  "min": ("daily low", "rozana minimum")}[intent.threshold_metric][urdu]
        limit = f"{Decimal(str(intent.threshold_c)):f}".removesuffix(".0") + " °C"
        label = (f"Jin dinon mein {metric} {limit} se zyada tha" if urdu
                 else f"Days with {metric} above {limit}")

    values, dates, lines = {}, {}, [f"{label} · {period}"]
    for city in intent.cities:
        row = summaries[city]
        number = measure(row)
        if op == "days_above":
            values[city] = number
            unit = "din" if urdu else ("day" if number == 1 else "days")
            value = f"{number} {unit}"
        else:
            values[city] = float(display_c(number))
            value = f"{display_c(number)} °C"
        if op in ("hottest", "coldest"):
            tied = row.hottest_dates if op == "hottest" else row.coldest_dates
            dates[city] = [d.isoformat() for d in tied]
            value += " (" + ", ".join(dates[city]) + ")"
        lines.append(f"{city} — {value}")
    if leaders:
        if op in ("minimum", "coldest"):
            prefix = "Sab se kam" if urdu else "Lowest"
        else:
            prefix = "Sab se zyada" if urdu else "Highest"
        lines.append(f"{prefix} — {', '.join(leaders)}")
    return Answer("\n".join(lines), "saved" if saved else "archive",
                  {"values": values, "dates": dates, "leaders": list(leaders)})


def answer(intent: Intent, *, archive_fetch=None) -> Answer:
    """Execute a fixed calculation on exactly the cities and dates requested."""
    urdu = intent.language == "roman_urdu"
    if intent.status != "ready":
        return Answer(MESSAGES[intent.status][urdu])
    start, end = intent.start_date, intent.end_date
    saved = START <= start <= end <= END
    try:
        if saved:
            data = saved_frames()
            frames = {c: data[c].loc[data[c].date.between(start, end)] for c in intent.cities}
        else:
            fetch = archive_fetch or fetch_temperatures
            frames = {c: fetch(c, start, end).to_frame() for c in intent.cities}
        # For non-count operations the backend's count field is never displayed.
        options = dict(threshold_c=intent.threshold_c if intent.threshold_c is not None else 40,
                       metric=intent.threshold_metric or "max")
        if len(frames) == 1:
            city = intent.cities[0]
            summaries = {city: analyze_temperatures(frames[city], start, end, **options)}
            leaders = ()
        else:
            comparison = compare_cities(frames, start, end, **options)
            summaries = comparison.summaries
            leaders = {
                "average": comparison.warmest_by_average,
                "maximum": comparison.highest_maximum, "hottest": comparison.highest_maximum,
                "minimum": comparison.lowest_minimum, "coldest": comparison.lowest_minimum,
                "days_above": comparison.most_days_above,
            }[intent.operation]
    except (WeatherError, OSError, KeyError, TypeError, ValueError):
        raise AskError("Is muddat ke liye mukammal data nahi mila. Doosri tareekhein chunein."
                       if urdu else "Complete data unavailable. Try another period.") from None
    return _format_result(intent, summaries, leaders, saved)
