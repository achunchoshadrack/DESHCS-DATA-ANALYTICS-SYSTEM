Phase 52 automated checks
Run from project root:
  python -m unittest tests.python.test_phase52_broker -v
  python -m py_compile python_engine/phase52_broker.py scripts/phase52_worker.py
Phase 52 uses a local eight-partition JSONL broker abstraction. It is not Kafka/RabbitMQ and needs the PHP session/CSRF authentication for the publish API.
