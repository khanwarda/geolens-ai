"""Presentation of validated temperatures and GeoNames locations."""

from base64 import b64encode
from pathlib import Path

import plotly.graph_objects as go

from .calculations import HIGH, LOW, MEAN, display_c
from .cities import CITIES

INK = "#173348"
TEAL = "#08786c"
ORANGE = "#c65227"
BLUE = "#336abb"
GRID = "#e3ebef"
FONT = dict(family="Arial, sans-serif", size=13, color="#476073")
REGION = Path(__file__).resolve().parents[1] / "assets" / "region.svg"


def trend(frame):
    fig = go.Figure()
    for field, label, color, dash in (
        (HIGH, "Maximum", ORANGE, "dash"),
        (MEAN, "Mean", TEAL, "solid"),
        (LOW, "Minimum", BLUE, "dot"),
    ):
        fig.add_scatter(
            x=frame.date.tolist(), y=frame[field].tolist(), name=label,
            mode="lines+markers" if len(frame) <= 45 else "lines",
            marker=dict(size=5 if len(frame) > 1 else 9),
            line=dict(color=color, width=3 if field == MEAN else 2, dash=dash),
            hovertemplate=f"{label}: %{{y:.2f}} °C<extra></extra>",
        )
    fig.update_layout(
        template="none", font=FONT, height=306, hovermode="x unified",
        margin=dict(t=4, b=12, l=4, r=12),
        legend=dict(orientation="h", x=0, y=1.01, yanchor="bottom", font=dict(size=12)),
        hoverlabel=dict(bgcolor="white", font_color=INK),
        xaxis=dict(type="date", nticks=6, showgrid=False, automargin=True,
                   hoverformat="%d %b %Y", tickformat="%d %b" if len(frame) < 100 else "%b %Y"),
        yaxis=dict(ticksuffix="°C", gridcolor=GRID, zerolinecolor=GRID, automargin=True),
    )
    if len(frame) <= 6:
        fig.update_xaxes(tickvals=frame.date.tolist())
    return fig


def comparison(summaries, selected):
    cities = sorted(summaries, key=lambda c: summaries[c].average_c, reverse=True)
    values = [summaries[c].average_c for c in cities]
    fig = go.Figure(go.Bar(
        y=cities, x=list(map(float, values)), orientation="h", width=0.48,
        marker_color=[TEAL if city == selected else "#718da6" for city in cities],
        text=[display_c(v) + " °C" for v in values], textposition="outside",
        textfont=dict(color=INK, size=14), cliponaxis=False,
        hovertemplate="%{y} · %{text}<extra></extra>",
    ))
    fig.update_layout(
        height=230, font=FONT, template="none", showlegend=False,
        margin=dict(l=5, t=5, r=73, b=4),
        xaxis=dict(rangemode="tozero", ticksuffix="°C", gridcolor=GRID,
                   zerolinecolor=GRID, automargin=True, nticks=4),
        yaxis=dict(autorange="reversed", automargin=True, tickfont=dict(color=INK)),
    )
    return fig


def location_map(selected):
    """Label the fixed city points on the bundled Natural Earth map."""
    marks = []
    for city, (_, lat, lon) in CITIES.items():
        # Match the equirectangular projection of assets/region.svg.
        x, y = 200 + (lon - 69) * 15, 150 + (30 - lat) * 17.3
        color = TEAL if city == selected else INK
        if city == selected:
            marks.append(f'<circle cx="{x}" cy="{y}" r="14" fill="{color}" opacity=".20"/>')
        marks.append(f'''
          <circle cx="{x}" cy="{y}" r="6" stroke="white" stroke-width="2.4" fill="{color}"/>
          <text x="{x+12}" y="{y+5}" fill="{color}" font-family="sans-serif"
           font-size="16" font-weight="bold" stroke="white" stroke-width="4"
           paint-order="stroke">{city}</text>''')
    svg = REGION.read_text().replace("</svg>", "".join(marks) + "</svg>")
    return "data:image/svg+xml;base64," + b64encode(svg.encode()).decode()
