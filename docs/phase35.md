# Phase 35 — Security Monitoring, Threat Detection & Incident Response

## Installation
1. Back up the application and database.
2. Merge this package into the existing project root.
3. Import `database/migrations/phase35.sql` after Phases 30 and 34.
4. Confirm the Apache/PHP account can write to the database and that Phase 31 login throttling is active.
5. Sign in and open `phase35.php`. Administrators use `admin` or `super_admin` roles to review all accounts' incidents.

## Detection logic
- A successful sign-in from an IP address not found in the user's 30 most recently active recorded sessions adds 35 risk points.
- A browser/device user-agent signature not found in those sessions adds 25 points.
- A score of 35–59 creates a warning; 60 or more creates a critical unfamiliar-login incident.
- Five or more failed password attempts from one IP in 15 minutes creates a warning incident; ten or more creates a critical incident. Existing Phase 31 per-account/IP throttling remains the actual login blocking control.
- A change in the IP address of an existing active session creates a warning incident.
- Repeated events of the same type for the same account are grouped into an open incident within a 24-hour window.

## Incident workflow
- Regular users can see incidents associated with their account.
- `admin` and `super_admin` users can see all incidents and mark them investigating, resolved or dismissed with a review note.
- Incident updates are written to the Phase 30 security event log.

## Important limitations
- IP addresses and user-agent strings are imperfect signals. VPNs, mobile networks, proxies and browser updates can trigger false positives.
- Risk scores are heuristic and do not establish that an account is compromised.
- No GeoIP lookup, impossible-travel calculation, email/SMS notification, automatic account lock, IP blocking or external SIEM integration is included.
- The dashboard is a review interface; it does not replace server monitoring, backups, MFA, least-privilege access or incident-response procedures.
- Live MySQL, browser, and multi-device integration tests must be performed in the target Laragon environment after applying the migration.
