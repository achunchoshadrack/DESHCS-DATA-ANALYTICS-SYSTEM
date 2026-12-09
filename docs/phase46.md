# Phase 46 — Enterprise Data Visualization & Interactive Dashboard Intelligence

## Overview
Phase 46 adds a local-first dashboard builder for CSV datasets already stored in a user's private Phase 43 workspace. It supports up to six saved visualization widgets per workspace, with bar, line, doughnut, histogram and scatter chart types; count, sum, average, minimum and maximum aggregations; category ranking; workspace row/column KPIs; widget removal; and browser printing.

## Files
- `phase46.php` — authenticated dashboard builder and renderer.
- `python_engine/phase46_visualization.py` — CSV profiling and chart-data engine.
- `python_engine/test_phase46_visualization.py` — automated tests.
- `storage/phase43/<user-id>/<workspace-id>/phase46_dashboard.json` — per-user dashboard configuration, created on first save.

## Installation
1. Back up the current project.
2. Extract this phase package over the existing `DESHCS-DATA-ANALYTICS-SYSTEM` directory, preserving folders.
3. Ensure the configured Python executable can run `python_engine/phase46_visualization.py` and PHP `proc_open` is enabled.
4. Sign in and open `phase46.php?id=<workspace-id>` from a Phase 43 workspace.
5. Add charts using the builder. Dashboard configuration is saved within that user's workspace.

No database migration is required. No dataset is sent to a third-party AI service. Chart.js is loaded from jsDelivr; if external scripts are blocked, the chart canvas will not render. Browser print can be used to create a PDF; direct PDF file generation is not included.

## Supported chart semantics
- Bar, line, doughnut: group by the selected X/category column and aggregate the optional Y numeric column, or count records.
- Histogram: numeric distribution using automatically selected bins.
- Scatter: numeric X/Y pairs, limited to 1,500 plotted observations.
- Grouped charts show up to 30 categories, ranked by aggregate value.
- CSV processing is capped at 250,000 rows.

## Security and limitations
- Requires login; workspace ID is validated and the file is resolved only beneath the authenticated user's Phase 43 directory.
- Chart fields are checked against CSV headers by the Python engine; output is JSON encoded for safe script embedding.
- Dashboard config is stored in the user's private workspace and does not modify the source CSV.
- No database migration or cross-tenant shared dashboard feature is introduced.
- This is an interactive chart/dashboard foundation, not yet a full drag-and-drop grid, live streaming dashboard, scheduled PDF exporter, or dashboard sharing service.
- Chart.js uses a CDN. For offline deployment, vendor a locally approved Chart.js build and update the script source.
- Live MySQL is not needed for this phase; live browser testing has to be completed in the user's Laragon environment.

## Tests
Run `python -m unittest python_engine.test_phase46_visualization -v`. The tests cover profile detection, grouped sum/count, histogram, scatter and invalid-column rejection.
