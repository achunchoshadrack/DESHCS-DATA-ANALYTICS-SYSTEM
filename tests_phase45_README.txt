Phase 45 tests:
python -m unittest discover -s tests/python -p "test_phase45.py" -v

Requires pandas and numpy. Tests cover forecasts, metrics, association discovery, default target selection, horizon limits, and insufficient/non-numeric data handling.
