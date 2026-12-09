PHASE 58 TESTS
Run from project root:
  python -m unittest tests.python.test_phase58_self_healing -v
  python -m unittest discover -s tests/python -p "test_phase*.py" -v
Worker:
  python scripts/phase58_incident_worker.py --uid USER_ID --workspace WORKSPACE_ID --once
  python scripts/phase58_incident_worker.py --uid USER_ID --workspace WORKSPACE_ID --interval 15
Dashboard:
  http://deshcs-data-analytics-system.test/phase58.php?id=WORKSPACE_ID
