# Phase 23 — Enterprise Warehouse Model Designer

## Installation
1. Back up the application and database.
2. Merge this project into the existing DESHCS installation.
3. In phpMyAdmin select `deshcs_data_analytics` and import `database/migrations/phase23.sql`.
4. Sign in and open `phase23.php` (also linked from the dashboard).

## Included
- Per-user warehouse model catalog.
- Star, snowflake and custom schema labels.
- Fact and dimension object definitions.
- Validated column names and a deliberately restricted SQL type allowlist.
- SCD strategy metadata (`none`, Type 1, Type 2).
- Per-warehouse model activity / lineage records.

## Important scope boundary
This is the warehouse **modeling and metadata** stage. It does not create physical warehouse tables, copy data, execute SCD history management, or reconcile ETL rows. Phase 22 remains a separate append-based ETL worker. SCD Type 1/2 values are descriptive metadata only at this stage. Physical DDL generation, incremental watermarks, upserts, SCD execution, and end-to-end pipeline integration are planned follow-on work.

## Security
All metadata operations require login, use CSRF validation and prepared statements, and are scoped to the current user. Identifiers and SQL column types are allowlisted. Do not treat model metadata as permission to access an external database; continue using Phase 21 read-only database credentials.
