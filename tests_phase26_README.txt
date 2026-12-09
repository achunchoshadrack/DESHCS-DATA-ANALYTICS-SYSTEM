PHASE 26 MANUAL TEST CHECKLIST
1. Import database/migrations/phase26.sql.
2. Sign in and open phase26.php.
3. Add required rule for customer_id (error).
4. Add unique rule for customer_id (error).
5. Add email rule for email (warning).
6. Submit a JSON array with one missing ID, one repeated ID and one invalid email.
7. Confirm rows with error issues fail, warning-only issues do not fail, and all issues are stored.
8. Confirm run summary and quality score appear in history.
9. Sign in as a different user and confirm their rules/runs are isolated.
10. Test invalid JSON, invalid regex, invalid identifiers and >5,000 rows.
