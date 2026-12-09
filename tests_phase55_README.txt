PHASE 55 - EXTERNAL MESSAGE BROKER INTEGRATION

Adds authenticated per-workspace Kafka and RabbitMQ broker profiles, AES-256-GCM encrypted credentials, connection testing, and an optional external broker consumer.

Optional Python dependencies:
  pip install cryptography kafka-python
  pip install pika

Configure DESHCS_DB_VAULT_KEY as the same random 64-character hexadecimal key used by Phase 21, in both the PHP web-server environment and the Python worker environment. Do not put the key in the project repository.

Kafka endpoints use host:port[,host:port]. RabbitMQ endpoints use amqp:// or amqps:// URLs without embedded credentials. The RabbitMQ consumer uses a durable queue named in the profile and binds it to the configured exchange/routing key.

Connection test:
  python scripts/phase55_broker_worker.py --uid USER_ID --workspace WORKSPACE_ID --broker-id BROKER_ID --topic TOPIC --test

Consume one batch:
  python scripts/phase55_broker_worker.py --uid USER_ID --workspace WORKSPACE_ID --broker-id BROKER_ID --topic TOPIC --group deshcs-analytics --once

Continuous consumer:
  python scripts/phase55_broker_worker.py --uid USER_ID --workspace WORKSPACE_ID --broker-id BROKER_ID --topic TOPIC --group deshcs-analytics

Consumed messages are appended to storage/phase55/USER_ID/WORKSPACE_ID/consumed/. The current worker is a reference integration consumer, not a fully managed production service. Configure broker ACLs, TLS certificates, firewall rules, queue retention, monitoring and process supervision before production deployment.

Publish one JSON object:
  python scripts/phase55_broker_worker.py --uid USER_ID --workspace WORKSPACE_ID --broker-id BROKER_ID --topic TOPIC --publish-file event.json
