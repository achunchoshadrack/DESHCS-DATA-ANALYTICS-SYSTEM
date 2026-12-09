# Phase 39 — Tenant isolation and organization-wide data security

## Install
1. Back up the database and project folder.
2. Apply `database/migrations/phase39.sql` after Phases 37 and 38.
3. Deploy the Phase 39 files over the existing project.
4. Sign in and open `phase39.php` to review tenant access decisions.

## Authorization policy
- A dataset explicitly linked in `phase38_dataset_tenants` is governed by the linked organization's active status, plan status/date, active membership and organization role.
- Role capabilities: viewer=read; member=read/analyze/export/predict; analyst=read/analyze/export/predict; org_admin and owner include management.
- Tenant-linked datasets use tenant membership as their sharing boundary; the older Phase 32 share grant is retained for datasets that are not tenant-linked.
- Dataset listing/profile, analysis execution, saved analysis results, report dataset selection/download (with an explicit report-to-dataset link even when no analysis job exists), CSV/TSV/TXT direct export, and model prediction paths now call the Phase 39 policy helper.
- New uploads can optionally target an organization. The upload path locks the plan row, checks active plan dates, dataset count and storage bytes, then creates the tenant link with the dataset record.
- Access decisions for tenant-linked datasets are recorded in `phase39_tenant_access_events`.

## Important scope limits
- Existing datasets are not automatically assigned to organizations; an organization manager must link them in Phase 38.
- A personal upload remains personal unless an organization is selected.
- The upload transaction serializes quota checks on the plan row, but all legacy data-creation routes have not been migrated to this quota service.
- Phase 40 adds tenant checks for ETL pipeline execution and warehouse object loads/refreshes when those resources are explicitly bound to an organization. Unbound resources remain under their personal owner rules. Every legacy visualization/cleaning route and every report format/download route is still not fully audited for tenant context; do not claim complete platform-wide isolation.
- API prediction authorization is checked against the model's source dataset and model owner's current tenant membership. Models without a source dataset continue to follow deployment-token controls.
- Tenant access dashboard reports only Phase 39 guarded checks; it is not a complete SIEM or immutable audit ledger.
- Live MySQL, multi-account browser, ETL/warehouse, and external API integration tests must be run in the target Laragon environment.

## Verification
Run `php tests/php/phase39_tenant_test.php` and lint all PHP files. The included test covers deterministic role capability ranking and source-level invariants; it does not replace database integration tests.
