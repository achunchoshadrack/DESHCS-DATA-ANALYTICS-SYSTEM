# Phase 38 — Enterprise Multi-Tenant Organization Management

## Included
- Organization memberships with owner, organization-admin, analyst, member and viewer roles.
- Backfill of Phase 37 organization creators as owners.
- Department assignment validation.
- Tenant dataset registry and explicit dataset linking.
- Per-organization Starter/Trial plan defaults and configurable user, dataset and storage quotas.
- Organization usage overview and audit events.
- Authorization helpers in `app/phase38_tenants.php`.

## Install
1. Back up the application and database.
2. Merge this package into the existing DESHCS project directory.
3. Apply `database/migrations/phase38.sql` after Phase 37.
4. Sign in and open `/phase38.php`.
5. A Phase 37 organization creator is automatically backfilled as its owner.
6. Organization owners/admins can add existing active platform users by email. The platform account must already exist.
7. Super administrators can configure plans and limits.

## Authorization integration
Use `p38_require_member($db, $organizationId, $userId, 'viewer')` before showing organization content. Use minimum roles `viewer`, `member`, `org_admin`, or `owner`. For tenant-linked datasets, call `p38_can_use_dataset($db, $datasetId, $userId, 'viewer')` before reading or exporting. These helpers are provided for module integration; legacy platform routes are not all tenant-filtered automatically in this phase.

## Important limitations
- This is a tenant membership and dataset association layer, not yet full hard isolation across every legacy route.
- Dataset linking does not copy files and does not automatically rewrite existing dataset permissions.
- User invitations require an existing active account; outbound invitation workflow is not implemented.
- Quotas are checked when adding members/linking datasets, but upload ingestion and every background job do not yet enforce storage limits.
- Plan records are operational limits only; no payment gateway or billing integration.
- Validate SQL migration and application behavior against a backup on the target Laragon/MySQL version before production.
