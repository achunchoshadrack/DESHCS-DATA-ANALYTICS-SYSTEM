#!/usr/bin/env python3
"""Local, explainable predictive insight engine for DESHCS Phase 45."""
import argparse, json, math
from pathlib import Path
import numpy as np
import pandas as pd

MAX_ROWS=250_000

def _num(v):
    try:
        x=float(v)
        return round(x,6) if math.isfinite(x) else None
    except (TypeError,ValueError): return None

def analyse(path: Path, target: str|None=None, horizon: int=5):
    if not path.is_file(): raise ValueError('Dataset file not found.')
    df=pd.read_csv(path,nrows=MAX_ROWS,low_memory=False)
    if df.empty or len(df.columns)<1: raise ValueError('The dataset contains no usable records.')
    df.columns=[str(c) for c in df.columns]
    numeric=list(df.select_dtypes(include='number').columns)
    insights=[]; recommendations=[]; profiles=[]
    for col in numeric:
        s=df[col].replace([np.inf,-np.inf],np.nan).dropna()
        if len(s)<4: continue
        q1,q3=s.quantile([.25,.75]); iqr=q3-q1
        low,high=q1-1.5*iqr,q3+1.5*iqr
        count=int(((s<low)|(s>high)).sum()) if iqr>0 else 0
        std=float(s.std(ddof=0)); cv=abs(std/float(s.mean())) if s.mean()!=0 else None
        profiles.append({'column':col,'count':int(len(s)),'mean':_num(s.mean()),'median':_num(s.median()),'std':_num(std),'min':_num(s.min()),'max':_num(s.max()),'outliers_iqr':count,'outlier_percent':_num(count/max(len(s),1)*100),'coefficient_of_variation':_num(cv)})
        if count:
            insights.append({'type':'outlier','priority':'medium' if count/len(s)<.05 else 'high','title':f'Potential outliers in {col}','detail':f'{count:,} values ({count/len(s)*100:.1f}%) fall outside the 1.5×IQR fences. Validate them before removal.'})
        if cv is not None and cv>.5:
            insights.append({'type':'variability','priority':'medium','title':f'High relative variability in {col}','detail':f'The standard deviation is {cv:.2f} times the absolute mean. Consider segment-level analysis.'})
    if not numeric: raise ValueError('No numeric columns were found. Predictive analysis requires at least one numeric field.')
    if target not in numeric: target=numeric[0]
    y=pd.to_numeric(df[target],errors='coerce').replace([np.inf,-np.inf],np.nan)
    valid=y.dropna(); n=len(valid)
    if n<6: raise ValueError(f'Target {target} needs at least 6 numeric observations; found {n}.')
    # Deterministic holdout in original row order. Simple linear trend is transparent and dependency-light.
    positions=np.arange(len(y),dtype=float); mask=y.notna().to_numpy(); x=positions[mask]; values=y.to_numpy(dtype=float)[mask]
    split=max(3,int(len(values)*.8)); split=min(split,len(values)-2)
    x_train,x_test=x[:split],x[split:]; y_train,y_test=values[:split],values[split:]
    slope,intercept=np.polyfit(x_train,y_train,1)
    pred=intercept+slope*x_test
    mae=float(np.mean(np.abs(y_test-pred))); rmse=float(np.sqrt(np.mean((y_test-pred)**2)))
    denom=float(np.sum((y_test-np.mean(y_train))**2)); r2=1-float(np.sum((y_test-pred)**2))/denom if denom>0 else None
    baseline=float(np.mean(y_train)); baseline_mae=float(np.mean(np.abs(y_test-baseline)))
    improvement=((baseline_mae-mae)/baseline_mae*100) if baseline_mae else None
    all_slope,all_intercept=np.polyfit(x,values,1)
    start=float(values[-1]); forecast=[]
    for step in range(1,max(1,min(int(horizon),30))+1):
        estimate=all_intercept+all_slope*(float(x[-1])+step)
        forecast.append({'step':step,'predicted':_num(estimate),'change_from_last':_num(estimate-start),'lower_approx':_num(estimate-1.96*rmse),'upper_approx':_num(estimate+1.96*rmse)})
    # Feature associations, with explicit caveat that association is not causation.
    feature_scores=[]
    for col in numeric:
        if col==target: continue
        pair=pd.concat([pd.to_numeric(df[col],errors='coerce'),y],axis=1).dropna()
        if len(pair)>=6 and pair.iloc[:,0].nunique()>1 and pair.iloc[:,1].nunique()>1:
            corr=float(pair.iloc[:,0].corr(pair.iloc[:,1]))
            if math.isfinite(corr): feature_scores.append({'feature':col,'correlation':_num(corr),'absolute_correlation':abs(corr),'paired_rows':int(len(pair))})
    feature_scores.sort(key=lambda z:z['absolute_correlation'],reverse=True)
    for f in feature_scores[:3]:
        if f['absolute_correlation']>=.35:
            insights.append({'type':'association','priority':'normal','title':f"{f['feature']} is associated with {target}",'detail':f"Pearson correlation {f['correlation']:.2f} across {f['paired_rows']:,} paired rows. This does not establish causation."})
    if improvement is not None and improvement>0:
        model_note=f'The row-order linear trend reduced holdout MAE by {improvement:.1f}% versus a training-mean baseline.'
    elif improvement is not None:
        model_note=f'The row-order linear trend did not beat the training-mean baseline (MAE change {improvement:.1f}%). Treat forecasts cautiously.'
    else: model_note='A baseline comparison was unavailable because the baseline error was zero.'
    if abs(all_slope)>1e-12:
        direction='increasing' if all_slope>0 else 'decreasing'
        insights.append({'type':'trend','priority':'normal','title':f'{target} has an estimated {direction} row-order trend','detail':f'Estimated change is {all_slope:.4g} target units per row. Row order is used as a time proxy only; confirm records are chronologically ordered.'})
    recommendations.append({'title':'Validate the forecast against domain context','reason':model_note,'action':'Compare the holdout errors with an acceptable business error threshold before operational use.'})
    if feature_scores:
        recommendations.append({'title':'Investigate the strongest associated fields','reason':f"{feature_scores[0]['feature']} has the strongest observed linear association with {target} (r={feature_scores[0]['correlation']:.2f}).",'action':'Use subject-matter knowledge and controlled analysis to test whether this relationship is meaningful.'})
    if any(p['outliers_iqr'] for p in profiles):
        recommendations.append({'title':'Review flagged outliers','reason':'IQR screening found values outside conventional fences.','action':'Check source records and business rules; do not automatically delete flagged observations.'})
    if not insights: insights.append({'type':'overview','priority':'normal','title':'No strong automated signal found','detail':'The available numeric fields did not produce prominent outlier, variability or association signals under the current heuristics.'})
    return {'ok':True,'target':target,'rows_analysed':int(len(df)),'valid_target_rows':n,'numeric_columns':numeric,'model':{'name':'Univariate linear trend','training_rows':int(split),'test_rows':int(len(y_test)),'mae':_num(mae),'rmse':_num(rmse),'r2':_num(r2),'baseline_mae':_num(baseline_mae),'mae_improvement_percent':_num(improvement),'interpretation':model_note},'trend':{'slope_per_row':_num(all_slope),'intercept':_num(all_intercept),'last_observed':_num(start),'forecast':forecast},'feature_associations':feature_scores[:10],'profiles':profiles,'insights':insights[:30],'recommendations':recommendations,'limitations':['Local statistical heuristics only; no external LLM or cloud provider is called.','Forecasts use row position as a time proxy and are meaningful only when row order represents sequence.','The holdout split preserves row order but is not a substitute for domain-specific backtesting.','Approximate forecast bands use holdout RMSE and are not calibrated prediction intervals.','Correlation does not establish causation; outlier flags are review prompts, not deletion instructions.','Only the first 250,000 CSV rows are analysed.']}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--file',required=True);ap.add_argument('--target',default='');ap.add_argument('--horizon',type=int,default=5);a=ap.parse_args()
    try: print(json.dumps({'ok':True,'result':analyse(Path(a.file),a.target or None,a.horizon)},ensure_ascii=False,allow_nan=False))
    except Exception as exc: print(json.dumps({'ok':False,'error':str(exc)},ensure_ascii=False));raise SystemExit(1)
