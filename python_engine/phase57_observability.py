"""Phase 57 streaming observability and operational alerts."""
from __future__ import annotations
import argparse, json, os, time, statistics
from pathlib import Path
from collections import Counter
from typing import Any
from python_engine.phase56_reliability import _scope, _exclusive_lock


def _jsonl(path: Path) -> list[dict[str, Any]]:
    rows=[]
    if path.exists():
        for line in path.read_text(encoding='utf-8').splitlines():
            try:
                item=json.loads(line)
                if isinstance(item,dict): rows.append(item)
            except json.JSONDecodeError: continue
    return rows


def configure_alerts(root: Path, uid: int, workspace: str, rules: dict[str, Any]) -> dict[str, Any]:
    allowed={'pending_warning','pending_critical','dead_warning','failure_rate_warning','latency_warning_ms','worker_stale_seconds'}
    clean={}
    defaults={'pending_warning':100,'pending_critical':500,'dead_warning':10,'failure_rate_warning':10.0,'latency_warning_ms':5000,'worker_stale_seconds':120}
    for key, default in defaults.items():
        value=rules.get(key,default)
        if isinstance(default,float): value=max(0.0,min(100.0,float(value)))
        else: value=max(1,min(86400,int(value)))
        clean[key]=value
    base=_scope(root,uid,workspace); tmp=base/'alerts.json.tmp'
    tmp.write_text(json.dumps(clean,indent=2),encoding='utf-8'); os.chmod(tmp,0o600); os.replace(tmp,base/'alerts.json')
    return clean


def collect_metrics(root: Path, uid: int, workspace: str, now: int | None=None) -> dict[str, Any]:
    now=int(time.time() if now is None else now); base=_scope(root,uid,workspace)
    outbox=_jsonl(base/'outbox.jsonl'); audit=_jsonl(base/'delivery-audit.jsonl'); dead=_jsonl(base/'dead-letter.jsonl')
    counts=Counter(str(x.get('status','pending')) for x in outbox)
    recent=[x for x in audit if int(x.get('at',0) or 0)>=now-3600]
    delivered=[x for x in recent if x.get('status')=='delivered']
    retries=[x for x in recent if x.get('status')=='retry_scheduled']
    errors=[x for x in recent if x.get('status') in ('failed','dead_lettered')]
    latencies=[]
    for row in outbox:
        try:
            if row.get('status')=='delivered' and row.get('delivered_at') and row.get('created_at'):
                latencies.append(max(0,(int(row['delivered_at'])-int(row['created_at']))*1000))
        except (ValueError,TypeError): pass
    latencies.sort()
    p95=latencies[min(len(latencies)-1,int((len(latencies)-1)*.95))] if latencies else 0
    broker_data=_jsonl(base/'broker-health.jsonl'); broker_latest={}
    for item in broker_data:
        bid=str(item.get('broker_id',''))
        if bid and (bid not in broker_latest or int(item.get('checked_at',0))>int(broker_latest[bid].get('checked_at',0))): broker_latest[bid]=item
    heartbeat_path=base/'observability-worker.json'; heartbeat=None
    try: heartbeat=json.loads(heartbeat_path.read_text(encoding='utf-8'))
    except (OSError,json.JSONDecodeError): pass
    worker_age=max(0,now-int(heartbeat.get('at',0))) if heartbeat else None
    rules={**{'pending_warning':100,'pending_critical':500,'dead_warning':10,'failure_rate_warning':10.0,'latency_warning_ms':5000,'worker_stale_seconds':120},**(_read_alerts(base))}
    total_recent=len(delivered)+len(retries)+len(errors)
    failure_rate=(len(errors)/total_recent*100) if total_recent else 0.0
    alerts=[]
    if counts['pending']>=rules['pending_critical']: alerts.append({'level':'critical','code':'queue_depth_critical','message':f"Pending deliveries reached {counts['pending']} (critical threshold {rules['pending_critical']})."})
    elif counts['pending']>=rules['pending_warning']: alerts.append({'level':'warning','code':'queue_depth_warning','message':f"Pending deliveries reached {counts['pending']} (warning threshold {rules['pending_warning']})."})
    if counts['dead']>=rules['dead_warning']: alerts.append({'level':'warning','code':'dead_letter_growth','message':f"Dead-letter count is {counts['dead']}."})
    if failure_rate>=rules['failure_rate_warning'] and total_recent: alerts.append({'level':'warning','code':'delivery_failure_rate','message':f"Recent failure rate is {failure_rate:.1f}% over the last hour."})
    if p95>=rules['latency_warning_ms'] and latencies: alerts.append({'level':'warning','code':'delivery_latency','message':f"Observed p95 delivery latency is {p95} ms."})
    if worker_age is None or worker_age>rules['worker_stale_seconds']: alerts.append({'level':'warning','code':'observability_worker_stale','message':'Observability worker heartbeat is missing or stale.'})
    return {'generated_at':now,'queue':{'pending':counts['pending'],'delivered':counts['delivered'],'dead':counts['dead'],'total':len(outbox)},'throughput':{'delivered_last_hour':len(delivered),'retries_last_hour':len(retries),'failures_last_hour':len(errors),'failure_rate_percent':round(failure_rate,2)},'latency':{'sample_count':len(latencies),'average_ms':round(statistics.mean(latencies),2) if latencies else 0,'p95_ms':p95,'max_ms':max(latencies) if latencies else 0},'dead_letter':{'count':len(dead)},'brokers':list(broker_latest.values()),'worker':{'heartbeat_at':heartbeat.get('at') if heartbeat else None,'age_seconds':worker_age,'status':'online' if worker_age is not None and worker_age<=rules['worker_stale_seconds'] else 'stale'},'alerts':alerts,'alert_rules':rules}


def _read_alerts(base: Path) -> dict[str, Any]:
    try:
        data=json.loads((base/'alerts.json').read_text(encoding='utf-8'))
        return data if isinstance(data,dict) else {}
    except (OSError,json.JSONDecodeError): return {}


def record_broker_health(root: Path, uid: int, workspace: str, broker_id: str, status: str, latency_ms: int | None=None, detail: str='') -> None:
    if len(broker_id)!=16 or any(c not in '0123456789abcdef' for c in broker_id): raise ValueError('Invalid broker profile ID.')
    if status not in ('healthy','degraded','unavailable','unknown'): raise ValueError('Invalid broker health status.')
    base=_scope(root,uid,workspace); path=base/'broker-health.jsonl'
    row={'broker_id':broker_id,'status':status,'latency_ms':max(0,int(latency_ms or 0)),'detail':str(detail)[:240],'checked_at':int(time.time())}
    with _exclusive_lock(base/'observability.lock'):
        with path.open('a',encoding='utf-8') as f: f.write(json.dumps(row,separators=(',',':'))+'\n'); f.flush(); os.fsync(f.fileno())


def run_once(root: Path, uid: int, workspace: str, now: int | None=None) -> dict[str, Any]:
    base=_scope(root,uid,workspace); now=int(time.time() if now is None else now)
    heartbeat={'at':now,'pid':os.getpid(),'status':'running'}
    tmp=base/'observability-worker.json.tmp'; tmp.write_text(json.dumps(heartbeat),encoding='utf-8'); os.chmod(tmp,0o600); os.replace(tmp,base/'observability-worker.json')
    metrics=collect_metrics(root,uid,workspace,now)
    snap={'at':now,'pending':metrics['queue']['pending'],'delivered_last_hour':metrics['throughput']['delivered_last_hour'],'failures_last_hour':metrics['throughput']['failures_last_hour'],'p95_latency_ms':metrics['latency']['p95_ms'],'alert_count':len(metrics['alerts'])}
    with _exclusive_lock(base/'observability.lock'):
        with (base/'metrics-history.jsonl').open('a',encoding='utf-8') as f: f.write(json.dumps(snap,separators=(',',':'))+'\n'); f.flush(); os.fsync(f.fileno())
    return metrics


def history(root: Path, uid: int, workspace: str, limit: int=100) -> list[dict[str, Any]]:
    base=_scope(root,uid,workspace); rows=_jsonl(base/'metrics-history.jsonl')
    return rows[-max(1,min(500,limit)):]


def main() -> int:
    ap=argparse.ArgumentParser(description='DESHCS Phase 57 observability worker'); ap.add_argument('--root',default=str(Path(__file__).resolve().parents[1])); ap.add_argument('--uid',type=int,required=True); ap.add_argument('--workspace',required=True); ap.add_argument('--once',action='store_true'); ap.add_argument('--interval',type=int,default=15)
    a=ap.parse_args(); root=Path(a.root)
    try:
        while True:
            m=run_once(root,a.uid,a.workspace); print(json.dumps({'queue':m['queue'],'throughput':m['throughput'],'alerts':m['alerts'],'worker':m['worker']}),flush=True)
            if a.once: return 0
            time.sleep(max(5,min(300,a.interval)))
    except KeyboardInterrupt: return 0
    except Exception as exc: print(json.dumps({'ok':False,'error':str(exc)})); return 1

if __name__=='__main__': raise SystemExit(main())
