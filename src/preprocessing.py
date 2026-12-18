from __future__ import annotations

import numpy as np
import pandas as pd

from config import ALGERIA_BOUNDS


COORDINATE_PATTERN = (
    r"^\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))\s*,\s*"
    r"([-+]?(?:\d+(?:\.\d*)?|\.\d+))\s*$"
)


def parse_coordinates(values: pd.Series) -> pd.DataFrame:
    """Parse longitude, latitude pairs without assuming valid input."""
    parts = values.astype("string").str.extract(COORDINATE_PATTERN)
    return pd.DataFrame(
        {
            "longitude": pd.to_numeric(parts[0], errors="coerce"),
            "latitude": pd.to_numeric(parts[1], errors="coerce"),
        },
        index=values.index,
    )


def parse_duration_seconds(values: pd.Series) -> pd.Series:
    """Parse HH:MM:SS durations, including hours greater than 23."""
    parts = values.astype("string").str.strip().str.extract(
        r"^(\d+):([0-5]\d):([0-5]\d)(?:\.(\d+))?$"
    )
    hours = pd.to_numeric(parts[0], errors="coerce")
    minutes = pd.to_numeric(parts[1], errors="coerce")
    seconds = pd.to_numeric(parts[2], errors="coerce")
    fractions = pd.to_numeric("0." + parts[3].fillna("0"), errors="coerce")
    return hours * 3600 + minutes * 60 + seconds + fractions


def haversine_km(
    start_latitude: pd.Series,
    start_longitude: pd.Series,
    end_latitude: pd.Series,
    end_longitude: pd.Series,
) -> pd.Series:
    """Calculate great-circle displacement in kilometres."""
    lat1 = np.radians(start_latitude.astype(float))
    lon1 = np.radians(start_longitude.astype(float))
    lat2 = np.radians(end_latitude.astype(float))
    lon2 = np.radians(end_longitude.astype(float))
    delta_lat = lat2 - lat1
    delta_lon = lon2 - lon1
    term = (
        np.sin(delta_lat / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin(delta_lon / 2) ** 2
    )
    term = np.clip(term, 0.0, 1.0)
    return pd.Series(
        6371.0088 * 2 * np.arcsin(np.sqrt(term)),
        index=start_latitude.index,
    )


def preprocess_events(events: pd.DataFrame) -> pd.DataFrame:
    """Preserve source columns and append validated temporal and spatial fields."""
    result = events.copy()
    start_text = (
        result["EventStartDate"].astype("string").str.strip()
        + " "
        + result["EventStartTime"].astype("string").str.strip()
    )
    end_text = (
        result["EventEndDate"].astype("string").str.strip()
        + " "
        + result["EventEndTime"].astype("string").str.strip()
    )
    result["start_ts"] = pd.to_datetime(
        start_text, format="%d/%m/%Y %H:%M:%S", errors="coerce"
    )
    result["end_ts"] = pd.to_datetime(
        end_text, format="%d/%m/%Y %H:%M:%S", errors="coerce"
    )
    result["elapsed_seconds"] = (
        result["end_ts"] - result["start_ts"]
    ).dt.total_seconds()
    result["reported_duration_seconds"] = parse_duration_seconds(
        result["TotalDuration"]
    )
    result["duration_mismatch"] = (
        result["elapsed_seconds"].notna()
        & result["reported_duration_seconds"].notna()
        & (
            result["elapsed_seconds"] - result["reported_duration_seconds"]
        ).abs().gt(60)
    )
    result["timestamp_invalid"] = (
        result["start_ts"].isna() | result["end_ts"].isna()
    )
    result["negative_interval"] = result["elapsed_seconds"].lt(0)
    result["long_interval_review"] = result["elapsed_seconds"].gt(86_400).fillna(False)

    start_coordinates = parse_coordinates(result["StartLongLat"])
    end_coordinates = parse_coordinates(result["EndLongLat"])
    result["start_lon"] = start_coordinates["longitude"]
    result["start_lat"] = start_coordinates["latitude"]
    result["end_lon"] = end_coordinates["longitude"]
    result["end_lat"] = end_coordinates["latitude"]
    result["start_coordinate_valid"] = (
        result["start_lon"].between(-180, 180)
        & result["start_lat"].between(-90, 90)
    ).fillna(False)
    result["end_coordinate_valid"] = (
        result["end_lon"].between(-180, 180)
        & result["end_lat"].between(-90, 90)
    ).fillna(False)
    result["coordinates_valid"] = (
        result["start_coordinate_valid"] & result["end_coordinate_valid"]
    )
    result["start_in_algeria_envelope"] = (
        result["start_coordinate_valid"]
        & result["start_lon"].between(
            ALGERIA_BOUNDS["west"], ALGERIA_BOUNDS["east"]
        )
        & result["start_lat"].between(
            ALGERIA_BOUNDS["south"], ALGERIA_BOUNDS["north"]
        )
    )
    result["end_in_algeria_envelope"] = (
        result["end_coordinate_valid"]
        & result["end_lon"].between(
            ALGERIA_BOUNDS["west"], ALGERIA_BOUNDS["east"]
        )
        & result["end_lat"].between(
            ALGERIA_BOUNDS["south"], ALGERIA_BOUNDS["north"]
        )
    )
    result["displacement_km"] = np.nan
    valid = result["coordinates_valid"]
    if valid.any():
        result.loc[valid, "displacement_km"] = haversine_km(
            result.loc[valid, "start_lat"],
            result.loc[valid, "start_lon"],
            result.loc[valid, "end_lat"],
            result.loc[valid, "end_lon"],
        )
    result["implied_speed_kmh"] = (
        result["displacement_km"] * 3600 / result["elapsed_seconds"]
    ).where(result["elapsed_seconds"].gt(0))
    valid_coordinates = result["coordinates_valid"].fillna(False)
    stationary = result["displacement_km"].le(0.1).fillna(False)
    moving = result["displacement_km"].gt(1).fillna(False)
    result["mobility_pattern"] = np.select(
        [
            ~valid_coordinates.to_numpy(dtype=bool),
            stationary.to_numpy(dtype=bool),
            moving.to_numpy(dtype=bool),
        ],
        ["Uncertain coordinates", "Near-stationary", "Inferred movement"],
        default="Limited displacement",
    )
    result["gps_review"] = (
        result["displacement_km"].gt(500)
        | result["implied_speed_kmh"].gt(160)
    ).fillna(False)
    result["quality_flags"] = result.apply(_quality_flags, axis=1)
    return result


def _quality_flags(event: pd.Series) -> str:
    flags: list[str] = []
    if event["timestamp_invalid"]:
        flags.append("Invalid timestamp")
    if event["negative_interval"]:
        flags.append("Negative elapsed interval")
    if event["long_interval_review"]:
        flags.append("Elapsed interval exceeds 24 hours")
    if pd.isna(event["reported_duration_seconds"]):
        flags.append("Missing or invalid reported duration")
    if event["duration_mismatch"]:
        flags.append("Duration differs by more than 60 seconds")
    if not event["start_coordinate_valid"]:
        flags.append("Invalid or missing start coordinates")
    if not event["end_coordinate_valid"]:
        flags.append("Invalid or missing end coordinates")
    if event["start_coordinate_valid"] and not event["start_in_algeria_envelope"]:
        flags.append("Start location outside broad Algeria review envelope")
    if event["end_coordinate_valid"] and not event["end_in_algeria_envelope"]:
        flags.append("End location outside broad Algeria review envelope")
    if event["gps_review"]:
        flags.append("Implausible displacement or implied speed")
    return "; ".join(flags) if flags else "No flagged issues"
