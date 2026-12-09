PHASE 13 SMOKE TESTS

Python compilation:
  python -m py_compile python_engine\phase13_engine.py

Forecast:
  python python_engine\phase13_engine.py --file sample_timeseries.csv --mode forecast --date date --target sales --horizon 12 --seasonal-period 7

Explainability:
  python python_engine\phase13_engine.py --file sample.csv --mode explain --target target --features age,income,region

Candidate comparison:
  python python_engine\phase13_engine.py --file sample.csv --mode compare --target target --features age,income,region

Drift:
  python python_engine\phase13_engine.py --file baseline.csv --mode drift --baseline baseline.csv --current current.csv

Each command prints JSON. Use CSV files with headers. See docs/phase13.md for assumptions and limitations.
