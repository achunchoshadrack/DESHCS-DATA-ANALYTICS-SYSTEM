PHASE 27 MANUAL TEST CHECKLIST
1. Import database/migrations/phase27.sql.
2. Sign in and open phase27.php.
3. Register a source dataset and a destination table.
4. Add column metadata to each asset; test a personal/financial/credential sensitivity label.
5. Register a source-to-target lineage relationship and confirm it appears in the lineage map.
6. Add a glossary term and steward.
7. Confirm catalogue, columns, lineage, glossary and audit history are isolated per user.
8. Attempt invalid column identifiers, same-source/target lineage and cross-user asset IDs; these should be rejected.
9. Confirm a missing/invalid CSRF token blocks writes.
10. Test on a backed-up database before production use.
