# Phase 45 — Predictive Insights & Automated Analytical Recommendations

## Overview
Phase 45 adds a local-first predictive analysis workspace for CSV datasets already stored in a user's Phase 43 workspace. It provides a univariate linear trend model, chronological holdout validation, forecast projections, IQR outlier screening, numeric feature associations, and explainable recommendations.

## Access
Open `phase45.php?id=<24-character-workspace-id>` while signed in. The route resolves the dataset only beneath `storage/phase43/<current-user-id>/`, validates the workspace identifier, and never accepts a filesystem path from the browser.

## Installation
Extract the Phase 45 archive over the existing project, preserving directories. Ensure Python, pandas and numpy are installed and `proc_open` is enabled. Open Phase 43 and select a workspace, then use Phase 45 from the analytics navigation or open the URL above.

## Method
- Reads up to 250,000 rows from the workspace CSV.
- Uses the selected numeric column (or first numeric column) as the target.
- Splits valid target observations in original row order into training and holdout portions.
- Fits a one-variable least-squares linear trend; reports MAE, RMSE, R² when defined, and comparison with a training-mean baseline.
- Projects up to 30 subsequent row positions. Approximate bands are forecast ± 1.96 × holdout RMSE.
- Flags potential outliers with 1.5×IQR fences and reports Pearson associations for other numeric fields.
- Stores the latest result as `phase45_latest.json` inside the user's private Phase 43 workspace.

## Important limitations
This is a transparent statistical baseline, not a general AI model or causal inference system. Row order is used as a time proxy; meaningful trend forecasting requires chronologically ordered data. Holdout evaluation is not domain-specific backtesting. The forecast bands are not calibrated prediction intervals. Correlations do not establish causation. Outlier flags are review prompts and do not modify source data. No external AI provider is called and no API key is required. The web UI and live MySQL environment were not exercised by the automated test run.
