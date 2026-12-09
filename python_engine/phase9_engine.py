#!/usr/bin/env python3
"""Phase 9 statistical intelligence engine. Outputs machine-readable JSON."""
import argparse, json, sys, warnings
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
warnings.filterwarnings('ignore')

def safe(v):
    if isinstance(v, dict): return {str(k): safe(x) for k,x in v.items()}
    if isinstance(v, (list,tuple)): return [safe(x) for x in v]
    if isinstance(v, (np.integer,)): return int(v)
    if isinstance(v, (np.floating,float)):
        return float(v) if np.isfinite(v) else None
    if isinstance(v, (np.bool_,)): return bool(v)
    if pd.isna(v) if not isinstance(v,(dict,list,tuple)) else False: return None
    return v.item() if hasattr(v,'item') else v

def load(path):
    p=Path(path); ext=p.suffix.lower()
    if ext=='.csv': return pd.read_csv(p)
    if ext=='.tsv': return pd.read_csv(p,sep='\t')
    if ext=='.txt': return pd.read_csv(p,sep=None,engine='python')
    if ext in ('.xlsx','.xls'): return pd.read_excel(p)
    if ext in ('.json','.jsonl','.ndjson'):
        try: return pd.read_json(p,lines=ext in ('.jsonl','.ndjson'))
        except ValueError: return pd.DataFrame(json.loads(p.read_text(encoding='utf-8')))
    if ext=='.xml': return pd.read_xml(p)
    raise ValueError('Unsupported dataset format.')

def numeric(df,col):
    if col not in df.columns: raise ValueError(f'Variable not found: {col}')
    s=pd.to_numeric(df[col],errors='coerce').replace([np.inf,-np.inf],np.nan).dropna()
    if len(s)<3: raise ValueError(f'{col} needs at least 3 valid numeric observations.')
    return s

def recommend(df):
    nums=list(df.select_dtypes(include='number').columns)
    cats=[c for c in df.columns if c not in nums and df[c].nunique(dropna=True)<=30]
    rec=[]
    if nums: rec.append({'analysis':'descriptive','label':'Descriptive statistics','reason':'Summarize numeric variables with mean, spread and quartiles.'})
    if len(nums)>=2:
        rec.append({'analysis':'spearman','label':'Spearman correlation','reason':'Assess monotonic association between two numeric or ordinal variables.'})
        rec.append({'analysis':'multiple_regression','label':'Multiple linear regression','reason':'Model a numeric outcome using multiple numeric predictors.'})
    if nums and cats:
        rec.append({'analysis':'mann_whitney','label':'Mann–Whitney U test','reason':'Compare a numeric outcome across exactly two groups without assuming normality.'})
        rec.append({'analysis':'kruskal','label':'Kruskal–Wallis test','reason':'Compare a numeric outcome across two or more independent groups.'})
        rec.append({'analysis':'assumptions','label':'Normality and variance checks','reason':'Inspect distribution normality and group variance before parametric comparisons.'})
    if len(cats)>=2: rec.append({'analysis':'chi_square','label':'Chi-square association','reason':'Test association between two categorical variables.'})
    if len(nums)>=1: rec.append({'analysis':'shapiro','label':'Shapiro–Wilk normality','reason':'Assess whether a numeric sample is compatible with a normal distribution.'})
    return {'title':'Suggested analyses','rows':len(df),'columns':len(df.columns),'numeric_variables':nums,'categorical_variables':cats,'recommendations':rec,'caution':'Suggestions depend on inferred data types and do not replace study-design review, independence checks or subject-matter judgement.'}

def run(df,a):
    if df.empty: raise ValueError('Dataset has no records.')
    kind=a.analysis; x=a.x; y=a.y; group=a.group
    if kind=='recommend': return recommend(df)
    if kind=='descriptive':
        n=df.select_dtypes(include='number')
        return {'title':'Extended descriptive statistics','method':'Count, mean, standard deviation, median, quartiles, skewness and kurtosis','table':n.describe().T.join(n.skew().rename('skewness')).join(n.kurtosis().rename('kurtosis')).replace({np.nan:None}).to_dict(orient='index'),'rows':len(df),'interpretation':'Review skewness and outliers alongside central tendency and dispersion.'}
    if kind=='shapiro':
        s=numeric(df,x); sample=s.sample(min(len(s),5000),random_state=42) if len(s)>5000 else s
        w,p=stats.shapiro(sample)
        return {'title':'Shapiro–Wilk normality test','variable':x,'n':len(sample),'statistic_W':w,'p_value':p,'interpretation':'Evidence against normality at alpha=0.05.' if p<.05 else 'No statistically significant evidence against normality at alpha=0.05. This does not prove normality.','caveat':'For large samples, small departures can be significant; inspect plots and model residuals.'}
    if kind=='assumptions':
        s=numeric(df,x); out={'title':'Distribution and variance diagnostics','normality':None,'variance_homogeneity':None}
        sample=s.sample(min(len(s),5000),random_state=42) if len(s)>5000 else s
        w,p=stats.shapiro(sample); out['normality']={'test':'Shapiro–Wilk','W':w,'p_value':p,'n':len(sample),'interpretation':'Evidence against normality' if p<.05 else 'No evidence against normality'}
        if group and group in df.columns:
            z=df[[x,group]].copy(); z[x]=pd.to_numeric(z[x],errors='coerce'); z=z.dropna(); groups=[g[x].values for _,g in z.groupby(group) if len(g)>1]
            if len(groups)>=2:
                lev=stats.levene(*groups,center='median'); out['variance_homogeneity']={'test':'Levene (median-centred)','statistic':lev.statistic,'p_value':lev.pvalue,'interpretation':'Evidence of unequal variances' if lev.pvalue<.05 else 'No evidence of unequal variances'}
        out['title']='Distribution and variance diagnostics'; out['interpretation']='Use these diagnostics with residual plots and the design assumptions; no single test establishes that a model is valid.'; return out
    if kind in ('mann_whitney','kruskal'):
        if not group or group not in df: raise ValueError('Choose a valid grouping variable.')
        z=df[[x,group]].copy(); z[x]=pd.to_numeric(z[x],errors='coerce'); z=z.dropna(); levels=list(z[group].unique()); arrays=[z.loc[z[group]==v,x].astype(float).values for v in levels]
        if kind=='mann_whitney':
            if len(arrays)!=2: raise ValueError('Mann–Whitney U requires exactly two independent groups.')
            if min(map(len,arrays))<2: raise ValueError('Each group needs at least two valid observations.')
            t=stats.mannwhitneyu(arrays[0],arrays[1],alternative='two-sided',method='auto'); title='Mann–Whitney U test'; stat_name='U'; statistic=t.statistic; p=t.pvalue
        else:
            if len(arrays)<2 or any(len(v)<2 for v in arrays): raise ValueError('Kruskal–Wallis requires at least two groups with two observations each.')
            t=stats.kruskal(*arrays); title='Kruskal–Wallis H test'; stat_name='H'; statistic=t.statistic; p=t.pvalue
        summaries={str(levels[i]):{'n':len(arrays[i]),'median':float(np.median(arrays[i]))} for i in range(len(levels))}
        return {'title':title,'outcome':x,'grouping_variable':group,'groups':summaries,'statistic_name':stat_name,'statistic':statistic,'p_value':p,'interpretation':'Statistically significant group distribution difference at alpha=0.05.' if p<.05 else 'No statistically significant group distribution difference detected at alpha=0.05.','caveat':'These rank tests compare distributions; interpreting them specifically as median differences requires comparable distribution shapes. Independent observations are required.'}
    if kind=='spearman':
        if not y: raise ValueError('Choose two numeric variables.')
        z=pd.DataFrame({'x':numeric(df,x),'y':pd.to_numeric(df[y],errors='coerce')}).dropna()
        if len(z)<3: raise ValueError('At least three paired numeric observations are required.')
        r,p=stats.spearmanr(z.x,z.y)
        return {'title':'Spearman rank correlation','variables':[x,y],'n':len(z),'rho':r,'p_value':p,'interpretation':'Evidence of a monotonic association at alpha=0.05.' if p<.05 else 'No statistically significant monotonic association detected at alpha=0.05.','caveat':'Association is not causation; ties and influential observations may affect interpretation.'}
    if kind=='multiple_regression':
        if not y: raise ValueError('Choose a numeric outcome variable.')
        predictors=[v.strip() for v in (a.predictors or x or '').split(',') if v.strip()]
        if not predictors or y in predictors or len(set(predictors))!=len(predictors): raise ValueError('Provide one or more distinct predictor columns, excluding the outcome.')
        missing=[c for c in predictors+[y] if c not in df.columns]
        if missing: raise ValueError('Unknown variable(s): '+', '.join(missing))
        z=df[predictors+[y]].apply(pd.to_numeric,errors='coerce').replace([np.inf,-np.inf],np.nan).dropna()
        if len(z)<len(predictors)+3: raise ValueError('Insufficient complete observations for the number of predictors.')
        if any(z[c].nunique()<2 for c in predictors): raise ValueError('Every predictor must have at least two distinct values.')
        import statsmodels.api as sm
        from statsmodels.stats.diagnostic import het_breuschpagan
        X=sm.add_constant(z[predictors],has_constant='add'); model=sm.OLS(z[y],X).fit(); resid=model.resid
        coeff={name:{'coefficient':float(model.params[name]),'standard_error':float(model.bse[name]),'t':float(model.tvalues[name]),'p_value':float(model.pvalues[name]),'ci_low':float(model.conf_int().loc[name,0]),'ci_high':float(model.conf_int().loc[name,1])} for name in model.params.index}
        diag={'durbin_watson':float(sm.stats.stattools.durbin_watson(resid))}
        if len(resid)>=3:
            sample=resid.sample(min(len(resid),5000),random_state=42) if len(resid)>5000 else resid
            sw=stats.shapiro(sample); diag['residual_shapiro']={'W':float(sw.statistic),'p_value':float(sw.pvalue),'n':len(sample)}
        if len(z)>len(predictors)+2:
            bp=het_breuschpagan(resid,model.model.exog); diag['breusch_pagan']={'LM':float(bp[0]),'p_value':float(bp[1]),'interpretation':'Possible heteroscedasticity' if bp[1]<.05 else 'No evidence of heteroscedasticity'}
        try:
            from statsmodels.stats.outliers_influence import variance_inflation_factor
            diag['vif']={predictors[i]:float(variance_inflation_factor(X[predictors].values,i)) for i in range(len(predictors))}
        except Exception: pass
        return {'title':'Multiple linear regression (OLS)','outcome':y,'predictors':predictors,'n':len(z),'r_squared':float(model.rsquared),'adjusted_r_squared':float(model.rsquared_adj),'f_statistic':float(model.fvalue) if model.fvalue is not None else None,'model_p_value':float(model.f_pvalue) if model.f_pvalue is not None else None,'coefficients':coeff,'diagnostics':diag,'interpretation':'Model fit and coefficient estimates are conditional associations, not causal effects. Review linearity, independence, residual distribution, homoscedasticity, multicollinearity and study design.'}
    if kind=='forecast':
        if not y: raise ValueError('Choose a numeric series variable in Outcome.')
        horizon=max(1,min(int(a.horizon or 6),36)); z=pd.DataFrame({'value':pd.to_numeric(df[y],errors='coerce')})
        if x and x in df.columns: z['date']=pd.to_datetime(df[x],errors='coerce'); z=z.dropna().sort_values('date')
        else: z=z.dropna()
        vals=z.value.astype(float).values
        if len(vals)<8: raise ValueError('Forecasting requires at least 8 valid observations.')
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        model=ExponentialSmoothing(vals,trend='add',damped_trend=True,initialization_method='estimated').fit(optimized=True)
        fc=model.forecast(horizon)
        labels=[d.strftime('%Y-%m-%d') for d in pd.date_range(z.date.iloc[-1],periods=horizon+1,freq='D')[1:]] if 'date' in z else [f'Period {len(vals)+i+1}' for i in range(horizon)]
        return {'title':'Damped-trend exponential smoothing forecast','series':y,'observations':len(vals),'horizon':horizon,'forecast':{'labels':labels,'values':fc.tolist()},'fit':{'AIC':float(model.aic) if np.isfinite(model.aic) else None,'SSE':float(model.sse)},'interpretation':'Forecasts extrapolate historical patterns and may fail under structural breaks, seasonality or changing conditions. Prediction intervals are not included in this model output.'}
    if kind=='chi_square':
        if not y: raise ValueError('Choose two categorical variables.')
        tab=pd.crosstab(df[x],df[y]);
        if tab.shape[0]<2 or tab.shape[1]<2: raise ValueError('Chi-square requires at least two categories in each variable.')
        chi,p,dof,exp=stats.chi2_contingency(tab); n=tab.to_numpy().sum(); denom=min(tab.shape)-1; v=float(np.sqrt(chi/(n*denom))) if denom>0 and n else None
        return {'title':'Chi-square test of independence','variables':[x,y],'contingency_table':tab.to_dict(),'statistic':chi,'degrees_freedom':int(dof),'p_value':p,'cramers_v':v,'expected_minimum':float(exp.min()),'interpretation':'Evidence of association at alpha=0.05.' if p<.05 else 'No statistically significant association detected at alpha=0.05.','caveat':'Inspect expected cell counts; sparse tables may require an exact or alternative procedure.'}
    raise ValueError('Unknown Phase 9 analysis.')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--file',required=True); ap.add_argument('--analysis',required=True); ap.add_argument('--x'); ap.add_argument('--y'); ap.add_argument('--group'); ap.add_argument('--predictors'); ap.add_argument('--horizon',type=int,default=6); a=ap.parse_args()
    try:
        df=load(a.file); print(json.dumps({'success':True,'result':safe(run(df,a))},ensure_ascii=False,allow_nan=False))
    except Exception as exc: print(json.dumps({'success':False,'error':str(exc)},ensure_ascii=False)); sys.exit(2)
if __name__=='__main__': main()
