PHASE 24 MANUAL TEST CHECKLIST
1. Import database/migrations/phase24.sql after Phases 21 and 23 migrations.
2. Configure DESHCS_DB_VAULT_KEY and confirm saved connection credentials decrypt.
3. Save a MySQL/MariaDB destination with CREATE/SELECT/INSERT/UPDATE privileges.
4. Create a Phase 23 fact model; build its table; run a small SELECT load; verify row counts.
5. Create a dimension with SCD Type 1; load a natural key twice with changed values; verify one row is updated.
6. Create a dimension with SCD Type 2; load a key, then change one business value and reload; verify old row is closed and new current row inserted.
7. Submit a source query containing a semicolon or write statement; confirm rejection.
8. Use a non-MySQL destination; confirm clear rejection before DDL.
9. Force a load failure; confirm destination row transaction rolls back and job history records failure.
10. Confirm users cannot select another user's connection or model object.
Live database tests are environment-dependent; syntax checks alone do not prove external database connectivity.
