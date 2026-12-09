import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path(__file__).resolve().parents[2]
ENGINE=ROOT/'python_engine'/'phase10_ml.py'

def run_case(task, algorithm='random_forest'):
    with tempfile.TemporaryDirectory() as td:
        td=Path(td); rng=np.random.default_rng(17); n=160
        a=rng.normal(size=n); b=rng.normal(size=n); c=np.where(a+b>0,'yes','no')
        df=pd.DataFrame({'feature_a':a,'feature_b':b,'segment':np.where(a>0,'A','B')})
        if task=='classification': df['target']=c
        else: df['target']=4*a-2*b+rng.normal(0,.15,n)
        csv=td/'data.csv'; df.to_csv(csv,index=False); artifact=td/'model.joblib'
        cmd=[sys.executable,str(ENGINE),'--file',str(csv),'--target','target','--features','feature_a,feature_b,segment','--algorithm',algorithm,'--artifact',str(artifact)]
        p=subprocess.run(cmd,text=True,capture_output=True)
        assert p.returncode==0,(p.stdout,p.stderr)
        payload=json.loads(p.stdout); assert payload['success'],payload
        r=payload['result']; assert r['task']==task; assert artifact.exists()
        assert r['feature_importance']; assert r['metrics']
        if task=='classification': assert r['confusion_matrix'] and 'accuracy' in r['metrics']
        else: assert 'root_mean_squared_error' in r['metrics']

if __name__=='__main__':
    for algo in ('random_forest','decision_tree','gradient_boosting'):
        run_case('classification',algo);run_case('regression',algo)
    print('Phase 10 classification/regression tests passed for all three algorithms.')
