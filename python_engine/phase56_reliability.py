"""Phase 56 reliable delivery orchestration for DESHCS Phase 55 brokers.

File-backed transactional-ish outbox for a single shared filesystem. Delivery is
at-least-once; receivers should deduplicate by delivery_id. Not a distributed DB.
"""
from __future__ import annotations
import argparse, json, os, time, uuid, hashlib, contextlib
from pathlib import Path
from typing import Any

class DeliveryError(RuntimeError): pass


def _scope(root: Path, uid: int, workspace: str) -> Path:
    if uid <= 0 or len(workspace) != 24 or any(c not in '0123456789abcdef' for c in workspace):
        raise DeliveryError('Invalid user or workspace scope.')
    base=root/'storage'/'phase56'/str(uid)/workspace
    base.mkdir(parents=True,exist_ok=True)
    return base


def _read_json(path: Path, default: Any) -> Any:
    try: return json.loads(path.read_text(encoding='utf-8'))
    except (OSError,json.JSONDecodeError): return default


def save_routes(root: Path, uid: int, workspace: str, routes: list[dict[str,Any]]) -> None:
    if len(routes)>50: raise DeliveryError('A maximum of 50 routes is allowed.')
    clean=[]; seen=set()
    for r in routes:
        rid=str(r.get('id',''))
        brokers=r.get('brokers',[])
        if len(rid)!=16 or any(c not in '0123456789abcdef' for c in rid): raise DeliveryError('Invalid route ID.')
        if rid in seen: raise DeliveryError('Duplicate route ID.')
        seen.add(rid)
        if not isinstance(brokers,list) or not 1<=len(brokers)<=8 or any(not isinstance(x,str) or len(x)!=16 or any(c not in '0123456789abcdef' for c in x) for x in brokers): raise DeliveryError('Each route needs 1–8 valid broker profile IDs.')
        clean.append({'id':rid,'name':str(r.get('name',''))[:80],'event_type':str(r.get('event_type','*'))[:100] or '*','topic':str(r.get('topic','events'))[:180] or 'events','brokers':list(dict.fromkeys(brokers)),'enabled':bool(r.get('enabled',True)),'max_attempts':max(1,min(12,int(r.get('max_attempts',5)))),'base_delay':max(1,min(3600,int(r.get('base_delay',5))))})
    base=_scope(root,uid,workspace); tmp=base/'routes.json.tmp'; tmp.write_text(json.dumps({'routes':clean},indent=2),encoding='utf-8'); os.chmod(tmp,0o600); os.replace(tmp,base/'routes.json')


def enqueue(root: Path, uid: int, workspace: str, event: dict[str,Any], route_id: str|None=None, delivery_id: str|None=None) -> str:
    if not isinstance(event,dict) or len(json.dumps(event,allow_nan=False).encode())>65536: raise DeliveryError('Event must be a JSON object no larger than 64 KB.')
    base=_scope(root,uid,workspace); did=delivery_id or uuid.uuid4().hex
    if len(did)!=32 or any(c not in '0123456789abcdef' for c in did): raise DeliveryError('Invalid delivery ID.')
    path=base/'outbox.jsonl'
    with _exclusive_lock(base/'worker.lock'):
        if path.exists():
            for line in path.read_text(encoding='utf-8').splitlines()[-10000:]:
                try:
                    if json.loads(line).get('delivery_id')==did: return did
                except json.JSONDecodeError: continue
        row={'delivery_id':did,'workspace_id':workspace,'route_id':route_id,'event':event,'created_at':int(time.time()),'attempts':0,'next_attempt_at':0,'status':'pending'}
        with path.open('a',encoding='utf-8') as f: f.write(json.dumps(row,allow_nan=False,separators=(',',':'))+'\n'); f.flush(); os.fsync(f.fileno())
    return did


def _write_state(base: Path, rows: list[dict[str,Any]]) -> None:
    tmp=base/'outbox.jsonl.tmp'
    with tmp.open('w',encoding='utf-8') as f:
        for row in rows: f.write(json.dumps(row,allow_nan=False,separators=(',',':'))+'\n')
        f.flush(); os.fsync(f.fileno())
    os.chmod(tmp,0o600); os.replace(tmp,base/'outbox.jsonl')


def _process_batch(root: Path, uid: int, workspace: str, limit: int=50, now: int|None=None, publisher=None) -> dict[str,int]:
    """Attempt due messages; publisher signature (broker_id,event)->None."""
    from python_engine.phase55_brokers import publish as phase55_publish
    publisher=publisher or (lambda broker,event: phase55_publish(root,uid,workspace,broker,event.get('_topic','events'),event))
    base=_scope(root,uid,workspace); now=int(now or time.time())
    routes=_read_json(base/'routes.json',{'routes':[]}).get('routes',[])
    brokers=_read_json(root/'storage'/'phase55'/str(uid)/workspace/'brokers.json',{'brokers':[]}).get('brokers',[])
    enabled={b['id']:b for b in brokers if b.get('enabled',True)}
    outbox=base/'outbox.jsonl'; rows=[]
    if outbox.exists():
        for line in outbox.read_text(encoding='utf-8').splitlines():
            try: rows.append(json.loads(line))
            except json.JSONDecodeError: continue
    delivered=failed=deferred=0; audit=base/'delivery-audit.jsonl'; dead=base/'dead-letter.jsonl'
    for row in rows:
        if delivered+failed+deferred>=limit: break
        if row.get('status')!='pending' or int(row.get('next_attempt_at',0))>now: continue
        route=next((x for x in routes if x.get('id')==row.get('route_id') and x.get('enabled')),None)
        if route is None:
            row['status']='dead'; row['last_error']='No enabled route matches this delivery.'; failed+=1
            with dead.open('a',encoding='utf-8') as f: f.write(json.dumps(row)+'\n')
            continue
        row['attempts']=int(row.get('attempts',0))+1; row['last_attempt_at']=now
        order=route['brokers']; start=(row['attempts']-1)%len(order); ordered=order[start:]+order[:start]
        errors=[]; success=None
        for broker_id in ordered:
            if broker_id not in enabled: errors.append(f'{broker_id}: disabled or missing'); continue
            try:
                payload=dict(row['event']); payload.setdefault('_topic',route.get('topic','events')); publisher(broker_id,payload); success=broker_id; break
            except Exception as exc: errors.append(f'{broker_id}: {type(exc).__name__}: {str(exc)[:240]}')
        if success:
            row['status']='delivered'; row['delivered_at']=now; row['broker_id']=success; row.pop('last_error',None); delivered+=1
            with audit.open('a',encoding='utf-8') as f: f.write(json.dumps({'delivery_id':row['delivery_id'],'status':'delivered','broker_id':success,'attempt':row['attempts'],'at':now})+'\n')
        else:
            row['last_error']=' | '.join(errors)[:1000]
            if row['attempts']>=route['max_attempts']:
                row['status']='dead'; failed+=1
                with dead.open('a',encoding='utf-8') as f: f.write(json.dumps(row)+'\n')
            else:
                delay=min(3600,route['base_delay']*(2**min(row['attempts']-1,10)))
                row['next_attempt_at']=now+delay; deferred+=1
                with audit.open('a',encoding='utf-8') as f: f.write(json.dumps({'delivery_id':row['delivery_id'],'status':'retry_scheduled','attempt':row['attempts'],'next_attempt_at':row['next_attempt_at'],'error':row['last_error'],'at':now})+'\n')
    _write_state(base,rows)
    return {'delivered':delivered,'dead_lettered':failed,'retry_scheduled':deferred,'pending':sum(1 for r in rows if r.get('status')=='pending')}



@contextlib.contextmanager
def _exclusive_lock(path: Path):
    """Cross-platform exclusive lock for a single shared local filesystem."""
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a+b') as handle:
        if os.name == 'nt':
            import msvcrt
            handle.seek(0)
            if handle.tell() == 0: handle.write(b'0'); handle.flush()
            handle.seek(0); msvcrt.locking(handle.fileno(),msvcrt.LK_LOCK,1)
            try: yield
            finally: handle.seek(0); msvcrt.locking(handle.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(handle,fcntl.LOCK_EX)
            try: yield
            finally: fcntl.flock(handle,fcntl.LOCK_UN)


def process_batch(root: Path, uid: int, workspace: str, limit: int=50, now: int|None=None, publisher=None) -> dict[str,int]:
    base=_scope(root,uid,workspace)
    with _exclusive_lock(base/'worker.lock'):
        return _process_batch(root,uid,workspace,limit,now,publisher)


def replay_dead_letter(root: Path, uid: int, workspace: str, delivery_id: str) -> bool:
    base=_scope(root,uid,workspace); dead=base/'dead-letter.jsonl'; out=base/'outbox.jsonl'
    if len(delivery_id)!=32 or any(c not in '0123456789abcdef' for c in delivery_id): raise DeliveryError('Invalid delivery ID.')
    with _exclusive_lock(base/'worker.lock'):
        found=None; remaining=[]
        if dead.exists():
            for line in dead.read_text(encoding='utf-8').splitlines():
                try: row=json.loads(line)
                except json.JSONDecodeError: continue
                if row.get('delivery_id')==delivery_id and found is None: found=row
                else: remaining.append(row)
        if found is None: return False
        found['status']='pending'; found['attempts']=0; found['next_attempt_at']=0; found.pop('last_error',None); found['replayed_at']=int(time.time())
        out_rows=[]; updated=False
        if out.exists():
            for line in out.read_text(encoding='utf-8').splitlines():
                try: item=json.loads(line)
                except json.JSONDecodeError: continue
                if item.get('delivery_id')==delivery_id:
                    item.update(found); updated=True
                out_rows.append(item)
        if not updated: out_rows.append(found)
        _write_state(base,out_rows)
        tmp=dead.with_suffix('.jsonl.tmp')
        with tmp.open('w',encoding='utf-8') as f:
            for row in remaining: f.write(json.dumps(row,separators=(',',':'))+'\n')
            f.flush(); os.fsync(f.fileno())
        os.chmod(tmp,0o600); os.replace(tmp,dead)
        return True

def stats(root: Path, uid: int, workspace: str) -> dict[str,int]:
    base=_scope(root,uid,workspace); rows=[]
    p=base/'outbox.jsonl'
    if p.exists():
        for line in p.read_text(encoding='utf-8').splitlines():
            try: rows.append(json.loads(line))
            except json.JSONDecodeError: pass
    return {'pending':sum(r.get('status')=='pending' for r in rows),'delivered':sum(r.get('status')=='delivered' for r in rows),'dead':sum(r.get('status')=='dead' for r in rows),'total':len(rows)}


def main():
    ap=argparse.ArgumentParser(description='DESHCS Phase 56 delivery worker'); ap.add_argument('--root',default=str(Path(__file__).resolve().parents[1])); ap.add_argument('--uid',type=int,required=True); ap.add_argument('--workspace',required=True); ap.add_argument('--once',action='store_true'); ap.add_argument('--replay-dead-letter',dest='replay_id'); ap.add_argument('--interval',type=int,default=5); ap.add_argument('--batch-size',type=int,default=50)
    a=ap.parse_args(); root=Path(a.root)
    try:
        if a.replay_id:
            ok=replay_dead_letter(root,a.uid,a.workspace,a.replay_id); print(json.dumps({'replayed':ok,'delivery_id':a.replay_id})); return 0 if ok else 2
        while True:
            print(json.dumps(process_batch(root,a.uid,a.workspace,max(1,min(a.batch_size,500)))),flush=True)
            if a.once: break
            time.sleep(max(1,min(a.interval,300)))
    except KeyboardInterrupt: return 0
    except Exception as exc: print(json.dumps({'ok':False,'error':str(exc)})); return 1
    return 0
if __name__=='__main__': raise SystemExit(main())
