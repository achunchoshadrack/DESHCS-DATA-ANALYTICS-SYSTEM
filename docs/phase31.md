# Phase 31 — Security Operations & Multi-Factor Authentication

## Delivered
- Login throttling keyed by HMAC(email + source IP), with a five-failure threshold and a 15-minute lockout.
- Optional TOTP authenticator MFA (RFC 6238, SHA-1, six digits, 30-second period).
- TOTP secrets encrypted at rest using AES-256-GCM.
- Login challenge: authenticated session is created only after the TOTP challenge succeeds for MFA-enabled accounts.
- Security audit events for MFA enable/disable and login challenge success/failure.
- Account security page at `phase31.php` and dashboard navigation link.

## Installation
1. Back up the project and database.
2. Merge the Phase 31 files into the existing project.
3. Import `database/migrations/phase31.sql` into `deshcs_data_analytics`.
4. Generate a cryptographically random key with PHP CLI: `php -r "echo bin2hex(random_bytes(32)), PHP_EOL;"`. Configure the resulting value as `DESHCS_SECURITY_KEY` in the Apache/PHP service environment. On Windows, `setx DESHCS_SECURITY_KEY "<generated-value>"` sets it for future processes; fully exit and restart Laragon so Apache inherits it. If Apache runs under a separate service account, configure the variable for that account or at machine scope.
5. Restart Apache/PHP so the environment variable is available to the web process.
6. Sign in and visit `phase31.php` to enroll an authenticator app.

Do not put the production key in a public web directory, source control, or a downloadable `.env` file. If the key is lost or changed, existing encrypted TOTP secrets cannot be decrypted and users will need an administrator-assisted recovery procedure.

## Login throttling
The throttle table stores only an HMAC fingerprint rather than raw email/IP values. Five failed attempts in a 15-minute window trigger a 15-minute lockout for that email/IP pair. A successful password login clears that fingerprint. The throttle is application-level; upstream reverse-proxy rate limits remain recommended.

## MFA setup
The account page displays a manual Base32 secret and an `otpauth://` provisioning URI. Add it to a TOTP-compatible authenticator app and verify a six-digit code to enable MFA. The verifier accepts a one-step time window on either side to tolerate modest clock drift.

## Limitations and operational cautions
- No recovery codes, SMS/email OTP, passkeys, administrator reset workflow or device management are included.
- Users should securely back up their authenticator before enabling MFA.
- MFA enrollment does not terminate sessions that were already authenticated. Sign out and sign back in to test the second factor.
- Login throttling uses the client IP presented to PHP. Configure trusted proxy handling carefully if behind Cloudflare or another reverse proxy; do not blindly trust arbitrary forwarded headers.
- The project still needs integration of Phase 30 asset authorization gates at every legacy dataset/report/model/export endpoint. Phase 31 does not claim universal RBAC enforcement.
- Existing password reset, registration, API token and background worker flows are not modified by this phase.
- Live MySQL/Apache integration must be tested in the deployment environment after applying the migration and setting the environment key.

For this local Laragon installation, if the Apache environment variable is not configured, the application can use the generated `config/security.local.php` fallback. That file is ignored by source control and protected by `config/.htaccess`. Keep it private, include it in protected backups, and do not delete or regenerate it after users enroll MFA. For production, prefer setting `DESHCS_SECURITY_KEY` in the PHP service environment; it takes precedence over the local fallback.
