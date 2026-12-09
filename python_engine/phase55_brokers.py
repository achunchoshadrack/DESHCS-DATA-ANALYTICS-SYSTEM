"""Optional Kafka/RabbitMQ integration for DESHCS Phase 55.

Broker secrets are stored by PHP as base64(nonce || tag || AES-256-GCM ciphertext).
The key is SHA-256(DESHCS_SECURITY_KEY), matching Phase 21's key derivation.
"""
from __future__ import annotations
import argparse, base64, hashlib, json, os, time
from pathlib import Path
from typing import Any

class BrokerError(RuntimeError): pass

def decrypt_secret(value: str, security_key: str | None = None) -> str:
    key = security_key or os.environ.get('DESHCS_DB_VAULT_KEY', '')
    if len(key) != 64 or any(c not in '0123456789abcdefABCDEF' for c in key): raise BrokerError('Set DESHCS_DB_VAULT_KEY to the same 64-character hexadecimal vault key used by Phase 21.')
    try:
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
    except ImportError as exc: raise BrokerError('Install optional dependency cryptography to decrypt broker credentials.') from exc
    try:
        raw = base64.b64decode(value, validate=True)
        if len(raw) < 29: raise ValueError('short secret')
        return AESGCM(bytes.fromhex(key)).decrypt(raw[:12], raw[28:]+raw[12:28], b'DESHCS-PHASE55').decode()
    except Exception as exc: raise BrokerError('Broker credential could not be decrypted. Check DESHCS_SECURITY_KEY and stored configuration.') from exc

def _profile(root: Path, uid: int, workspace: str, broker_id: str) -> dict[str, Any]:
    if uid <= 0 or not workspace.isalnum() or len(workspace) != 24 or any(c not in '0123456789abcdef' for c in workspace): raise BrokerError('Invalid workspace scope.')
    if not broker_id.isalnum() or len(broker_id) != 16 or any(c not in '0123456789abcdef' for c in broker_id): raise BrokerError('Invalid broker profile ID.')
    path = root / 'storage' / 'phase55' / str(uid) / workspace / 'brokers.json'
    try: data = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError): raise BrokerError('Broker registry not found.')
    for p in data.get('brokers', []):
        if p.get('id') == broker_id and p.get('enabled', True): return p
    raise BrokerError('Enabled broker profile not found.')

def _connect(profile: dict[str, Any], security_key: str | None = None):
    kind = profile.get('type')
    secret = decrypt_secret(profile.get('secret', ''), security_key) if profile.get('secret') else ''
    if kind == 'kafka':
        try: from kafka import KafkaProducer
        except ImportError as exc: raise BrokerError('Install kafka-python to use Kafka: pip install kafka-python') from exc
        servers = [x.strip() for x in profile.get('endpoint', '').split(',') if x.strip()]
        if not servers: raise BrokerError('Kafka bootstrap servers are required.')
        kwargs: dict[str, Any] = {'bootstrap_servers': servers, 'client_id': 'deshcs-phase55', 'request_timeout_ms': 10000, 'api_version_auto_timeout_ms': 10000}
        if profile.get('security_protocol') in ('SASL_SSL','SASL_PLAINTEXT'):
            kwargs.update(security_protocol=profile['security_protocol'], sasl_mechanism=profile.get('sasl_mechanism','PLAIN'), sasl_plain_username=profile.get('username',''), sasl_plain_password=secret)
        elif profile.get('security_protocol') == 'SSL': kwargs['security_protocol'] = 'SSL'
        return KafkaProducer(**kwargs)
    if kind == 'rabbitmq':
        try: import pika
        except ImportError as exc: raise BrokerError('Install pika to use RabbitMQ: pip install pika') from exc
        url = profile.get('endpoint','')
        if secret:
            from urllib.parse import urlsplit, urlunsplit, quote
            u=urlsplit(url)
            if u.scheme not in ('amqp','amqps'): raise BrokerError('RabbitMQ endpoint must use amqp:// or amqps://.')
            netloc=(quote(profile.get('username',''),safe='')+':'+quote(secret,safe='@')+'@'+u.hostname+((':'+str(u.port)) if u.port else ''))
            url=urlunsplit((u.scheme,netloc,u.path,u.query,u.fragment))
        params=pika.URLParameters(url); params.connection_attempts=1; params.socket_timeout=8; params.blocked_connection_timeout=8
        conn=pika.BlockingConnection(params); ch=conn.channel(); ch.confirm_delivery()
        return (conn,ch,pika)
    raise BrokerError('Unsupported broker type.')


def test_connection(root: Path, uid: int, workspace: str, broker_id: str, security_key: str | None=None) -> dict[str, Any]:
    p=_profile(root,uid,workspace,broker_id); conn=_connect(p,security_key)
    try:
        if p['type']=='kafka':
            conn.bootstrap_connected()
            return {'ok':True,'type':'kafka','message':'Kafka bootstrap connection established.'}
        return {'ok':True,'type':'rabbitmq','message':'RabbitMQ connection and channel established.'}
    finally:
        if p['type']=='kafka': conn.close(timeout=5)
        elif conn[0].is_open: conn[0].close()

def publish(root: Path, uid: int, workspace: str, broker_id: str, topic: str, event: dict[str, Any], security_key: str | None=None) -> None:
    p=_profile(root,uid,workspace,broker_id); conn=_connect(p,security_key)
    try:
        body=json.dumps({'workspace_id':workspace,'event':event},allow_nan=False,separators=(',',':')).encode()
        if p['type']=='kafka': conn.send(topic,body).get(timeout=15)
        else:
            connection,ch,pika=conn; ch.exchange_declare(exchange=topic,exchange_type='topic',durable=True)
            ch.basic_publish(exchange=topic,routing_key=p.get('routing_key','events'),body=body,properties=pika.BasicProperties(delivery_mode=2,content_type='application/json'),mandatory=True)
    finally:
        if p['type']=='kafka': conn.flush(10); conn.close(timeout=10)
        else: conn[0].close()

def consume(root: Path, uid: int, workspace: str, broker_id: str, topic: str, group: str='deshcs-analytics', once: bool=False, security_key: str | None=None) -> int:
    p=_profile(root,uid,workspace,broker_id); kind=p['type']; conn=_connect(p,security_key); count=0
    out=root/'storage'/'phase55'/str(uid)/workspace/'consumed'; out.mkdir(parents=True,exist_ok=True)
    target=out/(broker_id+'-'+''.join(c for c in group if c.isalnum() or c in '-_')+'.jsonl')
    def save(event: Any):
        nonlocal count
        if not isinstance(event,dict): return
        line=json.dumps({'received_at':int(time.time()),'topic':topic,'payload':event},allow_nan=False,separators=(',',':'))+'\n'
        with target.open('a',encoding='utf-8') as f:
            f.write(line); f.flush(); os.fsync(f.fileno())
        count+=1
    try:
        if kind=='kafka':
            try: from kafka import KafkaConsumer
            except ImportError as exc: raise BrokerError('Install kafka-python to consume Kafka.') from exc
            conn.close(timeout=10)
            servers=[x.strip() for x in p['endpoint'].split(',') if x.strip()]
            consumer_kwargs: dict[str, Any] = {'bootstrap_servers':servers,'group_id':group,'auto_offset_reset':'earliest','enable_auto_commit':False,'consumer_timeout_ms':1000 if once else 10000}
            if p.get('security_protocol') in ('SASL_SSL','SASL_PLAINTEXT'):
                consumer_kwargs.update(security_protocol=p['security_protocol'],sasl_mechanism=p.get('sasl_mechanism','PLAIN'),sasl_plain_username=p.get('username',''),sasl_plain_password=decrypt_secret(p.get('secret',''),security_key))
            elif p.get('security_protocol') == 'SSL': consumer_kwargs['security_protocol']='SSL'
            consumer=KafkaConsumer(topic,**consumer_kwargs)
            try:
                while True:
                    batch=consumer.poll(timeout_ms=1000,max_records=100)
                    if not batch:
                        if once: break
                        continue
                    for _, records in batch.items():
                        for rec in records:
                            try: save(json.loads(rec.value.decode()))
                            except (ValueError,UnicodeDecodeError): pass
                    consumer.commit()
                    if once: break
            finally: consumer.close()
        else:
            connection,ch,pika=conn; queue=p.get('queue') or topic; ch.queue_declare(queue=queue,durable=True); ch.queue_bind(queue=queue,exchange=topic,routing_key=p.get('routing_key','events'))
            for method,props,body in ch.consume(queue,inactivity_timeout=1,auto_ack=False):
                if method is None:
                    if once: break
                    continue
                try: save(json.loads(body.decode())); ch.basic_ack(method.delivery_tag)
                except (ValueError,UnicodeDecodeError): ch.basic_nack(method.delivery_tag,requeue=False)
                if once: break
            ch.cancel()
    finally:
        if kind=='rabbitmq' and conn[0].is_open: conn[0].close()
    return count

def main() -> int:
    ap=argparse.ArgumentParser(description='DESHCS Phase 55 external broker consumer')
    ap.add_argument('--root',default=str(Path(__file__).resolve().parents[1])); ap.add_argument('--uid',type=int,required=True); ap.add_argument('--workspace',required=True); ap.add_argument('--broker-id',required=True); ap.add_argument('--topic',required=True); ap.add_argument('--group',default='deshcs-analytics'); ap.add_argument('--once',action='store_true'); ap.add_argument('--test',action='store_true'); ap.add_argument('--publish-file',help='Publish one JSON event from this file instead of consuming.')
    a=ap.parse_args()
    try:
        if a.test: print(json.dumps(test_connection(Path(a.root),a.uid,a.workspace,a.broker_id))); return 0
        if a.publish_file:
            payload=json.loads(Path(a.publish_file).read_text(encoding='utf-8'))
            if not isinstance(payload,dict): raise BrokerError('Publish file must contain a JSON object.')
            publish(Path(a.root),a.uid,a.workspace,a.broker_id,a.topic,payload)
            print(json.dumps({'published':True,'topic':a.topic})); return 0
        print(json.dumps({'consumed':consume(Path(a.root),a.uid,a.workspace,a.broker_id,a.topic,a.group,a.once)})); return 0
    except BrokerError as e: print(f'Broker error: {e}'); return 2
if __name__=='__main__': raise SystemExit(main())
