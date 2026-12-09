# Phase 36 — Notifications, Security Alerts & Automated Response

## Delivered
- Per-user in-app notification centre with read/unread state.
- Preferences for in-app alerts, email queueing, security/admin alerts and temporary protection.
- Email outbox with retry count, error tracking and a CLI SMTP worker.
- Critical incident response: optional 15-minute temporary account protection.
- Login checks enforce an active temporary protection after valid password entry and before MFA completion.
- Administrator view to release active temporary protections.
- Dashboard navigation and unread notification count.

## Installation
1. Merge the Phase 36 ZIP into the existing project.
2. Import `database/migrations/phase36.sql` after Phase 35.
3. In-app alerts work immediately after migration.
4. For email, copy `config/notifications.example.php` to `config/notifications.php`, enter SMTP credentials, and protect that file from public access. Do not commit credentials.
5. Schedule the worker from the project directory, for example every five minutes:
   `php phase36_mail_worker.php`

## Safety and operation
- Email is opt-in and disabled by default. The worker does not run from HTTP requests.
- The worker retries failed messages up to five attempts; inspect `phase36_email_queue.last_error` for delivery failures.
- Automatic protection is preference-controlled, applies only to critical incidents associated with a known account, and expires after 15 minutes. It does not permanently disable an account or block an IP address.
- An administrator can release a temporary protection early from `phase36.php`.
- Risk-based temporary protection can inconvenience legitimate users. Review thresholds and ensure administrator access is available before enabling it for production.
- SMS, push notifications, external SIEM and provider-specific webhook delivery are not included.

## Validation
Run `php tests/php/phase36_notifications_test.php`. Validate PHP syntax across the project. Live SMTP, browser, and MySQL integration tests require the user's configured environment and were not performed during package construction.
