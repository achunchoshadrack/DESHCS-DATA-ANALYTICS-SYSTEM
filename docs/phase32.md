# Phase 32 — Enterprise-wide Security Enforcement

## Scope

Phase 32 introduces a reusable authorization layer and integrates it with dataset sharing and dataset profile access.

### Delivered
- Maps a DESHCS dataset to a Phase 27 governance asset using `source_entity_type` and `source_entity_id`.
- Reuses Phase 30 permission grants with hierarchical `read`, `export`, `edit`, and `administer` levels.
- Adds dataset sharing and revocation UI at `phase32.php`.
- Lists datasets shared with the signed-in user in `datasets.php`.
- Enforces `read` permission in `dataset_view.php`.
- Masks preview values for shared users when the dataset's Phase 27 column dictionary marks those columns sensitive.
- Logs denied access, grants and revocations in the Phase 30 security event log.
- Exposes `p32_require_dataset()` and `p32_dataset_permission()` for integration by other protected routes.

## Installation
1. Back up the project and `deshcs_data_analytics` database.
2. Merge the Phase 32 files into the existing project.
3. Import `database/migrations/phase32.sql` once, after Phases 27, 30 and 31 migrations.
4. Sign in and open `phase32.php`.

## Permission API

```php
require_once __DIR__ . '/app/phase32_enforcement.php';
require_login();
p32_require_dataset(db(), $datasetId, (int) current_user()['id'], 'read');
// For an export operation, use 'export' instead of 'read'.
```

For generic Phase 27 assets, use `p30_require_asset_permission()` from `app/phase30_security.php`.

## Security boundaries
- Dataset profile access is enforced. This phase does not claim every analysis, model, report, API or export route has been migrated to the new gate.
- Masking currently applies to the dataset preview in `dataset_view.php`; every export/download endpoint must call the authorization and masking helpers before it can be considered protected.
- Only columns already classified in the Phase 27 dictionary are masked. Automatic discovery is not a substitute for classification review.
- Permission sharing requires the recipient to have an active DESHCS account.
- No live MySQL, browser, or Laragon integration test was available in the build environment.

## Validation checklist
- PHP syntax check across all project PHP files.
- Static helper checks for permission ranking, masking-mode mapping, and denied access paths.
- ZIP archive integrity check.
