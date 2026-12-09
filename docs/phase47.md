# Phase 47 — Enterprise Dashboard Design & Reporting

## Overview
Phase 47 adds a multi-page dashboard designer to the authenticated Phase 43 dataset workspace. It supports per-workspace dashboard titles, page names, four themes (midnight, light, ocean, forest), one-to-four-column responsive grids, chart and KPI widgets, widget width controls, ordering and deletion, an executive overview template, and up to eight pages. Page-level filters are applied consistently to every widget on that page.

## New files
- `phase47.php` — authenticated dashboard designer and report view.
- `python_engine/phase47_dashboard.py` — local CSV filter, chart and KPI engine.
- `tests/python/test_phase47_dashboard.py` — automated filter/KPI/chart tests.
- `docs/phase47.md` — this document.
- `storage/phase43/<user-id>/<workspace-id>/phase47_dashboard.json` — per-user, per-workspace dashboard configuration, created automatically.

## Installation
1. Back up the existing project directory.
2. Extract this phase archive over the existing project, preserving folder structure.
3. Ensure the Python executable in `config/python.php` is available to PHP and `proc_open` is enabled.
4. Sign in and open `phase47.php?id=<workspace-id>` from a valid Phase 43 dataset workspace.
5. Add pages, select a theme/grid, add KPI or chart widgets, and apply page filters.

No database migration is required. Phase 46 files and saved dashboards are retained. Phase 47 configuration is stored separately in the user's existing private workspace directory.

## Supported functionality
- Up to eight dashboard pages per workspace and 24 widgets per page.
- Chart types supported by Phase 46: bar, line, doughnut, histogram and scatter.
- KPI metrics: count, sum, average, minimum and maximum.
- Page-wide filters: equals, contains, numeric greater/less comparisons, empty and non-empty checks; maximum eight filters per page.
- Widget ordering and one-to-four-column width spans.
- Four dashboard themes and responsive one-to-four-column layouts.
- Executive overview template uses available numeric and categorical columns.
- Browser print dialog can save the report as PDF.

## Security and limitations
- Requires authenticated login and validates the 24-character workspace identifier.
- Dataset files are resolved only within the authenticated user's Phase 43 workspace directory.
- Filter column names are checked against dataset headers; operators are allow-listed; numeric comparisons require numeric values.
- JSON output is HTML-script escaped before client-side chart rendering.
- Dashboard settings are saved using a temporary file and atomic rename where supported by the filesystem.
- Dataset processing uses the Phase 46 CSV reader limit (250,000 rows). Chart.js is loaded from jsDelivr; offline deployments should host a locally approved Chart.js file and update the script URL.
- Printing uses browser print-to-PDF, not a dedicated server-side PDF renderer. Live Laragon/browser integration and multi-user browser tests were not run in this build environment.

## Tests
Run:
`python -m unittest tests.python.test_phase47_dashboard -v`
`python -m unittest python_engine.test_phase46_visualization -v`
The Phase 47 tests cover categorical and numeric filters, filtered chart output, KPI calculations, empty-value checks, and invalid-filter rejection.
