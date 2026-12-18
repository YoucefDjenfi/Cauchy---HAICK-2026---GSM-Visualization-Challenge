# ATS Network Intelligence

**A geospatial and temporal intelligence dashboard for observed GSM degradation events.**

Built for the HAICK 2026 Spatio-Temporal GSM Data Visualization Challenge and the
Algeria Telecom Satellite (ATS) presentation.

## What it shows

The supplied records are generated only when GSM signal falls below **30%**. The dashboard
helps operators explore where those events were recorded, how event frequency differs from
summed interval duration, when events started, and which records need data-quality review.

It is **not** a GSM coverage map. Empty locations are unknown: they may have no fleet
observation, missing telemetry, or no threshold-triggered event. No fleet exposure or
vehicle-traffic denominator is available.

### Dashboard sections

- **Executive overview:** observed-degradation map, event and duration KPIs, hotspots, and
  missing-report warnings.
- **Temporal intelligence:** daily activity, hourly starts and interval overlap, weekday
  patterns, and equal-length period comparisons.
- **Event investigation:** timestamps, calculated/reported duration, start/end coordinates,
  inferred displacement, and anomaly flags.
- **Predictive Intelligence:** “Forecasting integration upcoming — independently developed
  team model.” No predictions are displayed before the separate model is integrated.

The overview map aggregates reported start locations into configurable 0.1°, 0.25°, or
0.5° cells. Bubble size shows event frequency; colour shows cumulative elapsed interval
duration. Default map bounds focus on Algeria and provide an explicit option to include
suspected regional outliers. The temporal duration charts split intervals across the hours
and calendar days they overlap.

## Verified dataset profile

The local source corpus contains **334 CSV reports and 16,113,835 records** (about 1.75 GB).
Event starts span **1 March 2023 to 30 March 2024**. Reports are absent for **October and
November 2023** and **15 December 2023**. The application preserves these 62 report gaps as
unknown in daily charts.

Other material findings:

- 21.12% of `StartLongLat` values are missing; another 102 non-empty values fail parsing.
- 106 event end timestamps are missing/invalid; three intervals have negative elapsed time.
- 2,500 records cross calendar dates; 51 intervals exceed 24 hours.
- Seven start and seven end coordinates fall outside a broad Algeria review envelope.
- The leading 0.1° cell is near Algiers, with 817,738 recorded events.

See [REPORT.md](REPORT.md) for full verified counts, temporal/spatial findings, anomaly
rules, and interpretation limits.

## Project layout

```text
app.py                  Streamlit interface and coordinated filters
config.py               Paths, design tokens, map scales, and region bounds
src/data_loader.py      Dialect-aware DuckDB ingestion and local Parquet cache
src/preprocessing.py    Timestamp, duration, coordinate, and mobility validation
src/analytics.py        Weekday, comparison, and duration helpers
src/visualizations.py   Plotly map and temporal/event charts
tests/                  Focused parsing, caching, and interval-splitting tests
data/                   Local challenge CSV files; intentionally ignored by Git
```

## Setup on Windows with Git Bash

Use Python **3.10 or newer**. Place the challenge-provided CSV files under `data/`, keeping
their report subfolders and original files unchanged. The dataset is intentionally not
included in Git.

```bash
python -m venv .venv
source .venv/Scripts/activate
python -m pip install -r requirements.txt
```

Launch the dashboard from the repository root:

```bash
streamlit run app.py
```

The first launch scans the original CSVs and creates a month-partitioned DuckDB/Parquet
cache in `data/.cache/` (ignored by Git). Later launches reuse that cache unless source
files change. No raw CSV is overwritten. Streamlit prints the local URL, normally
`http://localhost:8501`.

## Tests

```bash
python -m pytest -q
```

Tests cover coordinate and duration parsing, invalid timestamps/coordinates, comma and
semicolon CSVs, empty filters, and duration allocation across hour/day boundaries,
including multi-day intervals.

## Five-minute demo flow

1. Start with the overview and explain that each record is triggered below the 30% GSM
   threshold; the map describes recorded events, not coverage.
2. Point out the Algiers hotspot and compare bubble size (event count) with colour
   (cumulative duration); change the map aggregation to show scale sensitivity.
3. Open **Temporal** to contrast event starts with duration split across overlapping hours
   and days, then show weekday patterns and the equal-length prior-period comparison.
4. Open **Investigate** to inspect an event's endpoints, displacement, duration, and review
   flags; call out that endpoint displacement is not a reconstructed route.
5. Finish at **Predictive Intelligence** to show the reserved team-model integration
   boundary without presenting fabricated forecasts.

## Methodology and limits

- Dates/times are parsed from their explicit day/month/year and time fields. No timezone is
  supplied, so timestamps remain naive local times.
- Calculated elapsed seconds are preferred over `TotalDuration`; mismatches over 60 seconds,
  negative intervals, and intervals over 24 hours are flagged.
- Haversine distance is an endpoint displacement, not a reconstructed route.
- Speed above 160 km/h or endpoint displacement above 500 km is a review heuristic, not
  proof of GPS failure.
- Map duration is attributed to the reported start cell. Aggregated durations may overlap
  and do not represent unique network downtime.
- Event counts and duration totals are observations, not exposure-normalized measurements
  of network quality.

## Forecasting integration

The future integration boundary expects a documented historical input table and an output
contract containing forecast timestamp, target metric, estimate, uncertainty bounds,
model/version identifier, and training cutoff. The separate team model must be validated
before its outputs are shown.
