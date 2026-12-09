Phase 40 static checks
- Run: php tests/php/phase40_policy_test.php
- Run PHP lint across all PHP files.
- Apply database/migrations/phase40.sql only after a database backup and Phases 37-39.
- Live multi-tenant database tests are required before production deployment.
