# Phase 27 — Enterprise Metadata, Data Lineage and Governance

## Install
1. Back up the application and database.
2. Merge this project folder into the Phase 26 installation.
3. Import `database/migrations/phase27.sql` into `deshcs_data_analytics`.
4. Sign in and open `/phase27.php`.

## Capabilities
- User-scoped catalogue of database, table, dataset, report, model, pipeline, dashboard and file assets.
- Asset owner, source system, description and public/internal/confidential/restricted classification metadata.
- Column dictionary with type, nullable/key flags, business definitions and sensitivity labels.
- Explicit source-to-target lineage relationships with transformation descriptions.
- Business glossary and steward field.
- Governance audit entries for catalogue, column, lineage and glossary creation.

## Security
All write operations require an authenticated session and CSRF validation. Asset and lineage ownership is checked against the current user. SQL values use prepared statements; identifiers are validated before storage. User data is scoped by user_id.

## Boundaries
This is a metadata registry, not a live schema crawler. Lineage links are manually registered and do not yet derive from SQL parsing or ETL execution logs. Classification values are descriptive metadata and do not themselves enforce row/column access restrictions or encrypt data. No live database integration test is claimed.
