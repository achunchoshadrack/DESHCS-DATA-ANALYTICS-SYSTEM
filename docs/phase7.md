# Phase 7 — Reporting and Analysis History

## Included
- Authenticated report builder for PDF, DOCX and XLSX.
- Reports can include selected project information, research questions, dataset profile metadata and the latest 50 analysis jobs for a selected dataset.
- Reports are stored under `reports/generated/{user_id}` and tracked in the existing `reports` table.
- Authenticated report download endpoint checks report ownership and confines resolved paths to the current user's report directory.
- Analysis history page lists the latest 200 jobs owned by the signed-in user.
- `.env.example` documents future AI provider settings. External AI transmission is intentionally not active in this release.

## Install / upgrade
1. Back up the Phase 6 project and database.
2. Extract this Phase 7 package over the existing project, preserving `config/database.php`, uploaded datasets and generated reports.
3. No database migration is required; Phase 7 uses existing `reports`, `projects`, `research_questions`, `datasets` and `analysis_jobs` tables.
4. Install Python packages from `python_engine/requirements.txt` using the same Python executable configured in `config/python.php`.
5. Ensure PHP `exec()` is enabled and the web-server account can write to `reports/generated`.
6. Sign in and open `phase7.php`.

## Security and data handling
- Every report query is scoped to the current user; project and dataset IDs are checked against ownership.
- Downloads require authentication and a matching `reports.user_id`.
- Generated reports may contain project and dataset metadata; protect backups and the reports directory.
- No remote AI API is called and no uploaded data is transmitted externally in this Phase 7 build. AI integration requires a separately reviewed, explicit opt-in implementation.

## Known limitations
- Report export currently summarizes metadata, research questions and analysis-job history; it does not embed raw dataset rows, chart images or full statistical result JSON.
- Analysis history displays job records already written by earlier modules; it does not retrofit missing job logging into old analysis workflows.
- Team sharing and role-based collaboration are not enabled yet. They require permission enforcement across every project, dataset, report and download endpoint, not just a sharing screen.
- Runtime validation against the user's Laragon/WAMP database and browser is still required.
