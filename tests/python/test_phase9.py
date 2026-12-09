import json, subprocess, sys, tempfile
from pathlib import Path
import pandas as pd
ROOT=Path(__file__).resolve().parents[2]
ENGINE=ROOT/'python_engine'/'phase9_engine.py'

def run(df, analysis, **args):
    with tempfile.TemporaryDirectory() as td:
        f=Path(td)/'sample.csv'; df.to_csv(f,index=False)
        cmd=[sys.executable,str(ENGINE),'--file',str(f),'--analysis',analysis]
        for k,v in args.items(): cmd += ['--'+k,str(v)]
        p=subprocess.run(cmd,capture_output=True,text=True)
        data=json.loads(p.stdout)
        assert p.returncode==0 and data['success'], data
        return data['result']

def main():
    df=pd.DataFrame({'score':[4,5,6,7,8,9,10,11,12,13,14,15], 'hours':[1,2,2,3,4,4,5,6,6,7,8,9], 'team':['A']*6+['B']*6, 'segment':['x','y']*6})
    assert len(run(df,'recommend')['recommendations'])>=4
    assert 'p_value' in run(df,'shapiro',x='score')
    assert 'normality' in run(df,'assumptions',x='score',group='team')
    assert 'p_value' in run(df,'mann_whitney',x='score',group='team')
    assert 'p_value' in run(df,'kruskal',x='score',group='team')
    assert 'rho' in run(df,'spearman',x='score',y='hours')
    assert 'coefficients' in run(df,'multiple_regression',y='score',predictors='hours')
    assert len(run(df,'forecast',y='score',horizon=3)['forecast']['values'])==3
    assert 'cramers_v' in run(df,'chi_square',x='team',y='segment')
    print('Phase 9 tests passed: recommendations, diagnostics, non-parametric tests, Spearman, OLS, forecast and chi-square.')
if __name__=='__main__': main()
