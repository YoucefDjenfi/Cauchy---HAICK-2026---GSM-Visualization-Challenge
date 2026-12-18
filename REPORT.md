# ATS Network Intelligence — Exploration & Methodology

## Executive summary

The supplied corpus contains **16,113,835 records in 334 daily CSV reports**, totaling
**1,749,517,113 bytes**. Reports span **1 March 2023–30 March 2024**, but the series is
not continuous: no reports were supplied for **1 October–30 November 2023** or
**15 December 2023** (62 missing report days in the observed date range).

Every event description is `Signal GSM < 30%`. These are threshold-triggered observations,
not continuous coverage measurements. A location with no event is unobserved/unknown, not
evidence of healthy service. There are no vehicle-traffic or observation-time denominators.

The main observed spatial concentration is around **Algiers**. At a 0.1-degree grid,
the leading cell is centred at approximately **3.05° E, 36.75° N**, with **817,738 recorded
events** and **127,491,351 seconds** of summed event intervals. This describes the supplied
fleet observations only and is not normalized by exposure.

## 1. Source data

### 1.1 Inventory and schema

The original CSV files were read in place and never modified. The data is split between
comma- and semicolon-delimited files; the application detects the delimiter from each
header. Representative files contain these nine fields:

| Field | Observed format / meaning |
|---|---|
| `EventDescription` | Text; one observed value: `Signal GSM < 30%` |
| `EventStartDate`, `EventEndDate` | `DD/MM/YYYY` |
| `EventStartTime`, `EventEndTime` | `HH:MM:SS` |
| `EventValue` | Numeric-looking signal value |
| `TotalDuration` | `HH:MM:SS` text |
| `StartLongLat`, `EndLongLat` | `"longitude, latitude"` text |

Coordinate strings contain whitespace around the comma in some records. Parsing preserves
the published longitude-then-latitude order and validates WGS-84 ranges.

### 1.2 Reporting coverage

The corpus includes March–September 2023 and December 2023–March 2024. The missing dates
are the complete October and November 2023 reports plus 15 December 2023. There are 334
distinct dated reports; the final report is dated 30 March 2024. The daily timeline marks
missing report dates as gaps rather than zero-event days.

| Month | Records |
|---|---:|
| 2023-03 | 1,656,201 |
| 2023-04 | 1,376,060 |
| 2023-05 | 1,624,369 |
| 2023-06 | 1,390,734 |
| 2023-07 | 1,389,015 |
| 2023-08 | 1,417,952 |
| 2023-09 | 1,371,398 |
| 2023-12 | 1,165,589 |
| 2024-01 | 1,640,784 |
| 2024-02 | 1,634,159 |
| 2024-03 | 1,447,574 |

## 2. Data quality findings

Counts below are from a full-corpus scan. “Invalid coordinate” includes both missing and
non-parseable coordinate strings; missing and parse failures are also listed separately.

| Field / check | Finding |
|---|---:|
| Missing `EventEndDate` and `EventEndTime` | 106 each |
| Missing `EventValue` | 107 |
| Missing `TotalDuration` | 107 |
| Missing `StartLongLat` | 3,403,186 (21.1197%) |
| Non-empty but unparseable start coordinate | 102 |
| Missing `EndLongLat` | 16,862 (0.1046%) |
| Non-empty but unparseable end coordinate | 111 |
| Invalid/missing start coordinates in total | 3,403,288 |
| Invalid/missing end coordinates in total | 16,973 |
| Invalid start timestamps | 0 |
| Invalid end timestamps | 106 |
| Negative elapsed intervals | 3 |
| Reported/calculated duration differences over 60 seconds | 2 |
| Elapsed intervals over 24 hours | 51 |

The 51 intervals exceeding 24 hours include extreme values; the maximum calculated elapsed
interval is **2,757,028 seconds (31 days, 21 hours, 50 minutes, 28 seconds)**. These are
retained for investigation but should not be read as typical degradation events. A sampled
98,765-row duplicate check found no exact duplicates; a full-corpus duplicate comparison
was not performed.

### 2.1 Coordinate quality and mobility

Of the records, **12,710,154** have both start and end coordinates that parse and fall
within WGS-84 numeric ranges. Across valid endpoints the observed bounding box is
**longitude −32.31092° to 143.01680°, latitude −26.31° to 44.83322°**. Numeric range
validity alone is not geographic plausibility: **7 valid start coordinates and 7 valid end
coordinates** fall outside the broad Algeria review envelope used by the dashboard
(−9° to 12° E, 18° to 38° N). Those starts are excluded from the default Algeria-focused
map but remain available through the outlier toggle and event inspector.

For records with two valid endpoints, **323,597** have displacement above 10 km,
**33,130** exceed 100 km, and **40,795** imply a speed above 160 km/h when displacement is
divided by elapsed time. The maximum endpoint displacement is **16,413.8 km** and the
maximum implied speed is **1,944,304.7 km/h**. These extreme telemetry-derived values
strongly warrant review; the thresholds are flags, not proof of GPS failure. Different
endpoints do not establish a continuous vehicle trajectory.

The dashboard derives great-circle distance with the Haversine formula. Mobility is
labelled as near-stationary (≤0.1 km), limited displacement (0.1–1 km), inferred movement
(>1 km), or uncertain when endpoints are unusable. Location alone does not establish
whether the reporting asset was moving.

## 3. Temporal findings

Timestamps are formed from the actual date and time columns using day/month/year parsing.
The source provides no timezone, so timestamps are kept as naive local times; no timezone
conversion is claimed.

For intervals with valid, non-negative calculated durations:

- Mean: **211.81 seconds** (about 3 minutes 32 seconds).
- Median: **110 seconds**.
- 75th percentile: **254 seconds**.
- 95th percentile: **727 seconds**.
- Maximum: **2,757,028 seconds**.
- Cumulative elapsed interval time: **3,413,096,523 seconds** (about **948,082.4 hours**).

There are **2,500** records whose start and end dates differ. The complete timestamps yield
three genuinely negative intervals; they are flagged, not silently reinterpreted as
midnight crossings. Calculated duration is preferred over `TotalDuration` where timestamps
are valid. Only two records differ from the reported value by more than 60 seconds.

Event starts peak at **11:00 (1,829,450)**, followed by **10:00 (1,819,797)**. Tuesday has
the highest weekday count (**2,996,048**), while Friday has **390,942**. These are observed
event-start counts and could reflect fleet operation or report coverage patterns; they do
not establish a change in network quality. The October–November reporting gap is visible
as missing data, not a low-activity period.

## 4. Implemented analytical methodology

### 4.1 Loading and reproducibility

DuckDB reads every source CSV using its detected delimiter, normalizes timestamps,
durations, and coordinates, then writes a local month-partitioned Parquet cache under
`data/.cache/`. The cache fingerprint includes source paths, sizes, and modification times.
The original CSVs remain untouched; the raw data and cache are ignored by Git.

Pandas/NumPy preprocessing functions are also provided for event-level inspection and
focused testing. Invalid and suspicious records are preserved with explicit flags rather
than discarded.

### 4.2 Time aggregation

Dashboard date filters select records by **event start date**. Event counts are grouped by
start date/hour/weekday. For duration, the actual non-negative interval is split across
each hour and calendar day it overlaps; it is not assigned wholesale to its start hour.
The hourly and daily duration totals reconcile over the full history at **3,413,096,523
seconds**. Missing source-report dates are left blank in daily charts.

### 4.3 Spatial aggregation and map

The overview map groups valid reported **start** coordinates into configurable rectangular
longitude/latitude grid cells at 0.1°, 0.25°, or 0.5°. At Algeria’s latitudes, the fine
0.1° grid is roughly 11 km north–south and about 8–11 km east–west. This transparent
degree-grid was selected instead of adding an H3 dependency; cells are approximate and not
equal-area.

Bubble size encodes recorded event count; colour encodes cumulative calculated interval
duration. Duration is assigned to the reported start cell because the records do not supply
a continuous path. The default map applies the broad Algeria review envelope; the user can
include outlier start coordinates. The leading 0.1° cell is near Algiers at 3.05° E,
36.75° N; the next high-activity cells remain in the Algiers area, with another notable
cell near 6.65° E, 36.35° N. Counts and durations are shown separately and are not divided
by fleet exposure.

### 4.4 Anomaly rules

- Invalid/missing timestamps and negative intervals remain visible in quality totals.
- Calculated versus reported duration differences above 60 seconds are flagged.
- Intervals above 24 hours are highlighted for review.
- Coordinates outside WGS-84 numeric ranges are invalid.
- Coordinates outside the broad Algeria envelope are region-review outliers, not
  automatically invalid.
- Endpoint displacement above 500 km or implied speed above 160 km/h triggers a GPS review
  flag. The user can inspect flagged events; none are silently removed.

These are operational review rules, not ground-truth labels.

## 5. Interpretation limits

1. Records exist only when reported GSM signal is below 30%; zero events do not prove good
   coverage.
2. No fleet exposure denominator, vehicle identity, continuous trajectory, or independent
   observation-density layer is supplied.
3. Missing daily reports and missing coordinates further limit spatial/temporal
   representativeness.
4. Summed event durations can overlap in time and are not equivalent to unique network
   downtime.
5. The map summarizes start-cell observations. It is not a coverage map, route map, or
   normalized network-quality surface.
6. Source timestamps have no documented timezone.

## 6. Dashboard and forecasting boundary

The Streamlit application provides an executive overview, coordinated temporal analysis,
event-level inspection, and a dedicated **Predictive Intelligence** section. The reserved
section displays: **“Forecasting integration upcoming — independently developed team
model.”** No competing model, predictions, or uncertainty intervals are fabricated.

The future integration should accept an agreed historical input table and return timestamp,
target metric, forecast, lower/upper uncertainty bounds, model/version identifier, and
training cutoff. The team must provide the model contract and evaluation semantics before
outputs are presented.
