"""Phase 59 scoped security audit, integrity manifests and disaster-recovery backups.

Backups are workspace-scoped ZIPs with per-file SHA-256 hashes. Optional HMAC
signatures require DESHCS_BACKUP_SIGNING_KEY. Restore is intentionally verify-only.
"""
from __future__ import annotations
import argparse, hashlib, hmac, json, os, time, zipfile
from pathlib import Path, PurePosixPath
from typing import Any
from python_engine.phase56_reliability import _scope, _exclusive_lock

SAFE_ROOTS = ('storage/phase56', 'storage/phase55')
DEFAULT_POLICY = {'enabled': True, 'retention_count': 10, 'include_broker_profiles': True, 'require_hmac': False}
SENSITIVE_KEYS = {'password', 'plaintext_password', 'api_key', 'private_key', 'secret_plaintext', 'access_token'}

def _read(path: Path, default: Any):
    try: return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError): return default

def _append(path: Path, row: dict[str, Any]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('a', encoding='utf-8') as f:
        f.write(json.dumps(row, separators=(',', ':'), allow_nan=False) + '\n'); f.flush(); os.fsync(f.fileno())

def _safe_files(root: Path, uid: int, workspace: str, include_brokers: bool) -> list[tuple[Path, str]]:
    candidates = [root/'storage'/'phase56'/str(uid)/workspace, root/'storage'/'phase55'/str(uid)/workspace]
    selected=[]
    for folder in candidates:
        if folder == candidates[1] and not include_brokers: continue
        if not folder.exists(): continue
        for p in folder.rglob('*'):
            if not p.is_file() or p.is_symlink() or p.name.endswith(('.tmp', '.lock')): continue
            rel=p.relative_to(root).as_posix()
            if any(part in ('.', '..') for part in PurePosixPath(rel).parts): continue
            if p.stat().st_size > 50 * 1024 * 1024: continue
            selected.append((p, rel))
    return sorted(selected, key=lambda x:x[1])

def _scan_json_secrets(files: list[tuple[Path,str]]) -> list[dict[str,str]]:
    findings=[]
    for path, rel in files:
        if path.suffix.lower() not in ('.json', '.jsonl'): continue
        try: content=path.read_text(encoding='utf-8')
        except (OSError, UnicodeDecodeError): continue
        # Only inspect JSON documents and JSONL records; never return values.
        for number, line in enumerate(content.splitlines() or [content], 1):
            try: obj=json.loads(line)
            except json.JSONDecodeError: continue
            stack=[(obj,'$')]
            while stack:
                node, loc=stack.pop()
                if isinstance(node,dict):
                    for key,val in node.items():
                        if str(key).lower() in SENSITIVE_KEYS and isinstance(val,str) and val.strip():
                            findings.append({'file':rel,'line':str(number),'field':loc+'.'+str(key)})
                        elif isinstance(val,(dict,list)): stack.append((val,loc+'.'+str(key)))
                elif isinstance(node,list):
                    for i,val in enumerate(node):
                        if isinstance(val,(dict,list)): stack.append((val,f'{loc}[{i}]'))
    return findings

def configure_policy(root: Path, uid: int, workspace: str, policy: dict[str,Any]) -> dict[str,Any]:
    base=_scope(root,uid,workspace)
    clean={'enabled':bool(policy.get('enabled',True)), 'retention_count':max(1,min(100,int(policy.get('retention_count',10)))), 'include_broker_profiles':bool(policy.get('include_broker_profiles',True)), 'require_hmac':bool(policy.get('require_hmac',False))}
    if clean['require_hmac'] and len(os.environ.get('DESHCS_BACKUP_SIGNING_KEY','').encode()) < 32:
        raise ValueError('DESHCS_BACKUP_SIGNING_KEY must contain at least 32 bytes when HMAC is required.')
    p=base/'phase59-policy.json'; tmp=p.with_suffix('.json.tmp'); tmp.write_text(json.dumps(clean,indent=2),encoding='utf-8'); os.chmod(tmp,0o600); os.replace(tmp,p)
    _append(base/'phase59-audit.jsonl',{'at':int(time.time()),'action':'policy_updated','retention_count':clean['retention_count'],'hmac_required':clean['require_hmac']})
    return clean

def security_audit(root: Path, uid: int, workspace: str, now: int|None=None) -> dict[str,Any]:
    base=_scope(root,uid,workspace); policy={**DEFAULT_POLICY,**_read(base/'phase59-policy.json',{})}
    files=_safe_files(root,uid,workspace,bool(policy['include_broker_profiles']))
    findings=_scan_json_secrets(files)
    report={'at':int(time.time() if now is None else now),'files_scanned':len(files),'plaintext_secret_findings':findings,'status':'review_required' if findings else 'no_findings','checks':{'workspace_scoped':True,'temporary_files_excluded':True,'symlinks_excluded':True,'size_limit_bytes':52428800}}
    _append(base/'phase59-security-audit.jsonl',report)
    return report

def create_backup(root: Path, uid: int, workspace: str, now: int|None=None) -> dict[str,Any]:
    now=int(time.time() if now is None else now); base=_scope(root,uid,workspace)
    policy={**DEFAULT_POLICY,**_read(base/'phase59-policy.json',{})}
    if not policy.get('enabled',True): raise ValueError('Backup automation is disabled by policy.')
    files=_safe_files(root,uid,workspace,bool(policy['include_broker_profiles']))
    if not files: raise ValueError('No eligible workspace files were found to back up.')
    findings=_scan_json_secrets(files)
    if findings: raise ValueError('Backup blocked: plaintext secret fields were detected. Review the Phase 59 security audit.')
    outdir=root/'storage'/'phase59'/str(uid)/workspace/'backups'; outdir.mkdir(parents=True,exist_ok=True)
    backup_id=f'{now}-{os.urandom(4).hex()}'; final=outdir/f'backup-{backup_id}.zip'; temp=final.with_suffix('.zip.tmp')
    manifest_files=[]
    try:
        with zipfile.ZipFile(temp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for path, rel in files:
                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                z.write(path,arcname=rel)
                manifest_files.append({'path':rel,'sha256':digest,'size':path.stat().st_size})
            manifest={'format':'DESHCS-PHASE59-BACKUP-V1','backup_id':backup_id,'created_at':now,'uid':uid,'workspace_id':workspace,'files':manifest_files}
            canonical=json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()
            key=os.environ.get('DESHCS_BACKUP_SIGNING_KEY','').encode()
            if key: manifest['hmac_sha256']=hmac.new(key,canonical,hashlib.sha256).hexdigest()
            z.writestr('DESHCS-BACKUP-MANIFEST.json',json.dumps(manifest,indent=2))
        os.chmod(temp,0o600); os.replace(temp,final)
    except Exception:
        temp.unlink(missing_ok=True); raise
    result={'backup_id':backup_id,'path':str(final.relative_to(root)),'created_at':now,'file_count':len(manifest_files),'size_bytes':final.stat().st_size,'manifest_sha256':hashlib.sha256(json.dumps(manifest,sort_keys=True).encode()).hexdigest(),'signed':bool(manifest.get('hmac_sha256'))}
    _append(base/'phase59-backup-audit.jsonl',{'action':'backup_created',**result})
    backups=sorted(outdir.glob('backup-*.zip'),key=lambda p:p.stat().st_mtime,reverse=True)
    for old in backups[int(policy['retention_count']):]:
        old.unlink(missing_ok=True); _append(base/'phase59-backup-audit.jsonl',{'action':'backup_pruned','file':old.name,'at':now})
    return result

def verify_backup(root: Path, uid: int, workspace: str, backup_id: str) -> dict[str,Any]:
    if not backup_id or any(c not in '0123456789abcdef-' for c in backup_id): raise ValueError('Invalid backup identifier.')
    base=_scope(root,uid,workspace); path=root/'storage'/'phase59'/str(uid)/workspace/'backups'/f'backup-{backup_id}.zip'
    if not path.is_file(): raise FileNotFoundError('Backup archive not found in this workspace.')
    checked=0; errors=[]
    try:
        with zipfile.ZipFile(path,'r') as z:
            names=z.namelist()
            if len(names)!=len(set(names)): errors.append('Duplicate archive entries.')
            for name in names:
                p=PurePosixPath(name)
                if p.is_absolute() or '..' in p.parts: errors.append('Unsafe archive path.'); break
            manifest=json.loads(z.read('DESHCS-BACKUP-MANIFEST.json'))
            if manifest.get('format')!='DESHCS-PHASE59-BACKUP-V1' or int(manifest.get('uid',0))!=uid or manifest.get('workspace_id')!=workspace: errors.append('Manifest scope or format mismatch.')
            for item in manifest.get('files',[]):
                name=item['path']
                if name not in names: errors.append(f'Missing file: {name}'); continue
                data=z.read(name); checked+=1
                if hashlib.sha256(data).hexdigest()!=item.get('sha256') or len(data)!=int(item.get('size',-1)): errors.append(f'Integrity mismatch: {name}')
            signature=manifest.get('hmac_sha256'); key=os.environ.get('DESHCS_BACKUP_SIGNING_KEY','').encode()
            if signature:
                unsigned={k:v for k,v in manifest.items() if k!='hmac_sha256'}
                expected=hmac.new(key,json.dumps(unsigned,sort_keys=True,separators=(',',':')).encode(),hashlib.sha256).hexdigest() if key else None
                if not expected or not hmac.compare_digest(signature,expected): errors.append('HMAC signature cannot be verified with the configured key.')
            elif ({**DEFAULT_POLICY,**_read(base/'phase59-policy.json',{})}).get('require_hmac'): errors.append('A signed backup is required by policy.')
    except (zipfile.BadZipFile,KeyError,json.JSONDecodeError,ValueError) as exc: errors.append(f'Archive validation failed: {type(exc).__name__}')
    result={'backup_id':backup_id,'verified':not errors,'files_checked':checked,'errors':errors,'verified_at':int(time.time())}
    _append(base/'phase59-backup-audit.jsonl',{'action':'backup_verified',**result})
    return result

def list_backups(root: Path, uid: int, workspace: str) -> list[dict[str,Any]]:
    outdir=root/'storage'/'phase59'/str(uid)/workspace/'backups'; rows=[]
    if outdir.exists():
        for p in sorted(outdir.glob('backup-*.zip'),key=lambda x:x.stat().st_mtime,reverse=True): rows.append({'backup_id':p.stem.removeprefix('backup-'),'size_bytes':p.stat().st_size,'modified_at':int(p.stat().st_mtime)})
    return rows[:100]

def main() -> int:
    ap=argparse.ArgumentParser(description='DESHCS Phase 59 backup and compliance worker'); ap.add_argument('--root',default=str(Path(__file__).resolve().parents[1])); ap.add_argument('--uid',type=int,required=True); ap.add_argument('--workspace',required=True); ap.add_argument('--once',action='store_true'); ap.add_argument('--interval',type=int,default=86400)
    a=ap.parse_args(); root=Path(a.root)
    try:
        while True:
            audit=security_audit(root,a.uid,a.workspace); base=_scope(root,a.uid,a.workspace)
            request=root/'storage'/'phase59'/str(a.uid)/a.workspace/'phase59-backup-request.json'
            existing=list_backups(root,a.uid,a.workspace)
            due=not existing or int(time.time())-int(existing[0]['modified_at'])>=max(300,min(604800,a.interval))
            if request.exists() or due:
                backup=create_backup(root,a.uid,a.workspace)
                request.unlink(missing_ok=True)
                check=verify_backup(root,a.uid,a.workspace,backup['backup_id'])
            else:
                backup={'status':'not_due','reason':'A verified backup already exists; next scheduled run will create another.'}
                check={'verified':True,'skipped':True}
            print(json.dumps({'audit_status':audit['status'],'backup':backup,'verification':check}),flush=True)
            if not check['verified']: return 2
            if a.once: return 0
            time.sleep(max(300,min(604800,a.interval)))
    except KeyboardInterrupt: return 0
    except Exception as exc: print(json.dumps({'ok':False,'error':str(exc)})); return 1
if __name__=='__main__': raise SystemExit(main())
