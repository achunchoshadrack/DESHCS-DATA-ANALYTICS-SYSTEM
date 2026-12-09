#!/usr/bin/env python3
"""Phase 47 dashboard query engine: filtered chart and KPI payloads, local-only."""
import argparse, json, os, sys
try:
    from .phase46_visualization import read_csv, profile, render, num
except ImportError:
    from phase46_visualization import read_csv, profile, render, num

OPS = {'equals', 'contains', 'gt', 'gte', 'lt', 'lte', 'not_empty', 'is_empty'}

def apply_filters(rows, filters):
    active = [f for f in filters if isinstance(f, dict) and f.get('column')]
    result = rows
    for f in active[:8]:
        col, op, target = str(f.get('column')), str(f.get('operator', 'equals')), str(f.get('value', ''))
        if op not in OPS: raise ValueError('Unsupported dashboard filter operator.')
        if op in ('gt','gte','lt','lte'):
            t = num(target)
            if t is None: raise ValueError('Numeric filters require a numeric comparison value.')
            def keep(row):
                v = num(row.get(col))
                if v is None: return False
                return {'gt':v>t,'gte':v>=t,'lt':v<t,'lte':v<=t}[op]
        elif op == 'is_empty': keep = lambda row: not str(row.get(col) or '').strip()
        elif op == 'not_empty': keep = lambda row: bool(str(row.get(col) or '').strip())
        elif op == 'contains': keep = lambda row: target.casefold() in str(row.get(col) or '').casefold()
        else: keep = lambda row: str(row.get(col) or '').strip().casefold() == target.casefold()
        result = [row for row in result if keep(row)]
    return result

def run(path, mode, payload):
    headers, rows = read_csv(path)
    if mode == 'profile':
        return {'columns': profile(headers, rows), 'rows': len(rows), 'filtered_rows': len(rows)}
    filters = payload.get('filters', [])
    if not isinstance(filters, list): raise ValueError('Dashboard filters must be a list.')
    for f in filters:
        if not isinstance(f, dict): raise ValueError('Invalid dashboard filter.')
        col = f.get('column')
        if col not in headers: raise ValueError('A selected filter column is not in this dataset.')
        if f.get('operator') in ('gt', 'gte', 'lt', 'lte'):
            sample = [str(row.get(col) or '').strip() for row in rows[:1000]]
            sample = [value for value in sample if value]
            if not sample or sum(num(value) is not None for value in sample) / len(sample) < 0.85:
                raise ValueError('Numeric comparisons require a numeric dataset column.')
    selected = apply_filters(rows, filters)
    if mode == 'chart':
        return {'chart': render(headers, selected, payload.get('chart', {})), 'rows_after_filters': len(selected)}
    if mode == 'kpi':
        metric = payload.get('metric', 'count'); column = payload.get('column')
        if metric == 'count': value = len(selected)
        else:
            if column not in headers: raise ValueError('Select a valid numeric KPI column.')
            vals = [num(r.get(column)) for r in selected]; vals = [v for v in vals if v is not None]
            if not vals: value = None
            elif metric == 'sum': value = sum(vals)
            elif metric == 'average': value = sum(vals)/len(vals)
            elif metric == 'min': value = min(vals)
            elif metric == 'max': value = max(vals)
            else: raise ValueError('Unsupported KPI metric.')
        return {'value': round(value, 6) if value is not None else None, 'rows_after_filters': len(selected), 'metric': metric, 'column': column}
    raise ValueError('Unsupported mode.')

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--file',required=True); ap.add_argument('--mode',choices=['profile','chart','kpi'],required=True); a=ap.parse_args()
    try:
        payload=json.load(sys.stdin) if a.mode!='profile' else {}
        print(json.dumps({'ok':True,'result':run(a.file,a.mode,payload)},ensure_ascii=False,allow_nan=False))
    except Exception as exc:
        print(json.dumps({'ok':False,'error':str(exc)},ensure_ascii=False)); sys.exit(1)
if __name__=='__main__': main()
