# Phase 20 — Automated Reporting and Scheduled Analytics

## Features
- Daily, weekly and monthly scheduled report generation from Phase 18 BI workspaces.
- PDF, XLSX and filtered CSV email attachments.
- Up to 10 recipients per schedule.
- Optional comparative KPI decline alert in the report email.
- Run history, protected report downloads, pause/resume and deletion.
- CLI-only worker with overlap lock, per-schedule lock, retry delay and automatic pause after three consecutive failures.

## Installation
1. Back up the project and database.
2. Merge this phase into the existing project.
3. In phpMyAdmin, select the application database and run `database/migrations/phase20.sql` once.
4. Copy `config/notifications.example.php` to `config/notifications.php` and configure an SMTP host, port, encryption, username, password and sender address. Keep `notifications.php` private; do not commit it.
5. Confirm `config/python.php` points to the Python executable and that `python_engine/requirements.txt` dependencies are installed.
6. Ensure Apache/PHP can write to `storage/phase20` and read Phase 18 workspaces under `storage/phase18`.
7. In Windows Task Scheduler, create a task running every 5 minutes. Program: the PHP CLI executable (for example `C:\laragon\bin\php\php-8.x.x\php.exe`). Argument: full path to `phase20_worker.php`. Start in: project root. Run whether the user is logged on or not if the hosting PC is unattended.
8. Keep the computer, Apache, MySQL and network connection running. The worker must be invoked by Task Scheduler; the browser does not run scheduled jobs.

## Worker command
From the project root:

```powershell
php phase20_worker.php
```

The worker is CLI-only. It selects due active schedules, creates a Phase 18 report, sends it over SMTP, stores a protected copy and logs the result. Failures retry after 10 minutes; after three consecutive failures the schedule is paused for manual review. A successful run resets the failure counter and calculates the next recurrence.

## Security notes
- Schedule create/update/delete actions require an authenticated session and CSRF token.
- Schedules and report history are scoped to the current user.
- The worker runs only under CLI and uses per-schedule locking to avoid overlapping delivery.
- Report files are stored under `storage/phase20` with direct web access denied; downloads check ownership and real paths.
- SMTP credentials belong in the untracked `config/notifications.php` file. Use an app password where your mail provider requires it.

## Limitations
- Schedules currently operate on Phase 18 CSV-backed BI workspaces only.
- Email delivery requires a correctly configured reachable SMTP server.
- Delivery time uses the PHP server timezone configured in `config/app.php` (default `Africa/Douala`).
- KPI decline alert requires a Phase 18 comparative period and only evaluates its `change_percent` value.
- The worker is polling-based, not an always-on queue daemon. A scheduled Windows Task Scheduler or cron invocation is required.
- SMTP credentials, external mail delivery, and live MySQL/Windows Task Scheduler integration must be verified in the deployment environment.
