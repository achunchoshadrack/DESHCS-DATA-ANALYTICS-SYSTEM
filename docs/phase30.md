# Phase 30 — Enterprise Security Enforcement

## Installation
Import `database/migrations/phase30.sql` after Phase 29. Merge the project files and open `phase30.php` while signed in.

## Permission model
Permissions are asset-scoped: `read < export < edit < administer`. Owners always have access. Active, non-expired grants authorize a grantee at or above the requested level. Phase 29 access approvals create a corresponding Phase 30 grant; revocation disables the linked grant.

Protected code should call:

```php
p30_require_asset_permission(db(), $assetId, (int) current_user()['id'], 'read');
```

Call the gate immediately before reading, exporting, changing or administering the asset. Do not trust UI visibility as authorization.

## Data protection
`p30_mask_cell()` and `p30_mask_csv_row()` provide explicit masking primitives. Export handlers must invoke them using approved column-to-mode mappings. The helper does not discover CSV headers or apply policy mappings automatically.

## Retention
Rules are metadata only. Evaluation updates a review timestamp; it never archives or deletes data. Destructive retention automation is deliberately not enabled in this phase.

## Security notes
Use least-privilege database credentials, HTTPS, protected backups, secret management and periodic access reviews. This application-level layer does not grant or revoke MySQL privileges.
