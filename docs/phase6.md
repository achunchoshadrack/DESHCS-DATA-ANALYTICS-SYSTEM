# Phase 6 — Research and Business Intelligence Workspace

## Included
- User-owned research/business projects with archive support.
- Research questions, null/alternative hypotheses, outcome and predictor variable capture.
- Interactive chart builder for bar, line, scatter and histogram visualizations.
- Saved visualization configurations in the existing `visualizations` table.
- Phase 6 workspace landing page with project, question, chart, report and model counts.
- Python extraction helper for CSV, TSV, TXT, Excel and JSON/JSONL datasets.

## Database
The phase uses the existing `projects`, `research_questions`, `datasets`, `dataset_columns`, and `visualizations` tables in `database/schema.sql`. If your database predates these tables, import the current schema or apply the relevant `CREATE TABLE` definitions before use. Existing projects and research questions are scoped to the signed-in user through ownership checks.

## Setup
1. Copy the project folder into Laragon `www` or WAMP `www`.
2. Configure `config/database.php` and `config/python.php`.
3. Install `python -m pip install -r python_engine/requirements.txt`.
4. Sign in and open `phase6.php`.
5. Create a project, record a research question, and open Visualizations to build a chart.

## Notes and limitations
- Chart preview uses Chart.js from jsDelivr; an internet connection is needed for the chart rendering library. Data extraction runs locally in Python.
- The visualization extractor currently loads up to 5,000 rows and limits displayed category/point counts to keep browser rendering responsive.
- Phase 6 does not claim that recorded hypotheses have been statistically tested. Run the relevant Phase 3 analysis and interpret results against study design and assumptions.
- The existing AI assistant remains the local rule-based assistant from Phase 5; this phase does not silently transmit data to an external AI provider.
- Live MySQL/Laragon/WAMP browser integration must be verified on the target computer.
