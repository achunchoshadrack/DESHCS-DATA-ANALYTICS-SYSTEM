#!/usr/bin/env python3
"""Phase 10 supervised machine-learning training and evaluation engine."""
import argparse, json, warnings
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor, GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.tree import DecisionTreeClassifier, DecisionTreeRegressor
from sklearn.metrics import (accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report, roc_auc_score, r2_score, mean_absolute_error,
    mean_squared_error)
warnings.filterwarnings('ignore')

def load_data(path):
    p=Path(path); ext=p.suffix.lower()
    if ext in ('.csv','.txt','.tsv'):
        return pd.read_csv(p, sep='\t' if ext=='.tsv' else None, engine='python')
    if ext in ('.xlsx','.xls'): return pd.read_excel(p)
    if ext in ('.json','.jsonl','.ndjson'):
        try: return pd.read_json(p, lines=ext in ('.jsonl','.ndjson'))
        except ValueError: return pd.DataFrame(json.loads(p.read_text(encoding='utf-8')))
    if ext=='.xml': return pd.read_xml(p)
    raise ValueError('Unsupported dataset format for machine learning.')

def clean_json(v):
    if isinstance(v, dict): return {str(k):clean_json(x) for k,x in v.items()}
    if isinstance(v, (list,tuple)): return [clean_json(x) for x in v]
    if isinstance(v, (np.integer,)): return int(v)
    if isinstance(v, (np.floating,float)): return None if not np.isfinite(v) else float(v)
    if isinstance(v, np.ndarray): return clean_json(v.tolist())
    if pd.isna(v): return None
    return v.item() if hasattr(v,'item') else v

def make_model(task, algorithm, seed):
    if task=='classification':
        return {
            'random_forest': RandomForestClassifier(n_estimators=250, random_state=seed, class_weight='balanced', n_jobs=-1, min_samples_leaf=1),
            'decision_tree': DecisionTreeClassifier(random_state=seed, class_weight='balanced', min_samples_leaf=2),
            'gradient_boosting': GradientBoostingClassifier(random_state=seed, n_estimators=120, learning_rate=.05, max_depth=2)
        }[algorithm]
    return {
        'random_forest': RandomForestRegressor(n_estimators=250, random_state=seed, n_jobs=-1, min_samples_leaf=1),
        'decision_tree': DecisionTreeRegressor(random_state=seed, min_samples_leaf=2),
        'gradient_boosting': GradientBoostingRegressor(random_state=seed, n_estimators=120, learning_rate=.05, max_depth=2)
    }[algorithm]

def run(a):
    df=load_data(a.file)
    if df.empty or len(df)<20: raise ValueError('Training requires at least 20 dataset rows.')
    if a.target not in df.columns: raise ValueError('Target column does not exist in this dataset.')
    if a.target in a.features: raise ValueError('The target column cannot also be a predictor.')
    feature_list=[c.strip() for c in a.features.split(',') if c.strip()]
    requested=[c for c in feature_list if c in df.columns and c!=a.target]
    if len(requested)!=len(feature_list): raise ValueError('One or more predictor columns are not present in the dataset.')
    if not requested: raise ValueError('Select at least one predictor column.')
    work=df[requested+[a.target]].copy().replace([np.inf,-np.inf],np.nan)
    work=work.dropna(subset=[a.target])
    y=work[a.target]
    # Classification is inferred for categorical targets and low-cardinality numeric targets.
    task='classification' if (not pd.api.types.is_numeric_dtype(y) or y.nunique()<=12) else 'regression'
    if task=='classification':
        if y.nunique()<2 or y.nunique()>20: raise ValueError('Classification target must contain between 2 and 20 distinct classes.')
        counts=y.value_counts()
        if counts.min()<2: raise ValueError('Each target class needs at least two observations.')
        y=y.astype(str)
        n_classes=int(y.nunique())
        test_count=max(int(np.ceil(len(work)*a.test_size)), n_classes)
        if len(work)-test_count<n_classes: raise ValueError('Not enough rows to create a stratified training and test split.')
        X=work[requested]
        stratify=y
    else:
        y=pd.to_numeric(y,errors='coerce')
        valid=y.notna(); work=work.loc[valid]; y=y.loc[valid]; X=work[requested]
        if len(work)<20: raise ValueError('At least 20 usable numeric-target observations are required.')
        test_count=max(2,int(np.ceil(len(work)*a.test_size)))
        stratify=None
    if len(X)<20: raise ValueError('Too few usable rows after removing missing target values.')
    nums=X.select_dtypes(include=['number','bool']).columns.tolist()
    cats=[c for c in X.columns if c not in nums]
    transformers=[]
    if nums: transformers.append(('numeric',Pipeline([('imputer',SimpleImputer(strategy='median')),('scaler',StandardScaler())]),nums))
    if cats: transformers.append(('categorical',Pipeline([('imputer',SimpleImputer(strategy='most_frequent')),('encoder',OneHotEncoder(handle_unknown='ignore'))]),cats))
    prep=ColumnTransformer(transformers, remainder='drop')
    X_train,X_test,y_train,y_test=train_test_split(X,y,test_size=test_count,random_state=a.seed,stratify=stratify)
    model=make_model(task,a.algorithm,a.seed)
    pipe=Pipeline([('preprocessor',prep),('model',model)])
    pipe.fit(X_train,y_train); pred=pipe.predict(X_test)
    metrics={}; roc_points=None
    if task=='classification':
        labels=sorted(pd.Series(y).astype(str).unique().tolist())
        cm=confusion_matrix(y_test,pred,labels=labels)
        metrics={'accuracy':float(accuracy_score(y_test,pred)),
          'precision_weighted':float(precision_score(y_test,pred,average='weighted',zero_division=0)),
          'recall_weighted':float(recall_score(y_test,pred,average='weighted',zero_division=0)),
          'f1_weighted':float(f1_score(y_test,pred,average='weighted',zero_division=0))}
        auc=None
        if len(labels)==2 and hasattr(pipe,'predict_proba'):
            try:
                from sklearn.metrics import roc_curve
                probabilities=pipe.predict_proba(X_test)[:,1]
                auc=float(roc_auc_score(y_test,probabilities)); metrics['roc_auc']=auc
                fpr,tpr,_=roc_curve(y_test,probabilities,pos_label=pipe.classes_[1])
                roc_points={'false_positive_rate':fpr.tolist(),'true_positive_rate':tpr.tolist()}
            except Exception: pass
        confusion={'labels':labels,'matrix':cm.tolist()}
        report=classification_report(y_test,pred,output_dict=True,zero_division=0)
    else:
        rmse=float(np.sqrt(mean_squared_error(y_test,pred)))
        metrics={'r_squared':float(r2_score(y_test,pred)) if len(y_test)>1 else None,
          'mean_absolute_error':float(mean_absolute_error(y_test,pred)), 'root_mean_squared_error':rmse}
        confusion=None; report=None
    fitted=pipe.named_steps['model']
    importance=[]
    if hasattr(fitted,'feature_importances_'):
        try:
            names=pipe.named_steps['preprocessor'].get_feature_names_out()
            pairs=sorted(zip(names,fitted.feature_importances_),key=lambda z:float(z[1]),reverse=True)[:30]
            importance=[{'feature':str(n),'importance':float(v)} for n,v in pairs]
        except Exception: pass
    artifact=Path(a.artifact).resolve(); artifact.parent.mkdir(parents=True,exist_ok=True)
    joblib.dump({'pipeline':pipe,'task':task,'target':a.target,'features':requested,'algorithm':a.algorithm,'trained_rows':len(X_train)},artifact)
    result={'title':f'{a.algorithm.replace("_"," ").title()} model evaluation','task':task,'algorithm':a.algorithm,
      'target':a.target,'features':requested,'rows_used':len(X),'training_rows':len(X_train),'test_rows':len(X_test),
      'test_fraction':len(X_test)/len(X),'metrics':metrics,'confusion_matrix':confusion,
      'classification_report':report,'roc_curve':roc_points,'feature_importance':importance,
      'actual_sample':[str(x) for x in list(y_test.iloc[:40])], 'predicted_sample':[str(x) for x in list(pred[:40])],
      'artifact_path':str(artifact),'interpretation':'This evaluation uses a single held-out test split. It is not a guarantee of future performance. Check data leakage, representativeness, class balance, temporal structure and domain-specific costs before deployment.'}
    return clean_json(result)

def main():
    p=argparse.ArgumentParser();p.add_argument('--file',required=True);p.add_argument('--target',required=True);p.add_argument('--features',required=True)
    p.add_argument('--algorithm',choices=['random_forest','decision_tree','gradient_boosting'],default='random_forest')
    p.add_argument('--test-size',type=float,default=.25);p.add_argument('--seed',type=int,default=42);p.add_argument('--artifact',required=True)
    a=p.parse_args()
    try:
        if not .15<=a.test_size<=.4: raise ValueError('Test fraction must be between 0.15 and 0.40.')
        if not 0<=a.seed<=1000000: raise ValueError('Invalid random seed.')
        result=run(a); print(json.dumps({'success':True,'result':result},ensure_ascii=False,allow_nan=False))
    except Exception as exc:
        print(json.dumps({'success':False,'error':str(exc)},ensure_ascii=False)); raise SystemExit(2)
if __name__=='__main__': main()
