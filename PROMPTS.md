# PROMPTS.md — Development Playbook

## Prompt 0 — Repository and Dataset Reconnaissance

Before implementing anything, read AGENTS.md.

Inspect the entire repository and identify:
- The supplied CSV file.
- Existing source files.
- Existing notebooks or preprocessing scripts.
- Existing project configuration.
- Current Python environment and dependencies.

Explore the CSV programmatically.

Produce a concise dataset profile containing:

1. Number of rows and columns.
2. Column names and inferred data types.
3. Missing-value percentages.
4. Duplicate records.
5. Distinct event descriptions.
6. Earliest and latest event timestamps.
7. Duration distribution.
8. Coordinate validity statistics.
9. Geographical bounding box.
10. Distinct start/end coordinate characteristics.
11. Temporal distributions.
12. Potential data quality issues.

Investigate the actual dataset rather than relying on the challenge description.

Specifically examine:
- Whether date formats are ambiguous.
- Whether timestamps cross midnight.
- Whether event intervals span multiple days.
- Whether TotalDuration agrees with calculated duration.
- Whether coordinate strings are consistently formatted.
- Whether there are suspicious GPS jumps.
- Whether coordinates cluster in identifiable geographical regions.

Do not modify the original CSV.

Save the exploration findings in REPORT.md under an initial data exploration section.

Recommend the most appropriate visualizations based on actual dataset characteristics.

Do not implement the dashboard yet.

At the end, provide a concise technical summary and proposed implementation plan.

---

## Prompt 1 — Analytical Foundation

Based on the exploration results, implement the preprocessing and analytics pipeline.

Create modular functions for:

- Dataset loading.
- Timestamp construction.
- Duration normalization.
- Coordinate parsing.
- Geographic validation.
- Event displacement.
- Haversine distance.
- Implied movement speed.
- Stationary/moving classification.
- GPS anomaly scoring.
- Temporal aggregation.
- Spatial aggregation.
- Summary KPI calculations.

Important requirements:

1. Preserve original records and source columns.
2. Do not silently discard invalid records.
3. Keep an explicit data-quality status for excluded or suspicious records.
4. Correctly handle midnight and multi-day intervals.
5. Validate calculated durations against TotalDuration.
6. Ensure hourly aggregation accounts for intervals overlapping multiple hours.
7. Avoid assigning healthy coverage labels to areas without recorded events.
8. Use a defensible spatial aggregation resolution.
9. Avoid misleading comparisons between regions with different observation densities.

Use vectorized Pandas/NumPy operations where practical.

Add tests for important edge cases.

Update REPORT.md with the actual implemented methodology.

Do not start building the full interface until the analytical foundation works.

---

## Prompt 2 — Visual Dashboard Implementation

Implement the complete Streamlit dashboard using the actual processed dataset.

The visual experience is the priority.

Design a polished dark enterprise telecom intelligence interface suitable for presentation to Algeria Telecom Satellite.

The dashboard should include:

### A. Executive Overview

- Platform branding.
- Concise description of the GSM degradation monitoring context.
- KPI cards.
- Total recorded events.
- Total cumulative degradation duration.
- Average event duration.
- Geographical hotspot summary.
- Data-quality and observation-bias indicators.

All values must come from the real dataset and respect active filters.

### B. Geospatial Intelligence

This is the most important visual component.

Build an interactive map with:

- Spatially aggregated incident frequency.
- Duration-weighted hotspots.
- Zoom-dependent aggregation where practical.
- Start/end event trajectories.
- Event selection and inspection.
- Clear legends.
- Geographic filtering.

Make frequency and duration distinguishable.

If a bivariate visualization is used, ensure its legend is immediately understandable.

Do not imply that empty regions have healthy coverage.

Add a visible map annotation explaining event-triggered sampling.

### C. Temporal Intelligence

Build coordinated interactive charts:

- Historical daily activity.
- Event frequency over time.
- Cumulative outage duration.
- Hourly activity distribution.
- Day-of-week patterns.
- Calendar heatmap if useful.
- Period comparison.

Ensure all charts respond consistently to the global date filter.

### D. Event Investigation

Create an event-level investigation interface.

Allow the user to:
- Browse filtered events.
- Select an event.
- Inspect its start/end timestamps.
- Inspect its duration.
- View its start/end coordinates.
- View its geographical displacement.
- Examine inferred mobility.
- Identify suspicious GPS or timestamp records.

Use useful details-on-demand rather than displaying huge tables by default.

### E. Observation Bias and Data Quality

Make the sampling limitation visible.

Show:
- Recorded incident activity.
- Areas with limited observed events.
- Areas without recorded events, explicitly labelled as unknown.
- Coordinate anomalies.
- Data-quality warnings.

Avoid suggesting that the dataset provides fleet exposure or complete network coverage.

### F. Predictive Analytics

Reserve a polished section for the teammate's future forecasting integration.

Label it clearly as:

"Predictive Intelligence — Integration Upcoming"

Do not fabricate predictions.

### Design Requirements

Use:
- Dark navy background.
- Restrained cyan and blue accents.
- Red for critical degradation.
- Amber for uncertainty and warnings.
- Clear typography.
- Consistent cards.
- Carefully aligned spacing.
- Interactive tooltips.
- Professional chart layouts.

The interface should feel like a real telecom network operations intelligence product, not a generic Streamlit tutorial.

Keep the interface responsive and performant.

---

## Prompt 3 — Visual Polish and Presentation Optimization

Perform a dedicated UI/UX refinement pass.

Do not introduce new analytical features unless necessary.

Inspect the running dashboard and improve:

- Visual hierarchy.
- Typography.
- Spacing.
- Map size and readability.
- Chart composition.
- KPI presentation.
- Sidebar organization.
- Tooltips.
- Legends.
- Filter placement.
- Empty states.
- Loading states.
- Responsive behavior.

Remove redundant charts and unnecessary components.

Make the main dashboard understandable within 30 seconds.

Ensure that the map and temporal overview communicate the most important findings immediately.

Optimize the first screen for a five-minute live demonstration.

---

## Prompt 4 — Validation and Debugging

Run the application locally.

Execute all relevant tests.

Verify:

- CSV loading.
- Timestamp parsing.
- Midnight and multi-day intervals.
- Duration calculations.
- Coordinate parsing.
- Distance calculations.
- GPS anomaly detection.
- Hourly interval splitting.
- Spatial aggregation.
- Filtering behavior.
- Empty states.
- Chart rendering.
- Map rendering.
- Streamlit startup.

Fix every reproducible error.

Check for misleading labels or metrics.

Confirm that no visualization implies complete network coverage.

Do not simply inspect the code and declare success. Execute the application and test its behavior.

---

## Prompt 5 — Final Repository Preparation

Prepare the project for public GitHub submission.

Verify:
- README.md.
- AGENTS.md.
- REPORT.md.
- PROMPTS.md.
- requirements.txt.
- .gitignore.
- Source code organization.
- Reproducible installation instructions.

Ensure the original dataset, virtual environment, secrets, caches, and unnecessary generated files are not committed.

Update REPORT.md with:
- Exploration findings.
- Data-processing methodology.
- Spatial aggregation choices.
- Temporal analysis methodology.
- GPS anomaly rules.
- Visualization design rationale.
- Event-triggered sampling limitations.
- Current project limitations.
- Forecasting integration roadmap.

Provide a final status report containing:
1. Implemented features.
2. Files created or modified.
3. Tests executed and results.
4. How to launch the application.
5. Remaining limitations.
6. Recommended five-minute demonstration sequence.

Do not push commits or publish anything without explicit authorization.

---

## Completion record

- Implemented the modular Streamlit dashboard, DuckDB/Parquet local cache, interval-aware
  temporal aggregations, spatial overview, event investigation, and forecasting placeholder.
- Profiled the supplied corpus: 334 CSV reports and 16,113,835 records; the verified data
  quality, temporal, spatial, and interpretation findings are documented in REPORT.md.
- Verified with `python -m pytest -q` (4 passed), `python -m compileall -q app.py config.py
  src tests`, and Streamlit AppTest across all four sections, including the October–November
  no-report window and its explicit unknown-coverage empty state.
- Launched Streamlit locally and inspected the rendered dark overview and interactive map.
- Added README setup, methodology, limitations, and a five-minute presentation sequence.
- Kept raw challenge data and generated cache/virtual-environment files outside Git; no
  commits or publication were made.