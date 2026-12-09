# Phase 4 — Advanced analytics

## Included modules
- Data preparation: preserve or remove missing values, drop rows containing missing values, impute numeric values with mean/median, impute all columns with mode, and remove duplicate records. Output is a new CSV; the source is never overwritten.
- Predictive modelling: automatic classification/regression selection from the target type, train/test split, and test-set metrics.
- K-means segmentation: mixed numeric/categorical feature support with scaling and one-hot encoding.
- Time-series forecasting: additive-trend exponential smoothing with a user-selected date, numeric target and horizon (1–36 periods).
- Interactive Chart.js visual summaries for forecasts and cluster sizes.

## Setup
Install `python_engine/requirements.txt`, configure `config/python.php`, enable PHP `proc_open`, and ensure `storage/phase4` is writable by the web server. Sign in and visit `phase4.php`.

## Notes and limitations
Forecasting currently uses a simple trend model without automatic seasonal-period detection. Predictive models use a single randomized holdout and are intended as an initial baseline, not production deployment. Review leakage, missingness, class imbalance, assumptions and out-of-sample performance. Chart.js is loaded from its public CDN; an offline deployment should vendor a local copy.
