# Phase 33 — Security enforcement at data-consumption points

## Delivered
- Added `dataset_export.php` for CSV, TSV and TXT source datasets.
- Export requires the Phase 30 `export` permission, verifies the resolved source path remains inside the dataset owner's upload directory, emits CSV with safe download headers, and applies Phase 27 sensitivity masks via the Phase 30 masking utility.
- Added export access/completion/path-rejection security events.
- Updated Analysis Studio to show datasets for which the signed-in user has Phase 30 `read` permission, including shared datasets. The selected source path is checked against the owner's dataset directory before Python is invoked.
- Updated saved analysis-result retrieval: the job owner may view their result; another user needs `read` permission on the associated dataset. Unauthorized attempts are logged.
- Updated report generation to require `export` permission for a selected dataset.
- Added `phase33.php`, a route coverage register that distinguishes enforced, owner-scoped, token-scoped and pending legacy routes.
- Added a protected download action to the dataset profile where the current user has export permission.

## Installation
1. Extract/merge this Phase 33 package over the existing DESHCS project.
2. No new SQL migration is required; this phase uses Phase 27, 30 and 32 tables.
3. Confirm Phases 27, 30 and 32 migrations have already been applied.
4. Sign in and open `phase33.php` to review coverage. Open a dataset profile and use **Download protected CSV** when export permission is available.

## Important constraints
- Direct secure export currently supports CSV, TSV and TXT only. Excel, JSON and XML require a conversion workflow before this route can export them.
- Phase 27 column sensitivity labels must be populated for masking to apply. Unclassified columns are not automatically masked.
- Dataset read permission enables Analysis Studio and saved result viewing, but does not grant export permission.
- Legacy modules such as advanced cleaning, several statistical/ML screens, and older report/download handlers are not universally integrated with dataset sharing. The coverage page marks this as pending rather than claiming system-wide enforcement.
- Shared saved analysis results are access-controlled by dataset read permission; the result JSON itself is not structurally redacted. Treat read permission as permission to view the saved analytical output.
- No live MySQL, browser, Python-model, or Windows/Laragon end-to-end tests were available in this build environment.
