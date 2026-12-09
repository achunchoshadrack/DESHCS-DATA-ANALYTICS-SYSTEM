# Phase 14 — Enterprise AI Automation and Intelligent Analytics

## Features
- Automated CSV profiling: inferred types, missingness, unique counts, numeric summaries, duplicate rows and rule-based cleaning/modeling recommendations.
- Isolation Forest anomaly screening with configurable expected anomaly fraction.
- Mixed-type drift screening: Population Stability Index (PSI) for numeric features and total-variation distance for categorical features.
- Holdout permutation feature importance for classification and regression.
- Authenticated PHP workspace at `phase14.php`; uploaded CSVs are held temporarily in `storage/phase14` and removed after processing.

## Installation
1. Extract the Phase 14 package over a backup copy of the existing project.
2. No database migration is required.
3. Install `python_engine/requirements.txt` in the Python environment configured in `config/python.php`.
4. Ensure PHP `proc_open` is enabled and the web server can write to `storage/phase14`.
5. Open `phase14.php` after logging in.

## Data and security notes
- CSV only, maximum 20 MB per uploaded file.
- The PHP workspace requires an authenticated session and CSRF token.
- Uploaded files receive random server-side names, are not directly served, and are deleted after processing.
- Python is invoked with an argument array (not a shell command string).
- This phase does not add database tables or persist uploaded raw data.

## Method limitations
- Type inference and recommendations are heuristics; validate business meaning, units and leakage.
- Isolation Forest flags unusual rows, not confirmed fraud or errors. Its contamination value is an expected fraction, not a measured truth rate.
- Numeric PSI and categorical total-variation distance are screening metrics; sample selection and binning affect results.
- Permutation importance indicates predictive reliance on a holdout sample, not causation or fairness.
- SHAP is not computed in this phase. It remains optional future integration; the report explicitly labels the current method.
- Model training requires enough labelled rows and may fail on extremely imbalanced or high-cardinality datasets.

## Verification
Run `python_engine/test_phase14.py` with the configured Python environment. Run `php -l phase14.php` and `php -l app/views/dashboard.php`. Full browser/MySQL integration must be verified on the target Laragon/WAMP host.
