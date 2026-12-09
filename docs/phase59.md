# Phase 59 — Enterprise Streaming Security, Compliance & Disaster Recovery

Phase 59 adds workspace-scoped JSON security audits, integrity-manifest ZIP backups, optional HMAC-SHA256 signatures, backup verification, retention, policy controls, audit history and a PHP dashboard/API.

## Dashboard

`http://deshcs-data-analytics-system.test/phase59.php?id=YOUR_WORKSPACE_ID`

## Worker

Run a one-time audit and backup:

```powershell
python scripts/phase59_compliance_worker.py --uid USER_ID --workspace WORKSPACE_ID --once
```

Run daily (minimum interval 300 seconds):

```powershell
python scripts/phase59_compliance_worker.py --uid USER_ID --workspace WORKSPACE_ID --interval 86400
```

A backup can also be requested from the dashboard. The request is consumed by the next worker run.

## Backup scope and security

- Archives only the selected user's Phase 55 and Phase 56 workspace storage.
- Excludes symlinks, temporary files, lock files and individual files larger than 50 MiB.
- Scans JSON/JSONL fields for likely plaintext secret keys and blocks backup when findings exist.
- Stores a manifest with per-file SHA-256 hashes, size, user and workspace scope.
- Supports optional HMAC-SHA256 signatures using `DESHCS_BACKUP_SIGNING_KEY` (minimum 32 bytes). Configure the same secret for PHP and Python if signatures are required.
- Applies configurable local retention (1–100 archives).
- Verification checks archive structure, workspace scope, file hashes and optional HMAC. It does not extract or restore files.

## Operational limitations

These are local, workspace-scoped backups, not a complete platform backup. They do not include MySQL databases, uploaded source files in Phase 43, user accounts, application configuration, `.env` files, or system-level services. Copy archives to a separate host/off-site storage for genuine disaster recovery. Restore must be performed manually after reviewing the archive and preparing a separate recovery procedure. Security scanning is heuristic and cannot guarantee that every secret format is detected. HMAC signing is optional unless explicitly required by policy. No external cloud storage provider is configured.
