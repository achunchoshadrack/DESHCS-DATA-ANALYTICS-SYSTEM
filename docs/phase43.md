# Phase 43 — Advanced AI Analytics & Automated Data Intelligence

Phase 43 introduces a local-first intelligence workspace at `phase43.php`. It analyses a private per-user CSV workspace, profiles columns, discovers missingness and duplicate records, reports strong numeric correlations with a non-causation warning, proposes a chart, creates an executive summary, and answers a bounded set of natural-language questions from the uploaded data.

## Install
1. Copy the Phase 43 project files over the existing installation.
2. Ensure Python and pandas are installed using `python -m pip install -r python_engine/requirements.txt`.
3. Configure `config/python.php` with the Python executable visible to Apache. Enable PHP `proc_open`.
4. Ensure Apache can write to `storage/phase43`; its contents must remain protected from direct web access.
5. Sign in and open `phase43.php`. Upload a CSV (maximum 20 MB).

## Supported question patterns
Ask for row counts, duplicate rows, missing cells, a column's average/mean, median, minimum, maximum, most frequent category, or column names. Answers are calculated from the uploaded data, not a general-purpose language model.

## SQL and AI provider scope
An optional SQL illustration may be shown for simple count/average/sum requests. It is never executed. Phase 43 does not connect to an external LLM, does not require an API key, and does not claim generative-AI reasoning. The local deterministic engine is a safe baseline; provider-backed natural-language reasoning is a later integration requiring explicit provider configuration and secret management.

## Limits
CSV only; 20 MB upload limit; first 250,000 rows; local heuristic insights; correlation is not causation; SQL output is illustrative only. No live MySQL or browser integration test was run as part of packaging.
