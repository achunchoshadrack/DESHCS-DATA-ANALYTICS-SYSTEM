#!/usr/bin/env python3
"""Deterministic, local-first analytical intelligence for DESHCS Phase 43."""
import argparse, json, math, re
from pathlib import Path
import pandas as pd

MAX_ROWS=250_000

def safe(v):
    if pd.isna(v): return None
    if hasattr(v,'item'): v=v.item()
    if isinstance(v,float) and (math.isnan(v) or math.isinf(v)): return None
    return v if isinstance(v,(str,int,float,bool)) else str(v)

def analyse(path: Path, question: str=''):
    if not path.is_file(): raise ValueError('Dataset file not found')
    df=pd.read_csv(path,nrows=MAX_ROWS,low_memory=False)
    if df.empty or len(df.columns)==0: raise ValueError('The CSV has no usable rows or columns.')
    df.columns=[str(c) for c in df.columns]
    numeric=list(df.select_dtypes(include='number').columns)
    categorical=[c for c in df.columns if c not in numeric]
    rows=len(df); insights=[]; profiles=[]
    for c in df.columns:
        s=df[c]; missing=int(s.isna().sum()); unique=int(s.nunique(dropna=True))
        item={'name':c,'type':'numeric' if c in numeric else 'categorical/text','missing':missing,'missing_percent':round(missing/max(rows,1)*100,2),'unique':unique}
        if c in numeric and s.notna().any():
            d=s.dropna(); item['stats']={'mean':safe(d.mean()),'median':safe(d.median()),'min':safe(d.min()),'max':safe(d.max()),'std':safe(d.std())}
            if d.nunique()>1:
                insights.append({'kind':'numeric','title':f'{c}: central tendency','detail':f'Mean {d.mean():.3g}; median {d.median():.3g}; observed range {d.min():.3g} to {d.max():.3g}.','priority':'normal'})
        else:
            top=s.dropna().astype(str).value_counts().head(3)
            item['top_values']=[{'value':str(k),'count':int(v)} for k,v in top.items()]
        if missing:
            insights.append({'kind':'quality','title':f'{c}: missing values','detail':f'{missing:,} of {rows:,} rows ({missing/max(rows,1)*100:.1f}%) are missing.','priority':'high' if missing/max(rows,1)>=.2 else 'normal'})
        profiles.append(item)
    duplicate=int(df.duplicated().sum())
    if duplicate: insights.append({'kind':'quality','title':'Duplicate records detected','detail':f'{duplicate:,} exact duplicate rows ({duplicate/max(rows,1)*100:.1f}%). Review before removing; duplicates may be valid repeated events.','priority':'high'})
    # Correlations: report only strongest meaningful pairs, without implying causation.
    if len(numeric)>=2:
        corr=df[numeric].corr(numeric_only=True).abs(); pairs=[]
        for i,a in enumerate(numeric):
            for b in numeric[i+1:]:
                v=corr.loc[a,b]
                if pd.notna(v): pairs.append((float(v),a,b,float(df[numeric].corr(numeric_only=True).loc[a,b])))
        for strength,a,b,signed in sorted(pairs,reverse=True)[:3]:
            if strength>=.65: insights.append({'kind':'relationship','title':f'{a} and {b} move together','detail':f'Pearson correlation is {signed:.2f} across available paired values. This is association, not evidence of causation.','priority':'normal'})
    # Recommend a chart using column types/cardinality.
    if numeric and categorical:
        cat=next((c for c in categorical if df[c].nunique(dropna=True)<=20),categorical[0]); metric=numeric[0]
        chart={'type':'bar','title':f'{metric} by {cat}','category':cat,'metric':metric,'reason':'A compact category count makes group differences easier to compare.'}
    elif len(numeric)>=2:
        chart={'type':'scatter','title':f'{numeric[0]} versus {numeric[1]}','x':numeric[0],'y':numeric[1],'reason':'A scatter plot helps inspect relationships and outliers.'}
    elif numeric:
        chart={'type':'histogram','title':f'Distribution of {numeric[0]}','metric':numeric[0],'reason':'A histogram reveals spread, skew and unusual values.'}
    else:
        chart={'type':'bar','title':f'Frequency of {df.columns[0]}','category':df.columns[0],'reason':'A frequency chart summarizes the most common categories.'}
    # Lightweight question answering grounded only in uploaded data.
    q=question.strip(); answer='Ask about row counts, missing values, duplicates, a column average, minimum, maximum, or most frequent category.'
    if q:
        ql=q.lower(); chosen=next((c for c in df.columns if c.lower() in ql),None)
        if any(w in ql for w in ['how many rows','number of rows','record count','row count']): answer=f'The analysed file contains {rows:,} rows and {len(df.columns):,} columns.'
        elif 'duplicate' in ql: answer=f'There are {duplicate:,} exact duplicate rows in the analysed data.'
        elif 'missing' in ql or 'null' in ql: answer=f'There are {int(df.isna().sum().sum()):,} missing cells across {rows:,} rows and {len(df.columns):,} columns.'
        elif chosen and chosen in numeric:
            s=df[chosen].dropna()
            if s.empty: answer=f'Column {chosen} has no numeric values available.'
            elif any(w in ql for w in ['average','mean']): answer=f'The mean of {chosen} is {s.mean():.6g} (n={len(s):,}).'
            elif 'median' in ql: answer=f'The median of {chosen} is {s.median():.6g} (n={len(s):,}).'
            elif 'minimum' in ql or re.search(r'\bmin\b',ql): answer=f'The minimum of {chosen} is {s.min():.6g}.'
            elif 'maximum' in ql or re.search(r'\bmax\b',ql): answer=f'The maximum of {chosen} is {s.max():.6g}.'
            else: answer=f'{chosen}: mean {s.mean():.6g}, median {s.median():.6g}, minimum {s.min():.6g}, maximum {s.max():.6g}.'
        elif chosen:
            vc=df[chosen].dropna().astype(str).value_counts()
            answer=f'Most frequent value in {chosen}: {vc.index[0]} ({int(vc.iloc[0]):,} rows).' if len(vc) else f'Column {chosen} has no non-missing values.'
        elif 'column' in ql: answer='Columns: '+', '.join(df.columns[:40])+('.' if len(df.columns)<=40 else ' …')
    # Generate a safe, non-executable SQL illustration only; never execute user text.
    sql=None
    if q and any(k in q.lower() for k in ['sql','query','select','average','mean','count','total','sum']):
        if re.search(r'\b(count|how many|number of rows)\b',q.lower()): sql='SELECT COUNT(*) AS row_count FROM your_table;'
        elif chosen and chosen in numeric and ('average' in q.lower() or 'mean' in q.lower()):
            col='`'+chosen.replace('`','``')+'`'; sql=f'SELECT AVG({col}) AS average_value FROM your_table;'
        elif chosen and chosen in numeric and ('sum' in q.lower() or 'total' in q.lower()):
            col='`'+chosen.replace('`','``')+'`'; sql=f'SELECT SUM({col}) AS total_value FROM your_table;'
        else: sql='SELECT * FROM your_table LIMIT 100;'
    summary=f'The dataset contains {rows:,} rows and {len(df.columns):,} columns. '
    summary+=f'{int(df.isna().sum().sum()):,} cells are missing and {duplicate:,} exact duplicate rows were found. '
    summary+=f'{len(numeric)} numeric and {len(categorical)} categorical/text columns were identified.'
    if not insights: insights.append({'kind':'overview','title':'No high-priority pattern detected','detail':'The initial scan did not find missing values, duplicates or strong numeric correlations. Explore domain-specific questions before drawing conclusions.','priority':'normal'})
    return {'ok':True,'rows':rows,'columns':len(df.columns),'numeric_count':len(numeric),'categorical_count':len(categorical),'missing_cells':int(df.isna().sum().sum()),'duplicates':duplicate,'summary':summary,'insights':insights[:30],'profiles':profiles,'chart':chart,'question':q,'answer':answer,'sql_suggestion':sql,'limitations':['Local statistical heuristics are used; no external LLM or cloud provider is called.','Correlation does not establish causation.','Only the first 250,000 CSV rows are analysed.','Generated SQL is illustrative and is not executed.']}

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--file',required=True); ap.add_argument('--question',default=''); ap.add_argument('--output',required=True); a=ap.parse_args()
    try:
        result=analyse(Path(a.file),a.question); Path(a.output).write_text(json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2),encoding='utf-8'); print(json.dumps({'ok':True,'result':result},ensure_ascii=False,allow_nan=False))
    except Exception as e:
        print(json.dumps({'ok':False,'error':str(e)},ensure_ascii=False)); raise SystemExit(1)
