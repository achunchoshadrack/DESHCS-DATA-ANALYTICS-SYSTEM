# Phase 55 — Production-Grade External Message Broker Integration

## Scope

Phase 55 adds optional Kafka and RabbitMQ integration without replacing the local Phase 52 broker. Broker profiles are scoped to the authenticated user and Phase 43 workspace. PHP encrypts credentials using AES-256-GCM with the Phase 21 vault key (`DESHCS_DB_VAULT_KEY`) and AAD `DESHCS-PHASE55`. Python decrypts the same format using `cryptography`.

## Features

- Kafka bootstrap server profiles and SASL protocol/mechanism settings.
- RabbitMQ AMQP/AMQPS endpoints, durable exchange publishing and durable queue consumption.
- Encrypted broker credentials; API never returns the stored secret.
- CSRF-protected profile create/update/delete API.
- CLI connection test and consumer worker.
- Per-workspace consumed-message JSONL output.

## Install optional clients

```powershell
pip install cryptography kafka-python pika
```

Only install the client required by the configured broker. Set `DESHCS_DB_VAULT_KEY` to the same 64-character hexadecimal secret used by Phase 21 in both PHP and Python environments. Never commit this key or broker credentials.

## CLI

```powershell
python scripts/phase55_broker_worker.py --uid USER_ID --workspace WORKSPACE_ID --broker-id BROKER_ID --topic TOPIC --test
python scripts/phase55_broker_worker.py --uid USER_ID --workspace WORKSPACE_ID --broker-id BROKER_ID --topic TOPIC --group deshcs-analytics --once
```

Omit `--once` for a continuous consumer. The consumer stores received JSON messages in `storage/phase55/USER_ID/WORKSPACE_ID/consumed/`.

## Security and operational boundaries

- Use TLS (`SASL_SSL` or `SSL` for Kafka, `amqps://` for RabbitMQ) in production.
- Apply least-privilege broker ACLs and network firewall restrictions.
- Do not expose broker endpoints or credentials to browsers or client-side JavaScript.
- The current API stores connection profiles; it does not execute outbound broker connections from PHP requests.
- The CLI worker is a reference consumer. It does not yet provide a managed supervisor, distributed health registry, exactly-once integration with the Phase 52 local broker, or automatic broker provisioning.
- Kafka and RabbitMQ services were not available for live integration testing in this build.

## Publish a JSON event

Create a UTF-8 JSON object file and run:

```powershell
python scripts/phase55_broker_worker.py --uid USER_ID --workspace WORKSPACE_ID --broker-id BROKER_ID --topic TOPIC --publish-file event.json
```

The `--topic` value is the Kafka topic or RabbitMQ exchange name. For RabbitMQ, the configured routing key is used.
