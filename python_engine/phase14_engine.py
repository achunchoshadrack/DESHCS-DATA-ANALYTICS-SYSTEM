#!/usr/bin/env python3
"""Phase 14 analytics: profiling, anomaly screening, mixed-type drift and model explanations."""
import argparse,json,sys,warnings
import numpy as np
import pandas as pd
warnings.filterwarnings('ignore')

def profile(df):
    rows=[]
    for c in df.columns:
        s=df[c]; n=pd.to_numeric(s,errors='coerce'); numeric=pd.api.types.is_numeric_dtype(s) or n.notna().mean()>.95
        item={'column':str(c),'dtype':str(s.dtype),'missing':int(s.isna().sum()),'missing_pct':round(float(s.isna().mean()*100),2),'unique':int(s.nunique(dropna=True)),'inferred_type':'numeric' if numeric else ('datetime' if pd.to_datetime(s,errors='coerce').notna().mean()>.9 else 'categorical')}
        if numeric:
            v=n.dropna()
            if len(v): item.update({'mean':float(v.mean()),'median':float(v.median()),'std':float(v.std()) if len(v)>1 else 0.0,'min':float(v.min()),'max':float(v.max())})
        else:
            top=s.astype('string').fillna('<MISSING>').value_counts().head(5)
            item['top_values']=[{'value':str(k),'count':int(v)} for k,v in top.items()]
        rec=[]
        if item['missing_pct']>0: rec.append('Review missing values; choose an imputation strategy appropriate to the field.')
        if item['unique']<=1: rec.append('Constant or empty feature: consider removing it from predictive models.')
        if numeric and len(n)>0 and n.notna().mean()<1: rec.append('Some values are not numeric; validate parsing and units.')
        if not numeric and item['unique']>50: rec.append('High-cardinality category: consider grouping rare values or using a suitable encoder.')
        item['recommendations']=rec; rows.append(item)
    return {'title':'Automated dataset intelligence profile','rows':len(df),'columns':len(df.columns),'duplicate_rows':int(df.duplicated().sum()),'columns_profile':rows,'recommendations':['Investigate duplicate records before modelling.'] if df.duplicated().any() else [],'caveat':'Automated type inference and recommendations are heuristics. Confirm business meaning, units, missingness mechanisms and target leakage manually.'}

def anomalies(df, contamination):
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder,StandardScaler
    from sklearn.ensemble import IsolationForest
    d=df.copy().replace([np.inf,-np.inf],np.nan)
    num=d.select_dtypes(include=np.number).columns.tolist(); cat=[c for c in d.columns if c not in num]
    if not num and not cat: raise ValueError('Dataset has no usable columns.')
    transformers=[]
    if num: transformers.append(('num',Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler())]),num))
    if cat: transformers.append(('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore',max_categories=30))]),cat))
    from sklearn.compose import ColumnTransformer
    X=ColumnTransformer(transformers).fit_transform(d)
    if X.shape[0]<10: raise ValueError('Anomaly screening requires at least 10 rows.')
    model=IsolationForest(contamination=float(contamination),random_state=42,n_estimators=200,n_jobs=-1).fit(X)
    labels=model.predict(X); scores=-model.decision_function(X)
    idx=np.argsort(scores)[::-1][:min(25,len(scores))]
    return {'title':'Isolation Forest anomaly screening','rows_scored':len(df),'anomaly_count':int((labels==-1).sum()),'anomaly_rate_pct':round(float((labels==-1).mean()*100),2),'top_suspicious_rows':[{'row_number':int(i+1),'anomaly':bool(labels[i]==-1),'anomaly_score':float(scores[i])} for i in idx],'caveat':'Anomaly scores identify unusual records relative to this sample; they do not establish fraud, error or harmful behaviour. Review flagged records with domain context.'}

def distribution(s):
    x=s.dropna().astype(str).value_counts(normalize=True)
    return x.to_dict()
def drift(base,cur):
    out={}; shared=[c for c in base.columns if c in cur.columns]
    for c in shared:
        a=base[c]; b=cur[c]
        if pd.api.types.is_numeric_dtype(a) or pd.api.types.is_numeric_dtype(b):
            x=pd.to_numeric(a,errors='coerce').dropna().to_numpy(float); y=pd.to_numeric(b,errors='coerce').dropna().to_numpy(float)
            if len(x)<10 or len(y)<10: out[c]={'kind':'numeric','status':'insufficient_data'}; continue
            edges=np.unique(np.quantile(x,np.linspace(0,1,11)))
            if len(edges)<3: edges=np.linspace(x.min()-1e-9,x.max()+1e-9,11)
            edges[0]=-np.inf;edges[-1]=np.inf
            p=np.histogram(x,bins=edges)[0]/len(x);q=np.histogram(y,bins=edges)[0]/len(y);p=np.clip(p,1e-6,None);q=np.clip(q,1e-6,None)
            val=float(np.sum((q-p)*np.log(q/p))); out[c]={'kind':'numeric','psi':val,'status':'high' if val>=.25 else ('moderate' if val>=.1 else 'low'),'baseline_n':len(x),'current_n':len(y)}
        else:
            p=distribution(a);q=distribution(b);keys=set(p)|set(q); tv=.5*sum(abs(p.get(k,0)-q.get(k,0)) for k in keys)
            out[c]={'kind':'categorical','total_variation':float(tv),'status':'high' if tv>=.25 else ('moderate' if tv>=.1 else 'low'),'baseline_unique':len(p),'current_unique':len(q)}
    if not out: raise ValueError('No shared columns found between baseline and current datasets.')
    return {'title':'Mixed-type data drift screening','features':out,'caveat':'Numeric PSI and categorical total-variation distance are screening indicators, not proof of model degradation. Ensure samples are representative and compare equivalent time windows.'}

def explain(df,target,features):
    from sklearn.compose import ColumnTransformer
    from sklearn.impute import SimpleImputer
    from sklearn.pipeline import Pipeline
    from sklearn.preprocessing import OneHotEncoder
    from sklearn.ensemble import ExtraTreesClassifier,ExtraTreesRegressor
    from sklearn.inspection import permutation_importance
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import f1_score,r2_score
    cols=[c for c in features if c in df.columns and c!=target]
    if not cols or target not in df: raise ValueError('Provide a valid target and at least one feature.')
    d=df[cols+[target]].dropna(subset=[target]); raw=d[target]; yy=pd.to_numeric(raw,errors='coerce'); reg=yy.notna().mean()>.95 and yy.nunique()>12; y=yy if reg else raw.astype(str); X=d[cols]
    if len(d)<30: raise ValueError('Explanation requires at least 30 labelled rows.')
    num=X.select_dtypes(include=np.number).columns.tolist();cat=[c for c in cols if c not in num]
    tr=[]
    if num: tr.append(('num',SimpleImputer(strategy='median'),num))
    if cat: tr.append(('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('onehot',OneHotEncoder(handle_unknown='ignore'))]),cat))
    prep=ColumnTransformer(tr); model=ExtraTreesRegressor(n_estimators=160,random_state=42,n_jobs=-1) if reg else ExtraTreesClassifier(n_estimators=160,random_state=42,n_jobs=-1,class_weight='balanced')
    pipe=Pipeline([('prep',prep),('model',model)])
    strat=y if not reg and y.value_counts().min()>=2 else None
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=strat);pipe.fit(Xtr,ytr)
    score=permutation_importance(pipe,Xte,yte,n_repeats=4,random_state=42,n_jobs=-1,scoring='r2' if reg else 'f1_weighted')
    ranking=sorted([{'feature':c,'importance':float(v),'std':float(s)} for c,v,s in zip(cols,score.importances_mean,score.importances_std)],key=lambda z:z['importance'],reverse=True)
    method='permutation importance'
    try:
        import shap
        # SHAP is optional; do not fail the workflow if unsupported for this pipeline.
        method='permutation importance (SHAP optional; not computed for this model pipeline)'
    except Exception: pass
    return {'title':'Explainable model feature analysis','task':'regression' if reg else 'classification','holdout_rows':len(Xte),'holdout_score':float(r2_score(yte,pipe.predict(Xte))) if reg else float(f1_score(yte,pipe.predict(Xte),average='weighted',zero_division=0)),'features':ranking,'method':method,'caveat':'Importance measures predictive reliance, not causality or fairness. SHAP is optional and is not claimed as computed in this report.'}

def main():
 p=argparse.ArgumentParser();p.add_argument('--mode',choices=['profile','anomaly','drift','explain'],required=True);p.add_argument('--file',required=True);p.add_argument('--current');p.add_argument('--target');p.add_argument('--features',default='');p.add_argument('--contamination',type=float,default=.05);a=p.parse_args()
 try:
  df=pd.read_csv(a.file)
  if df.empty: raise ValueError('CSV contains no data rows.')
  if a.mode=='profile': r=profile(df)
  elif a.mode=='anomaly': r=anomalies(df,max(.01,min(.2,a.contamination)))
  elif a.mode=='drift':
   if not a.current: raise ValueError('Current dataset is required for drift analysis.')
   r=drift(df,pd.read_csv(a.current))
  else:r=explain(df,a.target,[x.strip() for x in a.features.split(',') if x.strip()])
  print(json.dumps({'success':True,'result':r},allow_nan=False))
 except Exception as e: print(json.dumps({'success':False,'error':str(e)}));sys.exit(1)
if __name__=='__main__':main()
