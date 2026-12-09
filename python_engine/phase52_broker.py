#!/usr/bin/env python3
"""Phase 52 partitioned local broker and competing-consumer worker."""
from __future__ import annotations
import argparse, hashlib, json, math, os, time, uuid
from pathlib import Path
from typing import Any

PARTITIONS = 8

def atomic_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)

def read_json(path: Path, default: Any) -> Any:
    try: return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError): return default

class FileLock:
    """Cross-platform byte/file lock used to assign one worker per partition."""
    def __init__(self, path: Path): self.path=path; self.handle=None
    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle=self.path.open('a+b')
        if os.name == 'nt':
            import msvcrt
            self.handle.seek(0); msvcrt.locking(self.handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return self
    def __exit__(self, *_):
        if self.handle:
            if os.name == 'nt':
                import msvcrt
                self.handle.seek(0); msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
            self.handle.close()

def partition_for(key: str, count: int = PARTITIONS) -> int:
    return int(hashlib.sha256(key.encode()).hexdigest()[:8], 16) % count

def publish(root: str | Path, uid: int, workspace: str, event: dict) -> int:
    base=Path(root)/'storage'/'phase52'/str(uid)/workspace
    base.mkdir(parents=True, exist_ok=True)
    event=dict(event)
    event.setdefault('event_id', uuid.uuid4().hex)
    event.setdefault('timestamp', time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()))
    event.setdefault('epoch', int(time.time()))
    key=str(event.get('event_type','event'))+'|'+str(event.get('partition_key',''))
    part=partition_for(key)
    path=base/f'partition-{part:02d}.jsonl'
    with path.open('a',encoding='utf-8') as fh:
        if os.name == 'nt':
            import msvcrt
            fh.seek(0,2); msvcrt.locking(fh.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(),fcntl.LOCK_EX)
        fh.write(json.dumps(event,ensure_ascii=False,allow_nan=False)+'\n');fh.flush();os.fsync(fh.fileno())
        if os.name == 'nt':
            fh.seek(0);msvcrt.locking(fh.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(),fcntl.LOCK_UN)
    return part

def _valid_event(event: Any) -> dict:
    if not isinstance(event,dict): raise ValueError('event must be a JSON object')
    eid=str(event.get('event_id',''))
    if not eid or len(eid)>80: raise ValueError('event_id is missing or invalid')
    typ=str(event.get('event_type','event'))
    if not typ or len(typ)>40: raise ValueError('event_type is invalid')
    metrics=event.get('metrics',{})
    if not isinstance(metrics,dict) or len(metrics)>20: raise ValueError('metrics must be an object with at most 20 values')
    clean={}
    for key,value in metrics.items():
        number=float(value)
        if not math.isfinite(number): raise ValueError(f'metric {key} is not finite')
        clean[str(key)[:40]]=number
    return {'event_id':eid,'event_type':typ,'timestamp':str(event.get('timestamp','')),'epoch':int(event.get('epoch',0) or 0),'metrics':clean}

def process_partition(base: Path, partition: int, group: str='analytics') -> dict:
    source=base/f'partition-{partition:02d}.jsonl'
    group_dir=base/'groups'/group; state_file=group_dir/f'partition-{partition:02d}.json'
    lock_file=group_dir/f'partition-{partition:02d}.lock'
    group_dir.mkdir(parents=True,exist_ok=True)
    try: lock=FileLock(lock_file); lock.__enter__()
    except (BlockingIOError, OSError): return {'partition':partition,'locked':True,'processed':0,'failed':0}
    try:
        state=read_json(state_file,{'offset':0,'processed':0,'failed':0,'dead_lettered':0,'seen_ids':[],'metrics':{}})
        offset=max(0,int(state.get('offset',0))); processed=failed=dead=0
        if not source.exists(): return {'partition':partition,'processed':0,'failed':0,'dead_lettered':0,'offset':offset}
        dlq=base/'dead-letter.jsonl'; retry_file=base/'retry.jsonl'
        with source.open('rb') as stream, dlq.open('a',encoding='utf-8') as deadout:
            stream.seek(offset)
            while True:
                start=stream.tell(); raw=stream.readline()
                if not raw: break
                if not raw.endswith(b'\n'): break  # wait for complete append
                record_failed = False
                try:
                    parsed=json.loads(raw.decode('utf-8')); ev=_valid_event(parsed)
                    seen=set(state.get('seen_ids',[]))
                    if ev['event_id'] not in seen:
                        # Idempotent aggregate: each event id contributes at most once.
                        for name,value in ev['metrics'].items():
                            m=state.setdefault('metrics',{}).setdefault(name,{'count':0,'sum':0.0,'min':None,'max':None})
                            m['count']+=1;m['sum']+=value;m['min']=value if m['min'] is None else min(m['min'],value);m['max']=value if m['max'] is None else max(m['max'],value)
                        seen.add(ev['event_id']);state['seen_ids']=list(seen)[-10000:]
                    processed+=1
                except Exception as exc:
                    # Deterministic malformed records cannot succeed on retry; record attempt and isolate.
                    failed+=1;dead+=1;record_failed=True
                    deadout.write(json.dumps({'partition':partition,'offset':start,'attempts':1,'error':str(exc)[:240],'raw':raw.decode('utf-8',errors='replace')[:3000]},ensure_ascii=False)+'\n');deadout.flush()
                offset=stream.tell();state['offset']=offset
                state['processed']=int(state.get('processed',0))+1
                state['failed']=int(state.get('failed',0))+ (1 if record_failed else 0)
                state['dead_lettered']=int(state.get('dead_lettered',0))+ (1 if record_failed else 0)
                atomic_json(state_file,state)
        for m in state.get('metrics',{}).values():m['average']=m['sum']/m['count'] if m['count'] else 0.0
        atomic_json(group_dir/f'aggregate-{partition:02d}.json',{'partition':partition,'updated_at':int(time.time()),'metrics':state.get('metrics',{})})
        return {'partition':partition,'processed':processed,'failed':failed,'dead_lettered':dead,'offset':offset}
    finally: lock.__exit__(None,None,None)

def replay(base: Path, group: str='analytics') -> None:
    """Reset consumer offsets and aggregates; consumers rebuild idempotently from source."""
    group_dir=base/'groups'/group
    group_dir.mkdir(parents=True,exist_ok=True)
    for p in range(PARTITIONS):
        state_file=group_dir/f'partition-{p:02d}.json'
        state=read_json(state_file,{})
        state.update({'offset':0,'processed':0,'failed':0,'dead_lettered':0,'seen_ids':[],'metrics':{}})
        atomic_json(state_file,state)
        aggregate=group_dir/f'aggregate-{p:02d}.json'
        if aggregate.exists(): aggregate.unlink()

def run_once(base: Path, group: str='analytics') -> dict:
    results=[process_partition(base,p,group) for p in range(PARTITIONS)]
    return {'partitions':results,'processed':sum(x.get('processed',0) for x in results),'failed':sum(x.get('failed',0) for x in results),'dead_lettered':sum(x.get('dead_lettered',0) for x in results),'locked_partitions':sum(1 for x in results if x.get('locked'))}

def main() -> None:
    ap=argparse.ArgumentParser(description='Phase 52 partitioned event broker worker')
    ap.add_argument('--uid',type=int,required=True);ap.add_argument('--workspace',required=True)
    ap.add_argument('--root',default=str(Path(__file__).resolve().parents[1]));ap.add_argument('--group',default='analytics')
    ap.add_argument('--worker-id',default='worker-'+uuid.uuid4().hex[:8]);ap.add_argument('--once',action='store_true');ap.add_argument('--watch',action='store_true');ap.add_argument('--interval',type=float,default=2.0);ap.add_argument('--replay',action='store_true')
    args=ap.parse_args()
    if args.uid<1 or len(args.workspace)!=24 or any(c not in '0123456789abcdef' for c in args.workspace):ap.error('Invalid user or workspace identifier')
    if not args.group.replace('_','').isalnum() or len(args.group)>32:ap.error('Invalid consumer group name')
    base=Path(args.root).resolve()/'storage'/'phase52'/str(args.uid)/args.workspace
    if args.replay: replay(base,args.group);print(json.dumps({'ok':True,'replayed':True,'group':args.group}));return
    if args.watch:
        while True:
            print(json.dumps({'ok':True,'worker_id':args.worker_id,**run_once(base,args.group)},allow_nan=False),flush=True);time.sleep(max(.5,min(60,args.interval)))
    else: print(json.dumps({'ok':True,'worker_id':args.worker_id,**run_once(base,args.group)},allow_nan=False))
if __name__=='__main__':main()
