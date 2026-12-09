PHASE 23 MANUAL TEST CHECKLIST
1. Import database/migrations/phase23.sql after Phase 22 migration.
2. Sign in as User A; create a warehouse and add a dimension with valid JSON columns.
3. Add a fact object and choose a schema style.
4. Confirm inventory and lineage events appear after saves.
5. Sign in as User B; confirm User A's warehouses are not visible or editable.
6. Try an invalid identifier, duplicate column, unsupported SQL type, malformed JSON and invalid SCD value; each should be rejected.
7. Remove an object and confirm it disappears from the inventory.
Note: live MySQL/browser integration was not executed in the build environment.
