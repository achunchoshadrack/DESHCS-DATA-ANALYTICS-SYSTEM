#!/usr/bin/env python3
"""Phase 44 local conversational analytics query engine."""
from __future__ import annotations
import argparse, json, re
from pathlib import Path
import pandas as pd

AGGS = {
    'average': 'mean', 'avg': 'mean', 'mean': 'mean',
    'sum': 'sum', 'total': 'sum', 'maximum': 'max', 'max': 'max',
    'minimum': 'min', 'min': 'min', 'median': 'median',
    'count': 'count', 'number': 'count', 'standard deviation': 'std', 'std': 'std'
}

def norm(s: str) -> str:
    return re.sub(r'[^a-z0-9]+', ' ', str(s).lower()).strip()

def find_column(text: str, columns):
    t = norm(text)
    matches = []
    for c in columns:
        cn = norm(c)
        if cn and re.search(r'(?<![a-z0-9])'+re.escape(cn)+r'(?![a-z0-9])', t):
            matches.append(c)
    return max(matches, key=lambda x: len(norm(x))) if matches else None

def quote_ident(name: str) -> str:
    return '`' + str(name).replace('`', '``') + '`'

def query_dataset(csv_path: str, question: str, history=None):
    df = pd.read_csv(csv_path, nrows=250000)
    if df.empty: raise ValueError('The dataset contains no rows.')
    q = question.strip(); ql = q.lower(); history = history or []
    columns = list(df.columns)
    numeric = [c for c in columns if pd.api.types.is_numeric_dtype(df[c])]
    chosen = find_column(q, columns)
    # Follow-up context: use the previous referenced field when the new question uses a pronoun.
    if not chosen and history and re.search(r'\b(it|that|those|same column|same field|there)\b', ql):
        chosen = history[-1].get('column')
    group = None
    gm = re.search(r'\b(?:by|per|for each|grouped by)\s+(.+?)(?:\s+(?:where|with|having|sorted|ordered|top|limit)\b|[?.]|$)', q, re.I)
    if gm: group = find_column(gm.group(1), columns)
    filters=[]; mask=pd.Series(True,index=df.index)
    # Recognize simple, explicit comparisons: column greater/less/equal value.
    for c in columns:
        cn=re.escape(str(c))
        pat=r'(?<!\w)'+cn+r'\s*(?:is\s*)?(greater than|more than|above|over|less than|below|under|at least|at most|equal to|equals|is)\s*["\']?(-?\d+(?:\.\d+)?)'
        m=re.search(pat,q,re.I)
        if m and c in numeric:
            op=m.group(1).lower(); val=float(m.group(2)); series=pd.to_numeric(df[c],errors='coerce')
            if op in ('greater than','more than','above','over'): cond=series>val; symbol='>'
            elif op in ('less than','below','under'): cond=series<val; symbol='<'
            elif op=='at least': cond=series>=val; symbol='>='
            elif op=='at most': cond=series<=val; symbol='<='
            else: cond=series==val; symbol='='
            mask &= cond.fillna(False); filters.append({'column':c,'operator':symbol,'value':val})
    # Categorical exact-value filters, only when explicitly expressed as "where column is value".
    for c in columns:
        m=re.search(r'\bwhere\s+'+re.escape(str(c))+r'\s+(?:is|equals)\s+["\']?([^,;?.]+)',q,re.I)
        if m and c not in numeric:
            val=m.group(1).strip().strip('"\'')
            mask &= df[c].astype(str).str.casefold().eq(val.casefold()); filters.append({'column':c,'operator':'=','value':val})
    view=df.loc[mask].copy(); rows=len(view)
    agg=next((v for k,v in AGGS.items() if re.search(r'\b'+re.escape(k)+r'\b',ql)),None)
    if re.search(r'\bhow many\b|\bcount\b|\bnumber of rows\b',ql): agg='count'
    answer=''; table=[]; sql=''; metric=chosen if chosen in numeric else None
    if group:
        target=metric or (chosen if chosen and chosen!=group else None)
        if agg and target:
            grouped=view.groupby(group,dropna=False)[target]
            calc=getattr(grouped,agg if agg!='count' else 'count')()
            calc=calc.sort_values(ascending=False).head(25)
            table=[{'group':str(k),'value':(None if pd.isna(v) else float(v))} for k,v in calc.items()]
            answer=f'{agg.title()} of {target} grouped by {group}, showing {len(table)} groups from {rows:,} matching rows.'
            fn={'mean':'AVG','sum':'SUM','max':'MAX','min':'MIN','median':'AVG','count':'COUNT','std':'STDDEV'}[agg]
            sql=f'SELECT {quote_ident(group)}, {fn}({quote_ident(target)}) AS value FROM your_table'+where_sql(filters)+f' GROUP BY {quote_ident(group)} ORDER BY value DESC LIMIT 25;'
        else:
            vc=view[group].astype(str).value_counts().head(25)
            table=[{'group':str(k),'value':int(v)} for k,v in vc.items()]
            answer=f'Rows grouped by {group}: {len(table)} most frequent groups from {rows:,} matching rows.'
            sql=f'SELECT {quote_ident(group)}, COUNT(*) AS row_count FROM your_table'+where_sql(filters)+f' GROUP BY {quote_ident(group)} ORDER BY row_count DESC LIMIT 25;'
    elif agg=='count' and not metric:
        answer=f'{rows:,} rows match the requested conditions.'
        sql='SELECT COUNT(*) AS row_count FROM your_table'+where_sql(filters)+';'
    elif agg and metric:
        s=pd.to_numeric(view[metric],errors='coerce').dropna()
        if len(s):
            val=float(getattr(s,agg)())
            answer=f'{agg.title()} {metric} = {val:,.4f} across {len(s):,} non-missing values in {rows:,} matching rows.'
        else: answer=f'No numeric values remain for {metric} after applying the filters.'
        fn={'mean':'AVG','sum':'SUM','max':'MAX','min':'MIN','median':'AVG','count':'COUNT','std':'STDDEV'}[agg]
        sql=f'SELECT {fn}({quote_ident(metric)}) AS result FROM your_table'+where_sql(filters)+';'
    elif re.search(r'\b(top|highest|largest|most)\b',ql) and metric:
        n=int(re.search(r'\btop\s+(\d+)\b',ql).group(1)) if re.search(r'\btop\s+(\d+)\b',ql) else 10
        n=max(1,min(n,50)); sub=view[[metric]+([chosen] if chosen and chosen!=metric else [])].copy()
        vals=pd.to_numeric(sub[metric],errors='coerce'); sub=sub.assign(_v=vals).nlargest(n,'_v')
        table=[{'value':float(r['_v'])} for _,r in sub.iterrows()]
        answer=f'Top {len(table)} values in {metric}, descending.'
        sql=f'SELECT {quote_ident(metric)} FROM your_table'+where_sql(filters)+f' ORDER BY {quote_ident(metric)} DESC LIMIT {n};'
    elif re.search(r'\b(columns|fields|schema)\b',ql):
        answer='Dataset columns: '+', '.join(map(str,columns))+'.'
        table=[{'column':str(c),'dtype':str(df[c].dtype),'missing':int(df[c].isna().sum())} for c in columns[:50]]
    elif re.search(r'\b(missing|null|empty)\b',ql):
        table=[{'column':str(c),'missing':int(view[c].isna().sum())} for c in columns if view[c].isna().any()]
        answer=f'{int(view.isna().sum().sum()):,} missing cells across {rows:,} matching rows.'
        sql='SELECT '+', '.join('SUM(CASE WHEN '+quote_ident(c)+' IS NULL THEN 1 ELSE 0 END) AS '+quote_ident(str(c)+'_missing') for c in columns[:30])+' FROM your_table'+where_sql(filters)+';'
    elif re.search(r'\b(correlations?|correlate|relationship)\b',ql) and len(numeric)>=2:
        corr=view[numeric].corr(numeric_only=True); pairs=[]
        for i,a in enumerate(numeric):
            for b in numeric[i+1:]:
                v=corr.loc[a,b]
                if pd.notna(v): pairs.append((abs(float(v)),a,b,float(v)))
        pairs.sort(reverse=True)
        table=[{'column_a':a,'column_b':b,'correlation':v} for _,a,b,v in pairs[:20]]
        answer='Computed pairwise Pearson correlations for numeric columns. Correlation does not establish causation.'
        sql='-- Correlation is calculated by the analytics engine; portable SQL varies by database.'
    else:
        answer=f'{rows:,} rows match the recognized filters. Ask for count, average, sum, min, max, median, missing values, correlations, or a grouping such as "average Revenue by Region".'
        sql='SELECT COUNT(*) AS matching_rows FROM your_table'+where_sql(filters)+';'
    return {'ok':True,'question':q,'answer':answer,'rows_matched':rows,'column':chosen,'group_by':group,'aggregation':agg,'filters':filters,'table':table,'sql_preview':sql,'follow_up_hint':'You can ask a follow-up such as "now group it by Region" or "only values above 100".','history_context':{'column':chosen,'group_by':group,'aggregation':agg}}

def where_sql(filters):
    if not filters:return ''
    bits=[]
    for f in filters:
        val=f['value']; lit=str(val) if isinstance(val,(int,float)) else "'"+str(val).replace("'","''")+"'"
        bits.append(quote_ident(f['column'])+' '+f['operator']+' '+lit)
    return ' WHERE '+' AND '.join(bits)

if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--file',required=True); ap.add_argument('--question',required=True); ap.add_argument('--history',default='[]'); a=ap.parse_args()
    try:
        hist=json.loads(a.history); result=query_dataset(a.file,a.question,hist)
        print(json.dumps({'ok':True,'result':result},ensure_ascii=False,allow_nan=False))
    except Exception as exc:
        print(json.dumps({'ok':False,'error':str(exc)},ensure_ascii=False)); raise SystemExit(1)
