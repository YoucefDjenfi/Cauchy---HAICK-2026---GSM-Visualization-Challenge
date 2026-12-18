from __future__ import annotations

from collections.abc import Mapping
import math

import pandas as pd


WEEKDAY_ORDER = [
    "Monday",
    "Tuesday",
    "Wednesday",
    "Thursday",
    "Friday",
    "Saturday",
    "Sunday",
]


def weekday_activity(daily: pd.DataFrame) -> pd.DataFrame:
    """Summarize event starts and interval overlap by calendar weekday."""
    if daily.empty:
        return pd.DataFrame(
            columns=["weekday", "events_started", "outage_seconds"]
        )
    result = daily.copy()
    result["weekday"] = pd.to_datetime(result["activity_date"]).dt.day_name()
    grouped = result.groupby("weekday", as_index=False).agg(
        events_started=("event_count", "sum"),
        outage_seconds=("outage_seconds", "sum"),
    )
    grouped["weekday"] = pd.Categorical(
        grouped["weekday"], categories=WEEKDAY_ORDER, ordered=True
    )
    return grouped.sort_values("weekday").reset_index(drop=True)


def period_delta(
    current: Mapping[str, float | int],
    previous: Mapping[str, float | int],
    metric: str,
) -> float | None:
    """Return a percentage change, leaving a zero baseline undefined."""
    baseline = float(previous.get(metric, 0) or 0)
    if baseline == 0:
        return None
    return (float(current.get(metric, 0) or 0) - baseline) / baseline * 100


def format_duration(seconds: float | int) -> str:
    """Format an elapsed duration without wrapping at 24 hours."""
    if seconds is None or pd.isna(seconds):
        return "Unavailable"
    value = float(seconds)
    if not math.isfinite(value):
        return "Unavailable"
    if value < 0:
        return "Invalid"
    total_minutes = int(value // 60)
    days, minutes_remaining = divmod(total_minutes, 24 * 60)
    hours, minutes = divmod(minutes_remaining, 60)
    if days:
        return f"{days}d {hours}h"
    if hours:
        return f"{hours}h {minutes}m"
    return f"{minutes}m"
