# Phase 48 — Enterprise Reporting & Document Generation

## Features
- Generate branded PDF executive summaries and Excel workbooks from a user's Phase 43 CSV workspace.
- Excel workbook contains an Executive Summary sheet and a Data sheet.
- Per-user, per-workspace report storage and report history (latest 100 runs).
- CSV processing is capped at 250,000 records.
- Authenticated download endpoint with strict report filename validation.
- Command-line scheduler runner suitable for Windows Task Scheduler.

## Installation
1. Merge this phase archive into the existing project; preserve prior files.
2. Install dependencies from `python_engine/requirements.txt` (ReportLab and openpyxl are used).
3. Ensure PHP `proc_open` is enabled and `config/python.php` points to the same Python environment with those packages.
4. Run the Phase 43 workspace migration/setup as before; no SQL migration is needed for Phase 48.
5. Open `phase48.php?id=<workspace-id>` while signed in.

## Scheduled execution
Use Windows Task Scheduler to run `python scripts/phase48_scheduler.py --uid <user-id> --workspace <24-char-workspace-id> --title "Monthly Executive Report" --format both` on the desired cadence. The runner generates files; Windows Task Scheduler controls the cadence. Email delivery and an in-app schedule editor are not included in this phase.

## Security and limitations
- Source files and generated files are scoped to the authenticated numeric user ID and workspace ID.
- Downloads require login and validate generated report filenames.
- The report is a deterministic descriptive summary, not an AI-authored interpretation. Potential Excel formula cells from CSV data are written as text.
- Live MySQL, browser, SMTP and Windows Task Scheduler integration were not exercised in this build environment.
