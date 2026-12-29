"""GeoLens AI • historical temperature explorer."""

from base64 import b64encode
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import requests
import streamlit as st

from src import charts
from src.ask_ui import ask_section
from src.calculations import HIGH, LOW, MEAN, compare_cities, display_c
from src.cities import CITIES
from src.snapshot import END, START, saved_frames
from src.weather_service import TIMEZONE, WeatherError, fetch_temperatures

ASSETS = Path(__file__).resolve().parent / "assets"
THRESHOLD = 40
st.set_page_config(page_title="GeoLens AI · Historical temperatures", layout="wide")
st.html(ASSETS / "dashboard.css")


def svg_image(body, box="0 0 24 24", css=""):
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{box}">{body}</svg>'
    data = b64encode(svg.encode()).decode()
    return f'<img class="{css}" alt="" src="data:image/svg+xml;base64,{data}">'


def header():
    # Decorative contour lines, independent of the plotted weather series.
    paths = "".join(
        f'<path transform="translate({i * 6},{i * 5})" d="M0 155 C180 145 80 -18 290 27 S481 -85 720 -56"/>'
        for i in range(35)
    )
    contours = svg_image(f'<g stroke="#83efe0" fill="none" opacity=".30">{paths}</g>', "0 0 700 136")
    icon = svg_image('''<circle cx="24" cy="24" r="22" fill="none" stroke="#91e6d5" stroke-width="2"/>
        <circle cx="28" cy="16" r="5" fill="#ffc774"/>
        <path d="M4 31L16 18L26 29L33 23L44 32 M10 37Q20 31 37 37"
         stroke="white" fill="none" stroke-linejoin="round" stroke-width="2.5"/>''',
        "0 0 48 48", "logo")
    st.html(f'''<div class="gl-header">{contours}{icon}<div class="gl-title">
        <h1>GeoLens <span>AI</span></h1>
        <div class="sub">Historical air temperatures across Pakistan</div></div></div>''')


def reset():
    st.session_state.update(city="Karachi", start=START, end=END)


def filters():
    last = datetime.now(ZoneInfo(TIMEZONE)).date() - timedelta(days=1)
    if "city" not in st.session_state:
        reset()
    left, middle, right, button = st.columns([1.4, 1, 1, .65], vertical_alignment="bottom")
    city = left.selectbox("Focus city", list(CITIES), key="city", icon=":material/location_on:")
    options = dict(min_value=date(1940, 1, 1), max_value=last, format="DD/MM/YYYY")
    start = middle.date_input("Start date", key="start", **options)
    end = right.date_input("End date", key="end", **options)
    button.button("Reset", icon=":material/restart_alt:", on_click=reset, width="stretch")
    return city, start, end


def get_frames(start, end, saved):
    if saved:
        return {city: df.loc[df.date.between(start, end)].copy()
                for city, df in saved_frames().items()}
    return {city: fetch_temperatures(city, start, end).to_frame() for city in CITIES}


def date_list(dates):
    return ", ".join(day.strftime("%d %b %Y") for day in dates)


def summary_cards(row, days):
    cards = [
        ("Daily mean", display_c(row.average_c), "°C", f"Average over {days} {'day' if days == 1 else 'days'}",
         "#08786c", "#daf4ee", "M2 13h5l3-9 4 16 3-7h5"),
        ("Highest", display_c(row.highest_c), "°C", date_list(row.hottest_dates),
         "#be4f24", "#ffede4", "M5 19L19 5M6 5h13v13"),
        ("Lowest", display_c(row.lowest_c), "°C", date_list(row.coldest_dates),
         "#3064aa", "#e6efff", "M19 5L5 19M5 6v13h13"),
        (f"Above {THRESHOLD}°C", row.days_above, "day" if row.days_above == 1 else "days",
         "Based on daily maximum", "#875c0f", "#fff2d3",
         "M12 2v2M12 20v2M2 12h2M20 12h2M5 5l1.5 1.5M17.5 17.5L19 19M5 19l1.5-1.5M17.5 6.5L19 5M17 12a5 5 0 1 1-10 0 5 5 0 1 1 10 0"),
    ]
    html = ""
    for label, value, unit, note, color, tint, path in cards:
        icon = svg_image(f'<path stroke="{color}" stroke-width="2" stroke-linecap="round" fill="none" d="{path}"/>')
        html += f'''<div class="gl-stat" style="--tint:{tint}">
          <div class="label">{icon}{label}</div><strong>{value} <small>{unit}</small></strong>
          <div class="gl-note">{note}</div></div>'''
    st.html(f'<div class="gl-grid">{html}</div>')


def section(title, note):
    st.html(f'<div class="gl-section"><h3>{title}</h3><div class="gl-note">{note}</div></div>')


def results(city, frames, comparison):
    frame = frames[city]
    summary_cards(comparison.summaries[city], len(frame))
    left, right = st.columns([1.95, 1])
    with left.container(key="daily"):
        section("Daily temperature trend", f"{city} · Air temperature at 2 m above ground")
        st.plotly_chart(charts.trend(frame), theme=None, config={"displaylogo": False},
                        alt=f"{city} daily high, mean and low in Celsius. Values in Daily readings.")
    with right.container(key="map"):
        section("Study locations", "Pakistan · Selected city highlighted")
        _, lat, lon = CITIES[city]
        st.html(f'''<img class="gl-map" alt="Karachi in southern Pakistan, Lahore in the east,
            Islamabad in the north. Selected city: {city}." src="{charts.location_map(city)}">
            <div class="gl-point"><b>{city}</b> &nbsp; {lat:.4f}° N &nbsp; {lon:.4f}° E</div>''')
    left, right = st.columns([1, 1.35])
    with left.container(key="ranking"):
        section("City comparison", "Average of daily means · Same dates for all cities")
        text = ", ".join(f"{c}: {display_c(s.average_c)} °C" for c, s in comparison.summaries.items())
        st.plotly_chart(charts.comparison(comparison.summaries, city), theme=None,
                        config={"displayModeBar": False}, alt=text)
        st.caption("Highest average: " + ", ".join(comparison.warmest_by_average))
    with right.container(key="rows"):
        section("Daily readings", f"{city} · Local dates in Asia/Karachi")
        table = frame.rename(columns={"date": "Date", LOW: "Min (°C)", MEAN: "Mean (°C)", HIGH: "Max (°C)"})
        st.dataframe(table[["Date", "Min (°C)", "Mean (°C)", "Max (°C)"]],
                     hide_index=True, height=270, width="stretch")
    st.caption("**Weather:** [Open-Meteo Historical API](https://open-meteo.com/en/docs/historical-weather-api)"
               " · ECMWF ERA5 reanalysis ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)). "
               "Temperatures are model estimates for grid cells. City markers show GeoNames coordinates. "
               "**Map:** [Natural Earth](https://www.naturalearthdata.com/) · Generalized boundaries.")
    st.caption("Dates within June 2024 use the saved record. Other ranges use the live archive API "
               "for all three cities. Successful API responses are cached in memory.")


def main():
    header()
    ask_section()
    city, start, end = filters()
    if not start or not end or start > end:
        st.warning("Choose both dates. The end date must be on or after the start date.")
        return
    saved = START <= start <= end <= END
    source = "Saved data · ERA5" if saved else "Live API · ERA5 archive"
    period = date_list([start]) if start == end else f"{start:%d %b %Y} – {end:%d %b %Y}"
    st.html(f'''<div class="gl-focus"><h2>{city}</h2>
        <span class="gl-details">{period} &nbsp; · &nbsp; Asia/Karachi</span>
        <span class="gl-source {'' if saved else 'live'}">{source}</span></div>''')
    message = "Checking saved data…" if saved else "Loading historical temperatures from Open-Meteo…"
    try:
        with st.spinner(message):
            frames = get_frames(start, end, saved)
            comparison = compare_cities(frames, start, end, threshold_c=THRESHOLD)
    except (WeatherError, OSError, ValueError, TypeError, KeyError) as exc:
        if saved:
            st.error("The saved June 2024 file is missing or incomplete. Restore the original ERA5 record.")
        else:
            cause = exc.__cause__
            if isinstance(cause, requests.exceptions.SSLError):
                message = "The secure connection to Open-Meteo could not be verified."
            elif isinstance(cause, requests.Timeout):
                message = "Open-Meteo took too long to respond."
            elif isinstance(cause, requests.ConnectionError):
                message = "The archive is unreachable. Check the network connection."
            elif isinstance(cause, requests.HTTPError):
                message = "Open-Meteo could not process this request. Try a shorter period."
            else:
                message = "Incomplete data for this period. Recent days may still be unavailable."
            st.error(f"{message} Retry or reset to the saved June 2024 data.")
            st.button("Retry", icon=":material/refresh:")
        return
    results(city, frames, comparison)


if __name__ == "__main__":
    main()
