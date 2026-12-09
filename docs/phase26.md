# Phase 26 — Data Quality, Governance and Reconciliation

## Included
- Per-user quality rule registry: required, unique, email, numeric, min, max, regex and date checks.
- JSON batch validation (maximum 5,000 row objects per run).
- Error versus warning severity; only errors mark a row as failed.
- Persisted run summaries, quality scores and issue/quarantine payloads.
- User-scoped rules and run history; CSRF protection and prepared statements.

## Install
1. Back up the application and database.
2. Merge this project folder into the existing Laragon project.
3. Import `database/migrations/phase26.sql` into `deshcs_data_analytics`.
4. Sign in and open `/phase26.php`.

## Rule semantics
`unique` checks duplicate non-empty values within the submitted batch. `min` and `max` are numeric bounds. `regex` expects a PHP-compatible pattern including delimiters. Missing values do not trigger email/numeric/date/min/max/regex checks; use `required` separately when needed. Warning issues do not fail a row. The quality score is the percentage of rows with no error-severity issues.

## Scope boundary
This phase validates JSON batches submitted through the UI. It stores issues and source row payloads for quarantine review, but does not automatically change source/warehouse records. CSV/database connectors, cross-system reconciliation, lineage visualization, rule activation management and scheduled quality scans are future work. Test on a backup before production use.
