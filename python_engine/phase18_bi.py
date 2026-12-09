#!/usr/bin/env python3
"""Phase 18: template-based business analytics, period comparison and exports."""
import argparse, json, os, sys
from datetime import timedelta
import pandas as pd
from xml.sax.saxutils import escape

def spreadsheet_safe(value):
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')):
        return "'" + value
    return value

def safe_spreadsheet_frame(frame):
    safe = frame.copy()
    safe.columns = [spreadsheet_safe(str(column)) for column in safe.columns]
    for column in safe.columns:
        if pd.api.types.is_object_dtype(safe[column].dtype) or pd.api.types.is_string_dtype(safe[column].dtype):
            safe[column] = safe[column].map(spreadsheet_safe)
    return safe

TEMPLATES = {
 'sales': {'label':'Sales & Finance','terms':['revenue','sales','amount','total','income','profit','price','value'], 'date':['date','order_date','invoice_date'], 'category':['product','item','category','region','customer']},
 'education': {'label':'Education & Student Performance','terms':['score','grade','mark','result','attendance','fee','average'], 'date':['date','term','semester','session'], 'category':['class','grade','department','subject','student']},
 'inventory': {'label':'Inventory & Stock','terms':['stock','quantity','qty','inventory','value','cost','price'], 'date':['date','updated_at','received_date'], 'category':['product','item','category','warehouse','supplier']},
 'hr': {'label':'Human Resources','terms':['salary','wage','performance','age','hours','rating'], 'date':['date','hire_date','joined_at'], 'category':['department','team','role','position','gender']},
 'operations': {'label':'Operational Performance','terms':['cost','duration','time','output','volume','units','score'], 'date':['date','created_at','timestamp'], 'category':['department','process','status','region','type']},
}

def norm(s): return ''.join(c for c in str(s).lower() if c.isalnum())
def choose(cols, words):
    for w in words:
        for c in cols:
            if norm(c)==norm(w): return c
    for w in words:
        for c in cols:
            if norm(w) in norm(c): return c
    return None

def load_csv(path):
    df=pd.read_csv(path, dtype_backend='numpy_nullable', low_memory=False)
    if len(df)>250000 or len(df.columns)>250: raise ValueError('Maximum supported dataset size is 250,000 rows and 250 columns.')
    if df.empty or len(df.columns)==0: raise ValueError('The CSV file contains no data.')
    return df

def analyse(path, cfg):
    df=load_csv(path); cols=list(df.columns); template=cfg.get('template','operations')
    if template not in TEMPLATES: template='operations'
    spec=TEMPLATES[template]
    date_col=cfg.get('date_column') or choose(cols,spec['date'])
    metric=cfg.get('metric_column') or choose(cols,spec['terms'])
    category=cfg.get('category_column') or choose(cols,spec['category'])
    numeric=[c for c in cols if pd.api.types.is_numeric_dtype(pd.to_numeric(df[c],errors='coerce'))]
    if metric not in numeric: metric=numeric[0] if numeric else None
    if category not in cols: category=next((c for c in cols if c!=date_col),None)
    if date_col not in cols: date_col=None
    base=df.copy(); date_series=None
    if date_col:
        date_series=pd.to_datetime(base[date_col],errors='coerce',utc=True).dt.tz_convert(None)
        base['_phase18_date']=date_series
    start=cfg.get('start_date') or ''; end=cfg.get('end_date') or ''
    filtered=base.copy()
    if date_col and (start or end):
        if start: filtered=filtered[filtered['_phase18_date']>=pd.Timestamp(start)]
        if end: filtered=filtered[filtered['_phase18_date']<pd.Timestamp(end)+pd.Timedelta(days=1)]
    if filtered.empty: raise ValueError('No records fall within the selected date range.')
    n=len(filtered); missing=int(filtered[cols].isna().sum().sum()); dup=int(filtered[cols].duplicated().sum())
    metric_values=pd.to_numeric(filtered[metric],errors='coerce').dropna() if metric else pd.Series(dtype=float)
    total=float(metric_values.sum()) if len(metric_values) else None
    average=float(metric_values.mean()) if len(metric_values) else None
    kpis=[{'label':'Records in selected period','value':n,'format':'number'}, {'label':'Missing cells','value':missing,'format':'number'}, {'label':'Duplicate rows','value':dup,'format':'number'}]
    if metric:
        kpis.insert(1,{'label':f'Total {metric}','value':total,'format':'number'})
        kpis.insert(2,{'label':f'Average {metric}','value':average,'format':'decimal'})
    comparison=None
    if date_col and start and end:
        s=pd.Timestamp(start); e=pd.Timestamp(end); days=(e-s).days+1
        prev_end=s-pd.Timedelta(days=1); prev_start=prev_end-pd.Timedelta(days=days-1)
        prev=base[(base['_phase18_date']>=prev_start)&(base['_phase18_date']<prev_end+pd.Timedelta(days=1))]
        curvals=pd.to_numeric(filtered[metric],errors='coerce').dropna() if metric else pd.Series(dtype=float)
        prevvals=pd.to_numeric(prev[metric],errors='coerce').dropna() if metric else pd.Series(dtype=float)
        current=float(curvals.sum()) if metric and len(curvals) else float(n)
        previous=float(prevvals.sum()) if metric and len(prevvals) else float(len(prev))
        change=((current-previous)/abs(previous)*100) if previous else None
        comparison={'current_label':f'{start} to {end}','previous_label':f'{prev_start.date()} to {prev_end.date()}','current':current,'previous':previous,'change_percent':change,'current_records':n,'previous_records':len(prev),'metric':metric or 'Records'}
    group_data=[]
    if category:
        tmp=filtered.copy(); tmp[category]=tmp[category].fillna('(Missing)').astype(str)
        if metric:
            tmp['_phase18_metric']=pd.to_numeric(tmp[metric],errors='coerce')
            grouped=tmp.groupby(category,dropna=False)['_phase18_metric'].agg(['count','sum','mean']).reset_index().sort_values('sum',ascending=False).head(15)
            group_data=[{'label':str(r[category]),'records':int(r['count']),'total':float(r['sum']) if pd.notna(r['sum']) else 0,'average':float(r['mean']) if pd.notna(r['mean']) else None} for _,r in grouped.iterrows()]
        else:
            grouped=tmp.groupby(category).size().sort_values(ascending=False).head(15)
            group_data=[{'label':str(k),'records':int(v),'total':int(v),'average':None} for k,v in grouped.items()]
    trend=[]
    if date_col:
        tmp=filtered.dropna(subset=['_phase18_date']).copy()
        if len(tmp):
            tmp['_period']=tmp['_phase18_date'].dt.to_period('M').astype(str)
            if metric:
                tmp['_metric']=pd.to_numeric(tmp[metric],errors='coerce')
                g=tmp.groupby('_period')['_metric'].sum().sort_index()
                trend=[{'period':str(k),'value':float(v)} for k,v in g.items()]
            else:
                g=tmp.groupby('_period').size().sort_index()
                trend=[{'period':str(k),'value':int(v)} for k,v in g.items()]
    alerts=[]; recs=[]
    miss_pct=(missing/(len(filtered)*len(cols))*100) if len(filtered)*len(cols) else 0
    if miss_pct>=5: alerts.append({'level':'warning','text':f'{miss_pct:.1f}% of cells are missing.'}); recs.append('Review missing values before using this dataset for high-impact decisions.')
    if dup: alerts.append({'level':'warning','text':f'{dup:,} duplicate rows were detected.'}); recs.append('Check whether duplicate records represent repeated transactions or accidental duplicates.')
    if metric and len(metric_values) and (metric_values<0).any(): alerts.append({'level':'info','text':f'Negative values occur in {metric}.'}); recs.append(f'Validate negative {metric} values; they may represent refunds, reversals or data-entry errors.')
    if comparison and comparison['change_percent'] is not None:
        pct=comparison['change_percent']
        if pct<=-10: alerts.append({'level':'warning','text':f'{comparison["metric"]} decreased {abs(pct):.1f}% versus the preceding equal-length period.'}); recs.append('Investigate the period decline by segment, product or department before taking action.')
        elif pct>=10: alerts.append({'level':'success','text':f'{comparison["metric"]} increased {pct:.1f}% versus the preceding equal-length period.'}); recs.append('Identify which segments contributed most to the improvement.')
    if not recs: recs.append('Data quality indicators are within the basic screening thresholds; review segment and trend patterns for context.')
    summary={'template':template,'template_label':spec['label'],'rows_total':len(df),'rows_filtered':n,'columns':len(cols),'missing':missing,'duplicates':dup,'missing_percent':round(miss_pct,2),'metric':metric,'category':category,'date_column':date_col,'start_date':start,'end_date':end,'kpis':kpis,'comparison':comparison,'groups':group_data,'trend':trend,'alerts':alerts,'recommendations':recs,'generated_at':pd.Timestamp.now().isoformat(timespec='seconds'),'numeric_columns':numeric,'columns_list':[str(c) for c in cols]}
    return summary, filtered[cols].copy()

def export_xlsx(summary, df, output):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    wb=Workbook(); ws=wb.active; ws.title='Executive Summary'
    ws.append(['DESHCS DATA ANALYTICS — PHASE 18']); ws.append(['Template',summary['template_label']]); ws.append(['Generated',summary['generated_at']]); ws.append([]); ws.append(['KPI','Value'])
    for k in summary['kpis']: ws.append([spreadsheet_safe(k['label']),k['value']])
    if summary['comparison']:
        ws.append([]); ws.append(['Period comparison','Value']);
        for k in ['current_label','current','previous_label','previous','change_percent']: ws.append([k,spreadsheet_safe(summary['comparison'].get(k))])
    for c in ws[1]: c.font=Font(bold=True,color='FFFFFF'); c.fill=PatternFill('solid',fgColor='17365D')
    ws2=wb.create_sheet('Category Analysis'); ws2.append(['Category','Records','Total','Average'])
    for g in summary['groups']: ws2.append([spreadsheet_safe(g['label']),g['records'],g['total'],g['average']])
    ws3=wb.create_sheet('Filtered Data (first 5,000 rows)');
    preview=safe_spreadsheet_frame(df.head(5000))
    for row in [list(map(str,preview.columns))]+preview.astype(object).where(pd.notna(preview),None).values.tolist(): ws3.append(row)
    wb.save(output)

def export_pdf(summary, output):
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
    from reportlab.lib import colors
    from reportlab.lib.styles import getSampleStyleSheet
    def para(value, style): return Paragraph(escape(str(value)), style)
    styles=getSampleStyleSheet(); story=[para('DESHCS DATA ANALYTICS',styles['Title']),para('Phase 18 - Executive Business Intelligence Report',styles['Heading2']),para(summary['template_label'],styles['Heading3']),Spacer(1,12)]
    data=[['Indicator','Value']]+[[k['label'],str(k['value'])] for k in summary['kpis']]
    t=Table(data,hAlign='LEFT'); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.grey),('PADDING',(0,0),(-1,-1),6)])); story += [t,Spacer(1,14)]
    if summary['comparison']:
        c=summary['comparison']; story += [para('Period comparison',styles['Heading2']),para(f"Current: {c['current_label']} - {c['current']:,.2f}; previous: {c['previous_label']} - {c['previous']:,.2f}; change: {c['change_percent'] if c['change_percent'] is not None else 'n/a'}%",styles['BodyText']),Spacer(1,10)]
    story.append(para('Alerts and recommendations',styles['Heading2']))
    for a in summary['alerts']: story.append(para('- '+a['text'],styles['BodyText']))
    for r in summary['recommendations']: story.append(para('- '+r,styles['BodyText']))
    if summary['groups']:
        story += [Spacer(1,10),para('Category analysis',styles['Heading2'])]
        rows=[['Category','Records','Total','Average']]+[[g['label'][:45],str(g['records']),f"{g['total']:,.2f}",'' if g['average'] is None else f"{g['average']:,.2f}"] for g in summary['groups']]
        t=Table(rows,repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.grey),('FONTSIZE',(0,0),(-1,-1),8)])); story.append(t)
    SimpleDocTemplate(output,pagesize=A4,title='DESHCS Phase 18 BI Report').build(story)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--input',required=True); ap.add_argument('--config',required=True); ap.add_argument('--output',required=True); ap.add_argument('--export',choices=['xlsx','pdf','csv']); args=ap.parse_args()
    try:
        with open(args.config,encoding='utf-8') as f: cfg=json.load(f)
        summary, filtered=analyse(args.input,cfg)
        if args.export=='xlsx': export_xlsx(summary,filtered,args.output)
        elif args.export=='pdf': export_pdf(summary,args.output)
        elif args.export=='csv': safe_spreadsheet_frame(filtered).to_csv(args.output,index=False)
        else:
            with open(args.output,'w',encoding='utf-8') as f: json.dump(summary,f,ensure_ascii=False,indent=2,allow_nan=False)
        print(json.dumps({'ok':True,'output':args.output}))
    except Exception as exc:
        print(json.dumps({'ok':False,'error':str(exc)})); sys.exit(1)
if __name__=='__main__': main()
