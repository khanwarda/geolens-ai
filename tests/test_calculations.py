"""Invented inputs for hand checks only. None of these rows are historical data."""

from datetime import date, timedelta
from decimal import Decimal

import pandas as pd
import pytest

from src.calculations import analyze_temperatures, compare_cities, display_c

D1, D2, D3 = (date(2000, 1, day) for day in (1, 2, 3))
LOW, MEAN, HIGH = "temperature_2m_min", "temperature_2m_mean", "temperature_2m_max"


@pytest.fixture
def toy():
    # Day | low | mean | high
    return pd.DataFrame([
        (D1, 5, 12, 20),
        (D2, 6, 15, 25),
        (D3, 5, 18, 25),
    ], columns=["date", LOW, MEAN, HIGH])


def analyze(frame, threshold=20, metric="max"):
    return analyze_temperatures(frame, D1, D3, threshold_c=threshold, metric=metric)


def test_average_uses_daily_means_not_midpoints(toy):
    assert analyze(toy).average_c == 15  # (12 + 15 + 18) / 3


def test_highest_daily_maximum(toy):
    assert analyze(toy).highest_c == 25


def test_lowest_daily_minimum(toy):
    assert analyze(toy).lowest_c == 5


def test_all_hottest_dates_sorted_without_modifying_input(toy):
    reversed_rows = toy.iloc[::-1]
    assert analyze(reversed_rows).hottest_dates == (D2, D3)
    assert reversed_rows.date.tolist() == [D3, D2, D1]


def test_all_coldest_dates(toy):
    assert analyze(toy).coldest_dates == (D1, D3)


def test_strict_threshold_excludes_the_equal_day(toy):
    assert analyze(toy, 20).days_above == 2  # 25 and 25, excluding 20


def test_no_days_above_highest_value(toy):
    assert analyze(toy, 25).days_above == 0


def test_threshold_can_use_daily_means(toy):
    assert analyze(toy, 15, "mean").days_above == 1  # only 18


def test_threshold_can_use_daily_lows(toy):
    assert analyze(toy, 5, "min").days_above == 1  # only 6


def test_one_subzero_day_and_negative_threshold(toy):
    single = pd.DataFrame([(D1, -8, -5, -2)], columns=toy.columns)
    row = analyze_temperatures(single, D1, D1, threshold_c=-3)
    assert (row.lowest_c, row.average_c, row.highest_c) == (-8, -5, -2)
    assert row.hottest_dates == row.coldest_dates == (D1,)
    assert row.days_above == 1


def test_average_is_rounded_only_for_display(toy):
    pair = pd.DataFrame([(D1, 0, 1.00, 2), (D2, 0, 1.01, 2)], columns=toy.columns)
    row = analyze_temperatures(pair, D1, D2, threshold_c=1)
    assert row.average_c == Decimal("1.005")
    assert display_c(row.average_c) == "1.01"
    assert display_c(-row.average_c) == "-1.01"


def test_different_cities_lead_different_metrics(toy):
    other = pd.DataFrame([(D1, 4, 16, 21), (D2, 7, 16, 21), (D3, 8, 16, 21)],
                         columns=toy.columns)
    result = compare_cities({"A": toy, "B": other}, D1, D3, threshold_c=20)
    assert result.warmest_by_average == ("B",)  # 16 versus 15
    assert result.highest_maximum == ("A",)    # 25 versus 21
    assert result.lowest_minimum == ("B",)     # 4 versus 5
    assert result.most_days_above == ("B",)    # 3 versus 2


def test_tied_cities_are_all_returned_alphabetically(toy):
    result = compare_cities({"B": toy, "A": toy.iloc[::-1]}, D1, D3, threshold_c=20)
    assert result.warmest_by_average == result.lowest_minimum == ("A", "B")
    assert result.highest_maximum == result.most_days_above == ("A", "B")


def test_display_rounding_does_not_create_a_tie(toy):
    other = toy.copy()
    other[MEAN] = [12, 15, 18.01]  # 45.01 / 3 is slightly above 15
    result = compare_cities({"A": toy, "B": other}, D1, D3, threshold_c=20)
    assert {display_c(s.average_c) for s in result.summaries.values()} == {"15.00"}
    assert result.warmest_by_average == ("B",)


def test_equal_lengths_but_shifted_dates_fail(toy):
    shifted = toy.assign(date=[D2, D3, D3 + timedelta(days=1)])
    with pytest.raises(ValueError, match="B:"):
        compare_cities({"A": toy, "B": shifted}, D1, D3, threshold_c=20)


@pytest.mark.parametrize("missing", [0, 1, 2])
def test_missing_boundary_or_interior_day_fails(toy, missing):
    with pytest.raises(ValueError, match="one row"):
        analyze(toy.drop(missing))


def test_duplicate_dates_fail(toy):
    with pytest.raises(ValueError, match="one row"):
        analyze(toy.assign(date=[D1, D1, D3]))


@pytest.mark.parametrize("bad", [None, float("nan"), float("inf"), "15", True])
def test_invalid_temperature_invalidates_entire_comparison(toy, bad):
    other = toy.copy()
    other[MEAN] = [12, bad, 18]
    with pytest.raises(ValueError, match="B:"):
        compare_cities({"A": toy, "B": other}, D1, D3, threshold_c=20)


def test_inconsistent_values_fail(toy):
    toy.loc[0, MEAN] = 21  # exceeds 20
    with pytest.raises(ValueError, match="inconsistent"):
        analyze(toy)


def test_empty_frame_fails(toy):
    with pytest.raises(ValueError):
        analyze(toy.iloc[:0])


def test_missing_column_fails(toy):
    with pytest.raises(ValueError):
        analyze(toy.drop(columns=HIGH))


def test_invalid_threshold_and_metric_fail(toy):
    with pytest.raises(ValueError):
        analyze(toy, float("nan"))
    with pytest.raises(ValueError):
        analyze(toy, 20, "unknown")


def test_one_city_is_not_a_comparison(toy):
    with pytest.raises(ValueError, match="two cities"):
        compare_cities({"A": toy}, D1, D3, threshold_c=20)
