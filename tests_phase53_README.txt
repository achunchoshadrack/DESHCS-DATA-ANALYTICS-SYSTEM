PHASE 53 TESTS

Run from the project root:
  python -m unittest discover -s tests/python -p "test_phase53_stream.py" -v

The tests cover schema validation, deterministic transformations, event-time tumbling windows, retry backoff, dead-letter replay/audit, retention dry-run/commit with offset reset, and consumer lag status.

For PHP syntax validation, run:
  php -l phase53.php
  php -l api/phase53_stream_admin.php

Operational caution: stop all Phase 52 publishers/workers and back up storage/phase52 before committing retention compaction.
