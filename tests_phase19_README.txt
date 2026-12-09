PHASE 19 TEST CHECKLIST
1. Run database/migrations/phase19.sql once on the application database.
2. Sign in as owner A and create a Phase 18 workspace.
3. Open phase19.php and share it with active user B's account email.
4. Sign in as B; confirm the share appears and opens phase19_view.php.
5. Confirm the shared view is read-only and does not expose source.csv.
6. As A, revoke the share; confirm B can no longer open it.
7. Set an expiry date and verify expired links are rejected after expiry.
8. Confirm phase19_audit_logs records share_created, shared_workspace_viewed and share_revoked.
9. Confirm invalid IDs, inactive/nonexistent recipients, CSRF failures and cross-user revocations are rejected.
