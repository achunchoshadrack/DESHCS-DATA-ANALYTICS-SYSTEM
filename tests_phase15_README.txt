Phase 15 smoke tests
1. python python_engine/phase15_engine.py --file SAMPLE.csv --cleaned-out storage/phase15/test_clean.csv
2. Repeat with --target TARGET_COLUMN for baseline modelling.
3. Confirm duplicate removal, missing-value handling and JSON success output.
4. Test phase15.php and authenticated phase15_download.php in Laragon/WAMP.
5. Delete test artifacts after verification.
