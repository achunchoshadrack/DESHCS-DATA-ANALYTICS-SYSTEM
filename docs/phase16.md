# Phase 16 — Executive BI Reports

Adds authenticated CSV-to-report generation for PDF, DOCX and XLSX.

## Installation
1. Merge this phase into the existing Phase 15 project (do not replace the project with a clean install).
2. Confirm Python packages from `python_engine/requirements.txt` are installed.
3. Configure `config/python.php`; PHP `proc_open` must be enabled.
4. Ensure the PHP worker can write to `storage/phase16`.
5. Open `/phase16.php` while signed in.

No database migration is required. Uploads are limited to CSV and 20 MB; the engine additionally limits processing to 250,000 rows and 250 columns. The source CSV is deleted after report generation. Generated reports remain under per-user storage and downloads require the same authenticated session.

## Interpretation limits
This phase produces descriptive, rule-based interpretations and data-quality prompts. It does not claim causal discovery, statistical significance, forecasting, or generative-LLM reasoning. Review the source data and recommendations before making decisions.
