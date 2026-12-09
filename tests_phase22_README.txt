PHASE 22 MANUAL TEST CHECKLIST
1. Apply database/migrations/phase22.sql after Phase 21 migration.
2. Configure DESHCS_DB_VAULT_KEY and PDO drivers.
3. Create two Phase 21 connections, one SELECT-only source and one restricted destination.
4. Create a pipeline with a SELECT query and a safe destination table name.
5. Queue the pipeline and run `php phase22_worker.php --limit=1` from the project directory.
6. Confirm the job status, rows_read, rows_written, and destination rows.
7. Test a mapping with trim/upper/null_if_empty.
8. Test invalid SQL and invalid identifiers; verify they are rejected.
9. Pause the pipeline and verify queueing is blocked.
10. Verify `phase22_worker.php` returns 404 when requested over HTTP.
