"""Deterministic analysis of complete Phase 2 daily Celsius tables."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP, localcontext
from math import isfinite
from numbers import Real
from typing import Mapping

import pandas as pd

from .weather_service import FIELDS

MEAN, LOW, HIGH = FIELDS
METRICS = {"mean": MEAN, "min": LOW, "max": HIGH}


@dataclass(frozen=True)
class Summary:
    average_c: Decimal
    highest_c: Decimal
    lowest_c: Decimal
    hottest_dates: tuple[date, ...]
    coldest_dates: tuple[date, ...]
    days_above: int


@dataclass(frozen=True)
class Comparison:
    summaries: dict[str, Summary]
    warmest_by_average: tuple[str, ...]
    highest_maximum: tuple[str, ...]
    lowest_minimum: tuple[str, ...]
    most_days_above: tuple[str, ...]


def display_c(value: Decimal) -> str:
    """Round only for display. Halfway cases go away from zero."""
    rounded = value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return f"{rounded if rounded else Decimal(0):.2f}"


def _finite_number(value) -> bool:
    return isinstance(value, Real) and not isinstance(value, bool) and isfinite(value)


def _validated_days(frame: pd.DataFrame, start: date, end: date) -> pd.DataFrame:
    """Use explicit bounds so missing first/last days are detectable too."""
    if type(start) is not date or type(end) is not date or start > end:
        raise ValueError("Supply an ordered pair of local calendar dates.")
    if not frame.columns.is_unique or not {"date", *FIELDS}.issubset(frame.columns):
        raise ValueError("Expected date and all three temperature columns exactly once.")
    if frame.empty or frame.isna().loc[:, ["date", *FIELDS]].any().any():
        raise ValueError("Empty period or missing date/temperature.")
    if not all(type(day) is date for day in frame["date"]):
        raise ValueError("Expected local datetime.date values from WeatherRecord.to_frame().")
    days = frame.set_index("date").sort_index().loc[:, list(FIELDS)]
    expected = pd.date_range(start, end, freq="D").date.tolist()
    if days.index.tolist() != expected:
        raise ValueError("Expected exactly one row per day for the entire requested period.")
    for field in FIELDS:
        if not all(_finite_number(value) for value in days[field]):
            raise ValueError(f"Expected finite numeric Celsius values in {field}.")
    if not ((days[LOW] <= days[MEAN]) & (days[MEAN] <= days[HIGH])).all():
        raise ValueError("Daily minimum, mean and maximum are inconsistent.")
    return days


def _average_daily_mean(means: pd.Series) -> Decimal:
    # Decimal strings keep base-10 inputs intact at rounding boundaries.
    with localcontext() as ctx:
        ctx.prec = 28
        return sum(Decimal(str(value)) for value in means) / len(means)


def _extreme(series: pd.Series, *, highest: bool) -> tuple[Decimal, tuple[date, ...]]:
    value = series.max() if highest else series.min()
    return Decimal(str(value)), tuple(series.index[series.eq(value)])


def analyze_temperatures(
    frame: pd.DataFrame, start: date, end: date, *, threshold_c: float, metric: str = "max"
) -> Summary:
    """Summarize one complete inclusive period. Count strict > on max, mean or min."""
    if metric not in METRICS or not _finite_number(threshold_c):
        raise ValueError("Use max, mean or min and a finite Celsius threshold.")
    days = _validated_days(frame, start, end)
    highest, hot_dates = _extreme(days[HIGH], highest=True)
    lowest, cold_dates = _extreme(days[LOW], highest=False)
    return Summary(
        average_c=_average_daily_mean(days[MEAN]),
        highest_c=highest,
        lowest_c=lowest,
        hottest_dates=hot_dates,
        coldest_dates=cold_dates,
        days_above=int(days[METRICS[metric]].gt(threshold_c).sum()),
    )


def compare_cities(
    frames: Mapping[str, pd.DataFrame], start: date, end: date, *,
    threshold_c: float, metric: str = "max",
) -> Comparison:
    """Compare identical local days, including all tied cities alphabetically."""
    if len(frames) < 2:
        raise ValueError("Choose at least two cities.")
    summaries = {}
    for city in sorted(frames):
        try:
            summaries[city] = analyze_temperatures(
                frames[city], start, end, threshold_c=threshold_c, metric=metric
            )
        except ValueError as exc:
            raise ValueError(f"{city}: {exc}") from exc

    def leaders(field, best=max):
        values = {city: getattr(summary, field) for city, summary in summaries.items()}
        target = best(values.values())
        return tuple(city for city, value in values.items() if value == target)

    return Comparison(
        summaries=summaries,
        warmest_by_average=leaders("average_c"),
        highest_maximum=leaders("highest_c"),
        lowest_minimum=leaders("lowest_c", min),
        most_days_above=leaders("days_above"),
    )
