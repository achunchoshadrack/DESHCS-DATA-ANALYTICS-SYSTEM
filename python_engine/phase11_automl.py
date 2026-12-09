#!/usr/bin/env python3
"""Phase 11: bounded AutoML search and safe batch prediction."""
import argparse, json, os, sys, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from joblib import dump, load
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier, HistGradientBoostingClassifier, RandomForestRegressor, ExtraTreesRegressor, HistGradientBoostingRegressor, GradientBoostingClassifier, GradientBoostingRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score, roc_auc_score, mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split, StratifiedKFold, KFold, cross_val_score, RandomizedSearchCV
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler, LabelEncoder
warnings.filterwarnings('ignore')

def read_frame(path):
    p=Path(path)
    if p.suffix.lower() in ('.xlsx','.xls'): return pd.read_excel(p)
    if p.suffix.lower() in ('.json','.jsonl','.ndjson'):
        return pd.read_json(p, lines=p.suffix.lower() in ('.jsonl','.ndjson'))
    return pd.read_csv(p, sep='\t' if p.suffix.lower()=='.tsv' else None, engine='python')

def emit(obj): print(json.dumps(obj, ensure_ascii=False, default=lambda x: x.item() if hasattr(x,'item') else str(x)))

def train(a):
    df=read_frame(a.file)
    features=[x for x in a.features.split(',') if x]
    if a.target not in df or not features or any(x not in df for x in features): raise ValueError('Target or predictor columns are missing.')
    if a.target in features: raise ValueError('Target cannot also be a predictor.')
    df=df[features+[a.target]].replace([np.inf,-np.inf],np.nan).dropna(subset=[a.target])
    if len(df)<30: raise ValueError('AutoML requires at least 30 rows with a target value.')
    X=df[features].copy(); y=df[a.target].copy()
    if y.nunique()<2: raise ValueError('Target must contain at least two distinct values.')
    if y.nunique()>30 and not (pd.api.types.is_numeric_dtype(y) and y.nunique()/len(y)>.2): task='regression'
    elif pd.api.types.is_numeric_dtype(y) and y.nunique()>30 and y.nunique()/len(y)>.2: task='regression'
    else: task='classification'
    if task=='classification':
        counts=y.value_counts()
        if counts.min()<3: raise ValueError('Each classification class needs at least 3 rows for cross-validation.')
        if len(counts)>30: raise ValueError('Classification target has more than 30 classes; check whether it is actually a numeric outcome.')
        strat=y
    else:
        y=pd.to_numeric(y,errors='coerce'); valid=y.notna(); X=X.loc[valid];y=y.loc[valid]
        if len(y)<30: raise ValueError('Too few numeric target rows after conversion.')
        strat=None
    numeric=list(X.select_dtypes(include=['number','bool']).columns)
    categorical=[c for c in features if c not in numeric]
    transformers=[]
    if numeric: transformers.append(('numeric',Pipeline([('imputer',SimpleImputer(strategy='median')),('scale',StandardScaler())]),numeric))
    if categorical: transformers.append(('categorical',Pipeline([('imputer',SimpleImputer(strategy='most_frequent')),('onehot',OneHotEncoder(handle_unknown='ignore',min_frequency=2))]),categorical))
    prep=ColumnTransformer(transformers,remainder='drop')
    if task=='classification':
        candidates={
          'logistic_regression':(LogisticRegression(max_iter=1500,class_weight='balanced'),{'model__C':[0.1,1.0,5.0]}),
          'random_forest':(RandomForestClassifier(class_weight='balanced',n_jobs=-1),{'model__n_estimators':[150,300],'model__max_depth':[None,8,16],'model__min_samples_leaf':[1,3]}),
          'extra_trees':(ExtraTreesClassifier(class_weight='balanced',n_jobs=-1),{'model__n_estimators':[150,300],'model__max_depth':[None,8,16],'model__min_samples_leaf':[1,3]}),
          'gradient_boosting':(GradientBoostingClassifier(),{'model__n_estimators':[100,180],'model__learning_rate':[0.03,0.08],'model__max_depth':[2,3]})}
        scoring='f1_weighted'; cv=StratifiedKFold(n_splits=3,shuffle=True,random_state=a.seed)
    else:
        candidates={
          'ridge_regression':(Ridge(),{'model__alpha':[0.1,1.0,10.0,50.0]}),
          'random_forest':(RandomForestRegressor(n_jobs=-1),{'model__n_estimators':[150,300],'model__max_depth':[None,8,16],'model__min_samples_leaf':[1,3]}),
          'extra_trees':(ExtraTreesRegressor(n_jobs=-1),{'model__n_estimators':[150,300],'model__max_depth':[None,8,16],'model__min_samples_leaf':[1,3]}),
          'gradient_boosting':(GradientBoostingRegressor(),{'model__n_estimators':[100,180],'model__learning_rate':[0.03,0.08],'model__max_depth':[2,3]})}
        scoring='neg_root_mean_squared_error';cv=KFold(n_splits=3,shuffle=True,random_state=a.seed)
    stratify=strat if task=='classification' else None
    Xtr,Xte,ytr,yte=train_test_split(X,y,test_size=a.test_size,random_state=a.seed,stratify=stratify)
    leaderboard=[];best=None
    for name,(est,params) in candidates.items():
        pipe=Pipeline([('preprocess',prep),('model',est)])
        search=RandomizedSearchCV(pipe,params,n_iter=min(a.iterations,6),scoring=scoring,cv=cv,random_state=a.seed,n_jobs=1,refit=True,error_score='raise')
        try:
            search.fit(Xtr,ytr); score=float(search.best_score_)
            leaderboard.append({'algorithm':name,'cv_score':score,'scoring':scoring,'best_params':search.best_params_})
            if best is None or score>best[0]: best=(score,name,search.best_estimator_,search.best_params_)
        except Exception as ex:
            leaderboard.append({'algorithm':name,'error':str(ex)[:300]})
    if best is None: raise ValueError('All candidate models failed. Check your columns, missing values and data types.')
    score,name,model,params=best; pred=model.predict(Xte)
    if task=='classification':
        metrics={'accuracy':float(accuracy_score(yte,pred)),'precision_weighted':float(precision_score(yte,pred,average='weighted',zero_division=0)),'recall_weighted':float(recall_score(yte,pred,average='weighted',zero_division=0)),'f1_weighted':float(f1_score(yte,pred,average='weighted',zero_division=0))}
        if len(np.unique(yte))==2 and hasattr(model,'predict_proba'):
            try: metrics['roc_auc']=float(roc_auc_score(yte,model.predict_proba(Xte)[:,1]))
            except Exception: pass
    else:
        metrics={'r2':float(r2_score(yte,pred)),'mae':float(mean_absolute_error(yte,pred)),'rmse':float(np.sqrt(mean_squared_error(yte,pred)))}
    artifact=Path(a.artifact);artifact.parent.mkdir(parents=True,exist_ok=True)
    dump({'pipeline':model,'task':task,'features':features,'target':a.target,'algorithm':name},artifact)
    result={'task':task,'selected_algorithm':name,'metrics':metrics,'cv_best_score':score,'scoring':scoring,'best_params':params,'leaderboard':leaderboard,'rows_used':int(len(df)),'train_rows':int(len(Xtr)),'test_rows':int(len(Xte)),'features':features,'target':a.target,'actual_sample':[str(v) for v in list(yte.iloc[:20])],'predicted_sample':[str(v) for v in list(pred[:20])],'interpretation':f"Selected {name} using 3-fold cross-validation optimizing {scoring}. Holdout metrics are reported separately; they are not a guarantee of future performance."}
    emit({'success':True,'result':result})

def predict(a):
    bundle=load(a.artifact); model=bundle['pipeline']; features=bundle['features']
    frame=read_frame(a.file)
    missing=[c for c in features if c not in frame]
    if missing: raise ValueError('Prediction file is missing required columns: '+', '.join(missing))
    out=pd.DataFrame({'prediction':model.predict(frame[features]).astype(str)})
    # Prevent spreadsheet formula execution when downloaded predictions are opened.
    out['prediction']=out['prediction'].map(lambda value: "'"+value if value.lstrip().startswith(('=','+','-','@','\t','\r')) else value)
    if bundle['task']=='classification' and hasattr(model,'predict_proba'):
        try:
            probs=model.predict_proba(frame[features]);out['confidence']=probs.max(axis=1)
        except Exception: pass
    if a.output: out.to_csv(a.output,index=False)
    emit({'success':True,'result':{'rows':len(out),'predictions':out.head(100).to_dict(orient='records'),'output':a.output}})

if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    t=sub.add_parser('train');t.add_argument('--file',required=True);t.add_argument('--target',required=True);t.add_argument('--features',required=True);t.add_argument('--artifact',required=True);t.add_argument('--test-size',type=float,default=.2);t.add_argument('--seed',type=int,default=42);t.add_argument('--iterations',type=int,default=4)
    q=sub.add_parser('predict');q.add_argument('--file',required=True);q.add_argument('--artifact',required=True);q.add_argument('--output')
    args=p.parse_args()
    try: train(args) if args.mode=='train' else predict(args)
    except Exception as exc: emit({'success':False,'error':str(exc)});sys.exit(1)
