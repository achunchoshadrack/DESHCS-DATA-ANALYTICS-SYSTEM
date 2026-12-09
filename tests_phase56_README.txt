DESHCS DATA ANALYTICS SYSTEM — PHASE 56 TESTS

Run from the project root:
  python -m unittest discover -s tests/python -p "test_phase56_*.py" -v

Phase 56 tests cover route validation, scoped outbox enqueue, duplicate delivery IDs,
primary-to-fallback broker routing, exponential retry scheduling, dead-lettering,
manual dead-letter replay, and invalid workspace/event rejection.

External Kafka/RabbitMQ servers are not required for the unit tests.
