"""Historical snapshot regression checks, separate from synthetic unit tests."""

from datetime import date

from scripts.verify_calculations import june_comparison
from src.calculations import display_c


def test_saved_june_era5_results():
    # Reference totals computed independently in tenths of °C from the JSON.
    # Daily means sum to 9600, 10442 and 9844 tenths respectively over 30 days.
    expected = {
        "Karachi": ("32.00", "39.30", (1,), "28.40", (7, 8), 0),
        "Lahore": ("34.81", "44.40", (1,), "23.70", (6,), 20),
        "Islamabad": ("32.81", "43.30", (17,), "21.80", (7,), 16),
    }
    result = june_comparison()
    assert result.summaries.keys() == expected.keys()
    for city, (mean, high, hot, low, cold, count) in expected.items():
        row = result.summaries[city]
        assert display_c(row.average_c) == mean
        assert display_c(row.highest_c) == high
        assert display_c(row.lowest_c) == low
        assert row.hottest_dates == tuple(date(2024, 6, day) for day in hot)
        assert row.coldest_dates == tuple(date(2024, 6, day) for day in cold)
        assert row.days_above == count
    assert result.warmest_by_average == result.highest_maximum == ("Lahore",)
    assert result.lowest_minimum == ("Islamabad",)
    assert result.most_days_above == ("Lahore",)
