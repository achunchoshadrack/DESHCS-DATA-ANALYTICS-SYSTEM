# Phase 9 — Advanced Statistical Intelligence

## Included
- Dataset-aware automatic analysis suggestions based on numeric and low-cardinality columns.
- Extended numeric descriptive statistics (quartiles, spread, skewness and kurtosis).
- Shapiro–Wilk normality test (sample capped at 5,000 observations).
- Shapiro–Wilk and median-centred Levene diagnostics.
- Mann–Whitney U and Kruskal–Wallis independent-group tests.
- Spearman rank correlation.
- Multiple-predictor ordinary least squares with coefficient confidence intervals, adjusted R-squared, residual Shapiro check, Breusch–Pagan test, Durbin–Watson statistic and VIF estimates.
- Damped-trend exponential-smoothing forecasts (up to 36 periods).
- Chi-square test with Cramér's V and expected-cell warning.
- Each successful run is recorded in `analysis_jobs` and `analysis_results`; p-value procedures are also recorded in `statistical_tests`.

## Installation
1. Back up the existing Phase 8 folder and database.
2. Extract the Phase 9 package over the existing application folder. Keep `config/database.php` or `database.local.php`, `.env`, and `storage/` data.
3. Ensure Python dependencies are installed: `pip install -r python_engine/requirements.txt`.
4. Ensure PHP `proc_open` is enabled and `config/python.php` points to a working Python executable.
5. Sign in and open `phase9.php`.

No database migration is required: Phase 9 writes to the existing `analysis_jobs`, `analysis_results`, and `statistical_tests` tables.

## Statistical cautions
- Automatic suggestions are based on inferred types and cardinality, not a complete understanding of research design.
- P-values do not measure effect size or practical importance. Interpret alongside confidence intervals, effect sizes, sample size, missingness, independence and domain knowledge.
- Mann–Whitney and Kruskal–Wallis compare rank distributions; they are not automatically tests of medians unless distribution shapes are comparable.
- OLS diagnostics are screening aids and do not prove assumptions. VIF may be unstable for collinear or singular predictor matrices.
- The forecasting page provides point forecasts only, not prediction intervals, and currently labels future periods as daily when a date column is supplied. It does not infer the true sampling frequency or seasonality.
- No causal inference is claimed. Validate the model and study design before publication or operational decisions.

## Security and boundaries
- The analysis page lists and accepts only ready datasets owned by the signed-in user.
- Dataset paths are resolved and constrained to the application's `uploads/datasets/` directory before execution.
- Python is invoked with an argument array rather than shell-concatenated user input.
- Existing collaboration roles from Phase 8 are not yet enforced consistently across every legacy analysis/report page. Phase 9 currently analyzes the signed-in user's own datasets only.

## Testing
Run `python tests/python/test_phase9.py` from the project root. PHP syntax can be checked with `php -l phase9.php` and `php -l app/views/dashboard.php`.
