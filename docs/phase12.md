# Phase 12 — Model deployment and lifecycle

Phase 12 extends Phase 11 with controlled HTTP prediction deployments.

## Features
- Create a deployment for a ready model owned by the signed-in user.
- Generate high-entropy bearer tokens. Only SHA-256 token hashes are stored; the raw token is displayed once.
- Enable/disable deployments without deleting their audit history.
- JSON prediction endpoint with ownership-backed deployment lookup, active-token checks, bounded request size (1 MiB) and row count (500), and protected artifact-path validation.
- Prediction request logs record success/failure, row count, request size and timestamp.
- Model deployment page summarizes request volume and successful calls.

## Installation
1. Back up your database and project folder.
2. Extract this Phase 12 package over the Phase 11 project (or use the complete extracted folder).
3. In phpMyAdmin, select the application database and import `database/migrations/phase12.sql` once.
4. Confirm `config/python.php` points to the same Python environment used for Phase 11 and that its dependencies are installed.
5. Ensure PHP has `proc_open` enabled and the web-server account can write to `storage/api_requests`.
6. Sign in, open **Model deployments**, select a ready model and create a deployment.

## API contract
`POST /api/predict.php`

Headers:
- `Authorization: Bearer dcs_live_<secret>`
- `Content-Type: application/json`

Body:
```json
{
  "rows": [
    {"age": 32, "income": 45000, "segment": "A"},
    {"age": 41, "income": 61000, "segment": "B"}
  ]
}
```

Each object must include every feature used by the selected model. Extra fields are ignored. A successful response contains `count` and `predictions`; classification models may also return confidence values. Do not send secrets or personal data unless authorized. Use HTTPS in production. Store tokens in a secret manager and rotate by disabling the old deployment and creating a new one.

## Important limitations
- This phase exposes synchronous prediction only; it is not a queue or high-throughput inference server.
- The endpoint accepts JSON objects, not CSV uploads or arbitrary model files.
- Logs are operational audit records, not feature-distribution drift detection. Statistical drift monitoring and automatic retraining are not claimed as implemented.
- Rate limiting should be added at the reverse proxy/API gateway before public high-volume use.
- Use only trusted server-created Joblib artifacts. Never allow API callers to upload or select artifact paths.
- API tokens are shown once. If lost, disable the deployment and create a replacement.
