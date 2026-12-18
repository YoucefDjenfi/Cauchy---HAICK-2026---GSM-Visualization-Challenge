from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

import pandas as pd
import duckdb
import streamlit as st

from config import (
    APP_SUBTITLE,
    APP_TITLE,
    ALGERIA_BOUNDS,
    COLORS,
    DATA_DIR,
    MAP_CELL_OPTIONS,
    MAX_EVENT_CHOICES,
    SIGNAL_THRESHOLD,
)
from src.analytics import format_duration, period_delta, weekday_activity
from src.data_loader import (
    ensure_dataset_cache,
    get_daily_activity,
    get_date_bounds,
    get_hourly_activity,
    get_kpis,
    get_quality_totals,
    get_recent_events,
    get_source_dates,
    get_spatial_activity,
)
from src.preprocessing import preprocess_events
from src.visualizations import (
    daily_activity_chart,
    event_endpoint_map,
    event_table,
    hourly_activity_chart,
    spatial_map,
    weekday_activity_chart,
)


st.set_page_config(
    page_title=APP_TITLE,
    page_icon="ATS",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_data(show_spinner=False)
def cached_daily(cache_path: str, start: str, end: str) -> pd.DataFrame:
    return get_daily_activity(Path(cache_path), start, end)


@st.cache_data(show_spinner=False)
def cached_hourly(cache_path: str, start: str, end: str) -> pd.DataFrame:
    return get_hourly_activity(Path(cache_path), start, end)


@st.cache_data(show_spinner=False)
def cached_spatial(
    cache_path: str,
    start: str,
    end: str,
    resolution: float,
    include_outliers: bool,
) -> pd.DataFrame:
    return get_spatial_activity(
        Path(cache_path), start, end, resolution, include_outliers
    )


@st.cache_data(show_spinner=False)
def cached_kpis(cache_path: str, start: str, end: str) -> dict[str, float | int]:
    return get_kpis(Path(cache_path), start, end)


@st.cache_data(show_spinner=False)
def cached_quality(cache_path: str) -> dict[str, int]:
    return get_quality_totals(Path(cache_path))


@st.cache_data(show_spinner=False)
def cached_events(
    cache_path: str, start: str, end: str, limit: int
) -> pd.DataFrame:
    return get_recent_events(Path(cache_path), start, end, limit)


def _inject_styles() -> None:
    st.markdown(
        f"""
        <style>
        :root {{
          --ats-bg: {COLORS["background"]};
          --ats-surface: {COLORS["surface"]};
          --ats-raised: {COLORS["surface_raised"]};
          --ats-border: {COLORS["border"]};
          --ats-text: {COLORS["text"]};
          --ats-muted: {COLORS["muted"]};
          --ats-cyan: {COLORS["cyan"]};
        }}
        .stApp {{
          background:
            radial-gradient(ellipse at 80% -20%, rgba(66,214,232,.08), transparent 38%),
            var(--ats-bg);
          color: var(--ats-text);
        }}
        [data-testid="stHeader"] {{ background: rgba(7,17,31,.85); }}
        [data-testid="stSidebar"] {{
          background: #091625;
          border-right: 1px solid var(--ats-border);
        }}
        [data-testid="stSidebar"] > div:first-child {{ padding-top: 1.25rem; }}
        .block-container {{ padding-top: 1.35rem; padding-bottom: 3rem; max-width: 1540px; }}
        section[data-testid="stSidebar"] {{
          min-width: 250px !important; max-width: 250px !important;
        }}
        section[data-testid="stSidebar"] > div {{ width:250px !important; }}
        [data-testid="stAppDeployButton"], [data-testid="stHeaderActionElements"] {{
          display:none;
        }}
        [data-testid="stSidebar"] p {{ color:#A9BACC !important; }}
        [data-testid="stDateInput"] [data-baseweb="input"] > div,
        [data-testid="stSelectbox"] [data-baseweb="select"] > div {{
          background:#102033 !important;
          border-color:#2B4156 !important;
          color:#E8F0F7 !important;
        }}
        [data-testid="stDateInput"] input {{
          background:transparent !important; color:#E8F0F7 !important;
          color-scheme:dark;
        }}
        [data-testid="stSegmentedControl"] button {{
          background:#102033 !important; color:#A9BACC !important;
          border-color:#2B4156 !important;
        }}
        [data-testid="stSegmentedControl"] button[aria-checked="true"] {{
          background:#163649 !important; color:#42D6E8 !important;
          border-color:#42D6E8 !important;
        }}
        .ats-brand {{ display:flex; align-items:center; gap:.75rem; margin-bottom:.3rem; }}
        .ats-mark {{
          display:flex; align-items:center; justify-content:center;
          width:2.45rem; height:2.45rem; border-radius:.7rem;
          color:#06131d; background:var(--ats-cyan);
          font-size:.8rem; font-weight:850; letter-spacing:.06em;
        }}
        .ats-overline {{
          color:#70E5EF; font-size:.7rem; font-weight:750;
          letter-spacing:.15em; text-transform:uppercase;
        }}
        .ats-title {{ font-size:1.55rem; font-weight:750; letter-spacing:-.03em; }}
        .ats-subtitle {{ color:var(--ats-muted); margin:.35rem 0 1.25rem; font-size:.94rem; }}
        .ats-section-title {{
          font-size:1.03rem; font-weight:700; margin:.2rem 0 .2rem;
          color:var(--ats-text);
        }}
        .ats-section-caption {{ color:var(--ats-muted); font-size:.82rem; margin:0 0 .8rem; }}
        .ats-card {{
          background:linear-gradient(145deg, rgba(18,35,55,.98), rgba(13,27,42,.98));
          border:1px solid var(--ats-border); border-radius:14px;
          padding:.9rem .72rem; min-height:160px;
        }}
        .ats-card-label {{
          color:var(--ats-muted); font-size:.76rem; font-weight:650;
          letter-spacing:.01em; text-transform:uppercase; line-height:1.35;
          word-break:normal; overflow-wrap:normal; hyphens:none;
        }}
        .ats-card-value {{
          color:var(--ats-text); font-size:clamp(1.05rem, 1.5vw, 1.32rem);
          line-height:1.35; white-space:nowrap;
          font-weight:760; letter-spacing:-.03em; margin-top:.4rem;
        }}
        .ats-card-note {{
          color:var(--ats-muted); font-size:.75rem; line-height:1.35; margin-top:.1rem;
        }}
        .ats-note {{
          border:1px solid rgba(242,184,75,.38);
          border-left:3px solid {COLORS["amber"]};
          border-radius:10px; padding:.78rem .95rem;
          background:rgba(242,184,75,.07); color:#E7D7B3;
          font-size:.84rem; line-height:1.5; margin:.7rem 0 1rem;
        }}
        .ats-panel {{
          border:1px solid var(--ats-border); border-radius:14px;
          padding:1rem 1.1rem; background:rgba(13,27,42,.7);
        }}
        .ats-muted {{ color:var(--ats-muted); font-size:.82rem; }}
        div[data-testid="stMetric"] {{
          background:rgba(18,35,55,.7); border:1px solid var(--ats-border);
          padding:.9rem 1rem; border-radius:12px;
        }}
        div[data-testid="stMetricLabel"] p {{ color:var(--ats-muted); }}
        div[data-testid="stMetricValue"] {{ color:var(--ats-text); }}
        .stButton button, [data-testid="stDownloadButton"] button {{
          border-radius:8px;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def _duration_label(seconds: float | int) -> str:
    total_hours = float(seconds or 0) / 3600
    return f"{total_hours:,.1f} h"


def _kpi_card(label: str, value: str, note: str) -> None:
    st.markdown(
        f"""
        <div class="ats-card">
          <div class="ats-card-label">{label}</div>
          <div class="ats-card-value">{value}</div>
          <div class="ats-card-note">{note}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _date_range_label(start: date, end: date) -> str:
    return f"{start:%d %b %Y} — {end:%d %b %Y}"


def _set_data_coverage(
    daily: pd.DataFrame, source_dates: set[str]
) -> pd.DataFrame:
    if daily.empty:
        return daily
    result = daily.copy()
    result["source_report_present"] = (
        pd.to_datetime(result["activity_date"]).dt.strftime("%Y-%m-%d").isin(source_dates)
    )
    result.loc[
        ~result["source_report_present"], ["event_count", "outage_seconds"]
    ] = float("nan")
    return result


def _period_dates(start: date, end: date) -> tuple[date, date]:
    span = (end - start).days + 1
    prior_end = start - timedelta(days=1)
    return prior_end - timedelta(days=span - 1), prior_end


def _show_overview(
    cache_path: str,
    start: date,
    end: date,
    start_key: str,
    end_key: str,
    resolution: float,
    include_outliers: bool,
    source_dates: set[str],
) -> None:
    metrics = cached_kpis(cache_path, start_key, end_key)
    valid_count = int(metrics["event_count"])
    outage_seconds = float(metrics["outage_seconds"])
    mappable = int(metrics["mappable_events"])
    geo_pct = (mappable / valid_count * 100) if valid_count else 0

    cards = st.columns(4, gap="small")
    with cards[0]:
        _kpi_card("Recorded events", f"{valid_count:,}", "Signal below 30%")
    with cards[1]:
        _kpi_card(
            "Cumulative duration",
            _duration_label(outage_seconds),
            "Elapsed interval sum",
        )
    with cards[2]:
        _kpi_card(
            "Median duration",
            format_duration(metrics["median_seconds"]),
            "Valid, non-negative intervals",
        )
    with cards[3]:
        _kpi_card(
            "Geocoded events",
            f"{geo_pct:.1f}%",
            f"{mappable:,} with valid endpoints",
        )

    st.markdown(
        f"""
        <div class="ats-note">
          <strong>Interpretation guardrail</strong> · These records are triggered only when
          GSM signal falls below {SIGNAL_THRESHOLD}%. The map shows observed degradation events,
          not coverage quality or fleet exposure. A blank location is <strong>unknown</strong>:
          no event may mean no vehicle observation, missing telemetry, or no threshold crossing.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown('<div class="ats-section-title">Geospatial intelligence</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="ats-section-caption">Observed activity aggregated to approximate geographic cells. '
        'Frequency and cumulative interval duration use separate visual channels.</div>',
        unsafe_allow_html=True,
    )
    map_column, hotspot_column = st.columns([2.35, 1], gap="large")
    with map_column:
        cells = cached_spatial(
            cache_path, start_key, end_key, resolution, include_outliers
        )
        if cells.empty:
            st.info(
                "No valid starting coordinates are available in this date range. "
                "Coverage status cannot be inferred."
            )
        else:
            figure = spatial_map(cells)
            st.plotly_chart(
                figure, width="stretch", config={"displaylogo": False}
            )
            st.caption(
                f"Grid size {resolution:g}° (roughly {resolution * 111:.0f} km north–south; "
                "east–west varies by latitude). Bubble size = event count; colour = "
                "cumulative elapsed duration assigned to the reported start cell. "
                f"Default view excludes starts outside the broad Algeria review envelope "
                f"({ALGERIA_BOUNDS['west']:g}° to {ALGERIA_BOUNDS['east']:g}° E, "
                f"{ALGERIA_BOUNDS['south']:g}° to {ALGERIA_BOUNDS['north']:g}° N)."
            )
            if not include_outliers and int(metrics["regional_outliers"]):
                st.warning(
                    f'{int(metrics["regional_outliers"]):,} valid WGS84 start coordinate(s) '
                    "fall outside the broad Algeria review envelope and are excluded from this map."
                )
    with hotspot_column:
        st.markdown("#### Hotspots by event count")
        if not cells.empty:
            hotspots = cells.sort_values(
                ["event_count", "outage_seconds"], ascending=False
            ).head(8)
            display = hotspots[
                ["latitude", "longitude", "event_count", "outage_seconds"]
            ].copy()
            display["grid centre"] = display.apply(
                lambda row: f'{row["latitude"]:.3f}, {row["longitude"]:.3f}', axis=1
            )
            display["cumulative hours"] = (
                display["outage_seconds"] / 3600
            ).map(lambda value: f"{value:,.1f}")
            display = display.rename(columns={"event_count": "events"})[
                ["grid centre", "events", "cumulative hours"]
            ]
            st.dataframe(display, hide_index=True, width="stretch")
            st.markdown(
                '<div class="ats-muted">Hotspots describe recorded fleet events only; '
                'they are not normalized by vehicle traffic or observation time.</div>',
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                '<div class="ats-muted">No mappable event cells in this period.</div>',
                unsafe_allow_html=True,
            )

    daily = _set_data_coverage(
        cached_daily(cache_path, start_key, end_key), source_dates
    )
    if daily["source_report_present"].sum() < len(daily):
        unknown_days = int((~daily["source_report_present"]).sum())
        st.warning(
            f"{unknown_days} calendar day(s) in this window have no supplied daily report. "
            "They are left blank in the timeline, not treated as zero activity."
        )
    st.markdown('<div class="ats-section-title">Activity over time</div>', unsafe_allow_html=True)
    st.plotly_chart(
        daily_activity_chart(daily),
        width="stretch",
        config={"displaylogo": False},
    )


def _show_temporal(
    cache_path: str,
    start: date,
    end: date,
    start_key: str,
    end_key: str,
    source_dates: set[str],
) -> None:
    daily = _set_data_coverage(
        cached_daily(cache_path, start_key, end_key), source_dates
    )
    hourly = cached_hourly(cache_path, start_key, end_key)
    weekdays = weekday_activity(daily[daily["source_report_present"]])
    st.markdown(
        '<div class="ats-section-title">Temporal intelligence</div>'
        '<div class="ats-section-caption">All views use events whose start date falls within the active '
        'window. Elapsed outage seconds are split across the actual hours and days they overlap.</div>',
        unsafe_allow_html=True,
    )
    st.plotly_chart(
        daily_activity_chart(daily),
        width="stretch",
        config={"displaylogo": False},
    )
    left, right = st.columns(2, gap="large")
    with left:
        st.markdown("#### Hour-of-day profile")
        st.markdown(
            '<div class="ats-section-caption">Event starts are counted at their start hour; '
            'duration is split across every overlapped hour.</div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            hourly_activity_chart(hourly),
            width="stretch",
            config={"displaylogo": False},
        )
    with right:
        st.markdown("#### Day-of-week profile")
        st.markdown(
            '<div class="ats-section-caption">Events are grouped by start weekday; duration is '
            'attributed to each actual calendar day overlapped.</div>',
            unsafe_allow_html=True,
        )
        st.plotly_chart(
            weekday_activity_chart(weekdays),
            width="stretch",
            config={"displaylogo": False},
        )

    period_days = (end - start).days + 1
    if period_days <= 92:
        previous_start, previous_end = _period_dates(start, end)
        previous_metrics = cached_kpis(
            cache_path, previous_start.isoformat(), previous_end.isoformat()
        )
        current_metrics = cached_kpis(cache_path, start_key, end_key)
        current_count = int(current_metrics["event_count"])
        previous_count = int(previous_metrics["event_count"])
        st.markdown("#### Period comparison")
        comparison = st.columns(2)
        event_delta = period_delta(current_metrics, previous_metrics, "event_count")
        duration_delta = period_delta(
            current_metrics, previous_metrics, "outage_seconds"
        )
        with comparison[0]:
            st.metric(
                "Recorded events",
                f"{current_count:,}",
                "no prior baseline" if event_delta is None else f"{event_delta:+.1f}%",
                help="Observed event-count change versus the previous window of equal calendar length, not a network-quality change.",
            )
        with comparison[1]:
            st.metric(
                "Cumulative interval time",
                _duration_label(current_metrics["outage_seconds"]),
                "no prior baseline"
                if duration_delta is None
                else f"{duration_delta:+.1f}%",
                help="Change in valid elapsed interval seconds. It is not normalized by fleet exposure.",
            )
        st.caption(
            f"Current: {_date_range_label(start, end)} · Previous: "
            f"{_date_range_label(previous_start, previous_end)}. "
            f"Previous-window count: {previous_count:,}."
        )


def _show_investigation(
    cache_path: str,
    start: date,
    end: date,
    start_key: str,
    end_key: str,
) -> None:
    st.markdown(
        '<div class="ats-section-title">Event investigation</div>'
        '<div class="ats-section-caption">Browse the most recent records in the active start-date window. '
        'The list is capped to keep the investigation view responsive.</div>',
        unsafe_allow_html=True,
    )
    events = cached_events(
        cache_path, start_key, end_key, MAX_EVENT_CHOICES
    )
    if events.empty:
        st.info("No event starts are recorded in this window. This does not establish healthy coverage.")
        return
    events = preprocess_events(events)
    if len(events) == MAX_EVENT_CHOICES:
        st.caption(
            f"Showing the newest {MAX_EVENT_CHOICES:,} events in the selected window."
        )
    options = list(range(len(events)))

    def event_label(index: int) -> str:
        row = events.iloc[index]
        when = row["start_ts"]
        when_label = when.strftime("%d %b %Y · %H:%M:%S") if pd.notna(when) else "Invalid start time"
        duration = format_duration(row["elapsed_seconds"])
        return f"{when_label} · {duration} · {row['mobility_pattern']}"

    selected_index = st.selectbox(
        "Select a recorded event",
        options=options,
        format_func=event_label,
    )
    event = events.iloc[selected_index]
    details, map_column = st.columns([1.05, 1.6], gap="large")
    with details:
        st.markdown("#### Event details")
        event_metrics = st.columns(2)
        event_metrics[0].metric(
            "Elapsed interval",
            format_duration(event["elapsed_seconds"]),
        )
        event_metrics[1].metric(
            "Reported duration",
            format_duration(event["reported_duration_seconds"]),
        )
        st.write(
            {
                "Start": event["start_ts"].strftime("%Y-%m-%d %H:%M:%S")
                if pd.notna(event["start_ts"])
                else "Invalid",
                "End": event["end_ts"].strftime("%Y-%m-%d %H:%M:%S")
                if pd.notna(event["end_ts"])
                else "Invalid",
                "Start coordinate (lon, lat)": event["StartLongLat"],
                "End coordinate (lon, lat)": event["EndLongLat"],
                "Displacement": (
                    f'{event["displacement_km"]:.2f} km'
                    if pd.notna(event["displacement_km"])
                    else "Unavailable"
                ),
                "Implied speed": (
                    f'{event["implied_speed_kmh"]:.1f} km/h'
                    if pd.notna(event["implied_speed_kmh"])
                    else "Unavailable"
                ),
                "Mobility interpretation": event["mobility_pattern"],
            }
        )
        if event["quality_flags"] != "No flagged issues":
            st.warning(event["quality_flags"])
        else:
            st.success("No configured timestamp, duration, or coordinate flags for this record.")
        st.caption(
            "Different endpoints indicate inferred displacement only; they do not prove "
            "a vehicle trajectory. The implied speed assumes the reported endpoints span "
            "the full event interval."
        )
    with map_column:
        endpoint_figure = event_endpoint_map(event)
        if endpoint_figure is None:
            st.info("This event has no valid endpoints to map.")
        else:
            st.plotly_chart(
                endpoint_figure,
                width="stretch",
                config={"displaylogo": False},
            )
    with st.expander("Recent event list and data-quality fields"):
        st.dataframe(
            event_table(events.head(100)),
            hide_index=True,
            width="stretch",
        )


def _show_predictive() -> None:
    st.markdown(
        '<div class="ats-section-title">Predictive Intelligence</div>'
        '<div class="ats-section-caption">A reserved integration point for the independently developed '
        'team forecasting component.</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        """
        <div class="ats-panel">
          <div class="ats-overline">Integration status</div>
          <h3 style="margin:.45rem 0;color:#E8F0F7">Forecasting integration upcoming — independently developed team model.</h3>
          <p style="color:#8FA4B8;line-height:1.6;margin-bottom:.2rem">
            No predictions or uncertainty intervals are shown until the model interface,
            evaluation results, and output semantics are provided and validated.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    with st.expander("Planned integration contract"):
        st.markdown(
            """
            - **Input:** dated historical event counts and interval-duration aggregates, with
              explicit reporting gaps and data-quality context.
            - **Output:** forecast timestamp, target metric, point estimate, lower/upper
              uncertainty bounds, model/version identifier, and training cutoff.
            - **Validation:** confirm timezone, horizon, evaluation metrics, and coverage
              semantics before rendering; distinguish forecasts from observations.
            """
        )


def main() -> None:
    _inject_styles()
    with st.sidebar:
        st.markdown(
            f"""
            <div class="ats-brand">
              <div class="ats-mark">ATS</div>
              <div>
                <div class="ats-overline">Network intelligence</div>
                <div style="font-size:.92rem;font-weight:700;color:{COLORS["text"]}">GSM operations</div>
              </div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.caption("HAICK 2026 · Spatio-temporal challenge")
        st.markdown("---")
        st.markdown("**Analysis window**")
        st.caption("Filter by event start date. Empty report days are kept distinct from zero activity.")

    if not DATA_DIR.exists():
        st.error(f"Challenge data folder not found: {DATA_DIR}")
        st.stop()
    try:
        with st.spinner(
            "Preparing the local columnar cache from the challenge CSV files. "
            "The first run reads the source files; later launches reuse the cache."
        ):
            cache_dir = ensure_dataset_cache(DATA_DIR)
            first_event, last_event = get_date_bounds(cache_dir)
            source_dates = get_source_dates(cache_dir)
    except (FileNotFoundError, OSError, ValueError, duckdb.Error) as error:
        st.error(f"Unable to load the challenge dataset: {error}")
        st.stop()

    minimum_date = first_event.date()
    maximum_date = last_event.date()
    with st.sidebar:
        selected_range = st.date_input(
            "Event start date",
            value=(minimum_date, maximum_date),
            min_value=minimum_date,
            max_value=maximum_date,
            format="DD/MM/YYYY",
        )
        st.selectbox(
            "Map aggregation",
            options=list(MAP_CELL_OPTIONS),
            index=0,
            key="map_resolution_label",
        )
        resolution = MAP_CELL_OPTIONS[st.session_state["map_resolution_label"]]
        include_outliers = st.checkbox(
            "Include suspected regional outliers on map", value=False
        )
        st.markdown("---")
        st.caption(
            f"History: {minimum_date:%d %b %Y} — {maximum_date:%d %b %Y}"
        )
        st.caption(
            f'{len(source_dates):,} daily report files indexed · timestamps treated as local/naive '
            "(source timezone not supplied)"
        )

    if isinstance(selected_range, (tuple, list)) and len(selected_range) == 2:
        start, end = selected_range
    elif isinstance(selected_range, date):
        start = end = selected_range
    else:
        start, end = minimum_date, maximum_date
    if start > end:
        start, end = end, start
    start_key, end_key = start.isoformat(), end.isoformat()

    st.markdown(
        f"""
        <div class="ats-brand">
          <div class="ats-mark">ATS</div>
          <div>
            <div class="ats-overline">HAICK 2026 · Fleet telemetry intelligence</div>
            <div class="ats-title">{APP_TITLE}</div>
          </div>
        </div>
        <div class="ats-subtitle">{APP_SUBTITLE} · GSM threshold below {SIGNAL_THRESHOLD}%</div>
        """,
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="ats-muted">Active window: <strong>{_date_range_label(start, end)}</strong>'
        " · All temporal and geographic views use the same event-start filter.</div>",
        unsafe_allow_html=True,
    )

    navigation = st.segmented_control(
        "Dashboard section",
        ["Overview", "Temporal", "Investigate", "Predictive"],
        default="Overview",
        selection_mode="single",
        width="stretch",
        label_visibility="collapsed",
    )
    navigation = navigation or "Overview"
    if navigation == "Overview":
        _show_overview(
            str(cache_dir),
            start,
            end,
            start_key,
            end_key,
            resolution,
            include_outliers,
            source_dates,
        )
    elif navigation == "Temporal":
        _show_temporal(
            str(cache_dir), start, end, start_key, end_key, source_dates
        )
    elif navigation == "Investigate":
        _show_investigation(
            str(cache_dir), start, end, start_key, end_key
        )
    else:
        _show_predictive()

    with st.expander("Dataset quality and methodology"):
        totals = cached_quality(str(cache_dir))
        st.markdown(
            f"""
            - **Records:** {totals['total_records']:,}
            - **Invalid timestamps:** {totals['invalid_timestamps']:,}
            - **Negative intervals:** {totals['negative_intervals']:,}
            - **Invalid/missing reported durations:** {totals['invalid_reported_duration']:,}
            - **Duration discrepancies over 60 seconds:** {totals['duration_mismatches']:,}
            - **Intervals longer than 24 hours:** {totals['long_intervals_over_24h']:,}
            - **Invalid/missing start coordinates:** {totals['invalid_start_coordinates']:,}
            - **Invalid/missing end coordinates:** {totals['invalid_end_coordinates']:,}
            - **Start coordinates outside broad Algeria envelope:** {totals['regional_start_outliers']:,}
            - **End coordinates outside broad Algeria envelope:** {totals['regional_end_outliers']:,}
            - **Records flagged for GPS review:** {totals['gps_review_events']:,}

            Timestamps have no supplied timezone and are treated as naive local time.
            Duration charts split valid elapsed intervals across the hours and calendar days
            they overlap. The map aggregates reported start coordinates into degree-grid
            cells; cumulative duration is assigned to the start cell and is not a route or
            exposure measure. The broad region envelope is a review filter, not a
            coordinate-validity rule; coordinates outside it remain inspectable.
            GPS flags prompt review and do not remove events.
            """
        )

    st.markdown(
        '<div class="ats-muted" style="text-align:center;margin-top:1.7rem">'
        "ATS Network Intelligence · Observed degradation, not a coverage verdict</div>",
        unsafe_allow_html=True,
    )


if __name__ == "__main__":
    main()
