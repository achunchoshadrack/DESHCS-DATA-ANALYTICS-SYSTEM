PHASE 31 TEST NOTES

Automated checks performed for this package:
- PHP syntax validation across project PHP files.
- TOTP RFC 6238 known-vector check: secret GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ, time slice 1 => 287082.
- TOTP verification accepted the known vector at Unix time 59 seconds.
- AES-256-GCM secret encrypt/decrypt round-trip using a test-only DESHCS_SECURITY_KEY.
- ZIP archive integrity validation.

Not performed:
- Live MySQL migration or concurrent login throttle test.
- Browser-based authenticator enrollment/sign-in test.
- Apache environment-variable propagation test.

Before production use, import database/migrations/phase31.sql, configure DESHCS_SECURITY_KEY for the Apache/PHP service, restart the service, and test MFA with a non-administrator account first.
