# Phase 40 — Tenant-aware ETL and warehouse execution

## Install
1. Back up `deshcs_data_analytics` and the project directory.
2. Apply `database/migrations/phase40.sql` after Phases 37–39.
3. Deploy the project files from this archive.
4. Sign in as an organization owner/admin and open `phase40.php`.
5. Link the ETL pipelines and warehouse model objects that should be governed by that organization.
6. Add the intended users to the organization with `analyst`, `org_admin`, or `owner` roles to permit execution.

## Enforcement
- `app/phase40_tenant_jobs.php` resolves resource-to-organization bindings, validates active membership, role rank, organization status, plan status and plan dates, and writes allow/deny audit records.
- `app/phase22_etl.php` checks the tenant boundary before executing a queued ETL pipeline.
- `app/phase24_warehouse.php` checks the tenant boundary when a warehouse object is loaded or used.
- `app/phase25_automation.php` checks the warehouse object boundary when a scheduled job is loaded.
- Unbound resources retain their existing personal-owner model. Bound resources require analyst-or-higher membership.
- Database connections remain user-owned; this phase does not implement shared organization credentials.

## Limitations
- Binding is resource-level, not dataset-row-level; physical warehouse tables are not automatically provisioned into separate schemas per tenant.
- Existing queued jobs are checked at execution time, not only at queue time.
- Worker claim selection is still global; the worker authorizes each claimed job and records a failure for a denied run. Dedicated tenant queues and concurrency quotas are future work.
- No live MySQL, external database, multi-account, or scheduler integration test was run in this build environment.
