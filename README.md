# DESHCS-DATA-ANALYTICS-SYSTEM

Phase 9 of a hybrid AI data analytics platform by DESH COMPUTER SOLUTION. This release adds advanced statistical methods, diagnostics, saved results, and analysis history.

## Selected configuration
- Hybrid AI: local Python analysis first; optional cloud AI integration later.
- Server support: Laragon and WAMP (Apache + PHP + MySQL/MariaDB).
- Interface: dark theme.
- Backend: PHP + MySQLi.
- Analysis engine: Python 3.

## Requirements
- Apache with PHP 8.1+ (PHP 8.2+ recommended).
- MySQL 8+ or compatible MariaDB with InnoDB and JSON support.
- PHP extensions: mysqli, mbstring, json, fileinfo, openssl; cURL is required for optional Phase 8 AI requests.
- Python 3.10+ (3.11/3.12 recommended).

## Installation (Laragon)
1. Extract this folder to `C:\laragon\www\DESHCS-DATA-ANALYTICS-SYSTEM`.
2. Start Apache and MySQL from Laragon.
3. Import `database/schema.sql` using HeidiSQL or phpMyAdmin.
4. Check `config/database.php`; default Laragon root/no-password settings are shown.
5. Edit `config/app.php` if your virtual-host URL differs.
6. In Laragon, choose **Reload** to generate the `.test` virtual host, or configure Apache manually.
7. Open `http://deshcs-data-analytics-system.test/` (or `/register.php`) and create your first account.
8. Sign in and open the dashboard.

## Installation (WAMP)
1. Extract to `C:\wamp64\www\DESHCS-DATA-ANALYTICS-SYSTEM`.
2. Start WAMP services and ensure Apache and MySQL are green.
3. Import `database/schema.sql` in phpMyAdmin.
4. Update `config/database.php` with your MySQL username/password.
5. Set `base_url` in `config/app.php` to your local URL, for example `http://localhost/DESHCS-DATA-ANALYTICS-SYSTEM`.
6. Browse to `/register.php`, create an account, then sign in.

## Python environment
From the project root:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r python_engine\requirements.txt
python python_engine\main.py
```

The engine accepts one JSON object on stdin and returns JSON on stdout:

```powershell
'{"action":"health"}' | python python_engine\main.py
```

The PHP upload handler invokes the Python engine through `proc_open`. Set `config/python.php` `executable` to the absolute Python executable if Apache cannot find `python` on its PATH.

## Security notes
- Use a strong database password outside local development.
- Do not expose uploads, storage or reports directories directly; the included `.htaccess` denies access on Apache 2.4.
- Keep PHP `display_errors=Off` on any internet-facing deployment.
- Configure HTTPS, backups, upload validation, malware scanning, quotas and per-user access controls before production.
- The initial registration endpoint is intentionally open for local setup. Before public deployment, disable public registration or add administrator approval.
- Do not store cloud AI API keys in source files; use environment variables or a secrets manager.

## Phase 2–9 scope
Included: authenticated uploads up to 100 MB; CSV, TSV, TXT, XLSX, XLS, JSON, JSONL, NDJSON and XML support; per-user randomized file storage; bounded Python/pandas profiling; dataset listing, column summaries and previews; statistical and advanced analytics; local and optional consent-based AI assistants; downloadable reports; research projects and questions; saved visualizations; project membership records; and saved analysis history/results.

Phase 3 supports descriptive statistics, frequency tables, Pearson correlation, Welch independent-samples t-tests, chi-square independence tests, simple linear regression and one-way ANOVA. Sign in and open `analysis.php` to run an analysis on a ready dataset. Successful results are saved in Analysis History and can be viewed in tabular form or downloaded as Word, PDF, Excel or CSV. For t-tests and ANOVA, select the numeric outcome in X and the grouping variable in Group. For regression, select the predictor in X and outcome in Y. Statistical assumptions should be checked; correlation and regression do not establish causation.

Phase 4 adds data preparation that exports a cleaned copy without modifying the upload, predictive model evaluation, K-means segmentation, and time-series forecasting. Sign in and open `phase4.php`. Ensure PHP can use `proc_open` and write to `storage/phase4`; cleaned files are available only through the authenticated download endpoint. The forecast and cluster charts load Chart.js from its public CDN.

Phase 5 adds `phase5.php`, a local rule-based assistant that profiles a ready dataset, summarizes data quality and numeric variables, and suggests next analyses. It can generate HTML reports under `reports/generated/<user_id>/`; reports are accessed through the authenticated `report_download.php` route. The assistant does not call a remote AI service. Ensure the web server can write to `reports/generated` and PHP has `proc_open` enabled. The existing schema already has the `reports` table, so no database migration is required.

Not yet implemented: background job processing and application-wide enforcement of shared-project permissions. The Phase 8 member table records viewer/editor roles, but most earlier pages still enforce owner-only access.

## Phase 6 — Research & Business Intelligence

Open `phase6.php` for the workspace overview. `projects.php` lets you create and archive user-owned projects; `research.php` records questions, hypotheses, outcomes and predictors; and `visualizations.php` builds and saves bar, line, scatter and histogram charts from your ready datasets. Phase 6 uses the existing database tables, so no migration is required.

Visualization extraction runs locally and reads up to 5,000 rows. Chart previews use Chart.js from jsDelivr and need an internet connection. The stored research hypotheses are planning records; run the Phase 3 statistical methods separately to test them.

## Phase 8 — AI & Project Collaboration

Open `phase8.php` for the workspace. `ai_assistant.php` can send a research prompt to an administrator-configured OpenAI-compatible endpoint only when AI is enabled and the user confirms external transmission for that prompt. The prompt and response are stored in `ai_messages`; datasets are not attached automatically. AI is disabled by default.

To configure an optional provider, copy `.env.example` to `.env` in the project root and set `AI_ENABLED`, `AI_API_BASE_URL`, `AI_API_KEY` and `AI_MODEL`. Keep `.env` private; the project `.htaccess` denies direct access. PHP cURL must be enabled. Review the provider's data-handling terms before enabling AI, and do not submit confidential or identifying data.

Run `database/migrations/phase8.sql` once against `deshcs_data_analytics` to create project memberships. New installations also get this table from `database/schema.sql`. `project_sharing.php` lets project owners record viewer/editor memberships for existing accounts. These roles are not yet enforced across the application's older project, dataset, report and analysis routes, so membership does not grant broad access.

## Phase 7 — Reporting & Analysis History

Open `phase7.php` for recent reports and analysis-job history, or use `report_builder.php` to export selected project, research-question, dataset-profile and analysis-job metadata as PDF, DOCX or XLSX. Downloads are authenticated and restricted to reports owned by the signed-in user. Existing HTML reports from Phase 5 can also be downloaded from the reporting center.

Phase 7 uses existing database tables and Python packages. PHP must allow `exec`, and the web-server account needs write access to `reports/generated`. Report generation itself does not send data to an external AI provider.

## Phase 9 — Statistical Intelligence

Open `phase9.php` for automatic analysis suggestions, extended descriptives, Shapiro–Wilk and variance diagnostics, Mann–Whitney and Kruskal–Wallis tests, Spearman correlation, multiple-predictor OLS, damped-trend forecasts, and chi-square with Cramér's V. Runs are saved in `analysis_jobs` and `analysis_results`; applicable tests are also added to `statistical_tests`. Use `analysis_history.php` to review jobs and open their saved results. Phase 9 uses existing tables and dependencies; no migration is needed.

The analysis route accepts only ready datasets owned by the signed-in user and invokes Python with an argument array. Statistical assumptions, sample size and study design still require review. Forecast output is a point estimate without prediction intervals.

## Phase 10 — Machine Learning Studio

Open `ml_studio.php` to train supervised classification or regression models using Random Forest, Decision Tree or Gradient Boosting. The studio reports holdout metrics, confusion matrices and feature importance where available, and stores model artifacts under the protected `storage/models/` directory. See `docs/phase10.md` for training guidance and methodological limitations.

No database migration is required: `machine_learning_models` and `model_evaluations` already exist in the Phase 1 schema. Ensure the Python packages in `python_engine/requirements.txt` are installed for the interpreter configured by `config/python.php`, PHP `proc_open` is enabled, and the web-server account can write to `storage/models`.

## Phase 11 — AutoML and Batch Prediction

Open `auto_ml.php` to compare bounded classification and regression model searches using three-fold cross-validation and a separate holdout set. Saved models can be used for authenticated batch predictions through `model_predict.php`. See `docs/phase11.md` for workflow details and limitations. No database migration is required. PHP must have `proc_open` enabled, and the web-server account needs write access to `storage/models` and `storage/prediction_uploads`; both directories are protected from direct HTTP access.
## Phase 12 — Model Deployments

Open `deployments.php` to create and disable API deployments for ready models. Import `database/migrations/phase12.sql` once into the existing application database. The migration adds deployment credentials, prediction audit logs, and drift-baseline storage. The JSON prediction endpoint is `POST /api/predict.php`; see `docs/phase12.md` for request format and limits. Ensure the web server can write to `storage/api_requests`; request files are protected and removed after prediction.

## Phase 13 — Advanced Analytics Laboratory

Open `phase13.php` for CSV-based forecasting, permutation feature importance, baseline model comparison, and numeric drift screening. Uploads are limited to 15 MB, stored temporarily under protected `storage/phase13`, and deleted after processing. No database migration or new Python dependency is required. See `docs/phase13.md` for method limits and setup.

## Phase 14 — Enterprise Intelligence

Open `phase14.php` for automated CSV profiling, Isolation Forest anomaly screening, numeric and categorical drift checks, and holdout permutation feature importance. Uploads are limited to 20 MB, stored temporarily in protected `storage/phase14`, and deleted after processing. No database migration or additional Python dependency is required. See `docs/phase14.md` for limitations and setup.

## Phase 15 — Automated Analytics Pipeline

Open `phase15.php` for automated CSV profiling, duplicate removal, imputation, anomaly screening, and an optional Random Forest baseline model. Cleaned data is available through an authenticated one-time download; input and output files are stored in protected per-user storage. The original upload is not overwritten. No database migration or new dependency is required. See `docs/phase15.md`.

## Phase 16 — Executive BI Reports

Open `phase16.php` to generate PDF, Word, and Excel reports from a CSV dataset. Uploads are limited to 20 MB and source CSVs are removed after generation. Generated reports are stored in protected per-user job directories and can be downloaded only by the authenticated session that created them. No database migration or new dependency is required; see `docs/phase16.md`.

## Phase 17 — Interactive Executive Dashboards

Open `phase17.php` to upload a CSV, view dataset KPIs, and build a grouped count, sum, or average chart. Dashboards and source CSVs are isolated by signed-in user and stored in protected storage. No database migration or new Python dependency is required. See `docs/phase17.md` for limits and data handling.

## Phase 18 — Advanced Business Intelligence

Open `phase18.php` to create private, template-based BI workspaces with KPI cards, date filtering, period comparisons, category analysis, monthly trends, alerts, and Excel/PDF/CSV exports. Workspaces are stored per user under protected `storage/phase18`. No database migration is required. See `docs/phase18.md` for setup and limitations.

## Phase 19 — BI Workspace Sharing

Open `phase19.php` to share Phase 18 BI workspaces with active DESHCS accounts using viewer-only access. Owners can set expiry dates and revoke access; views and share actions are audited. Import `database/migrations/phase19.sql` once before use. See `docs/phase19.md` for permission details.

## Phase 20 — Scheduled Reporting

Open `phase20.php` to schedule PDF, Excel, or filtered CSV delivery from Phase 18 BI workspaces. Apply `database/migrations/phase20.sql` once. Configure SMTP privately in the untracked `config/notifications.php`, then schedule `phase20_worker.php` through Windows Task Scheduler. Reports and run history are user-scoped and stored in protected storage. See `docs/phase20.md` for setup and retry behavior.


## Phase 21 — Enterprise Data Integration

Open `phase21.php` to register MySQL/MariaDB, PostgreSQL, or SQL Server connections and run read-only analytics queries. Apply `database/migrations/phase21.sql` once. PHP needs OpenSSL and the matching PDO driver. Set a persistent `DESHCS_DB_VAULT_KEY` in the Apache environment; remote source hosts also require an exact entry in `DESHCS_DB_ALLOWED_HOSTS`. Use dedicated source accounts granted SELECT only. See `docs/phase21.md` for setup and security limits.

## Phase 22 — Enterprise ETL and Data Pipelines

Open `phase22.php` to define user-owned data pipelines between Phase 21 database connections. Apply `database/migrations/phase22.sql` after Phase 21, then run `php phase22_worker.php --limit=5` from Windows Task Scheduler or the command line. Pipelines append rows; repeated full runs may duplicate destination records. See `docs/phase22.md` for setup, mapping, permissions, and limitations.

## Phase 23 — Enterprise Warehouse Model Designer

Open `phase23.php` to define user-owned warehouse models, star/snowflake/custom schema labels, fact and dimension metadata, column types, SCD strategy labels, and lineage history. Apply `database/migrations/phase23.sql` after Phase 22. This phase records model metadata; it does not create physical warehouse tables or execute SCD history behavior. See `docs/phase23.md` for scope and security details.

## Phase 24 — Physical Data Warehouse Execution

Open `phase24.php` to create physical MySQL/MariaDB tables from Phase 23 models and load rows from Phase 21 source connections. Apply `database/migrations/phase24.sql` after Phases 21 and 23. Fact and SCD-none loads append rows; Type 1/2 dimensions update or version rows by natural key. Loads are capped at 10,000 rows per run. See `docs/phase24.md` for permissions and limitations.

## Phase 25 — Incremental Warehouse Automation

Open `phase25.php` to schedule watermark-based refreshes for Phase 23 warehouse objects using Phase 21 connections and Phase 24 loading. Apply `database/migrations/phase25.sql` after Phases 21–24. Schedule `php phase25_worker.php` every five minutes with Windows Task Scheduler; the CLI must have the same database settings and `DESHCS_DB_VAULT_KEY` as Apache. The worker processes up to 20 due jobs. See `docs/phase25.md` for watermark and concurrency limits.

## Phase 26 — Data Quality and Governance

Open `phase26.php` to create validation rules and assess JSON record batches. Apply `database/migrations/phase26.sql`. Runs save row-level issues and quality summaries; validation does not modify source records. Rules support required, unique, email, numeric, min/max, regex, and date checks. Batches are limited to 5,000 rows and 2 MB. See `docs/phase26.md` for rule semantics and limits.

## Phase 27 — Enterprise Metadata, Data Lineage and Governance

Open `phase27.php` to catalogue user-owned assets, document columns and sensitivity, manually map source-to-target lineage, maintain a business glossary, and review governance audit history. Apply `database/migrations/phase27.sql`. Classifications are descriptive metadata and do not enforce data access. See `docs/phase27.md` for the scope boundary.

## Phase 28 — Automated Metadata Discovery and Lineage

Open `phase28.php` to scan saved Phase 21 connections for schema metadata, update Phase 27 assets and column dictionaries, synchronize configured Phase 22/24/25 job lineage, search the catalogue, and export a CSV data dictionary. No migration is required; Phase 27 and the Phase 21/22/24/25 migrations must already be installed. Scans read metadata only, not business rows. SQL dependency recognition is best-effort; manually review inferred lineage. See `docs/phase28.md` for supported engines and limitations.

## Phase 29 — Governance and Privacy

Open `phase29.php` to review sensitive-column suggestions, record governance policies, preview masking, and manage access requests for Phase 27 metadata assets. Apply `database/migrations/phase29.sql` after Phase 27. Policies, masking previews and approvals are governance records; they do not automatically change database permissions or source data. See `docs/phase29.md` for details.

## Phase 30 — Security Enforcement

Open `phase30.php` to manage asset-scoped grants, review security events, create retention review rules, and preview data masking. Apply `database/migrations/phase30.sql` after Phase 29. Phase 29 access approvals and revocations synchronize to grants. Protected operations must call `p30_require_asset_permission()`; this reusable gate is not automatically applied to every existing page/API. Retention and masking remain manual and do not mutate stored data. See `docs/phase30.md`.

## Phase 31 — Security Operations and MFA

Open `phase31.php` to enable authenticator-based TOTP and review account security events. Phase 31 adds HMAC-fingerprinted login throttling and an MFA challenge after password verification. Apply `database/migrations/phase31.sql`. Configure a stable `DESHCS_SECURITY_KEY` for Apache/PHP; this local install uses an ignored, protected `config/security.local.php` fallback unless the environment variable is set. Preserve and securely back up the key or enrolled TOTP secrets cannot be decrypted. See `docs/phase31.md` for installation and recovery limitations.

## Phase 32 — Dataset Access Enforcement

Open `phase32.php` to share datasets with active DESHCS users and revoke access. Apply `database/migrations/phase32.sql` after Phases 27 and 30. Shared datasets appear in the recipient's dataset list; dataset profile access checks Phase 30 permissions and masks preview values for columns marked sensitive in Phase 27. Other analysis, export, model, report, and API routes still need their own authorization checks. See `docs/phase32.md` for integration boundaries.


## Phase 33 ? Security enforcement at data-consumption points

Open `phase33.php` to review route coverage. Dataset exports require Phase 30 `export` access, validate the stored file path, and apply configured sensitive-column masks. Analysis Studio and saved results enforce Phase 32 `read` permissions; report generation requires `export` and masks sensitive metadata for shared datasets. No migration is required; Phases 27, 30 and 32 must be installed. Direct export supports CSV, TSV and TXT source files. See `docs/phase33.md` for limits and coverage details.


## Phase 34 - Session and device security

Apply `database/migrations/phase34.sql` after Phase 31. Open `phase34.php` to generate one-time MFA recovery codes, review active sessions and revoke devices. Session revocation is enforced on the next request protected by `require_login()`. See `docs/phase34.md` for limits.


## Phase 35 - Security monitoring and incident response

Apply `database/migrations/phase35.sql` after Phases 30 and 34. Open `phase35.php` to review security incidents. Login and session flows record unfamiliar sign-ins, repeated password failures and session IP changes. Admin and super_admin roles can review incidents across accounts. Risk rules are heuristic and can produce false positives; they do not block logins or automatically disable accounts. See `docs/phase35.md` for rules and limits.


## Phase 36 - Notifications and temporary account protection

Apply `database/migrations/phase36.sql` after Phase 35. Open `phase36.php` to manage in-app/email alert preferences, view notifications and manage temporary protection. Email is disabled by default; copy `config/notifications.example.php` to the ignored `config/notifications.php` and add SMTP credentials. Run `php phase36_mail_worker.php` on a schedule to deliver queued email. Critical incidents can trigger a preference-controlled 15-minute protection. See `docs/phase36.md` for limits.


## Phase 37 - Enterprise administration

Apply `database/migrations/phase37.sql` after the earlier phase migrations. Admin and super_admin accounts can manage allowlisted platform settings, user status and roles, and organization/department directory records, and view health and job summaries at `phase37.php`. Create database backups with `php scripts/phase37_backup.php`; backups are stored under protected `storage/backups` and registered with SHA-256 metadata. `mysqldump` must be available on PATH or supplied as an argument. See `docs/phase37.md` for limitations and operations.


## Phase 38 - Organization tenants

Apply `database/migrations/phase38.sql` after Phase 37. Open `phase38.php` to manage organization memberships, departments, linked datasets and plan limits. New Phase 37 organizations receive their creator as owner and a default Starter trial plan. Tenant authorization helpers are in `app/phase38_tenants.php`; existing legacy dataset routes are not automatically tenant-isolated. See `docs/phase38.md` for integration boundaries.


## Phase 39 - Tenant dataset security

Apply database/migrations/phase39.sql after Phases 37 and 38. Tenant membership and plan status now gate dataset listing, profiles, analysis, export, report generation/download, and model prediction checks. New uploads can be linked to an organization with locked dataset/storage quota checks. Access decisions are recorded in phase39_tenant_access_events; legacy ETL, warehouse, visualization and some report routes still need tenant integration. See docs/phase39.md.


## Phase 40 - Tenant-aware ETL and warehouse execution

Apply database/migrations/phase40.sql after Phases 37-39. Open phase40.php to bind owned ETL pipelines and warehouse objects to an organization. Bound resources require analyst-level membership and an active organization plan at execution time; decisions are recorded in phase40_job_access_audit. Unbound resources keep their existing owner access. See docs/phase40.md for limits.


## Phase 41 - Centralized background job queue

Apply `database/migrations/phase41.sql` after Phases 37-40. Open `phase41.php` to enqueue owned ETL transfers and active warehouse automation jobs with priority and bounded retries. Start the CLI worker with `php scripts/phase41_worker.php --sleep=3 --worker=laragon-worker-1` (or use `--once` from Task Scheduler). Disable legacy ETL and warehouse automation workers for jobs routed through Phase 41 to prevent competing execution. The queue rechecks Phase 40 tenant access at execution time. See `docs/phase41.md` for worker and recovery limits.


## Phase 42 - Scheduling and recovery

Apply `database/migrations/phase42.sql` once after Phase 41. Open `phase42.php` to schedule existing ETL and warehouse automation jobs. Keep `php scripts/phase41_worker.php` running; it dispatches schedules, applies tenant queue limits and recovers stale leases. Scheduled ETL runs reset the existing transfer job for another execution. See `docs/phase42.md` for operational limits.


## Phase 43 - Local data intelligence

Open `phase43.php` to analyse private CSV uploads, view profiles and heuristic insights, request supported data-grounded answers, and review chart or illustrative SQL suggestions. Configure the Python executable in `config/python.php` and install the existing `python_engine/requirements.txt` dependencies. Uploads are kept under protected, ignored `storage/phase43` workspaces. No external LLM is used. See `docs/phase43.md` for supported questions and limits.


## Phase 44 - Conversational analytics

From a selected Phase 43 workspace, choose ?Open conversational analytics? or open `phase44.php?id=<workspace-id>`. The local Python query assistant supports bounded aggregations, simple filters, grouping, missing-value summaries, correlations and illustrative SQL previews. Conversation history is stored in the protected per-user Phase 43 workspace. No external AI provider is used and SQL is never executed. Phase 44 requires no schema changes; see `docs/phase44.md` for supported syntax and limits.


## Phase 45 - Predictive insights

Open `phase45.php?id=<workspace-id>` from a selected Phase 43 dataset workspace, or use its Predictive insights button. The local Python engine evaluates a row-order linear trend with chronological holdout metrics, projections, IQR outlier flags, numeric associations and recommendations. Results are saved within the existing protected workspace. It adds no database tables or external AI provider. See `docs/phase45.md` for assumptions and limits.


## Phase 46 - Interactive visualization dashboards

Open the Dashboard studio from a selected Phase 43 workspace, or visit `phase46.php?id=<workspace-id>`. Build and save up to six bar, line, doughnut, histogram, or scatter widgets from the workspace CSV; chart data is generated locally, and configurations remain inside the protected user workspace. This phase adds no database migration. Chart rendering uses Chart.js from jsDelivr, so the charts need access to that CDN. See `docs/phase46.md` for supported chart semantics and limits.


## Phase 47 - Dashboard design and reporting

Open Dashboard designer from a Phase 43 workspace or visit `phase47.php?id=<workspace-id>`. Build up to eight dashboard pages with KPI and chart widgets, page-wide filters, responsive layout, themes, and browser print-to-PDF. Settings are stored separately in the user's protected workspace; Phase 46 dashboards are retained. No database migration is required. See `docs/phase47.md` for supported filters and limitations.


## Phase 48 - Executive report generation

Open Generate reports from a Phase 43 workspace dashboard, or visit `phase48.php?id=<workspace-id>`. Generate branded PDF summaries and Excel workbooks with summary and source-data sheets. Downloads require sign-in and are served through `phase48_download.php`; generated files are stored in protected `storage/phase48`. To schedule generation, use `python scripts/phase48_scheduler.py --uid <user-id> --workspace <workspace-id> --title "Monthly Executive Report" --format both` with Windows Task Scheduler. Install the existing ReportLab and openpyxl dependencies in the Python environment configured for PHP. No database migration is required. See `docs/phase48.md` for details and limits.


## Phase 49 - Real-time event analytics

Open Real-time analytics from a Phase 43 workspace report view, or visit `phase49.php?id=<workspace-id>`. Authenticated, CSRF-protected HTTP requests can append batches of up to 50 numeric-metric events; the dashboard polls and displays aggregates. Event logs are stored under protected, ignored `storage/phase49` directories. No database migration is required. This is a local JSONL polling foundation, not a broker or WebSocket service. See `docs/phase49.md` for API details and limits.


## Phase 50 - Event-driven alert automation

Open Event automation from a Phase 49 workspace to configure threshold rules and review generated alerts. Run `python scripts/phase50_worker.py --uid <user-id> --workspace <workspace-id>` after events arrive or schedule it with Windows Task Scheduler. Rules, cursor state, alerts and dead letters are stored in protected, ignored `storage/phase50` files. No database migration is required. Run only one worker per user/workspace at a time. See `docs/phase50.md` for setup and delivery limitations.

### Phase 51: Real-time monitoring

Open Intelligent monitoring from a Phase 43 workspace to configure rolling metric windows, anomaly detection, event-type correlations and anomaly status. Run `python scripts/phase51_worker.py --uid <user-id> --workspace <workspace-id> --watch --interval 10` for continuous processing, or omit `--watch` for a scheduled pass. Monitoring data is held in protected, ignored `storage/phase51` files; no database migration or additional Python package is required. Only one worker per workspace should run at a time. See `docs/phase51.md` for configuration and limitations.

## Phase 52 - Partitioned event streaming

Open `phase52.php?id=<workspace-id>` from a Phase 43 workspace to publish events and inspect eight partition queues. The authenticated API is `api/phase52_broker.php`; consumers run with `python scripts/phase52_worker.py --uid <user-id> --workspace <workspace-id> --watch --interval 2`. Events and consumer state are stored in protected `storage/phase52` files. No database migration or additional Python package is required. This is a local/shared-filesystem broker foundation, not Kafka or a multi-host message bus. See `docs/phase52.md` for publishing, workers, replay and delivery limitations.
