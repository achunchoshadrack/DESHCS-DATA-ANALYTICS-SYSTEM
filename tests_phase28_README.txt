PHASE 28 STATIC VALIDATION

1. Run PHP lint over all project PHP files:
   Get-ChildItem -Recurse -Filter *.php | ForEach-Object { php -l $_.FullName }
2. Confirm the Phase 27 migration has been imported before opening phase28.php.
3. Confirm the DESHCS_DB_VAULT_KEY environment variable is set to 64 hexadecimal characters.
4. Create a test Phase 21 connection using a least-privilege account with metadata visibility.
5. Run a schema scan, verify discovered tables/columns in Phase 27, repeat the scan and confirm no duplicate column rows.
6. Create a simple Phase 22 pipeline with a SELECT ... FROM source_table query, run lineage synchronization, and inspect the graph.
7. Test the CSV dictionary export and search by a known column name.

Static checks do not replace a live MySQL/PostgreSQL/SQL Server integration test. SQL dependency detection is best-effort and must be manually reviewed.
