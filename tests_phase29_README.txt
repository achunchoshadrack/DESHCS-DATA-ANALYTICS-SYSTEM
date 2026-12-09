PHASE 29 - GOVERNANCE AND PRIVACY MODULE

Install:
1. Back up the project directory and deshcs_data_analytics database.
2. Merge this project package into the existing Laragon project.
3. Import database/migrations/phase29.sql into deshcs_data_analytics.
4. Sign in and open http://deshcs-data-analytics-system.test/phase29.php.

Features:
- Metadata-only sensitive-column name heuristics with human review.
- Governance policy register (classification, masking, retention, access, sharing).
- Partial, email and full-redaction masking preview.
- Asset access requests routed to the owner; owner or administrator review.
- Audit events recorded in the Phase 27 audit table.

Security and limitations:
- The scanner reads column names in the user's own Phase 27 catalogue, not source data values.
- Access workflow decisions do not grant external database permissions.
- Policy records are documentation, not automatic enforcement.
- Masking is preview-only and does not mutate or export data.
- Heuristic classification requires human verification.
- Live MySQL migration and multi-user authorization tests must be run in the target Laragon database.
