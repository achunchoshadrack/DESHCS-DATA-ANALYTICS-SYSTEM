#!/usr/bin/env python3
"""JSON-row prediction adapter for Phase 12 API deployments."""
import argparse, json, sys
from pathlib import Path
import pandas as pd
from joblib import load

def main():
    p=argparse.ArgumentParser();p.add_argument('--file',required=True);p.add_argument('--artifact',required=True);a=p.parse_args()
    rows=json.loads(Path(a.file).read_text(encoding='utf-8'))
    bundle=load(a.artifact);features=bundle['features'];frame=pd.DataFrame(rows)
    missing=[c for c in features if c not in frame.columns]
    if missing: raise ValueError('Missing required features: '+', '.join(missing))
    model=bundle['pipeline'];pred=model.predict(frame[features]);out=[]
    probabilities=None
    if bundle.get('task')=='classification' and hasattr(model,'predict_proba'):
        try: probabilities=model.predict_proba(frame[features]).max(axis=1)
        except Exception: pass
    for i,value in enumerate(pred):
        item={'prediction':str(value)}
        if probabilities is not None:item['confidence']=float(probabilities[i])
        out.append(item)
    print(json.dumps({'success':True,'predictions':out},ensure_ascii=False,allow_nan=False))
if __name__=='__main__':
    try: main()
    except Exception as exc:
        print(json.dumps({'success':False,'error':str(exc)},ensure_ascii=False));sys.exit(1)
