Phase 50 validation
===================
Run from the project root:
  python -m unittest tests.python.test_phase50_processor tests.python.test_phase49_stream tests.python.test_phase48_reporting -v
  python -m py_compile python_engine/phase50_processor.py scripts/phase50_worker.py
  Get-ChildItem -Recurse -Filter *.php | ForEach-Object { php -l $_.FullName }

Phase 50 tests cover threshold alert creation, event-type mismatch, disabled rules,
cursor/idempotency behavior, and dead-letter isolation for malformed events.
