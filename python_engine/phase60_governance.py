"""Phase 60 governance assessments and tamper-evident evidence manifests.

This engine reports evidence-backed control status. It does not certify compliance,
modify source data, or delete records automatically.
"""
from __future__ import annotations
import argparse, hashlib, json, os, time
from pathlib import Path
from typing import Any

DEFAULT_POLICY = {
    'enabled': True,
    'framework': 'DESHCS-BASELINE',
    'required_controls': ['workspace_scope','backup_integrity','secret_scan','audit_trail','retention_policy','privacy_review'],
    'retention_days': 365,
    'review_interval_days': 30,
    'data_categories': ['business_data'],
    'personal_data_present': False,
    'cross_border_transfer': False,
}
CONTROL_DESCRIPTIONS = {
    'workspace_scope': 'Workspace-scoped storage and access boundary',
    'backup_integrity': 'Integrity-verified backup evidence',
    'secret_scan': 'Latest plaintext-secret scan',
    'audit_trail': 'Security and backup activity records',
    'retention_policy': 'Documented retention period and review interval',
    'privacy_review': 'Privacy review of data categories and transfer context',
}

def _scope(root: Path, uid: int, workspace: str) -> Path:
    if uid <= 0 or len(workspace) != 24 or any(c not in '0123456789abcdef' for c in workspace):
        raise ValueError('Invalid user or workspace scope.')
    base=root/'storage'/'phase60'/str(uid)/workspace
    base.mkdir(parents=True,exist_ok=True)
    return base

def _read(path: Path, default: Any):
    try: return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError): return default

def _rows(path: Path):
    out=[]
    try:
        for line in path.read_text(encoding='utf-8').splitlines():
            try:
                row=json.loads(line)
                if isinstance(row,dict): out.append(row)
            except json.JSONDecodeError: pass
    except OSError: pass
    return out

def save_policy(root: Path, uid: int, workspace: str, policy: dict[str,Any]) -> dict[str,Any]:
    base=_scope(root,uid,workspace)
    required=policy.get('required_controls', DEFAULT_POLICY['required_controls'])
    allowed=list(CONTROL_DESCRIPTIONS)
    if not isinstance(required,list) or not required or any(x not in allowed for x in required):
        raise ValueError('Select one or more supported governance controls.')
    cats=policy.get('data_categories',['business_data'])
    allowed_cats={'business_data','personal_data','sensitive_personal_data','financial_data','health_data','credentials','telemetry'}
    if not isinstance(cats,list) or not cats or any(x not in allowed_cats for x in cats):
        raise ValueError('Choose valid data categories.')
    clean={
        'enabled':bool(policy.get('enabled',True)),
        'framework':str(policy.get('framework','DESHCS-BASELINE'))[:80],
        'required_controls':list(dict.fromkeys(required)),
        'retention_days':max(1,min(3650,int(policy.get('retention_days',365)))),
        'review_interval_days':max(1,min(365,int(policy.get('review_interval_days',30)))),
        'data_categories':list(dict.fromkeys(cats)),
        'personal_data_present':bool(policy.get('personal_data_present',False)),
        'cross_border_transfer':bool(policy.get('cross_border_transfer',False)),
    }
    p=base/'phase60-governance-policy.json'; tmp=p.with_suffix('.json.tmp')
    tmp.write_text(json.dumps(clean,indent=2),encoding='utf-8'); os.chmod(tmp,0o600); os.replace(tmp,p)
    _append(base/'phase60-governance-audit.jsonl',{'at':int(time.time()),'action':'policy_saved','framework':clean['framework'],'controls':len(clean['required_controls'])})
    return clean

def _append(path: Path, row: dict[str,Any]):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('a',encoding='utf-8') as f:
        f.write(json.dumps(row,separators=(',',':'),allow_nan=False)+'\n'); f.flush(); os.fsync(f.fileno())

def assess(root: Path, uid: int, workspace: str, now: int|None=None) -> dict[str,Any]:
    now=int(time.time() if now is None else now); base=_scope(root,uid,workspace)
    policy={**DEFAULT_POLICY,**_read(base/'phase60-governance-policy.json',{})}
    legacy=root/'storage'/'phase56'/str(uid)/workspace
    sec=_rows(legacy/'phase59-security-audit.jsonl'); backup=_rows(legacy/'phase59-backup-audit.jsonl')
    latest_sec=sec[-1] if sec else None
    verified=[x for x in backup if x.get('action')=='backup_verified' and x.get('verified') is True]
    events=_rows(legacy/'phase59-audit.jsonl')+_rows(legacy/'phase59-backup-audit.jsonl')+_rows(base/'phase60-governance-audit.jsonl')
    controls=[]
    def add(key,status,detail): controls.append({'id':key,'name':CONTROL_DESCRIPTIONS[key],'status':status,'detail':detail})
    add('workspace_scope','evidenced','Assessment is stored under the authenticated user and dataset workspace scope.')
    add('backup_integrity','pass' if verified else 'review',f'{len(verified)} successful backup verification record(s) found; latest evidence is required.')
    clean=bool(latest_sec and latest_sec.get('status')=='no_findings')
    add('secret_scan','pass' if clean else 'review','Latest Phase 59 scan found no likely plaintext secret fields.' if clean else 'No clean recent secret scan is available, or findings require review.')
    add('audit_trail','pass' if events else 'review',f'{len(events)} security, backup and governance audit event(s) available.')
    add('retention_policy','pass' if 1<=int(policy['retention_days'])<=3650 else 'review',f"Configured retention target: {policy['retention_days']} days. Enforcement is advisory; no records are deleted.")
    privacy_ok=not policy['personal_data_present'] or bool(policy['data_categories'])
    add('privacy_review','review' if policy['personal_data_present'] or policy['cross_border_transfer'] else ('pass' if privacy_ok else 'review'), 'Personal-data and/or cross-border context requires documented legal/privacy review.' if policy['personal_data_present'] or policy['cross_border_transfer'] else 'No personal-data or cross-border processing was declared in this workspace policy.')
    required=set(policy['required_controls']); relevant=[x for x in controls if x['id'] in required]
    passed=sum(x['status'] in ('pass','evidenced') for x in relevant); score=round(100*passed/max(1,len(relevant)))
    findings=[{'control':x['id'],'status':x['status'],'detail':x['detail']} for x in relevant if x['status']=='review']
    report={'assessment_id':f"{now}-{os.urandom(4).hex()}",'at':now,'uid':uid,'workspace_id':workspace,'framework':policy['framework'],'score':score,'status':'review_required' if findings else 'evidence_available','controls':controls,'required_controls':sorted(required),'findings':findings,'privacy_context':{'data_categories':policy['data_categories'],'personal_data_present':policy['personal_data_present'],'cross_border_transfer':policy['cross_border_transfer']},'limitations':['This is an operational evidence assessment, not a legal opinion, certification or regulatory attestation.','Retention is advisory; no source records are deleted.','Control status depends on available local evidence and must be reviewed by an authorized person.']}
    evidence=[]
    for p in (legacy/'phase59-security-audit.jsonl',legacy/'phase59-backup-audit.jsonl',legacy/'phase59-audit.jsonl'):
        if p.is_file(): evidence.append({'file':p.name,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'size_bytes':p.stat().st_size})
    report['evidence_manifest']={'algorithm':'SHA-256','files':evidence}
    _append(base/'phase60-assessments.jsonl',report)
    _append(base/'phase60-governance-audit.jsonl',{'at':now,'action':'assessment_completed','assessment_id':report['assessment_id'],'score':score,'status':report['status']})
    return report

def main():
    ap=argparse.ArgumentParser(description='Phase 60 governance assessment worker'); ap.add_argument('--root',default=str(Path(__file__).resolve().parents[1])); ap.add_argument('--uid',type=int,required=True); ap.add_argument('--workspace',required=True); ap.add_argument('--once',action='store_true'); ap.add_argument('--interval',type=int,default=3600)
    a=ap.parse_args(); root=Path(a.root); base=_scope(root,a.uid,a.workspace); req=root/'storage'/'phase60'/str(a.uid)/a.workspace/'phase60-assessment-request.json'
    try:
        while True:
            policy={**DEFAULT_POLICY,**_read(base/'phase60-governance-policy.json',{})}
            if policy.get('enabled',True) and (a.once or req.exists()):
                result=assess(root,a.uid,a.workspace); req.unlink(missing_ok=True); print(json.dumps({'ok':True,'assessment_id':result['assessment_id'],'score':result['score'],'status':result['status']}),flush=True)
            else: print(json.dumps({'ok':True,'status':'idle','enabled':policy.get('enabled',True)}),flush=True)
            if a.once: return 0
            time.sleep(max(60,min(86400,a.interval)))
    except KeyboardInterrupt: return 0
    except Exception as exc: print(json.dumps({'ok':False,'error':str(exc)})); return 1
if __name__=='__main__': raise SystemExit(main())
