Phase 48 tests
Run: python -m unittest discover -s tests/python -p 'test_phase48_reporting.py' -v
Run PHP syntax checks across the project with: Get-ChildItem -Recurse -Filter *.php | ForEach-Object { php -l $_.FullName }
