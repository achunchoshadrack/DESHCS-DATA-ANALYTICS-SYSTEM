"""Optional broker adapters. Install kafka-python or pika only when using the adapter."""
from __future__ import annotations
import json

class BrokerAdapter:
    def publish(self, topic: str, event: dict) -> None:
        raise NotImplementedError

class KafkaAdapter(BrokerAdapter):
    def __init__(self, bootstrap_servers: str, client_id: str = 'deshcs-phase53'):
        try: from kafka import KafkaProducer
        except ImportError as exc: raise RuntimeError('Install optional dependency kafka-python to enable Kafka') from exc
        self.producer = KafkaProducer(bootstrap_servers=[x.strip() for x in bootstrap_servers.split(',') if x.strip()], client_id=client_id, value_serializer=lambda v: json.dumps(v, allow_nan=False).encode('utf-8'))
    def publish(self, topic: str, event: dict) -> None:
        self.producer.send(topic, event).get(timeout=10)
    def close(self) -> None: self.producer.flush(); self.producer.close()

class RabbitMQAdapter(BrokerAdapter):
    def __init__(self, amqp_url: str):
        try: import pika
        except ImportError as exc: raise RuntimeError('Install optional dependency pika to enable RabbitMQ') from exc
        self.pika = pika
        self.connection = pika.BlockingConnection(pika.URLParameters(amqp_url))
        self.channel = self.connection.channel()
    def publish(self, topic: str, event: dict) -> None:
        self.channel.exchange_declare(exchange=topic, exchange_type='topic', durable=True)
        self.channel.basic_publish(exchange=topic, routing_key='events', body=json.dumps(event, allow_nan=False).encode('utf-8'), properties=self.pika.BasicProperties(delivery_mode=2, content_type='application/json'))
    def close(self) -> None: self.connection.close()
