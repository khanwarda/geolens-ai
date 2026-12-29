"""Offline June 2024 analysis using only the saved historical ERA5 responses."""

from src.calculations import compare_cities, display_c
from src.snapshot import START, END, saved_frames


def june_comparison():
    frames = saved_frames()
    return compare_cities(frames, START, END, threshold_c=40)


if __name__ == "__main__":
    result = june_comparison()
    print("ERA5 | 2024-06-01 to 2024-06-30 | Asia/Karachi | °C")
    print("City | Mean | High | Hottest dates | Low | Coldest dates | Days (max > 40)")
    for city, row in result.summaries.items():
        print(city, display_c(row.average_c), display_c(row.highest_c),
              ", ".join(map(str, row.hottest_dates)), display_c(row.lowest_c),
              ", ".join(map(str, row.coldest_dates)), row.days_above, sep=" | ")
    print("Warmest by average:", ", ".join(result.warmest_by_average))
