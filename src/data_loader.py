from __future__ import annotations

import hashlib
import json
import os
import re
import tempfile
import uuid
from collections import defaultdict
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd


SOURCE_COLUMNS = [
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

_COORDINATE_PATTERN = (
    r"^\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))\s*,\s*"
    r"([-+]?(?:\d+(?:\.\d*)?|\.\d+))\s*$"
)


def _fingerprint(files: list[Path], data_dir: Path) -> str:
    digest = hashlib.sha256()
    for path in files:
        stat = path.stat()
        digest.update(
            f"{path.relative_to(data_dir)}|{stat.st_size}|{stat.st_mtime_ns}\n".encode(
                "utf-8"
            )
        )
    return digest.hexdigest()[:20]


def _source_groups(files: list[Path]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = defaultdict(list)
    for path in files:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            header = handle.readline()
        delimiter = ";" if header.count(";") > header.count(",") else ","
        grouped[delimiter].append(str(path.resolve()))
    return grouped


def _report_date(path: Path) -> str | None:
    match = re.search(r"(\d{1,2})-(\d{1,2})(?:-(\d{4}))?", path.stem)
    if not match:
        return None
    day, month, filename_year = match.groups()
    folder_year = re.search(r"(?:19|20)\d{2}", path.parent.name)
    year = filename_year or (folder_year.group(0) if folder_year else None)
    if year is None:
        return None
    try:
        return pd.Timestamp(int(year), int(month), int(day)).date().isoformat()
    except ValueError:
        return None


def _connection() -> duckdb.DuckDBPyConnection:
    connection = duckdb.connect(database=":memory:")
    connection.execute("SET memory_limit='4GB'")
    connection.execute(f"SET threads={min(8, os.cpu_count() or 2)}")
    return connection


def ensure_dataset_cache(data_dir: Path) -> Path:
    """Create a local columnar cache; raw challenge files remain untouched."""
    data_dir = Path(data_dir).resolve()
    files = sorted(data_dir.rglob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No challenge CSV files found under {data_dir}")

    cache_root = data_dir / ".cache"
    cache_root.mkdir(parents=True, exist_ok=True)
    fingerprint = _fingerprint(files, data_dir)
    cache_dir = cache_root / f"normalized-{fingerprint}"
    manifest_path = cache_dir / "manifest.json"
    parquet_dir = cache_dir / "events"
    if manifest_path.exists() and list(parquet_dir.rglob("*.parquet")):
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if (
            manifest.get("fingerprint") == fingerprint
            and manifest.get("schema_version") == 2
        ):
            return cache_dir

    with tempfile.TemporaryDirectory(prefix="ats-build-", dir=cache_root) as staging:
        staging_dir = Path(staging)
        output_dir = staging_dir / "events"
        connection = _connection()
        try:
            views: list[str] = []
            for index, (delimiter, paths) in enumerate(_source_groups(files).items()):
                view = f"source_{index}"
                quoted_paths = ", ".join(
                    "'" + path.replace("'", "''") + "'" for path in paths
                )
                connection.execute(
                    f"""
                    CREATE TEMP VIEW {view} AS
                    SELECT * FROM read_csv(
                        [{quoted_paths}], delim='{delimiter}', header=true, all_varchar=true,
                        union_by_name=true, filename=true
                    )
                    """
                )
                views.append(f"SELECT * FROM {view}")
            connection.execute(
                "CREATE TEMP VIEW raw_events AS "
                + " UNION ALL BY NAME ".join(views)
            )
            connection.execute(
                f"""
                CREATE TEMP VIEW normalized_events AS
                WITH parsed AS (
                    SELECT
                        EventDescription,
                        EventStartDate,
                        EventStartTime,
                        EventEndDate,
                        EventEndTime,
                        EventValue,
                        TotalDuration,
                        StartLongLat,
                        EndLongLat,
                        filename AS source_file,
                        try_strptime(
                            nullif(trim(EventStartDate), '') || ' ' ||
                            nullif(trim(EventStartTime), ''),
                            '%d/%m/%Y %H:%M:%S'
                        ) AS start_ts,
                        try_strptime(
                            nullif(trim(EventEndDate), '') || ' ' ||
                            nullif(trim(EventEndTime), ''),
                            '%d/%m/%Y %H:%M:%S'
                        ) AS end_ts,
                        try_cast(regexp_extract(trim(EventValue), '^[+-]?[0-9]+(?:\\.[0-9]+)?$', 0) AS DOUBLE)
                            AS event_value_numeric,
                        try_cast(regexp_extract(trim(TotalDuration), '^(\\d+):([0-5]\\d):([0-5]\\d)(?:\\.\\d+)?$', 1) AS DOUBLE) * 3600
                        + try_cast(regexp_extract(trim(TotalDuration), '^(\\d+):([0-5]\\d):([0-5]\\d)(?:\\.\\d+)?$', 2) AS DOUBLE) * 60
                        + try_cast(regexp_extract(trim(TotalDuration), '^(\\d+):([0-5]\\d):([0-5]\\d)(?:\\.\\d+)?$', 3) AS DOUBLE)
                            AS reported_duration_seconds,
                        try_cast(regexp_extract(trim(StartLongLat), '{_COORDINATE_PATTERN}', 1) AS DOUBLE)
                            AS start_lon,
                        try_cast(regexp_extract(trim(StartLongLat), '{_COORDINATE_PATTERN}', 2) AS DOUBLE)
                            AS start_lat,
                        try_cast(regexp_extract(trim(EndLongLat), '{_COORDINATE_PATTERN}', 1) AS DOUBLE)
                            AS end_lon,
                        try_cast(regexp_extract(trim(EndLongLat), '{_COORDINATE_PATTERN}', 2) AS DOUBLE)
                            AS end_lat
                    FROM raw_events
                ),
                measured AS (
                    SELECT *,
                        date_diff('microsecond', start_ts, end_ts) / 1000000.0
                            AS elapsed_seconds,
                        coalesce(start_lon BETWEEN -180 AND 180
                            AND start_lat BETWEEN -90 AND 90, false)
                            AS start_coordinate_valid,
                        coalesce(end_lon BETWEEN -180 AND 180
                            AND end_lat BETWEEN -90 AND 90, false)
                            AS end_coordinate_valid,
                        coalesce(
                            start_lon BETWEEN -9 AND 12
                            AND start_lat BETWEEN 18 AND 38, false
                        ) AS start_in_algeria_envelope,
                        coalesce(
                            end_lon BETWEEN -9 AND 12
                            AND end_lat BETWEEN 18 AND 38, false
                        ) AS end_in_algeria_envelope
                    FROM parsed
                ),
                spatial AS (
                    SELECT *,
                        CASE WHEN start_coordinate_valid AND end_coordinate_valid THEN
                            6371.0088 * 2 * asin(sqrt(least(1.0,
                                power(sin(radians(end_lat - start_lat) / 2), 2)
                                + cos(radians(start_lat)) * cos(radians(end_lat))
                                * power(sin(radians(end_lon - start_lon) / 2), 2)
                            ))) END AS displacement_km
                    FROM measured
                )
                SELECT *,
                    CASE
                        WHEN elapsed_seconds > 0 THEN
                            displacement_km * 3600 / elapsed_seconds
                    END AS implied_speed_kmh,
                    abs(elapsed_seconds - reported_duration_seconds) > 60
                        AS duration_mismatch,
                    (start_ts IS NULL OR end_ts IS NULL) AS timestamp_invalid,
                    (elapsed_seconds < 0) AS negative_interval,
                    (displacement_km > 500 OR
                        (elapsed_seconds > 0 AND displacement_km * 3600 / elapsed_seconds > 160))
                        AS gps_review,
                    CAST(start_ts AS DATE) AS event_date,
                    coalesce(strftime(start_ts, '%Y-%m'), 'unknown') AS event_month
                FROM spatial
                """
            )
            parquet_path = str(output_dir).replace("'", "''")
            connection.execute(
                f"""
                COPY (
                    SELECT * FROM normalized_events
                ) TO '{parquet_path}'
                (FORMAT PARQUET, PARTITION_BY (event_month), COMPRESSION ZSTD)
                """
            )
        finally:
            connection.close()

        if cache_dir.exists():
            cache_dir = cache_root / f"normalized-{fingerprint}-{uuid.uuid4().hex[:8]}"
        staging_dir.replace(cache_dir)
        (cache_dir / "manifest.json").write_text(
            json.dumps(
                {
                    "fingerprint": fingerprint,
                    "source_files": len(files),
                    "source_bytes": sum(file.stat().st_size for file in files),
                    "source_dates": sorted(
                        date for date in (_report_date(file) for file in files)
                        if date is not None
                    ),
                    "schema_version": 2,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
    return cache_dir


def _parquet_files(cache_dir: Path) -> list[str]:
    files = sorted((Path(cache_dir) / "events").rglob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"Normalized event cache is missing under {cache_dir}")
    return [str(path.resolve()) for path in files]


def query_frame(
    cache_dir: Path, query: str, parameters: list[Any] | None = None
) -> pd.DataFrame:
    connection = _connection()
    try:
        return connection.execute(
            query, [_parquet_files(cache_dir), *(parameters or [])]
        ).fetchdf()
    finally:
        connection.close()


def get_date_bounds(cache_dir: Path) -> tuple[pd.Timestamp, pd.Timestamp]:
    bounds = query_frame(
        cache_dir,
        """
        SELECT min(start_ts) AS first_event, max(start_ts) AS last_event
        FROM read_parquet(?, hive_partitioning=true)
        """,
    )
    if bounds.empty or pd.isna(bounds.loc[0, "first_event"]):
        raise ValueError("The dataset contains no valid event start timestamps.")
    return bounds.loc[0, "first_event"], bounds.loc[0, "last_event"]


def get_source_dates(cache_dir: Path) -> set[str]:
    manifest_path = Path(cache_dir) / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return set(manifest.get("source_dates", []))


def get_kpis(
    cache_dir: Path, start_date: str, end_date: str
) -> dict[str, float | int]:
    result = query_frame(
        cache_dir,
        """
        SELECT
            count(*) AS event_count,
            sum(CASE WHEN elapsed_seconds >= 0 THEN elapsed_seconds ELSE 0 END)
                AS outage_seconds,
            avg(CASE WHEN elapsed_seconds >= 0 THEN elapsed_seconds END)
                AS average_seconds,
            median(CASE WHEN elapsed_seconds >= 0 THEN elapsed_seconds END)
                AS median_seconds,
            count(*) FILTER (WHERE NOT start_coordinate_valid) AS missing_start_coordinates,
            count(*) FILTER (WHERE NOT end_coordinate_valid) AS missing_end_coordinates,
            count(*) FILTER (WHERE timestamp_invalid OR negative_interval) AS invalid_intervals,
            count(*) FILTER (WHERE duration_mismatch) AS duration_mismatches,
            count(*) FILTER (WHERE elapsed_seconds > 86400) AS long_intervals_over_24h,
            count(*) FILTER (WHERE gps_review) AS gps_review_events,
            count(*) FILTER (WHERE start_coordinate_valid AND end_coordinate_valid)
                AS mappable_events,
            count(*) FILTER (WHERE start_coordinate_valid AND NOT start_in_algeria_envelope)
                AS regional_outliers
        FROM read_parquet(?, hive_partitioning=true)
        WHERE start_ts >= CAST(? AS DATE)
          AND start_ts < CAST(? AS DATE) + INTERVAL 1 DAY
        """,
        [start_date, end_date],
    )
    return result.iloc[0].fillna(0).to_dict()


def get_quality_totals(cache_dir: Path) -> dict[str, int]:
    result = query_frame(
        cache_dir,
        """
        SELECT
            count(*) AS total_records,
            count(*) FILTER (WHERE timestamp_invalid) AS invalid_timestamps,
            count(*) FILTER (WHERE negative_interval) AS negative_intervals,
            count(*) FILTER (WHERE reported_duration_seconds IS NULL) AS invalid_reported_duration,
            count(*) FILTER (WHERE duration_mismatch) AS duration_mismatches,
            count(*) FILTER (WHERE elapsed_seconds > 86400) AS long_intervals_over_24h,
            count(*) FILTER (WHERE NOT start_coordinate_valid) AS invalid_start_coordinates,
            count(*) FILTER (WHERE NOT end_coordinate_valid) AS invalid_end_coordinates,
            count(*) FILTER (WHERE start_coordinate_valid AND NOT start_in_algeria_envelope)
                AS regional_start_outliers,
            count(*) FILTER (WHERE end_coordinate_valid AND NOT end_in_algeria_envelope)
                AS regional_end_outliers,
            count(*) FILTER (WHERE gps_review) AS gps_review_events
        FROM read_parquet(?, hive_partitioning=true)
        """,
    )
    return {key: int(value or 0) for key, value in result.iloc[0].items()}


def get_daily_activity(
    cache_dir: Path, start_date: str, end_date: str
) -> pd.DataFrame:
    return query_frame(
        cache_dir,
        """
        WITH active AS (
            SELECT start_ts, end_ts, elapsed_seconds
            FROM read_parquet(?, hive_partitioning=true)
            WHERE start_ts >= CAST(? AS DATE)
              AND start_ts < CAST(? AS DATE) + INTERVAL 1 DAY
        ),
        event_counts AS (
            SELECT CAST(start_ts AS DATE) AS activity_date, count(*) AS event_count
            FROM active
            GROUP BY 1
        ),
        daily_duration AS (
            SELECT activity_date, sum(outage_seconds) AS outage_seconds
            FROM (
                SELECT CAST(start_ts AS DATE) AS activity_date,
                    elapsed_seconds AS outage_seconds
                FROM active
                WHERE end_ts >= start_ts
                  AND CAST(start_ts AS DATE) = CAST(end_ts AS DATE)
                UNION ALL
                SELECT CAST(day AS DATE) AS activity_date,
                sum(greatest(0, date_diff(
                    'microsecond',
                    greatest(start_ts, CAST(day AS TIMESTAMP)),
                    least(end_ts, CAST(day AS TIMESTAMP) + INTERVAL 1 DAY)
                ) / 1000000.0)) AS outage_seconds
                FROM active
                CROSS JOIN LATERAL UNNEST(generate_series(
                    CAST(start_ts AS DATE), CAST(end_ts AS DATE), INTERVAL 1 DAY
                )) AS days(day)
                WHERE end_ts >= start_ts
                  AND CAST(end_ts AS DATE) > CAST(start_ts AS DATE)
                GROUP BY 1
            ) AS duration_parts
            GROUP BY 1
        )
        SELECT CAST(calendar.activity_date AS DATE) AS activity_date,
            coalesce(event_counts.event_count, 0) AS event_count,
            coalesce(daily_duration.outage_seconds, 0) AS outage_seconds
        FROM (
            SELECT CAST(day AS DATE) AS activity_date
            FROM UNNEST(generate_series(
                CAST(? AS DATE), CAST(? AS DATE), INTERVAL 1 DAY
            )) AS dates(day)
        ) AS calendar
        LEFT JOIN event_counts USING (activity_date)
        LEFT JOIN daily_duration USING (activity_date)
        ORDER BY activity_date
        """,
        [start_date, end_date, start_date, end_date],
    )


def get_hourly_activity(
    cache_dir: Path, start_date: str, end_date: str
) -> pd.DataFrame:
    return query_frame(
        cache_dir,
        """
        WITH source AS (
            SELECT * FROM read_parquet(?, hive_partitioning=true)
        ),
        active AS (
            SELECT start_ts, end_ts, elapsed_seconds,
                date_trunc('hour', start_ts) AS start_hour,
                date_trunc('hour', end_ts) AS end_hour
            FROM source
            WHERE start_ts >= CAST(? AS DATE)
              AND start_ts < CAST(? AS DATE) + INTERVAL 1 DAY
              AND elapsed_seconds >= 0
        ),
        started AS (
            SELECT start_ts
            FROM source
            WHERE start_ts >= CAST(? AS DATE)
              AND start_ts < CAST(? AS DATE) + INTERVAL 1 DAY
        ),
        start_bins AS (
            SELECT CAST(strftime(start_hour, '%H') AS INTEGER) AS hour,
                0 AS events_started,
                sum(CASE WHEN end_ts < start_hour + INTERVAL 1 HOUR
                    THEN elapsed_seconds
                    ELSE date_diff('microsecond', start_ts,
                        start_hour + INTERVAL 1 HOUR) / 1000000.0
                END) AS outage_seconds
            FROM active
            GROUP BY 1
        ),
        start_counts AS (
            SELECT CAST(strftime(date_trunc('hour', start_ts), '%H') AS INTEGER) AS hour,
                count(*) AS events_started,
                0.0 AS outage_seconds
            FROM started
            GROUP BY 1
        ),
        end_bins AS (
            SELECT CAST(strftime(end_hour, '%H') AS INTEGER) AS hour,
                0 AS events_started,
                sum(date_diff('microsecond', end_hour, end_ts) / 1000000.0)
                    AS outage_seconds
            FROM active
            WHERE end_hour > start_hour
            GROUP BY 1
        ),
        interior_bins AS (
            SELECT CAST(strftime(hours.hour, '%H') AS INTEGER) AS hour,
                0 AS events_started,
                count(*) * 3600.0 AS outage_seconds
            FROM (
                SELECT start_hour, end_hour
                FROM active
                WHERE end_hour > start_hour + INTERVAL 1 HOUR
            ) AS long_events
            CROSS JOIN UNNEST(generate_series(
                long_events.start_hour + INTERVAL 1 HOUR,
                long_events.end_hour - INTERVAL 1 HOUR,
                INTERVAL 1 HOUR
            )) AS hours(hour)
            GROUP BY 1
        ),
        combined AS (
            SELECT * FROM start_bins
            UNION ALL SELECT * FROM start_counts
            UNION ALL SELECT * FROM end_bins
            UNION ALL SELECT * FROM interior_bins
        )
        SELECT hour, sum(events_started) AS events_started,
            sum(outage_seconds) AS outage_seconds
        FROM combined
        GROUP BY hour
        ORDER BY hour
        """,
        [start_date, end_date, start_date, end_date],
    )


def get_spatial_activity(
    cache_dir: Path,
    start_date: str,
    end_date: str,
    cell_degrees: float,
    include_regional_outliers: bool = False,
) -> pd.DataFrame:
    region_filter = "" if include_regional_outliers else "AND start_in_algeria_envelope"
    return query_frame(
        cache_dir,
        f"""
        WITH source AS (
            SELECT * FROM read_parquet(?, hive_partitioning=true)
        )
        SELECT
            floor(start_lon / ?) * ? + ? / 2 AS longitude,
            floor(start_lat / ?) * ? + ? / 2 AS latitude,
            count(*) AS event_count,
            sum(CASE WHEN elapsed_seconds >= 0 THEN elapsed_seconds ELSE 0 END)
                AS outage_seconds
        FROM source
        WHERE start_ts >= CAST(? AS DATE)
          AND start_ts < CAST(? AS DATE) + INTERVAL 1 DAY
          AND start_coordinate_valid
          {region_filter}
        GROUP BY 1, 2
        """,
        [
            cell_degrees,
            cell_degrees,
            cell_degrees,
            cell_degrees,
            cell_degrees,
            cell_degrees,
            start_date,
            end_date,
        ],
    )


def get_recent_events(
    cache_dir: Path, start_date: str, end_date: str, limit: int
) -> pd.DataFrame:
    return query_frame(
        cache_dir,
        """
        SELECT * FROM read_parquet(?, hive_partitioning=true)
        WHERE start_ts >= CAST(? AS DATE)
          AND start_ts < CAST(? AS DATE) + INTERVAL 1 DAY
        ORDER BY start_ts DESC
        LIMIT ?
        """,
        [start_date, end_date, limit],
    )
