# Phase 37 — Enterprise System Administration & Platform Configuration

## Included
- Administrator-only platform settings with allowlisted keys and validation.
- Organization and department directory management.
- User status and role administration. A normal administrator cannot assign `super_admin` or modify a super-administrator account; a super administrator can.
- Read-only system health and background job counts.
- CLI-only MySQL backup utility and backup metadata registry with SHA-256 hashes.

## Install
1. Back up the current project and database.
2. Merge this package into the existing project.
3. Import `database/migrations/phase37.sql` after earlier phase migrations.
4. Sign in with an `admin` or `super_admin` account.
5. Open `phase37.php`.

## Database backup
Ensure `mysqldump` is installed and available on PATH, or pass its full executable path:

```bash
php scripts/phase37_backup.php
php scripts/phase37_backup.php "C:\\laragon\\bin\\mysql\\mysql-8.0\\bin\\mysqldump.exe"
```

The script runs only under CLI, writes to `storage/backups`, and records the path, size and SHA-256. Keep backups outside the public web root in production, restrict filesystem permissions, and copy encrypted backups to a separate host. The supplied `.htaccess` is an Apache defense-in-depth rule, not a substitute for placing backups outside the document root.

## Important limitations
- Maintenance mode is a stored configuration flag only; it does not yet enforce a global maintenance gate.
- Organization and department records are directory metadata; user-to-department membership and multi-tenant data isolation are not implemented in this phase.
- Health checks are lightweight availability checks, not a full observability agent.
- Backup creation requires a compatible `mysqldump`; restore is intentionally not exposed in the web UI. Validate backup restoration manually in a non-production environment.
- Job monitoring is read-only and does not cancel or execute jobs.
- Live MySQL, web-server, and backup/restore integration tests must be run in the target Laragon environment.
