Phase 41 queue helper tests:
php tests/php/phase41_queue_test.php

CLI worker:
php scripts/phase41_worker.php --once
php scripts/phase41_worker.php --sleep=3 --worker=laragon-worker-1

Apply database/migrations/phase41.sql before opening phase41.php or starting the worker.
