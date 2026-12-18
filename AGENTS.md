# AGENTS.md — ATS Network Intelligence

## 1. Project Objective

Build a polished, interactive Streamlit dashboard for the HAICK 2026 Spatio-Temporal GSM Data Visualization Challenge.

The application analyzes fleet telemetry records generated exclusively when GSM signal drops below 30%.

The primary objective is to deliver an impressive, reliable, operator-oriented visualization experience suitable for a five-minute presentation to Algeria Telecom Satellite (ATS).

Prioritize:

1. Visual quality.
2. Analytical correctness.
3. Interactive exploration.
4. Performance.
5. Reproducibility.

Do not sacrifice data integrity for visual effects.

## 2. Autonomous Development Policy

You are expected to operate autonomously.

- Inspect the entire existing repository before changing files.
- Locate and inspect the actual CSV dataset.
- Determine its schema, size, date range, coordinate format, missing values, and data quality.
- Never assume filenames, column names, coordinate ordering, or timestamp formats.
- Make reasonable engineering decisions without repeatedly asking the user.
- Preserve existing useful work.
- Avoid unnecessary dependencies.
- Run the application and test it after implementation.
- Fix errors rather than merely reporting them.
- Do not fabricate analytical findings or dataset statistics.
- Never overwrite the original raw dataset.

If something is uncertain, investigate it before implementing assumptions.

## 3. Visual Design System

The application must look like a premium enterprise telecom intelligence platform.

### Design direction

- Dark operational interface.
- Deep navy / charcoal backgrounds.
- High-contrast typography.
- Restrained cyan and electric-blue accents.
- Amber for warnings.
- Red for critical degradation.
- Muted grey for secondary information.
- Consistent spacing and alignment.
- Clean cards and carefully controlled visual density.

Avoid:
- Default-looking Streamlit interfaces.
- Excessive gradients.
- Unnecessary decorative charts.
- Rainbow heatmaps.
- Oversized titles.
- Cluttered navigation.
- Excessive emojis.
- Arbitrary KPI values.

Use a coherent colorblind-conscious palette. Red/green should never be the only means of distinguishing two states.

### Interface expectations

Build a polished application shell with:

- Clear platform identity and branding.
- A concise analytical subtitle.
- A well-organized sidebar.
- Global date filters.
- Geographic filters where useful.
- KPI summary cards.
- Coordinated charts.
- Detailed tooltips.
- Responsive layout.

The map should be the visual centerpiece.

## 4. Analytical Rules

### Event-triggered observation bias

This is the most important methodological constraint.

The dataset only records events when GSM signal is below 30%.

NEVER:
- Interpret zero recorded events as proof of good coverage.
- Label unobserved geographical regions as healthy.
- Produce a complete coverage map from event-only data.
- Present fleet event density as a direct measurement of network quality.
- Invent exposure or vehicle-traffic denominators.

Always distinguish:

1. Observed degradation activity.
2. Regions with limited observations.
3. Regions with no recorded events and unknown coverage status.
4. Areas containing suspicious or invalid telemetry.

Where fleet observation density is unavailable, explicitly communicate that uncertainty.

### Temporal correctness

Construct timestamps using the actual date and time columns.

Handle:
- Midnight boundaries.
- Events spanning different days.
- Multi-day intervals.
- Missing timestamps.
- Invalid dates.
- Invalid or negative durations.

Calculate elapsed time from timestamps when possible.

Compare calculated duration with TotalDuration and flag meaningful discrepancies.

Never aggregate event duration by simply assigning the entire duration to its start hour. For hourly analysis, split intervals across the actual hours they overlap, or explicitly identify a simpler start-time-based metric.

Use consistent timezone assumptions and document them.

### Geospatial correctness

Parse longitude and latitude carefully.

Validate:
- Longitude range: -180 to 180.
- Latitude range: -90 to 90.
- Missing coordinates.
- Identical start/end coordinates.
- Implausible distances.
- Suspicious implied movement speeds.

Calculate displacement using a geographically appropriate distance calculation such as the Haversine formula.

Do not assume a moving vehicle from two different coordinates alone. Label the result as an inferred mobility pattern.

Distinguish:
- Stationary or near-stationary events.
- Moving degradation events.
- Uncertain coordinate records.
- Potential GPS anomalies.

### Spatial aggregation

Evaluate H3 or an alternative spatial aggregation strategy based on the dataset's actual geographical distribution.

Support multiple useful scales if practical.

The map must avoid overplotting.

Communicate both:
- Event frequency.
- Cumulative outage duration.

Do not confuse event frequency with duration severity.

A bivariate encoding is encouraged, provided the legend is clear and understandable.

Use appropriate aggregation and disclose the spatial resolution.

## 5. Historical Analytics

Provide coordinated temporal exploration.

Required:
- Full-history date range.
- Interactive date filtering.
- Daily event frequency.
- Hourly distribution.
- Day-of-week patterns.
- Cumulative outage duration.
- Period comparisons.
- Event-level inspection.

Where useful, implement calendar heatmaps or seasonality views.

Every chart must use the same active filter context.

Ensure intervals spanning midnight or multiple days are handled consistently.

## 6. Dashboard Architecture

Prefer modular, maintainable code.

Suggested responsibilities:

- app.py: Application entry point and dashboard layout.
- config.py: Configuration and design constants.
- src/data_loader.py: Dataset discovery and loading.
- src/preprocessing.py: Cleaning and normalization.
- src/analytics.py: Metrics, aggregations, and anomaly detection.
- src/visualizations.py: Maps and charts.

Add modules when they provide clear value.

Use Streamlit caching appropriately:
- Cache expensive dataset loading.
- Cache deterministic preprocessing.
- Cache expensive aggregations when their inputs are unchanged.

Avoid unnecessary recomputation during interaction.

Use stable function interfaces and readable code.

## 7. Interaction Requirements

Users should be able to:

- Select a historical period.
- Explore the map at different geographical scales.
- Inspect hotspots.
- Filter and investigate events.
- Compare frequency and duration.
- Examine individual start/end coordinates.
- Inspect suspicious events.
- Understand the limitations of the underlying data.

Use synchronized filtering across visualizations wherever practical.

Tooltips should communicate useful metrics, not just raw coordinates.

## 8. Predictive Analytics — Reserved for Later Integration

A teammate has independently completed the forecasting component.

Do not invent or independently implement a competing forecasting model.

Instead:
- Prepare a clean integration boundary.
- Reserve a dashboard section for future forecasts.
- Document expected input/output contracts when they become available.
- Clearly label the section as upcoming.
- Never display fabricated predictions or confidence intervals.

## 9. Performance

The application must remain responsive during a five-minute live demonstration.

- Avoid rendering every raw event simultaneously.
- Use spatial aggregation for overview maps.
- Use filtered subsets for event-level exploration.
- Cache preprocessing and analytical results.
- Avoid unnecessary chart complexity.
- Avoid expensive loops over individual rows when vectorization is possible.
- Check memory usage.
- Keep initial startup time reasonable.

## 10. Testing and Validation

Before considering the application complete:

- Verify dataset loading.
- Verify timestamp parsing.
- Verify duration calculations.
- Verify coordinate parsing.
- Verify geographic validation.
- Verify temporal aggregations.
- Verify spatial aggregations.
- Verify filtering consistency.
- Run the application.
- Check for import errors.
- Check for runtime exceptions.
- Test empty-filter scenarios.
- Test invalid-data scenarios.

Add automated tests for critical preprocessing and analytical functions where practical.

Do not claim something has been tested unless it actually has been executed.

## 11. Repository Hygiene

- Never commit the original dataset unless explicitly instructed.
- Never expose private data or credentials.
- Include an appropriate .gitignore.
- Pin or constrain dependencies in requirements.txt.
- Keep generated caches and temporary files out of Git.
- Document setup and execution.
- Maintain README.md.
- Maintain REPORT.md.
- Keep PROMPTS.md as the development task record.

## 12. Completion Criteria

The project is complete when:

1. The dashboard runs locally.
2. The visual interface is presentation-ready.
3. The central map is interactive and legible.
4. Historical exploration works.
5. Event-level investigation works.
6. Event-triggered observation bias is explicitly communicated.
7. Timestamp and coordinate processing is validated.
8. Analytical metrics are internally consistent.
9. Predictive analytics are documented as upcoming.
10. README.md and REPORT.md are complete.
11. The repository is clean and ready for a public GitHub submission.

## 13. Development Philosophy

Build an analytical product, not a collection of unrelated charts.

Every visual element must answer an operational question.

Prefer fewer excellent visualizations over many mediocre ones.

The final experience should communicate the value of fleet telemetry to a telecom network operator within minutes.