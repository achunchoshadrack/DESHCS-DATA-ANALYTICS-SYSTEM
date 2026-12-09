"""Phase 58 incident automation and guarded self-healing signals.

This module records incidents and emits bounded recovery requests. It never kills
processes, edits broker configuration, or replays messages automatically.
"""
from __future__ import annotations
import argparse, json, os, time, uuid
from pathlib import Path
from typing import Any
from python_engine.phase56_reliability import _scope, _exclusive_lock
from python_engine.phase57_observability import collect_metrics

DEFAULT_POLICY = {
    'enabled': True, 'incident_cooldown_seconds': 300,
    'request_worker_restart_on_stale': True,
    'request_queue_recovery_on_critical': True,
    'queue_recovery_threshold': 500,
    'max_open_incidents': 100,
}

def _read(path: Path, default: Any):
    try: return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError): return default

def _write(path: Path, data: Any):
    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('w',encoding='utf-8') as f:
        json.dump(data,f,ensure_ascii=False,indent=2); f.flush(); os.fsync(f.fileno())
    os.chmod(tmp,0o600); os.replace(tmp,path)

def configure_policy(root: Path, uid: int, workspace: str, policy: dict[str,Any]) -> dict[str,Any]:
    base=_scope(root,uid,workspace); p={**DEFAULT_POLICY}
    p['enabled']=bool(policy.get('enabled',p['enabled']))
    p['incident_cooldown_seconds']=max(30,min(86400,int(policy.get('incident_cooldown_seconds',p['incident_cooldown_seconds']))))
    p['request_worker_restart_on_stale']=bool(policy.get('request_worker_restart_on_stale',p['request_worker_restart_on_stale']))
    p['request_queue_recovery_on_critical']=bool(policy.get('request_queue_recovery_on_critical',p['request_queue_recovery_on_critical']))
    p['queue_recovery_threshold']=max(1,min(1000000,int(policy.get('queue_recovery_threshold',p['queue_recovery_threshold']))))
    p['max_open_incidents']=max(1,min(500,int(policy.get('max_open_incidents',p['max_open_incidents']))))
    _write(base/'phase58-policy.json',p); return p

def _append(path: Path, row: dict[str,Any]):
    with path.open('a',encoding='utf-8') as f:
        f.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n'); f.flush(); os.fsync(f.fileno())

def _rows(path: Path) -> list[dict[str,Any]]:
    out=[]
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            try:
                v=json.loads(line)
                if isinstance(v,dict): out.append(v)
            except json.JSONDecodeError: continue
    return out

def _signal(base: Path, kind: str, now: int, detail: dict[str,Any]) -> dict[str,Any]:
    folder=base/'recovery-requests'; folder.mkdir(mode=0o750,exist_ok=True)
    req={'request_id':uuid.uuid4().hex,'kind':kind,'created_at':now,'status':'requested','detail':detail}
    _append(folder/'requests.jsonl',req)
    return req

def run_once(root: Path, uid: int, workspace: str, now: int|None=None) -> dict[str,Any]:
    now=int(time.time() if now is None else now); base=_scope(root,uid,workspace)
    metrics=collect_metrics(root,uid,workspace,now)
    policy={**DEFAULT_POLICY,**(_read(base/'phase58-policy.json',{}))}
    if not policy.get('enabled',True): return {'at':now,'enabled':False,'incidents':[],'recovery_requests':[],'metrics':metrics}
    existing=_rows(base/'phase58-incidents.jsonl'); open_by_code={x.get('code'):x for x in existing if x.get('status') in ('open','acknowledged')}
    active=[]
    for alert in metrics.get('alerts',[]):
        code=str(alert.get('code','unknown'))[:80]
        if code not in open_by_code:
            recent=[x for x in existing if x.get('code')==code and int(x.get('opened_at',0))>=now-int(policy['incident_cooldown_seconds'])]
            if recent: incident=recent[-1]
            elif sum(x.get('status') in ('open','acknowledged') for x in existing)<int(policy['max_open_incidents']):
                incident={'incident_id':uuid.uuid4().hex,'code':code,'level':alert.get('level','warning'),'message':str(alert.get('message',''))[:500],'status':'open','opened_at':now,'updated_at':now,'occurrences':1,'workspace_id':workspace}
                existing.append(incident); _append(base/'phase58-incidents.jsonl',incident)
            else: continue
        else:
            incident=open_by_code[code]; incident['updated_at']=now; incident['occurrences']=int(incident.get('occurrences',1))+1
            # append an update event; canonical open incident is the latest event per id
            _append(base/'phase58-incidents.jsonl',{**incident,'event':'updated'})
        active.append(incident)
    active_codes={str(a.get('code')) for a in metrics.get('alerts',[])}
    for inc in existing:
        if inc.get('status') in ('open','acknowledged') and inc.get('code') not in active_codes:
            resolved={**inc,'status':'resolved','updated_at':now,'resolved_at':now,'event':'resolved'}
            _append(base/'phase58-incidents.jsonl',resolved)
    requests=[]
    # Guarded recovery requests are hand-offs for an external supervisor, not process actions.
    if policy.get('request_worker_restart_on_stale') and metrics.get('worker',{}).get('status')=='stale':
        req_path=base/'recovery-requests'/'worker-restart.json'
        prev=_read(req_path,{})
        if not prev or now-int(prev.get('created_at',0))>=int(policy['incident_cooldown_seconds']):
            req={'request_id':uuid.uuid4().hex,'kind':'worker_restart','created_at':now,'status':'requested','reason':'Phase 57 observability worker heartbeat is stale.'}
            req_path.parent.mkdir(mode=0o750,exist_ok=True); _write(req_path,req); requests.append(req)
    if policy.get('request_queue_recovery_on_critical') and metrics.get('queue',{}).get('pending',0)>=int(policy['queue_recovery_threshold']):
        req_path=base/'recovery-requests'/'queue-recovery.json'; prev=_read(req_path,{})
        if not prev or now-int(prev.get('created_at',0))>=int(policy['incident_cooldown_seconds']):
            req=_signal(base,'queue_recovery_review',now,{'pending':metrics['queue']['pending'],'instruction':'Inspect delivery worker capacity and broker availability; no automatic replay performed.'})
            _write(req_path,req); requests.append(req)
    snapshot={'at':now,'open_incidents':sum(1 for x in active if x.get('status')=='open'),'active_alerts':len(metrics.get('alerts',[])),'recovery_requests':len(requests)}
    _append(base/'phase58-history.jsonl',snapshot)
    # Append a compact notification/outbox event for integrations to consume.
    for inc in active:
        if inc.get('opened_at')==now:
            _append(base/'phase58-notifications.jsonl',{'type':'incident_opened','incident_id':inc['incident_id'],'code':inc['code'],'level':inc['level'],'at':now,'status':'pending'})
    return {'at':now,'enabled':True,'incidents':active,'recovery_requests':requests,'metrics':metrics}

def list_incidents(root: Path, uid: int, workspace: str, limit: int=100) -> list[dict[str,Any]]:
    base=_scope(root,uid,workspace); events=_rows(base/'phase58-incidents.jsonl'); latest={}
    for e in events:
        iid=e.get('incident_id')
        if iid: latest[iid]=e
    return sorted(latest.values(),key=lambda x:int(x.get('opened_at',0)),reverse=True)[:max(1,min(500,limit))]

def acknowledge_incident(root: Path, uid: int, workspace: str, incident_id: str, actor: str='operator') -> bool:
    if len(incident_id)!=32 or any(c not in '0123456789abcdef' for c in incident_id): return False
    base=_scope(root,uid,workspace)
    with _exclusive_lock(base/'phase58-incidents.lock'):
        inc=next((x for x in list_incidents(root,uid,workspace,500) if x.get('incident_id')==incident_id),None)
        if not inc or inc.get('status')!='open': return False
        _append(base/'phase58-incidents.jsonl',{**inc,'status':'acknowledged','acknowledged_at':int(time.time()),'acknowledged_by':str(actor)[:80],'event':'acknowledged'})
        return True

def main() -> int:
    ap=argparse.ArgumentParser(description='DESHCS Phase 58 incident automation worker')
    ap.add_argument('--root',default=str(Path(__file__).resolve().parents[1])); ap.add_argument('--uid',type=int,required=True); ap.add_argument('--workspace',required=True); ap.add_argument('--once',action='store_true'); ap.add_argument('--interval',type=int,default=15)
    a=ap.parse_args(); root=Path(a.root)
    try:
        while True:
            r=run_once(root,a.uid,a.workspace); print(json.dumps({'at':r['at'],'incidents':len(r['incidents']),'recovery_requests':len(r['recovery_requests']),'enabled':r['enabled']}),flush=True)
            if a.once: return 0
            time.sleep(max(5,min(300,a.interval)))
    except KeyboardInterrupt: return 0
    except Exception as exc: print(json.dumps({'ok':False,'error':str(exc)})); return 1
if __name__=='__main__': raise SystemExit(main())
