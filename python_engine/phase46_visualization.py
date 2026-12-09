#!/usr/bin/env python3
"""Phase 46 local chart-data engine. Reads CSV and emits safe JSON only."""
import argparse, csv, json, math, os, sys
from collections import defaultdict, Counter

MAX_ROWS = 250000

def num(v):
    try:
        x=float(str(v).replace(',','').strip())
        return x if math.isfinite(x) else None
    except (ValueError, TypeError): return None

def read_csv(path):
    if not os.path.isfile(path): raise ValueError('Dataset file is unavailable.')
    with open(path,'r',encoding='utf-8-sig',newline='') as f:
        reader=csv.DictReader(f)
        if not reader.fieldnames: raise ValueError('CSV has no header row.')
        headers=[str(x) for x in reader.fieldnames]
        rows=[]
        for row in reader:
            rows.append(row)
            if len(rows)>=MAX_ROWS: break
    return headers, rows

def profile(headers, rows):
    cols=[]
    for h in headers:
        vals=[(r.get(h) or '').strip() for r in rows]
        nonempty=[v for v in vals if v!='']
        numeric=sum(num(v) is not None for v in nonempty)
        cols.append({'name':h,'type':'numeric' if nonempty and numeric/len(nonempty)>=0.85 else 'categorical','nonempty':len(nonempty),'unique':len(set(nonempty))})
    return cols

def render(headers, rows, cfg):
    kind=cfg.get('type','bar'); x=cfg.get('x'); y=cfg.get('y'); agg=cfg.get('aggregation','count')
    if x not in headers: raise ValueError('Choose a valid category or X column.')
    if kind not in ('bar','line','doughnut','histogram','scatter'): raise ValueError('Unsupported chart type.')
    if agg not in ('count','sum','average','min','max'): raise ValueError('Unsupported aggregation.')
    if kind in ('histogram','scatter') and (not y or y not in headers): y=x if kind=='histogram' else None
    if kind=='scatter':
        if not y or y not in headers: raise ValueError('Scatter charts require both X and Y numeric columns.')
        points=[]
        for r in rows:
            a=num(r.get(x)); b=num(r.get(y))
            if a is not None and b is not None:
                points.append({'x':a,'y':b})
                if len(points)>=1500: break
        if len(points)<2: raise ValueError('At least two numeric pairs are required for a scatter chart.')
        return {'title':cfg.get('title') or f'{y} vs {x}','type':'scatter','labels':[],'values':[],'points':points,'rows_used':len(rows),'aggregation':'none'}
    if kind=='histogram':
        values=[num(r.get(y)) for r in rows]; values=[v for v in values if v is not None]
        if len(values)<2: raise ValueError('Histogram requires at least two numeric values.')
        lo=min(values); hi=max(values); bins= min(12,max(5,int(math.sqrt(len(values)))))
        if hi==lo: bins=1
        width=(hi-lo)/bins if bins>1 else 1
        counts=[0]*bins
        for v in values: counts[min(bins-1,int((v-lo)/width))]+=1
        labels=[f'{lo+i*width:.3g}–{lo+(i+1)*width:.3g}' for i in range(bins)] if bins>1 else [f'{lo:.3g}']
        return {'title':cfg.get('title') or f'Distribution of {y}','type':'bar','labels':labels,'values':counts,'points':[],'rows_used':len(rows),'aggregation':'frequency'}
    buckets=defaultdict(list)
    for r in rows:
        label=(r.get(x) or '').strip() or '(Blank)'
        if y and y in headers:
            v=num(r.get(y))
            if v is not None: buckets[label].append(v)
            elif agg=='count': buckets[label].append(1.0)
        else: buckets[label].append(1.0)
    if not buckets: raise ValueError('No usable values were found for this chart.')
    def aggregate(v):
        if agg=='count': return len(v)
        if not v: return 0
        if agg=='sum': return sum(v)
        if agg=='average': return sum(v)/len(v)
        if agg=='min': return min(v)
        return max(v)
    pairs=sorted(((k,aggregate(v)) for k,v in buckets.items()),key=lambda z:(-z[1],z[0]))[:30]
    return {'title':cfg.get('title') or f'{agg.title()} by {x}','type':kind,'labels':[p[0] for p in pairs],'values':[round(float(p[1]),6) for p in pairs],'points':[],'rows_used':len(rows),'aggregation':agg,'value_column':y or 'Record count'}

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--file',required=True); ap.add_argument('--mode',choices=['profile','render'],default='profile'); a=ap.parse_args()
    try:
        headers,rows=read_csv(a.file)
        if a.mode=='profile': result={'columns':profile(headers,rows),'rows':len(rows),'truncated':len(rows)>=MAX_ROWS}
        else:
            cfg=json.load(sys.stdin); result=render(headers,rows,cfg)
        print(json.dumps({'ok':True,'result':result},ensure_ascii=False,allow_nan=False))
    except Exception as exc:
        print(json.dumps({'ok':False,'error':str(exc)},ensure_ascii=False)); sys.exit(1)
if __name__=='__main__': main()
