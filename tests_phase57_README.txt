PHASE 57 TESTS

Run from the project root:
  python -m unittest tests.python.test_phase57_observability -v

Run observability worker once:
  python scripts/phase57_observability_worker.py --uid USER_ID --workspace WORKSPACE_ID --once

Dashboard:
  http://deshcs-data-analytics-system.test/phase57.php?id=WORKSPACE_ID

Broker health records are written by calling record_broker_health() from a trusted server-side integration.
