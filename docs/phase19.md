# Phase 19 — Enterprise Collaboration and Governance

## Features
- Share an owned Phase 18 BI workspace with an existing active DESHCS user by account email.
- Viewer-only access, optional expiry date, re-share/reactivation, and owner-controlled revocation.
- Recipient's shared-workspace inbox and a protected read-only analysis page.
- Audit events for share creation, revocation, and shared workspace views.
- Share records are tied to owner, recipient, and the 24-character workspace identifier. File paths are built server-side from numeric user IDs and validated workspace IDs; no user-supplied path is accepted.

## Installation
1. Back up the project and database.
2. Merge this Phase 19 project folder into the existing application.
3. In phpMyAdmin, select `deshcs_data_analytics` and import `database/migrations/phase19.sql` once.
4. Ensure `storage/phase18` remains protected from direct HTTP access and readable by PHP.
5. Sign in and open `phase19.php`.

## Permissions
Only the workspace owner can create or revoke shares. Recipients must be active users and receive Viewer permission. Viewer access is read-only and does not expose the original CSV or allow configuration changes. Access is checked on every page request; revoked and expired shares are rejected.

## Security notes
- CSRF protection on share and revoke actions.
- Prepared statements for all user-supplied database values.
- Share ownership is checked on revocation.
- Workspace ID format is validated and owner folder is selected from the database record.
- Audit log records actor, action, share, IP address and event details.
- Do not expose `storage/phase18` through an Apache alias; keep its `.htaccess` protection enabled.

## Limitations
- Sharing is currently limited to Phase 18 CSV-based BI workspaces.
- Only Viewer permission is implemented; collaborative editing is intentionally not offered.
- Recipient email notifications, scheduled reports, live database connectors and SSO are not included.
- Apply the migration before opening Phase 19. No live production MySQL/browser integration test is claimed.
