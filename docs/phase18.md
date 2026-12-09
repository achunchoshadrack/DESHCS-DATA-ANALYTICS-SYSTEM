# Phase 18 — Advanced Business Intelligence

## Features
- Five analytics templates: Sales & Finance, Education, Inventory & Stock, Human Resources, and Operations.
- Automatic KPI suggestions based on column names, with manual date, metric, and category column overrides.
- Date filtering and equal-length preceding-period comparison when both start and end dates are supplied.
- Category aggregation, monthly trends, missing-value and duplicate checks, negative-value flags, and rule-based recommendations.
- Authenticated per-user workspaces and secure Excel, PDF, and filtered CSV exports.
- No database migration; workspaces are stored under `storage/phase18/<user-id>/<random-id>`.

## Installation
1. Back up the current project.
2. Merge the Phase 18 package into the existing project root.
3. Install Python dependencies from `python_engine/requirements.txt` if not already installed: `pip install -r python_engine\\requirements.txt`.
4. Configure the absolute Python executable in `config/python.php` if Laragon cannot resolve `python`.
5. Ensure PHP `proc_open` is enabled and the Apache/PHP process can write to `storage/phase18`.
6. Visit `http://deshcs-data-analytics-system.test/phase18.php` after signing in.

## Notes and limitations
- CSV input only, maximum 20 MB; engine limits 250,000 rows and 250 columns.
- The preceding period comparison is computed only when both dates are supplied and uses an equal-length period immediately before the selected start date.
- Automatic column selection is heuristic; verify the selected metric/date/category columns.
- KPI alerts and recommendations are deterministic rules, not causal inference or a connected LLM.
- Charts use Chart.js CDN and need internet unless hosted locally.
- No scheduled refresh, direct database connectors, live streaming, dashboard sharing, or row-level security beyond per-user private workspace storage in this phase.
- Full live MySQL/browser integration testing must be completed in the target Laragon environment.

Excel exports include the first 5,000 filtered data rows as a workbook preview to keep large workbooks manageable. Use the filtered CSV export for the full selected dataset.
