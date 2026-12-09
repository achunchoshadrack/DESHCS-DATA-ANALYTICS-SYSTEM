Phase 11 smoke-test procedure

1. Install python_engine/requirements.txt.
2. Generate or prepare a CSV with >=30 usable rows and a target with adequate class counts (classification) or numeric outcome (regression).
3. Run auto_ml.php while authenticated and select target/features.
4. Verify leaderboard, holdout metrics, saved model history and model artifact.
5. Click Use model, upload a CSV with all original predictor columns, and verify the downloaded prediction CSV.

Automated engine smoke tests executed during package creation:
- Classification with mixed numeric/categorical predictors.
- Regression with numeric predictors.
- Saved artifact reload and batch prediction output.
- Python compilation.
- PHP syntax checks and ZIP integrity.

These smoke tests do not replace live integration testing with the user's Laragon/WAMP and MySQL database.
