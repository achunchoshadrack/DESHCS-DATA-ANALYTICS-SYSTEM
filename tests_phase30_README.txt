PHASE 30 SECURITY MODULE - TEST GUIDE
1. Back up the database and project before installing.
2. Import database/migrations/phase30.sql after migrations through phase29.sql.
3. Sign in and open phase30.php.
4. Create an asset permission for a second test user. Verify permission level, expiry and revoke behavior.
5. Approve a Phase29 access request and verify a matching active Phase30 permission is created.
6. Revoke the approved request in Phase29 and verify the linked permission becomes revoked.
7. Test p30_has_permission() and p30_require_asset_permission() from a protected asset operation.
8. Create retention rules and confirm evaluation only updates review timestamps; it must not delete data.
9. Test p30_mask_cell() for partial, redact, email and phone modes.

BOUNDARIES
- This phase does not automatically integrate the permission gate into every legacy page or API. Each protected asset operation must call the gate.
- Retention automation is intentionally disabled; no destructive action runs.
- CSV/report export paths need explicit integration with p30_mask_csv_row() to guarantee masking.
- Live MySQL integration must be performed in the user's Laragon environment.
