# Phase 24 — Physical Data Warehouse Execution

Phase 24 adds physical MySQL/MariaDB table generation from Phase 23 fact/dimension metadata and source-query loading through Phase 21 saved connections.

## Install
1. Back up the current project and `deshcs_data_analytics` database.
2. Merge this package over the Phase 23 project, preserving local configuration and uploads.
3. Import `database/migrations/phase24.sql` into `deshcs_data_analytics`.
4. Confirm `DESHCS_DB_VAULT_KEY` is configured and that saved Phase 21 connections can be decrypted.
5. Open `http://deshcs-data-analytics-system.test/phase24.php`.

## Operation
1. Select a Phase 23 model object.
2. Select a MySQL/MariaDB destination connection and generate/verify the table.
3. Choose a source connection and enter a single SELECT/WITH query that returns all model columns by exact name.
4. For Type 1/Type 2 dimensions, select the natural key column.
5. Run the load and review execution history.

## Physical schema
Every target table has an auto-increment `__warehouse_id` primary key. Type 2 dimensions additionally have `__valid_from`, `__valid_to`, `__is_current`, and `__row_hash`. Type 1 updates the row matched by the selected natural key. Type 2 closes the current row and inserts a new version when its business-column hash changes.

## Safety and limitations
- Destination DDL and loads are MySQL/MariaDB only in this release. Source connections use the Phase 21 PDO driver support.
- A destination account needs CREATE, SELECT, INSERT and UPDATE privileges.
- Source queries pass the Phase 21 single-statement SELECT/WITH guard. Use read-only source credentials.
- Each run reads at most 10,000 rows into memory and uses a destination transaction for row changes. Table creation is separate because MySQL DDL may implicitly commit.
- Fact and SCD-none dimension loads append. Re-running the same query can duplicate rows.
- Type 1/2 dimensions require a natural key selected from model columns. Ensure the source result has one row per key per load; duplicate keys in one batch can produce unintended versions.
- This phase does not yet provide incremental watermarks, delete reconciliation, scheduler integration, distributed transactions, automatic schema evolution, or automated retries.
- Verify the SQL type mappings and permissions in a test database before production use.
