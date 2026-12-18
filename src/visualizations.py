from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from config import COLORS


def apply_chart_theme(figure: go.Figure, height: int = 330) -> go.Figure:
    figure.update_layout(
        height=height,
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font={"color": COLORS["text"], "family": "Inter, Segoe UI, sans-serif"},
        margin={"l": 8, "r": 14, "t": 24, "b": 10},
        legend={
            "orientation": "h",
            "yanchor": "bottom",
            "y": 1.02,
            "xanchor": "right",
            "x": 1,
        },
        hoverlabel={
            "bgcolor": COLORS["surface_raised"],
            "bordercolor": COLORS["border"],
            "font": {"color": COLORS["text"]},
        },
    )
    figure.update_xaxes(
        showgrid=False,
        linecolor=COLORS["border"],
        tickfont={"color": COLORS["muted"]},
        title_font={"color": COLORS["muted"]},
    )
    figure.update_yaxes(
        gridcolor="rgba(143,164,184,0.12)",
        zerolinecolor=COLORS["border"],
        tickfont={"color": COLORS["muted"]},
        title_font={"color": COLORS["muted"]},
    )
    return figure


def spatial_map(cells: pd.DataFrame) -> go.Figure | None:
    if cells.empty:
        return None
    values = cells.copy()
    values["outage_hours"] = values["outage_seconds"].fillna(0) / 3600
    upper = float(values["outage_hours"].quantile(0.97))
    color_max = max(upper, 0.01)
    figure = px.scatter_map(
        values,
        lat="latitude",
        lon="longitude",
        size="event_count",
        size_max=24,
        color="outage_hours",
        color_continuous_scale=["#F2B84B", "#EF8172", "#A63846"],
        range_color=(0, color_max),
        hover_name="event_count",
        hover_data={
            "latitude": ":.4f",
            "longitude": ":.4f",
            "event_count": ":,",
            "outage_hours": ":.1f",
        },
        labels={
            "event_count": "Recorded events",
            "outage_hours": "Cumulative duration (h)",
        },
        zoom=4.1,
        center={"lat": 31.5, "lon": 2.8},
        map_style="carto-darkmatter",
    )
    figure.update_traces(
        marker={"opacity": 0.82, "sizemin": 4},
        hovertemplate=(
            "<b>%{customdata[2]:,} recorded events</b><br>"
            "Cumulative duration: %{customdata[3]:.1f} h<br>"
            "Grid centre: %{lat:.4f}, %{lon:.4f}<extra></extra>"
        ),
    )
    figure.update_layout(
        height=590,
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        font={"color": COLORS["text"]},
        coloraxis_colorbar={
            "title": "Cumulative<br>duration (h)",
            "tickfont": {"color": COLORS["muted"]},
            "title_font": {"color": COLORS["muted"]},
            "bgcolor": "rgba(7,17,31,0.75)",
        },
    )
    return figure


def daily_activity_chart(daily: pd.DataFrame) -> go.Figure:
    figure = make_subplots(specs=[[{"secondary_y": True}]])
    if not daily.empty:
        figure.add_trace(
            go.Bar(
                x=daily["activity_date"],
                y=daily["event_count"],
                name="Events started",
                marker_color=COLORS["cyan"],
                opacity=0.82,
                hovertemplate="%{x|%d %b %Y}<br>%{y:,} events started<extra></extra>",
            ),
            secondary_y=False,
        )
        figure.add_trace(
            go.Scatter(
                x=daily["activity_date"],
                y=daily["outage_seconds"] / 3600,
                name="Outage duration",
                mode="lines",
                line={"color": COLORS["amber"], "width": 2},
                hovertemplate="%{x|%d %b %Y}<br>%{y:.1f} h overlapped<extra></extra>",
            ),
            secondary_y=True,
        )
    figure.update_yaxes(title_text="Events started", secondary_y=False)
    figure.update_yaxes(title_text="Outage hours overlapped", secondary_y=True)
    return apply_chart_theme(figure, height=350)


def hourly_activity_chart(hourly: pd.DataFrame) -> go.Figure:
    figure = make_subplots(specs=[[{"secondary_y": True}]])
    hours = pd.DataFrame({"hour": range(24)}).merge(hourly, on="hour", how="left")
    if not hours.empty:
        hours[["events_started", "outage_seconds"]] = hours[
            ["events_started", "outage_seconds"]
        ].fillna(0)
        figure.add_trace(
            go.Bar(
                x=hours["hour"],
                y=hours["events_started"],
                name="Events started",
                marker_color=COLORS["cyan"],
                hovertemplate="%{x:02d}:00 · %{y:,} events started<extra></extra>",
            ),
            secondary_y=False,
        )
        figure.add_trace(
            go.Scatter(
                x=hours["hour"],
                y=hours["outage_seconds"] / 3600,
                name="Outage duration",
                mode="lines+markers",
                marker={"size": 5},
                line={"color": COLORS["amber"], "width": 2},
                hovertemplate="%{x:02d}:00 · %{y:.1f} h overlapped<extra></extra>",
            ),
            secondary_y=True,
        )
    figure.update_xaxes(
        tickmode="array", tickvals=list(range(0, 24, 2)), ticktext=[f"{h:02d}:00" for h in range(0, 24, 2)]
    )
    figure.update_yaxes(title_text="Events started", secondary_y=False)
    figure.update_yaxes(title_text="Outage hours overlapped", secondary_y=True)
    return apply_chart_theme(figure, height=330)


def weekday_activity_chart(weekday: pd.DataFrame) -> go.Figure:
    figure = make_subplots(specs=[[{"secondary_y": True}]])
    if not weekday.empty:
        figure.add_trace(
            go.Bar(
                x=weekday["weekday"].astype(str),
                y=weekday["events_started"],
                name="Events started",
                marker_color=COLORS["blue"],
            ),
            secondary_y=False,
        )
        figure.add_trace(
            go.Scatter(
                x=weekday["weekday"].astype(str),
                y=weekday["outage_seconds"] / 3600,
                name="Outage duration",
                mode="lines+markers",
                line={"color": COLORS["amber"], "width": 2},
            ),
            secondary_y=True,
        )
    figure.update_yaxes(title_text="Events started", secondary_y=False)
    figure.update_yaxes(title_text="Outage hours overlapped", secondary_y=True)
    return apply_chart_theme(figure, height=330)


def event_endpoint_map(event: pd.Series) -> go.Figure | None:
    coordinates = [
        (event.get("start_lon"), event.get("start_lat"), "Start"),
        (event.get("end_lon"), event.get("end_lat"), "End"),
    ]
    coordinates = [
        (lon, lat, name)
        for lon, lat, name in coordinates
        if pd.notna(lon) and pd.notna(lat)
    ]
    if not coordinates:
        return None
    points = pd.DataFrame(coordinates, columns=["longitude", "latitude", "endpoint"])
    figure = px.scatter_map(
        points,
        lat="latitude",
        lon="longitude",
        color="endpoint",
        color_discrete_map={"Start": COLORS["cyan"], "End": COLORS["amber"]},
        hover_name="endpoint",
        zoom=8,
        map_style="carto-darkmatter",
    )
    if len(points) == 2:
        figure.add_trace(
            go.Scattermap(
                lat=points["latitude"],
                lon=points["longitude"],
                mode="lines",
                line={"color": COLORS["muted"], "width": 2},
                hoverinfo="skip",
                showlegend=False,
            )
        )
    figure.update_layout(
        height=300,
        margin={"l": 0, "r": 0, "t": 0, "b": 0},
        paper_bgcolor="rgba(0,0,0,0)",
        map={"center": {"lat": points["latitude"].mean(), "lon": points["longitude"].mean()}},
    )
    return figure


def event_table(events: pd.DataFrame) -> pd.DataFrame:
    columns = [
        "start_ts",
        "end_ts",
        "elapsed_seconds",
        "event_value_numeric",
        "displacement_km",
        "implied_speed_kmh",
        "mobility_pattern",
        "quality_flags",
    ]
    result = events.reindex(columns=columns).copy()
    if "elapsed_seconds" in result:
        result["duration"] = result["elapsed_seconds"].map(
            lambda value: f"{value / 60:.1f} min" if pd.notna(value) and value >= 0 else "—"
        )
    if "start_ts" in result:
        result["start_ts"] = pd.to_datetime(result["start_ts"]).dt.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    if "end_ts" in result:
        result["end_ts"] = pd.to_datetime(result["end_ts"]).dt.strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    return result
