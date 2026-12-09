PHASE 21 MANUAL ACCEPTANCE TESTS

1. Back up the app/database; import database/migrations/phase21.sql.
2. Enable openssl and the target PDO driver; set DESHCS_DB_VAULT_KEY to a persistent 64-hex-character key; restart Apache.
3. Create a dedicated source DB account with SELECT-only permissions.
4. Sign in and open phase21.php. Save a valid connection and verify that the schema list appears.
5. Run SELECT 1 and a SELECT against a permitted table. Confirm results are capped at 5,000 rows and query history is written.
6. Try INSERT, UPDATE, DELETE, DROP, a semicolon-separated second statement, and SQL comments; confirm rejection.
7. Try an incorrect host/password and confirm the error is displayed without exposing credentials.
8. Sign in as another application user; confirm the first user's connection cannot be opened or deleted.
9. Confirm the stored password_cipher is not plaintext. Restart Apache and verify saved credentials still decrypt with the same vault key.
10. Test PostgreSQL and SQL Server only on hosts with their respective PDO drivers installed.

Automated package checks do not substitute for these live DB integration tests.
