# Phase 11 — Automated Machine Learning and Model Prediction

## Included

- Bounded AutoML search for classification and regression.
- Candidate pipelines: Logistic Regression / Ridge Regression, Random Forest, Extra Trees and Gradient Boosting.
- Numeric median imputation and scaling; categorical most-frequent imputation and one-hot encoding.
- Three-fold stratified or ordinary cross-validation, with randomized parameter search (1–6 iterations per candidate).
- Separate holdout evaluation and a cross-validation leaderboard.
- Saved fitted preprocessing/model pipelines (`joblib`) in protected `storage/models`.
- Authenticated batch prediction using a saved model and CSV, TSV, Excel or JSON input; downloadable CSV predictions.

## Installation

1. Back up the Phase 10 application folder and database.
2. Extract Phase 11 over the existing project, preserving `.env`, database settings, uploaded data and model artifacts.
3. Install dependencies: `pip install -r python_engine/requirements.txt`.
4. Ensure PHP `proc_open` is enabled and `config/python.php` points to the Python executable with pandas, NumPy and scikit-learn installed.
5. Ensure `storage/models` and `storage/prediction_uploads` are writable by the web server. Keep both directories inaccessible over HTTP; the included `.htaccess` denies access under Apache.
6. Open `auto_ml.php` from the authenticated application.

No database migration is required. Phase 11 reuses `machine_learning_models` and `model_evaluations`.

## Use

1. Choose a ready dataset.
2. Select the target column and comma-separated predictor columns.
3. Exclude the target, identifiers, post-outcome fields and any variables unavailable at prediction time.
4. Choose a holdout fraction and run the search.
5. Review cross-validation scores and holdout metrics. Use `Use model` to upload a new dataset with the same feature columns and download predictions.

## Method and limitations

- The task type is inferred heuristically from target cardinality and dtype. Verify the inferred classification/regression task before relying on results; numeric codes can be misclassified as categories and high-cardinality categorical targets may need recoding.
- Classification search optimizes weighted F1; regression search optimizes negative RMSE. Candidate models are compared on the same training split and 3-fold CV. The holdout set is kept separate from parameter search.
- This is a bounded baseline AutoML implementation, not a guarantee of the globally best model. It does not yet perform nested CV, time-aware validation, advanced feature engineering, calibration, fairness analysis, drift monitoring or automated leakage detection.
- For time-series data, do not use random holdout/CV; use a time-ordered validation design. For grouped/repeated observations, use group-aware validation.
- Predictions are not causal conclusions. Review data quality, class balance, metric suitability and domain constraints before operational use.
- Training and prediction run locally through Python. Uploaded prediction files are temporary and removed after processing. Prediction uploads are limited to 20 MB.
- `joblib` artifacts must only be loaded from trusted, server-controlled storage. Do not permit users to upload arbitrary serialized model files.

## Troubleshooting

- `Could not start Python`: check `config/python.php`, PHP `proc_open`, and the Apache service account PATH.
- Missing package: activate the same Python environment configured in `config/python.php`, then reinstall requirements.
- Too few rows/classes: provide at least 30 usable target rows; each classification class needs at least 3 rows for 3-fold CV.
- Missing prediction columns: include every predictor used at training time, preserving the exact column names.
- Permission errors: grant the Apache account write access to `storage/models` and `storage/prediction_uploads`, but do not expose these directories publicly.
