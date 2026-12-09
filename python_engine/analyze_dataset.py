#!/usr/bin/env python3
"""Phase 3 statistical analysis CLI. Reads a profiled dataset and emits JSON."""
import argparse, json, sys, warnings
from pathlib import Path
import pandas as pd
import numpy as np
from scipy import stats
from profile_dataset import load_excel_table

warnings.filterwarnings('ignore')

def clean(v):
    if isinstance(v, dict): return {str(k): clean(x) for k,x in v.items()}
    if isinstance(v, (list,tuple)): return [clean(x) for x in v]
    if isinstance(v, (np.integer,)): return int(v)
    if isinstance(v, (np.floating,)): return None if not np.isfinite(v) else float(v)
    if isinstance(v, float) and not np.isfinite(v): return None
    if pd.isna(v) if not isinstance(v,(dict,list,tuple)) else False: return None
    return v.item() if hasattr(v,'item') else v

def load(path):
    p=Path(path); ext=p.suffix.lower()
    if ext in ('.csv','.txt','.tsv'): return pd.read_csv(p, sep='\t' if ext=='.tsv' else None, engine='python')
    if ext in ('.xlsx','.xls'): return load_excel_table(p)[0]
    if ext in ('.json','.jsonl','.ndjson'):
        try: return pd.read_json(p, lines=ext in ('.jsonl','.ndjson'))
        except ValueError: return pd.DataFrame(json.loads(p.read_text(encoding='utf-8')))
    if ext=='.xml': return pd.read_xml(p)
    raise ValueError('Unsupported dataset format')

def run(df, kind, x=None, y=None, group=None):
    if df.empty: raise ValueError('The selected dataset contains no records.')
    numeric=df.select_dtypes(include='number')
    if kind=='descriptive':
        desc=numeric.describe().T.replace({np.nan:None}).to_dict(orient='index')
        return {'title':'Descriptive statistics','method':'Count, mean, standard deviation, minimum, quartiles and maximum','table':desc,'rows':len(df),'numeric_columns':list(numeric.columns),'interpretation':f'{len(df):,} records and {len(df.columns)} variables were analyzed. Numeric summaries are shown for {len(numeric.columns)} columns.'}
    if kind=='frequency':
        col=x or (df.columns[0] if len(df.columns) else None)
        if col not in df: raise ValueError('Choose a valid variable for frequency analysis.')
        counts=df[col].astype('string').fillna('(Missing)').value_counts(dropna=False).head(100)
        return {'title':f'Frequency distribution: {col}','variable':col,'table':{str(k):int(v) for k,v in counts.items()},'total':int(counts.sum()),'interpretation':f'The table displays the most frequent values for {col}; categories are capped at 100 for readability.'}
    if kind=='correlation':
        if len(numeric.columns)<2: raise ValueError('Correlation requires at least two numeric variables.')
        corr=numeric.corr(method='pearson').round(6)
        return {'title':'Pearson correlation matrix','method':'Pearson product-moment correlation','variables':list(corr.columns),'matrix':corr.where(pd.notna(corr),None).to_dict(),'interpretation':'Coefficients range from -1 to +1. Values near either extreme indicate stronger linear association; correlation does not establish causation.'}
    if kind=='ttest':
        if x not in df or group not in df: raise ValueError('Select a numeric outcome and a grouping variable.')
        vals=df[[x,group]].copy(); vals[x]=pd.to_numeric(vals[x],errors='coerce'); vals=vals.dropna(); levels=list(vals[group].unique())
        if len(levels)!=2: raise ValueError('Independent-samples t-test requires exactly two groups with non-missing data.')
        a=vals.loc[vals[group]==levels[0],x].astype(float); b=vals.loc[vals[group]==levels[1],x].astype(float)
        if min(len(a),len(b))<2: raise ValueError('Each group must contain at least two observations.')
        test=stats.ttest_ind(a,b,equal_var=False,nan_policy='omit'); diff=float(a.mean()-b.mean())
        return {'title':'Welch independent-samples t-test','outcome':x,'grouping_variable':group,'selected_variables':[x,group],'groups':{str(levels[0]):{'n':len(a),'mean':a.mean()},str(levels[1]):{'n':len(b),'mean':b.mean()}},'statistic':test.statistic,'p_value':test.pvalue,'mean_difference':diff,'interpretation':('The difference is statistically significant at the 0.05 level.' if test.pvalue<.05 else 'The difference is not statistically significant at the 0.05 level.')+' Interpret alongside sample size, confidence intervals and study design.'}
    if kind=='chi_square':
        if x not in df or y not in df: raise ValueError('Select two categorical variables.')
        table=pd.crosstab(df[x],df[y])
        if table.shape[0]<2 or table.shape[1]<2: raise ValueError('Chi-square requires at least two categories in each variable.')
        stat,p,dof,expected=stats.chi2_contingency(table)
        return {'title':'Chi-square test of independence','variables':[x,y],'selected_variables':[x,y],'contingency_table':table.to_dict(),'statistic':stat,'p_value':p,'degrees_freedom':dof,'expected_minimum':expected.min(),'interpretation':('Evidence of an association between the variables at the 0.05 level.' if p<.05 else 'No statistically significant association detected at the 0.05 level.')+' Check expected cell frequencies before relying on the approximation.'}
    if kind=='regression':
        if x not in df or y not in df: raise ValueError('Select predictor (X) and outcome (Y) variables.')
        vals=df[[x,y]].apply(pd.to_numeric,errors='coerce').dropna()
        if len(vals)<3 or vals[x].nunique()<2: raise ValueError('Regression needs at least three complete records and variation in X.')
        slope,intercept,r,p,se=stats.linregress(vals[x],vals[y])
        return {'title':'Simple linear regression','predictor':x,'outcome':y,'selected_variables':[x,y],'n':len(vals),'intercept':intercept,'slope':slope,'r_squared':r*r,'r':r,'p_value_slope':p,'standard_error_slope':se,'interpretation':f'Estimated outcome = {intercept:.4g} + ({slope:.4g} × {x}). R²={r*r:.3f}; this describes in-sample linear fit, not causal impact.'}
    if kind=='anova':
        if x not in df or group not in df: raise ValueError('Select a numeric outcome and a grouping variable.')
        vals=df[[x,group]].copy(); vals[x]=pd.to_numeric(vals[x],errors='coerce'); vals=vals.dropna(); grouped=list(vals.groupby(group,sort=False)); groups=[part[x].astype(float).values for _,part in grouped]
        if len(groups)<2 or any(len(g)<2 for g in groups): raise ValueError('One-way ANOVA needs at least two groups with two or more observations each.')
        f,p=stats.f_oneway(*groups)
        group_results={str(name):{'n':int(len(part)),'mean':float(part[x].mean()),'standard_deviation':float(part[x].std(ddof=1) or 0)} for name,part in grouped}
        return {'title':'One-way ANOVA','outcome':x,'grouping_variable':group,'group_count':len(groups),'group_sizes':[len(g) for g in groups],'group_means':{name:values['mean'] for name,values in group_results.items()},'groups':group_results,'selected_variables':[x,group],'statistic_F':f,'p_value':p,'interpretation':('At least one group mean differs at the 0.05 level; use a post-hoc test to locate differences.' if p<.05 else 'No statistically significant difference among group means detected at the 0.05 level.')+' Check independence, residual normality and variance homogeneity.'}
    raise ValueError('Unknown analysis type')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--file',required=True); ap.add_argument('--analysis',required=True); ap.add_argument('--x'); ap.add_argument('--y'); ap.add_argument('--group'); args=ap.parse_args()
    try:
        df=load(args.file); result=run(df,args.analysis,args.x,args.y,args.group)
        # ASCII-only output keeps PHP JSON decoding reliable under Windows code pages.
        print(json.dumps({'success':True,'result':clean(result)},ensure_ascii=True,allow_nan=False))
    except Exception as exc:
        print(json.dumps({'success':False,'error':str(exc)},ensure_ascii=True)); sys.exit(2)
if __name__=='__main__': main()
