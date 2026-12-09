# Phase 13 — Advanced AI Intelligence

Phase 13 adds a protected, authenticated workspace at `phase13.php` and a Python engine at `python_engine/phase13_engine.py`.

## Features

- **Time-series forecasting:** daily resampling and Holt-Winters damped-trend exponential smoothing; optional additive seasonality when the supplied seasonal period has at least two full cycles. Forecast horizon is limited to 120 periods.
- **Explainability:** holdout permutation feature importance using an Extra Trees baseline model. This is a model-agnostic feature reliance diagnostic, not SHAP and not a causal explanation.
- **Retraining comparison:** compares Random Forest and Extra Trees candidates on a reproducible holdout split. It reports metrics and a suggested candidate but never replaces a deployed model automatically.
- **Data drift:** calculates numeric-feature Population Stability Index (PSI) between baseline and current CSV samples. Categorical drift and prediction-quality drift are not covered in this release.

## Installation

1. Extract the Phase 13 ZIP over a backup copy of your Phase 12 project.
2. No database migration is required.
3. Install the existing dependencies: `pip install -r python_engine\\requirements.txt`.
4. Confirm `config/python.php` points to the Python executable available to Apache/PHP.
5. Enable PHP `proc_open` and grant the web-server account write access to `storage/phase13`.
6. Open `http://deshcs-data-analytics-system.test/phase13.php`.

## Input and security

The workspace accepts CSV only, with a 15 MB per-file limit. Uploaded samples are placed in `storage/phase13`, which is denied direct HTTP access, and deleted after the Python process completes. The workspace requires login and CSRF validation. The Python process is invoked with an argument array rather than a shell command string.

## Interpretation limits

- Forecast intervals are approximate residual-based bands, not calibrated prediction intervals. The engine assumes daily data and daily resampling; irregular, monthly, weekly, event-driven, or business-calendar data may need a different frequency strategy.
- PSI thresholds (<0.10, 0.10–0.25, >=0.25) are screening heuristics, not universal decision rules. Compare representative samples and investigate data quality before acting.
- Permutation importance can be misleading with correlated predictors and small samples. It measures predictive reliance on a held-out sample, not causation.
- The retraining comparison uses a random holdout split. It is not suitable for time series, grouped observations, or leakage-prone datasets without adapting the validation design.
- Neural-network frameworks, XGBoost, LightGBM, CatBoost and SHAP are not included as mandatory dependencies in this phase.

## Manual checks

- Run each of the four modes using representative CSV files.
- Confirm the temporary files disappear from `storage/phase13` after each run.
- Confirm unauthenticated access redirects to login and invalid CSRF tokens are rejected.
- Verify the configured Python executable is accessible to the web-server process.
