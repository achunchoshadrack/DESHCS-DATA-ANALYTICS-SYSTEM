# Phase 15 — Automated Analytics Pipeline

## Features
- CSV profiling: dimensions, missing values, duplicates and numeric summaries.
- Conservative cleaning export: remove exact duplicates; numeric median imputation; categorical mode imputation (or `Unknown`).
- Isolation Forest anomaly screening; flags are not automatically deleted.
- Optional Random Forest baseline classification/regression when a target is supplied.
- Actionable data-quality recommendations and explicit limitations.

## Installation
1. Extract the Phase 15 archive over a backed-up Phase 14 project.
2. Install `python_engine/requirements.txt` in the Python environment configured in `config/python.php`.
3. Ensure PHP `proc_open` is enabled and the web server can write to `storage/phase15`.
4. Sign in and open `/phase15.php`.
5. Upload CSV (20 MB maximum); optional target column enables baseline predictive modelling.

No database migration is required. Outputs are stored under user-specific protected storage. The cleaned download is authenticated and owner-scoped.

## Important limitations
Target task inference is heuristic (numeric target with <=20 distinct values is treated as classification). Random holdout is not suitable for time-series, grouped or repeated-measure data. Imputation assumptions must be reviewed. The baseline model is not an AutoML search and does not establish causality or production readiness. The input is CSV only.
