import sys,json
from pathlib import Path
import pandas as pd
from profile_dataset import load_excel_table

def load(path):
 p=Path(path); ext=p.suffix.lower()
 if ext in ('.csv','.txt','.tsv'): return pd.read_csv(p,sep='\t' if ext=='.tsv' else None,engine='python',nrows=5000)
 if ext in ('.xlsx','.xls'): return load_excel_table(p,nrows=5000)[0]
 if ext=='.json':
  try:return pd.read_json(p).head(5000)
  except ValueError:return pd.read_json(p,lines=True).head(5000)
 if ext in ('.jsonl','.ndjson'):return pd.read_json(p,lines=True).head(5000)
 raise ValueError('Unsupported file format for visualization')
try:
 req=json.load(sys.stdin);df=load(req['path']); x=req.get('x'); y=req.get('y'); kind=req.get('kind','bar')
 if x not in df.columns: raise ValueError('Selected horizontal/category column does not exist')
 if y and y not in df.columns: raise ValueError('Selected value column does not exist')
 if kind=='scatter':
  d=df[[x,y]].dropna().head(1500); labels=d[x].astype(str).tolist(); values=pd.to_numeric(d[y],errors='coerce').fillna(0).tolist()
 elif kind=='line':
  d=df[[x,y]].dropna().head(1500); labels=d[x].astype(str).tolist(); values=pd.to_numeric(d[y],errors='coerce').fillna(0).tolist()
 elif kind=='histogram':
  v=pd.to_numeric(df[x],errors='coerce').dropna(); counts,edges=__import__('numpy').histogram(v,bins=min(20,max(5,int(len(v)**0.5)))) if len(v) else ([],[]);labels=[f'{edges[i]:.3g}–{edges[i+1]:.3g}' for i in range(len(counts))];values=[int(z) for z in counts]
 else:
  if y:
   d=df[[x,y]].copy();d[y]=pd.to_numeric(d[y],errors='coerce');d=d.dropna().groupby(x,dropna=False)[y].mean().sort_values(ascending=False).head(30);labels=[str(z) for z in d.index];values=[float(z) for z in d.values]
  else:
   d=df[x].fillna('(missing)').astype(str).value_counts().head(30);labels=[str(z) for z in d.index];values=[int(z) for z in d.values]
 print(json.dumps({'ok':True,'labels':labels,'values':values,'rows_used':len(df),'x':x,'y':y,'kind':kind},default=str))
except Exception as e: print(json.dumps({'ok':False,'error':str(e)}));sys.exit(1)
