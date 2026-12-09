PHASE 32 — TEST CHECKLIST

1. Import database/migrations/phase32.sql after Phases 27, 30 and 31.
2. Sign in as dataset owner and open phase32.php.
3. Grant read access to a second active DESHCS account.
4. Sign in as recipient: dataset appears in Datasets and dataset_view.php opens.
5. Confirm a column classified as personal/financial/health/credential in Phase 27 is masked in the shared preview.
6. Confirm recipient cannot open the dataset after owner revokes access.
7. Confirm owner retains access regardless of grants.
8. Confirm expired permission is rejected.
9. Review Phase 30 security events for grant, revoke and denied-access events.
10. Test export permissions only after the specific export endpoint is integrated with p32_require_dataset(..., 'export').

Build checks do not replace these live database/browser tests.
