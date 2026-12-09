# Phase 34 — Enterprise Session Management, MFA Recovery & Device Security

## Features
- One-time MFA recovery codes, generated in sets of ten and stored as password hashes.
- Login accepts either a valid TOTP code or one unused recovery code when MFA is enabled.
- Active session registry stores a SHA-256 hash of the PHP session ID, device label, IP, user-agent and timestamps.
- Per-device revocation and revoke-all-other-sessions controls.
- Session registry is checked on authenticated requests through `require_login()`.
- Security events are written through the existing Phase 30 audit helper.

## Installation
1. Back up the database and project directory.
2. Merge this package into the existing project.
3. Import `database/migrations/phase34.sql` once, after Phase 31 tables exist.
4. Preserve the existing `DESHCS_SECURITY_KEY` value; do not rotate it casually because it encrypts TOTP secrets.
5. Sign in and open `phase34.php`. Enable MFA in `phase31.php` before generating recovery codes.

## Important boundaries
- Session tracking starts for successful sign-ins after this phase is installed; older sessions are registered on their next authenticated request.
- Revocation is enforced on the next request to a route that calls `require_login()`. Routes that bypass the common guard are not covered.
- Device names are best-effort user-agent labels, not verified hardware identities. IP addresses may be shared or change.
- Recovery codes are displayed only once. Store them offline; replacing codes invalidates the old set.
- No email/SMS recovery, geolocation, administrator takeover, or guaranteed instant browser termination is implemented.
