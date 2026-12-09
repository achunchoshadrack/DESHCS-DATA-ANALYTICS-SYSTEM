#!/usr/bin/env python3
"""Phase 13: practical forecasting, drift diagnostics, explainability and retraining comparison."""
import argparse, json, sys, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import ExtraTreesClassifier, ExtraTreesRegressor, RandomForestClassifier, RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

warnings.filterwarnings('ignore')

def psi(expected, actual, bins=10):
    a=pd.to_numeric(pd.Series(expected),errors='coerce').dropna().to_numpy(float)
    b=pd.to_numeric(pd.Series(actual),errors='coerce').dropna().to_numpy(float)
    if len(a)<10 or len(b)<10: return {'psi':None,'status':'insufficient_data','message':'At least 10 numeric observations are required in each sample.'}
    edges=np.unique(np.quantile(a,np.linspace(0,1,bins+1)))
    if len(edges)<3: edges=np.linspace(float(np.min(a))-1e-9,float(np.max(a))+1e-9,bins+1)
    edges[0]=-np.inf; edges[-1]=np.inf
    ea=np.histogram(a,bins=edges)[0]/len(a); ac=np.histogram(b,bins=edges)[0]/len(b)
    ea=np.clip(ea,1e-6,None); ac=np.clip(ac,1e-6,None)
    val=float(np.sum((ac-ea)*np.log(ac/ea)))
    return {'psi':val,'status':'ok','baseline_count':len(a),'current_count':len(b),'interpretation':'No material shift indicated' if val<0.1 else ('Moderate distribution shift; investigate' if val<0.25 else 'Substantial distribution shift; review model suitability')}

def forecast(df, date_col, value_col, horizon, seasonal_period):
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    d=df[[date_col,value_col]].copy(); d[date_col]=pd.to_datetime(d[date_col],errors='coerce'); d[value_col]=pd.to_numeric(d[value_col],errors='coerce'); d=d.dropna().sort_values(date_col)
    if len(d)<8: raise ValueError('Forecasting requires at least 8 valid dated observations.')
    s=d.set_index(date_col)[value_col].resample('D').mean().interpolate(limit_direction='both')
    if len(s)<8: raise ValueError('Not enough observations after daily resampling.')
    sp=int(seasonal_period or 0); use_season=sp>=2 and len(s)>=2*sp
    model=ExponentialSmoothing(s,trend='add',seasonal='add' if use_season else None,seasonal_periods=sp if use_season else None,damped_trend=True,initialization_method='estimated').fit(optimized=True)
    pred=model.forecast(horizon); resid=np.asarray(model.resid); sigma=float(np.nanstd(resid,ddof=1)) if len(resid)>2 else 0
    out=[]
    for dt,v in pred.items(): out.append({'date':dt.isoformat(),'forecast':float(v),'lower_approx':float(v-1.96*sigma),'upper_approx':float(v+1.96*sigma)})
    return {'title':'Damped-trend seasonal forecast' if use_season else 'Damped-trend forecast','observations':len(s),'frequency':'daily','seasonal_period':sp if use_season else None,'residual_rmse':float(np.sqrt(np.nanmean(resid**2))),'forecast':out,'caveat':'Intervals are approximate residual-based bands, not guaranteed prediction intervals. Daily resampling may not suit every dataset.'}

def explain(df,target,features):
    cols=[c for c in features if c in df.columns and c!=target]
    if not cols: raise ValueError('Choose at least one feature column different from the target.')
    d=df[cols+[target]].dropna(subset=[target]).copy(); y=d[target]
    numeric=pd.to_numeric(y,errors='coerce'); is_reg=numeric.notna().mean()>0.95 and numeric.nunique()>12
    if is_reg: y=numeric
    else: y=y.astype(str)
    X=d[cols]; num=X.select_dtypes(include=np.number).columns.tolist(); cat=[c for c in cols if c not in num]
    pre=ColumnTransformer([('num',SimpleImputer(strategy='median'),num),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('onehot',OneHotEncoder(handle_unknown='ignore'))]),cat)],remainder='drop')
    estimator=ExtraTreesRegressor(n_estimators=180,random_state=42,min_samples_leaf=2,n_jobs=-1) if is_reg else ExtraTreesClassifier(n_estimators=180,random_state=42,min_samples_leaf=2,n_jobs=-1,class_weight='balanced')
    model=Pipeline([('prep',pre),('model',estimator)])
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=y if not is_reg and y.value_counts().min()>=2 else None)
    model.fit(Xtr,ytr); score=permutation_importance(model,Xte,yte,n_repeats=5,random_state=42,n_jobs=-1,scoring='r2' if is_reg else 'f1_weighted')
    ranking=sorted([{'feature':c,'importance_mean':float(v),'importance_std':float(s)} for c,v,s in zip(cols,score.importances_mean,score.importances_std)],key=lambda z:z['importance_mean'],reverse=True)
    return {'title':'Permutation feature importance','task':'regression' if is_reg else 'classification','holdout_rows':len(Xte),'holdout_score':float(r2_score(yte,model.predict(Xte))) if is_reg else float(f1_score(yte,model.predict(Xte),average='weighted',zero_division=0)),'score_name':'R²' if is_reg else 'weighted F1','features':ranking,'caveat':'Permutation importance measures predictive reliance on this holdout sample, not causation. Correlated features can share or mask importance.'}

def compare(df,target,features):
    cols=[c for c in features if c in df.columns and c!=target]
    d=df[cols+[target]].dropna(subset=[target]); y0=d[target]; numy=pd.to_numeric(y0,errors='coerce'); reg=numy.notna().mean()>.95 and numy.nunique()>12; y=numy if reg else y0.astype(str); X=d[cols]
    if len(d)<30: raise ValueError('Retraining comparison requires at least 30 rows with a target value.')
    num=X.select_dtypes(include=np.number).columns.tolist(); cat=[c for c in cols if c not in num]
    prep=ColumnTransformer([('num',SimpleImputer(strategy='median'),num),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('onehot',OneHotEncoder(handle_unknown='ignore'))]),cat)])
    strat=y if not reg and y.value_counts().min()>=2 else None
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.2,random_state=42,stratify=strat)
    models=[('Random Forest',RandomForestRegressor(n_estimators=220,random_state=42,n_jobs=-1) if reg else RandomForestClassifier(n_estimators=220,random_state=42,n_jobs=-1,class_weight='balanced')),('Extra Trees',ExtraTreesRegressor(n_estimators=220,random_state=42,n_jobs=-1) if reg else ExtraTreesClassifier(n_estimators=220,random_state=42,n_jobs=-1,class_weight='balanced'))]
    rows=[]
    for name,est in models:
        pipe=Pipeline([('prep',prep),('model',est)]); pipe.fit(Xtr,ytr); p=pipe.predict(Xte)
        rows.append({'model':name,'mae':float(mean_absolute_error(yte,p)) if reg else None,'rmse':float(np.sqrt(mean_squared_error(yte,p))) if reg else None,'r2':float(r2_score(yte,p)) if reg else None,'accuracy':float(accuracy_score(yte,p)) if not reg else None,'weighted_f1':float(f1_score(yte,p,average='weighted',zero_division=0)) if not reg else None})
    metric='rmse' if reg else 'weighted_f1'; rows.sort(key=lambda z:z[metric],reverse=not reg)
    return {'title':'Baseline retraining comparison','task':'regression' if reg else 'classification','training_rows':len(Xtr),'holdout_rows':len(Xte),'ranking_metric':metric,'candidates':rows,'suggested_candidate':rows[0]['model'],'caveat':'This is a fresh baseline comparison, not automatic replacement of a deployed model. Review leakage, temporal ordering, subgroup performance and business costs before promotion.'}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--file',required=True); p.add_argument('--mode',choices=['drift','forecast','explain','compare'],required=True); p.add_argument('--baseline'); p.add_argument('--current'); p.add_argument('--column'); p.add_argument('--date'); p.add_argument('--target'); p.add_argument('--features',default=''); p.add_argument('--horizon',type=int,default=12); p.add_argument('--seasonal-period',type=int,default=0); a=p.parse_args()
    try:
        if a.mode=='drift':
            base=pd.read_csv(a.baseline); cur=pd.read_csv(a.current); cols=[c for c in base.columns if c in cur.columns and pd.api.types.is_numeric_dtype(base[c]) and pd.api.types.is_numeric_dtype(cur[c])];
            if not cols: raise ValueError('No shared numeric columns found for PSI drift checks.')
            result={'title':'Numeric feature drift report','features':{c:psi(base[c],cur[c]) for c in cols},'caveat':'PSI is a screening metric, not proof of model degradation. Compare representative, time-aligned samples.'}
        else:
            df=pd.read_csv(a.file); features=[x.strip() for x in a.features.split(',') if x.strip()]
            if a.mode=='forecast': result=forecast(df,a.date,a.target,max(1,min(a.horizon,120)),a.seasonal_period)
            elif a.mode=='explain': result=explain(df,a.target,features)
            else: result=compare(df,a.target,features)
        print(json.dumps({'success':True,'result':result},allow_nan=False))
    except Exception as ex: print(json.dumps({'success':False,'error':str(ex)})); sys.exit(1)
if __name__=='__main__': main()
