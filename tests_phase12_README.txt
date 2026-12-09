PHASE 12 TEST CHECKLIST
1. Import database/migrations/phase12.sql into the existing Phase 11 database.
2. Sign in and create a deployment for a ready AutoML model.
3. Confirm the token is displayed once and a SHA-256 hash (not raw token) is stored in model_deployments.
4. POST a valid JSON rows array to /api/predict.php with Authorization: Bearer <token>.
5. Confirm predictions are returned and model_prediction_logs records success.
6. Disable the deployment and confirm the same token returns HTTP 401.
7. Try missing features, malformed JSON, >500 rows, and >1 MiB payload; confirm safe rejection.
8. Confirm a token belonging to another user cannot be managed from this account.
