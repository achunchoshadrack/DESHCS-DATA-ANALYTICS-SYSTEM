#!/usr/bin/env python3
"""Phase 15: reproducible automated CSV analytics pipeline."""
import argparse, json, os, sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, IsolationForest
from sklearn.metrics import accuracy_score, f1_score, mean_absolute_error, mean_squared_error, r2_score


def run(args):
    df = pd.read_csv(args.file, low_memory=False)
    if df.empty or len(df.columns) < 1: raise ValueError('The CSV file has no usable rows or columns.')
    if len(df) > 250000 or len(df.columns) > 250: raise ValueError('Limit is 250,000 rows and 250 columns per run.')
    original_rows, original_cols = df.shape
    missing = df.isna().sum().to_dict()
    duplicate_rows = int(df.duplicated().sum())
    recommendations = []
    for c, n in missing.items():
        if n: recommendations.append({'type':'missing_values','column':str(c),'count':int(n),'recommendation':'Review missingness; use median for numeric or most-frequent for categorical when appropriate.'})
    for c in df.columns:
        if df[c].nunique(dropna=True) <= 1: recommendations.append({'type':'constant_column','column':str(c),'recommendation':'Consider removing this column because it has no variation.'})
        if df[c].nunique(dropna=True) == len(df): recommendations.append({'type':'possible_identifier','column':str(c),'recommendation':'Check whether this unique-valued column is an identifier rather than a predictive feature.'})
    cleaned = df.drop_duplicates().copy()
    # Keep rows; impute only where values can be sensibly inferred, and preserve categorical types.
    for c in cleaned.columns:
        if pd.api.types.is_numeric_dtype(cleaned[c]):
            if cleaned[c].isna().any(): cleaned[c] = cleaned[c].fillna(cleaned[c].median())
        elif cleaned[c].isna().any():
            mode = cleaned[c].mode(dropna=True)
            if len(mode): cleaned[c] = cleaned[c].fillna(mode.iloc[0])
            else: cleaned[c] = cleaned[c].fillna('Unknown')
    # Outlier screening uses numeric columns only; no rows are automatically deleted.
    numeric = cleaned.select_dtypes(include=np.number)
    anomaly = {'available':False,'flagged_rows':0,'method':'Isolation Forest','note':'No numeric features available.'}
    if numeric.shape[1] and len(cleaned) >= 20:
        matrix = numeric.replace([np.inf,-np.inf],np.nan).fillna(numeric.median()).fillna(0)
        detector = IsolationForest(contamination=float(args.contamination), random_state=42, n_estimators=150)
        labels = detector.fit_predict(matrix)
        anomaly = {'available':True,'flagged_rows':int((labels==-1).sum()),'flagged_fraction':round(float((labels==-1).mean()),5),'method':'Isolation Forest','note':'Anomalies are flagged for review; records are not automatically removed.'}
    model = {'available':False,'reason':'Select a target column to run baseline predictive modelling.'}
    if args.target:
        target = args.target
        if target not in cleaned.columns: raise ValueError('Selected target column does not exist.')
        features = [c for c in cleaned.columns if c != target]
        usable = cleaned.dropna(subset=[target])
        if len(features)<1 or len(usable)<30: raise ValueError('Predictive modelling requires at least one feature and 30 rows with a target.')
        y = usable[target]
        classification = (not pd.api.types.is_numeric_dtype(y)) or y.nunique() <= min(20, max(2, int(len(y)*0.05)))
        if y.nunique()<2: raise ValueError('Target must contain at least two distinct values.')
        X = usable[features]
        numeric_features = X.select_dtypes(include=np.number).columns.tolist()
        categorical_features = [c for c in features if c not in numeric_features]
        transformers=[]
        if numeric_features: transformers.append(('num',Pipeline([('impute',SimpleImputer(strategy='median')),('scale',StandardScaler())]),numeric_features))
        if categorical_features: transformers.append(('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore'))]),categorical_features))
        prep=ColumnTransformer(transformers)
        stratify=y if classification and y.value_counts().min()>=2 else None
        Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=.25,random_state=42,stratify=stratify)
        estimator=RandomForestClassifier(n_estimators=180,random_state=42,class_weight='balanced_subsample') if classification else RandomForestRegressor(n_estimators=180,random_state=42)
        pipe=Pipeline([('preprocess',prep),('model',estimator)])
        pipe.fit(Xtr,ytr); pred=pipe.predict(Xte)
        if classification:
            metrics={'accuracy':round(float(accuracy_score(yte,pred)),4),'weighted_f1':round(float(f1_score(yte,pred,average='weighted',zero_division=0)),4)}
            task='classification'
        else:
            metrics={'mae':round(float(mean_absolute_error(yte,pred)),4),'rmse':round(float(np.sqrt(mean_squared_error(yte,pred))),4),'r2':round(float(r2_score(yte,pred)),4)}
            task='regression'
        model={'available':True,'task':task,'algorithm':'Random Forest baseline','target':target,'rows_train':len(Xtr),'rows_test':len(Xte),'metrics':metrics,'warning':'Baseline holdout metrics are not a guarantee of future performance. Check leakage, class balance and validation design.'}
    # Save cleaned data only when explicitly requested by caller.
    if args.cleaned_out:
        Path(args.cleaned_out).parent.mkdir(parents=True,exist_ok=True)
        export = cleaned.copy()
        for c in export.select_dtypes(include=['object','string']).columns:
            export[c] = export[c].map(lambda value: "'" + value if isinstance(value,str) and value.lstrip().startswith(('=','+','-','@','\t','\r')) else value)
        export.to_csv(args.cleaned_out,index=False)
    numeric_stats={}
    for c in numeric.columns:
        s=numeric[c].replace([np.inf,-np.inf],np.nan).dropna()
        if len(s): numeric_stats[str(c)]={'mean':round(float(s.mean()),4),'median':round(float(s.median()),4),'std':round(float(s.std()),4) if len(s)>1 else 0.0}
    result={'title':'Automated analytics pipeline','dataset':{'rows':original_rows,'columns':original_cols,'rows_after_deduplication':len(cleaned),'duplicate_rows':duplicate_rows,'missing_by_column':{str(k):int(v) for k,v in missing.items()}},'numeric_summary':numeric_stats,'anomaly_detection':anomaly,'predictive_model':model,'recommendations':recommendations,'cleaning_actions':['Removed exact duplicate rows.','Imputed numeric missing values with column medians.','Imputed categorical missing values with most-frequent values (or Unknown if entirely missing).'],'caveats':['Automatic imputation may be inappropriate for some datasets; inspect the source and missingness mechanism.','Anomaly flags are review indicators, not proof of errors.','Target type detection is heuristic; verify classification versus regression.','This run does not establish causality.']}
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--file',required=True);p.add_argument('--target',default='');p.add_argument('--contamination',type=float,default=.05);p.add_argument('--cleaned-out',default='')
    a=p.parse_args()
    try: print(json.dumps({'success':True,'result':run(a)},allow_nan=False))
    except Exception as ex: print(json.dumps({'success':False,'error':str(ex)}));sys.exit(2)
