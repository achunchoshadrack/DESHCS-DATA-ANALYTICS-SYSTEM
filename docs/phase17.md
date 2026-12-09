# Phase 17 — Interactive Executive Dashboards

## Features
- Authenticated CSV upload (20 MB maximum; 100,000 rows; 250 columns).
- Per-user private dashboard workspace.
- KPI cards for row count, column count, missing cells and distinct groups.
- Group-by aggregation with record count, numeric sum or numeric average.
- Top 1–30 category chart rendered with Chart.js.
- Dashboard customization without re-uploading the CSV.
- No database migration required.

## Installation
1. Back up the current project.
2. Merge the Phase 17 files into the project root, preserving existing files.
3. Ensure `storage/phase17` is writable by the PHP process and Apache denies direct access to that directory.
4. Open `phase17.php` after signing in.

## Data handling
Uploaded CSVs and dashboard JSON are isolated by authenticated user ID and random dashboard IDs. The raw CSV is retained to support dashboard reconfiguration. It is not directly downloadable through the web server. Remove a dashboard's directory under `storage/phase17/<user-id>/<dashboard-id>` to delete it.

## Limitations
- CSV only; no Excel/JSON connectors in this workspace yet.
- Charts use Chart.js from a CDN, so chart rendering requires internet access unless Chart.js is hosted locally.
- No scheduled refresh, multi-user sharing, row-level filters, or live database connectors yet.
- Aggregation is descriptive and does not imply causation.
