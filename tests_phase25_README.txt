PHASE 25 VALIDATION CHECKLIST
- PHP syntax: run `find . -name "*.php" -print0 | xargs -0 -n1 php -l`.
- Python regression suite: run `python -m pytest tests/python` if pytest and dependencies are installed.
- Guard tests: `php -r 'require "app/phase21_database.php"; require "app/phase24_warehouse.php"; require "app/phase25_automation.php"; p25_ident("updated_at"); try { p25_ident("bad-name"); exit(1); } catch (Throwable $e) {} echo "ok\n";'`
- Integration: import `database/migrations/phase25.sql`; create a test model and Phase21 source/destination connections; test initial, incremental, failed, paused and SCD refreshes.
- CLI: run `php phase25_worker.php` and confirm only due active jobs are attempted.
- Production acceptance requires testing the configured PDO drivers, MySQL DDL, target schema, Windows Task Scheduler and vault-key environment.
