PHASE 20 TEST CHECKLIST
1. Run php -l on phase20.php, phase20_worker.php, phase20_download.php and app/phase20_mailer.php.
2. Apply database/migrations/phase20.sql in a test database.
3. Create a Phase 18 workspace and a daily/weekly/monthly schedule; verify next_run_at and recipients.
4. Configure test SMTP credentials and run `php phase20_worker.php` after setting next_run_at to the past.
5. Verify PDF/XLSX/CSV attachment delivery, run status, report download ownership, pause/resume and delete behavior.
6. Simulate SMTP failure and confirm 10-minute retry and pause after three consecutive failures.
7. Verify HTTP requests to phase20_worker.php are rejected and storage/phase20 files are not directly accessible.
Live SMTP and MySQL delivery tests require the user's own server and credentials; they are not claimed as completed by the package builder.
