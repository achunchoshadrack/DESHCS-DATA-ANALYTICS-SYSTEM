PHASE 54 TESTS

Run from project root:
  python -m unittest discover -s tests/python -p "test_phase54_orchestrator.py" -v

Worker smoke test:
  python scripts/phase54_worker.py --uid USER_ID --workspace WORKSPACE_ID --once

Phase 54 introduces independent per-pipeline/per-partition offsets. Processing is at-least-once; downstream consumers should deduplicate using _phase54.pipeline_event_id.
