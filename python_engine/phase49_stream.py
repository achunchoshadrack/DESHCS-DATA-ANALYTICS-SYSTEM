#!/usr/bin/env python3
"""Offline summary and integrity checks for Phase 49 JSONL event streams."""
from __future__ import annotations
import argparse, json, math
from collections import Counter
from pathlib import Path

def summarize(path: str | Path) -> dict:
    p=Path(path); counts=Counter(); metrics={}; total=0; malformed=0; latest=None
    if not p.exists(): return {'total_events':0,'types':{},'metrics':{},'malformed_lines':0,'latest_timestamp':None}
    with p.open('r',encoding='utf-8') as fh:
        for line in fh:
            if not line.strip(): continue
            try: event=json.loads(line)
            except json.JSONDecodeError: malformed+=1; continue
            if not isinstance(event,dict): malformed+=1; continue
            total+=1; typ=str(event.get('event_type','event')); counts[typ]+=1
            latest=max(latest or '',str(event.get('timestamp','')))
            values=event.get('metrics',{})
            if isinstance(values,dict):
                for key,value in values.items():
                    if isinstance(value,(int,float)) and not isinstance(value,bool) and math.isfinite(float(value)):
                        m=metrics.setdefault(str(key),{'count':0,'sum':0.0,'min':None,'max':None})
                        n=float(value);m['count']+=1;m['sum']+=n;m['min']=n if m['min'] is None else min(m['min'],n);m['max']=n if m['max'] is None else max(m['max'],n)
    for m in metrics.values(): m['average']=m['sum']/m['count'] if m['count'] else 0.0
    return {'total_events':total,'types':dict(counts),'metrics':metrics,'malformed_lines':malformed,'latest_timestamp':latest}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--file',required=True);ap.add_argument('--output');args=ap.parse_args();result=summarize(args.file)
    if args.output: Path(args.output).write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps({'ok':True,'result':result},allow_nan=False))
if __name__=='__main__': main()
