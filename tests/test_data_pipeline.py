from __future__ import annotations

import csv
from pathlib import Path

import pandas as pd

from src.data_loader import (
    ensure_dataset_cache,
    get_daily_activity,
    get_date_bounds,
    get_hourly_activity,
    get_kpis,
    get_quality_totals,
    get_spatial_activity,
)
from src.preprocessing import (
    parse_coordinates,
    parse_duration_seconds,
    preprocess_events,
)
from src.analytics import format_duration


def _event(
    start_date: str,
    start_time: str,
    end_date: str,
    end_time: str,
    duration: str,
    start: str = "2.00000, 36.00000",
    end: str = "2.00000, 36.00000",
) -> list[str]:
    return [
        "Signal GSM < 30%",
        start_date,
        start_time,
        end_date,
        end_time,
        "21.0",
        duration,
        start,
        end,
    ]


def _write_report(path: Path, delimiter: str, rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.writer(handle, delimiter=delimiter)
        writer.writerow(
            [
                "EventDescription",
                "EventStartDate",
                "EventStartTime",
                "EventEndDate",
                "EventEndTime",
                "EventValue",
                "TotalDuration",
                "StartLongLat",
                "EndLongLat",
            ]
        )
        writer.writerows(rows)


def test_coordinate_and_duration_parsers_handle_invalid_values() -> None:
    coordinates = parse_coordinates(
        pd.Series(["2.5, 36.25", None, "north, 36.25", "181, 91"])
    )
    assert coordinates.loc[0].to_dict() == {"longitude": 2.5, "latitude": 36.25}
    assert pd.isna(coordinates.loc[1, "longitude"])
    assert pd.isna(coordinates.loc[2, "latitude"])

    durations = parse_duration_seconds(
        pd.Series(["01:02:03", "27:00:00", "00:00:01.5", "invalid"])
    )
    assert durations.iloc[0] == 3723
    assert durations.iloc[1] == 27 * 3600
    assert durations.iloc[2] == 1.5
    assert pd.isna(durations.iloc[3])
    assert format_duration(float("nan")) == "Unavailable"
    assert format_duration(-1) == "Invalid"


def test_preprocessing_flags_invalid_time_and_coordinate_records() -> None:
    records = pd.DataFrame(
        [
            _event("01/08/2023", "23:30:00", "02/08/2023", "00:30:00", "01:00:00"),
            _event("01/08/2023", "23:30:00", "03/08/2023", "00:30:00", "25:00:00"),
            _event(
                "03/08/2023",
                "12:00:00",
                "03/08/2023",
                "11:00:00",
                "00:00:01",
                start="bad",
                end="2, 36",
            ),
        ],
        columns=[
            "EventDescription",
            "EventStartDate",
            "EventStartTime",
            "EventEndDate",
            "EventEndTime",
            "EventValue",
            "TotalDuration",
            "StartLongLat",
            "EndLongLat",
        ],
    )

    processed = preprocess_events(records)
    assert processed.loc[0, "elapsed_seconds"] == 3600
    assert not bool(processed.loc[0, "duration_mismatch"])
    assert processed.loc[0, "mobility_pattern"] == "Near-stationary"
    assert bool(processed.loc[1, "long_interval_review"])
    assert "Elapsed interval exceeds 24 hours" in processed.loc[1, "quality_flags"]
    assert processed.loc[2, "negative_interval"]
    assert not processed.loc[2, "coordinates_valid"]
    assert "Invalid or missing start coordinates" in processed.loc[2, "quality_flags"]


def test_duckdb_pipeline_splits_cross_boundary_durations(tmp_path: Path) -> None:
    data_dir = tmp_path / "data"
    _write_report(
        data_dir / "Août 2023" / "Detailed Event Report 01-08.csv",
        ",",
        [
            _event(
                "01/08/2023",
                "23:30:00",
                "02/08/2023",
                "00:30:00",
                "01:00:00",
            ),
            _event(
                "02/08/2023",
                "10:15:00",
                "02/08/2023",
                "11:45:00",
                "01:30:00",
                start="2.10000, 36.00000",
                end="2.20000, 36.00000",
            ),
        ],
    )
    _write_report(
        data_dir / "Août 2023" / "Detailed Event Report 03-08.csv",
        ";",
        [
            _event(
                "03/08/2023",
                "12:00:00",
                "03/08/2023",
                "",
                "",
            ),
            _event(
                "03/08/2023",
                "13:00:00",
                "03/08/2023",
                "12:00:00",
                "00:00:01",
            ),
        ],
    )

    cache_dir = ensure_dataset_cache(data_dir)
    first, last = get_date_bounds(cache_dir)
    assert first.date().isoformat() == "2023-08-01"
    assert last.date().isoformat() == "2023-08-03"

    daily = get_daily_activity(cache_dir, "2023-08-01", "2023-08-03")
    daily = daily.set_index("activity_date")
    assert daily.loc[pd.Timestamp("2023-08-01"), "outage_seconds"] == 1800
    assert daily.loc[pd.Timestamp("2023-08-02"), "outage_seconds"] == 7200
    assert daily.loc[pd.Timestamp("2023-08-03"), "outage_seconds"] == 0
    assert daily.loc[pd.Timestamp("2023-08-03"), "event_count"] == 2

    hourly = get_hourly_activity(cache_dir, "2023-08-01", "2023-08-03")
    hours = hourly.set_index("hour")
    assert hours.loc[23, "outage_seconds"] == 1800
    assert hours.loc[0, "outage_seconds"] == 1800
    assert hours.loc[10, "outage_seconds"] == 2700
    assert hours.loc[11, "outage_seconds"] == 2700
    assert hours.loc[12, "events_started"] == 1

    metrics = get_kpis(cache_dir, "2023-08-01", "2023-08-03")
    assert metrics["event_count"] == 4
    assert metrics["outage_seconds"] == 9000
    assert metrics["median_seconds"] == 4500

    quality = get_quality_totals(cache_dir)
    assert quality["total_records"] == 4
    assert quality["invalid_timestamps"] == 1
    assert quality["negative_intervals"] == 1
    assert quality["invalid_reported_duration"] == 1

    spatial = get_spatial_activity(
        cache_dir, "2023-08-01", "2023-08-03", 0.1
    )
    assert int(spatial["event_count"].sum()) == 4
    assert (spatial["outage_seconds"] >= 0).all()

    empty = get_kpis(cache_dir, "2023-08-04", "2023-08-04")
    assert empty["event_count"] == 0


def test_daily_and_hourly_aggregation_split_multi_day_intervals(
    tmp_path: Path,
) -> None:
    data_dir = tmp_path / "data"
    _write_report(
        data_dir / "August 2023" / "Detailed Event Report 01-08.csv",
        ",",
        [
            _event(
                "01/08/2023",
                "23:30:00",
                "03/08/2023",
                "00:30:00",
                "25:00:00",
            )
        ],
    )
    cache_dir = ensure_dataset_cache(data_dir)

    daily = get_daily_activity(cache_dir, "2023-08-01", "2023-08-03")
    assert daily["outage_seconds"].tolist() == [1800, 86400, 1800]
    hourly = get_hourly_activity(cache_dir, "2023-08-01", "2023-08-03")
    assert hourly["outage_seconds"].sum() == 25 * 3600
