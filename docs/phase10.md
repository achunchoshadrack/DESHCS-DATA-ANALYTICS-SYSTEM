# Phase 10 — Professional Machine Learning Studio

## Features
- Supervised classification and regression training.
- Random Forest, Decision Tree and Gradient Boosting algorithms.
- Numeric median and categorical mode imputation; numeric scaling and one-hot encoding.
- Reproducible holdout split with configurable test fraction and seed.
- Classification accuracy, weighted precision/recall/F1, confusion matrix, classification report and binary ROC-AUC where calculable.
- Regression R-squared, MAE and RMSE.
- Feature-importance summaries when supported by the fitted estimator.
- Persisted model pipelines using joblib and saved evaluation metrics.
- User-owned datasets, model records and protected model-artifact directory.

## Install
1. Back up the existing Phase 9 files and database.
2. Extract this package over the existing project folder.
3. Install `pip install -r python_engine/requirements.txt` using the same Python executable configured in `config/python.php`.
4. Ensure PHP `proc_open` is enabled and `storage/models` is writable by the web-server account.
5. Sign in and open `ml_studio.php`.

No database migration is required: Phase 1 schema already defines `machine_learning_models` and `model_evaluations`.

## Training guidance
Choose a target that represents the outcome you want to predict. List predictors as comma-separated column names. Do not include the target, record identifiers, post-outcome fields, or information unavailable at prediction time. Numeric targets with 12 or fewer distinct values are inferred as classification; other numeric targets are regression. Non-numeric targets are classification. The engine requires at least 20 usable rows and at least two observations per class.

## Important limitations
- Evaluation is a single random holdout split, not nested or repeated cross-validation. For time-dependent data, a chronological split is preferable and should be added before production use.
- Feature importance is model-specific and does not establish causality.
- Models are persisted for audit/reproducibility, but this release does not expose a production prediction API or model-serving endpoint.
- Dataset files remain on the local server; no remote AI call is made by the ML engine.
- Test in your own Laragon/WAMP environment and validate model suitability before operational decisions.
