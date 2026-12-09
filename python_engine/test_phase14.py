import json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np, pandas as pd
ROOT=Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
 p=Path(td); rng=np.random.default_rng(7)
 n=240
 df=pd.DataFrame({'age':rng.normal(35,8,n),'income':rng.normal(50000,12000,n),'region':rng.choice(['North','South','East'],n),'target':rng.choice([0,1],n)})
 df.loc[0,'income']=900000;df.loc[1,'region']=None;df.loc[2,'age']=np.nan
 base=p/'base.csv';cur=p/'current.csv';df.to_csv(base,index=False)
 changed=df.copy();changed['income']=changed['income']*1.8;changed['region']=changed['region'].replace({'North':'West'});changed.to_csv(cur,index=False)
 def run(*args):
  r=subprocess.run([sys.executable,str(ROOT/'phase14_engine.py'),*map(str,args)],capture_output=True,text=True)
  assert r.returncode==0,(r.stdout,r.stderr)
  j=json.loads(r.stdout);assert j['success'],j
  return j['result']
 a=run('--mode','profile','--file',base);assert a['rows']==n and a['duplicate_rows']>=0
 b=run('--mode','anomaly','--file',base,'--contamination','.05');assert b['anomaly_count']>0
 c=run('--mode','drift','--file',base,'--current',cur);assert 'income' in c['features'] and 'region' in c['features']
 d=run('--mode','explain','--file',base,'--target','target','--features','age,income,region');assert d['features']
 print('PASS: profile, anomaly detection, numeric/categorical drift, explainability')
