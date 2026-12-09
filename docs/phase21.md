# Phase 21 — Enterprise Data Integration and Live Database Analytics

## Included
- Per-user connection registry for MySQL/MariaDB, PostgreSQL and Microsoft SQL Server.
- Connection test before save; saved passwords encrypted using AES-256-GCM.
- Schema discovery for tables and views.
- Read-only SELECT/WITH query workbench with a 5,000-row display cap and query history.
- Ownership checks, CSRF checks, prepared statements for application-side SQL, and encrypted credential storage.

## Installation
1. Back up the project and database. Merge this phase package into the existing project.
2. Import `database/migrations/phase21.sql` into the existing `deshcs_data_analytics` database.
3. Ensure PHP has `openssl` and the appropriate PDO driver: `pdo_mysql`, `pdo_pgsql`, or `pdo_sqlsrv`.
4. Generate a persistent vault key once:
   `php -r "echo bin2hex(random_bytes(32)), PHP_EOL;"`
5. Set the resulting 64-character hexadecimal string as the `DESHCS_DB_VAULT_KEY` environment variable for the PHP/Apache process. Restart Apache. Do not change this key after saving connections; back it up securely and never commit it to source control.
6. Open `http://deshcs-data-analytics-system.test/phase21.php` while signed in.

Remote database servers are blocked by default. To allow specific hosts, set `DESHCS_DB_ALLOWED_HOSTS` in the PHP/Apache environment to a comma-separated list of exact hostnames or IP addresses (for example `db.example.test,10.0.0.12`) and restart Apache. Localhost and loopback IPs are allowed without this setting. Database names are restricted to letters, digits, underscore, dot, and hyphen to prevent DSN option injection.

## Database permissions and network
Create a dedicated read-only account on each source database and grant only SELECT on the intended schemas/tables. Do not use a database administrator account. Configure firewall rules to allow only the analytics host to connect. Use encrypted transport/TLS for remote database connections and validate server certificates according to your database deployment policy.

Examples of minimum privilege concepts (adapt to your schema and database version):
- MySQL/MariaDB: `GRANT SELECT ON reporting_db.* TO 'deshcs_reader'@'analytics-host';`
- PostgreSQL: grant CONNECT to the database, USAGE on the reporting schema, and SELECT on intended tables; consider default privileges for future tables.
- SQL Server: create a login/user and grant membership in `db_datareader` only for the intended database, avoiding broad server roles.

## Important security limitations
The workbench accepts one SELECT/WITH statement, blocks statement separators, comments and common write/administrative keywords, and limits displayed results to 5,000 rows. SQL text filtering is not a complete SQL parser and is not a security boundary. Database-level read-only permissions are mandatory. Some SQL Server environments cannot enforce read-only mode through the generic PDO transaction path; least-privilege SQL Server credentials are essential. The application does not yet implement query cancellation, per-source allowlists, parameterized query templates, or dataset registration of query results.

Credentials are encrypted using AES-256-GCM with authenticated additional data. The encryption key is supplied outside the project through the PHP environment. If the key is lost, saved credentials cannot be decrypted. If the key is changed, existing saved connections must be recreated.

## Verification
Run `php -l` on the PHP files. Test each driver only where its extension and a reachable database server are installed. This package does not include live database servers or production credentials; a successful PHP syntax check does not prove a particular database driver or remote connection works.
