#!/usr/bin/env python3
"""Phase 4 tools: preprocessing, supervised prediction, clustering and forecasting."""
import argparse, json, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.metrics import r2_score, mean_absolute_error, accuracy_score, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from statsmodels.tsa.holtwinters import ExponentialSmoothing
from profile_dataset import load_excel_table
warnings.filterwarnings('ignore')

def load(path):
 p=Path(path); e=p.suffix.lower()
 if e in ('.csv','.txt','.tsv'): return pd.read_csv(p,sep='\t' if e=='.tsv' else None,engine='python')
 if e in ('.xlsx','.xls'): return load_excel_table(p)[0]
 if e in ('.json','.jsonl','.ndjson'):
  try:return pd.read_json(p,lines=e in ('.jsonl','.ndjson'))
  except ValueError:return pd.DataFrame(json.loads(p.read_text(encoding='utf-8')))
 if e=='.xml':return pd.read_xml(p)
 raise ValueError('Unsupported file type')
def safe(v):
 if isinstance(v,dict):return {str(k):safe(x) for k,x in v.items()}
 if isinstance(v,(list,tuple)):return [safe(x) for x in v]
 if isinstance(v,(np.integer,)):return int(v)
 if isinstance(v,(np.floating,float)):return None if not np.isfinite(v) else float(v)
 if pd.isna(v):return None
 return v.item() if hasattr(v,'item') else v
def run(df,a):
 if df.empty: raise ValueError('Dataset has no rows.')
 if a.operation=='clean':
  out=df.copy(); before=len(out); missing_before=int(out.isna().sum().sum()); duplicates=int(out.duplicated().sum())
  if a.duplicates=='remove':out=out.drop_duplicates()
  for c in out.columns:
   if a.missing=='drop':out=out.dropna(subset=[c])
   elif a.missing in ('mean','median') and pd.api.types.is_numeric_dtype(out[c]):out[c]=out[c].fillna(getattr(out[c],a.missing)())
   elif a.missing=='mode' and out[c].notna().any():out[c]=out[c].fillna(out[c].mode(dropna=True).iloc[0])
  target=Path(a.output).resolve();target.parent.mkdir(parents=True,exist_ok=True);out.to_csv(target,index=False)
  return {'title':'Data preparation complete','rows_before':before,'rows_after':len(out),'missing_values_before':missing_before,'duplicate_rows_found':duplicates,'output_path':str(target),'columns':list(out.columns),'interpretation':'A cleaned CSV copy was created. The original uploaded dataset was not changed.'}
 if a.operation=='forecast':
  if a.date not in df or a.target not in df:raise ValueError('Choose valid date and numeric target columns.')
  s=df[[a.date,a.target]].copy();s[a.date]=pd.to_datetime(s[a.date],errors='coerce');s[a.target]=pd.to_numeric(s[a.target],errors='coerce');s=s.dropna().sort_values(a.date).groupby(a.date)[a.target].mean()
  if len(s)<6:raise ValueError('Forecasting needs at least six valid dated observations.')
  freq=pd.infer_freq(s.index)
  if freq is None: freq='D'
  s=s.asfreq(freq).interpolate()
  model=ExponentialSmoothing(s,trend='add',seasonal=None,initialization_method='estimated').fit(optimized=True)
  fc=model.forecast(a.horizon)
  return {'title':'Time-series forecast','method':'Additive-trend exponential smoothing','observations':len(s),'frequency':freq,'forecast':{'labels':[str(x) for x in fc.index],'values':fc.tolist()},'history':{'labels':[str(x) for x in s.index[-min(60,len(s)):]],'values':s.tail(60).tolist()},'interpretation':f'Forecast generated for the next {a.horizon} periods. This is an extrapolation based on historical patterns; validate seasonality, structural breaks and forecast errors.'}
 if a.operation=='cluster':
  cols=[x.strip() for x in (a.features or '').split(',') if x.strip()]
  if len(cols)<2 or any(c not in df for c in cols):raise ValueError('Select at least two valid feature columns, separated by commas.')
  X=df[cols].copy(); nums=X.select_dtypes(include='number').columns.tolist(); cats=[c for c in cols if c not in nums]
  pre=ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler())]),nums),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore'))]),cats)])
  mat=pre.fit_transform(X); k=max(2,min(a.clusters,len(df)-1)); labels=KMeans(n_clusters=k,random_state=42,n_init=10).fit_predict(mat)
  counts=pd.Series(labels).value_counts().sort_index().to_dict()
  return {'title':'K-means segmentation','features':cols,'clusters':k,'cluster_sizes':{str(k):int(v) for k,v in counts.items()},'labels':labels[:500].tolist(),'interpretation':f'{len(df)} records were segmented into {k} clusters using standardized numeric and one-hot encoded categorical features. Cluster labels are group identifiers, not rankings.'}
 if a.operation=='predict':
  if a.target not in df:raise ValueError('Choose a valid target column.')
  data=df.dropna(subset=[a.target]).copy(); y=data[a.target]; X=data.drop(columns=[a.target]).select_dtypes(include=['number','object','category','bool'])
  if X.shape[1]==0 or len(data)<12:raise ValueError('Prediction needs at least 12 usable rows and one feature column.')
  nums=X.select_dtypes(include='number').columns.tolist();cats=[c for c in X.columns if c not in nums]
  pre=ColumnTransformer([('num',Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler())]),nums),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore'))]),cats)])
  classification=(not pd.api.types.is_numeric_dtype(y)) or y.nunique()<=10
  model=LogisticRegression(max_iter=1000) if classification else LinearRegression()
  pipe=Pipeline([('prep',pre),('model',model)]); strat=y if classification and y.value_counts().min()>=2 else None
  Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=strat);pipe.fit(Xtr,ytr);pred=pipe.predict(Xte)
  metrics={'accuracy':accuracy_score(yte,pred)} if classification else {'r_squared':r2_score(yte,pred),'mean_absolute_error':mean_absolute_error(yte,pred)}
  return {'title':'Predictive model evaluation','task':'classification' if classification else 'regression','target':a.target,'features':list(X.columns),'training_rows':len(Xtr),'test_rows':len(Xte),'metrics':metrics,'actual_sample':yte.astype(str).head(30).tolist(),'predicted_sample':pd.Series(pred).astype(str).head(30).tolist(),'interpretation':'Evaluation uses a held-out test split. Metrics describe this dataset split and do not guarantee performance on future data. Review leakage, class balance and domain validity.'}
 raise ValueError('Unknown Phase 4 operation')
def main():
 p=argparse.ArgumentParser();p.add_argument('--file',required=True);p.add_argument('--operation',choices=['clean','forecast','cluster','predict'],required=True);p.add_argument('--date');p.add_argument('--target');p.add_argument('--horizon',type=int,default=6);p.add_argument('--features');p.add_argument('--clusters',type=int,default=3);p.add_argument('--missing',choices=['leave','drop','mean','median','mode'],default='leave');p.add_argument('--duplicates',choices=['keep','remove'],default='keep');p.add_argument('--output',default='')
 a=p.parse_args()
 try:
  if a.operation=='clean' and not a.output:raise ValueError('Output path is required for cleaning.')
  if not 1<=a.horizon<=36:raise ValueError('Forecast horizon must be between 1 and 36.')
  if not 2<=a.clusters<=12:raise ValueError('Choose between 2 and 12 clusters.')
  print(json.dumps({'success':True,'result':safe(run(load(a.file),a))},allow_nan=False,ensure_ascii=False))
 except Exception as e:print(json.dumps({'success':False,'error':str(e)},ensure_ascii=False));raise SystemExit(2)
if __name__=='__main__':main()
