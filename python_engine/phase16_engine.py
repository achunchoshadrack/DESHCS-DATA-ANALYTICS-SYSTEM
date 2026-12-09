#!/usr/bin/env python3
"""Phase 16: deterministic executive reporting for CSV datasets."""
import argparse, json, os, re, sys
from pathlib import Path
import pandas as pd

def excel_safe(value):
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@', '\t', '\r')):
        return "'" + value
    return value

def safe_excel_frame(frame):
    safe = frame.copy()
    safe.columns = [excel_safe(str(column)) for column in safe.columns]
    for column in safe.columns:
        if pd.api.types.is_object_dtype(safe[column].dtype) or pd.api.types.is_string_dtype(safe[column].dtype):
            safe[column] = safe[column].map(excel_safe)
    return safe

def build_report(src: Path, out: Path, title: str):
    df = pd.read_csv(src, low_memory=False)
    if df.empty: raise ValueError('The uploaded CSV contains no data rows.')
    if len(df) > 250000 or len(df.columns) > 250: raise ValueError('Report limit is 250,000 rows and 250 columns.')
    out.mkdir(parents=True, exist_ok=True)
    numeric = df.select_dtypes(include='number')
    missing = df.isna().sum().sort_values(ascending=False)
    duplicate_count = int(df.duplicated().sum())
    profile = []
    for col in df.columns:
        s=df[col]
        profile.append({'column':str(col),'dtype':str(s.dtype),'missing':int(s.isna().sum()),'unique':int(s.nunique(dropna=True))})
    summary = {'title':title,'rows':int(len(df)),'columns':int(len(df.columns)),'duplicates':duplicate_count,
      'missing_cells':int(df.isna().sum().sum()),'numeric_columns':int(len(numeric.columns)),
      'categorical_columns':int(len(df.columns)-len(numeric.columns)), 'column_profile':profile,
      'numeric_summary':json.loads(numeric.describe().round(4).to_json()),
      'missing_by_column':{str(k):int(v) for k,v in missing.items() if v>0},
      'recommendations':[]}
    rec=summary['recommendations']
    if summary['missing_cells']: rec.append(f"Review missing values: {summary['missing_cells']} cells are missing across {len(summary['missing_by_column'])} columns.")
    if duplicate_count: rec.append(f"Investigate {duplicate_count} duplicate rows before modelling or aggregation.")
    if not len(numeric.columns): rec.append('No numeric columns were detected; consider categorical frequency analysis.')
    if len(df)<30: rec.append('The dataset has fewer than 30 rows; interpret statistical estimates cautiously.')
    if not rec: rec.append('No obvious missing-value or duplicate-row issue was detected by this first-pass profile.')
    summary['interpretation'] = f"The dataset contains {len(df):,} records and {len(df.columns)} variables. It has {len(numeric.columns)} numeric and {len(df.columns)-len(numeric.columns)} non-numeric columns."
    (out/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
    # Excel workbook: overview, profile, numeric statistics, source preview.
    with pd.ExcelWriter(out/'executive_report.xlsx',engine='openpyxl') as w:
        pd.DataFrame([{'Metric':k,'Value':v} for k,v in [('Rows',len(df)),('Columns',len(df.columns)),('Duplicate rows',duplicate_count),('Missing cells',summary['missing_cells'])]]).to_excel(w,index=False,sheet_name='Overview')
        safe_excel_frame(pd.DataFrame(profile)).to_excel(w,index=False,sheet_name='Column profile')
        if not numeric.empty: safe_excel_frame(numeric.describe().T.reset_index(names='column')).to_excel(w,index=False,sheet_name='Numeric statistics')
        safe_excel_frame(df.head(5000)).to_excel(w,index=False,sheet_name='Data preview')
        pd.DataFrame({'Recommendation':rec}).to_excel(w,index=False,sheet_name='Recommendations')
    # Word report
    from docx import Document
    doc=Document(); doc.add_heading(title,0); doc.add_paragraph('DESHCS-DATA-ANALYTICS-SYSTEM | Phase 16 Executive Analytics Report')
    doc.add_heading('Executive summary',1); doc.add_paragraph(summary['interpretation'])
    t=doc.add_table(rows=1, cols=2); t.style='Light Shading Accent 1'; t.rows[0].cells[0].text='Metric'; t.rows[0].cells[1].text='Value'
    for k,v in [('Rows',len(df)),('Columns',len(df.columns)),('Duplicate rows',duplicate_count),('Missing cells',summary['missing_cells'])]:
        cells=t.add_row().cells; cells[0].text=k; cells[1].text=str(v)
    doc.add_heading('Data quality observations',1)
    for x in rec: doc.add_paragraph(x,style='List Bullet')
    doc.add_heading('Column profile',1)
    pt=doc.add_table(rows=1,cols=4); pt.style='Light Shading Accent 1'
    for i,h in enumerate(['Column','Type','Missing','Unique']): pt.rows[0].cells[i].text=h
    for p in profile:
        cells=pt.add_row().cells
        for i,k in enumerate(['column','dtype','missing','unique']): cells[i].text=str(p[k])
    if not numeric.empty:
        doc.add_heading('Numeric statistics',1)
        st=numeric.describe().round(4).T
        for col,row in st.iterrows(): doc.add_paragraph(f"{col}: count {row.get('count')}, mean {row.get('mean')}, std {row.get('std')}, min {row.get('min')}, median {row.get('50%')}, max {row.get('max')}")
    doc.add_paragraph('Method note: this is a descriptive, rule-based first-pass report. It does not establish causation, validate representativeness, or replace domain review.')
    doc.save(out/'executive_report.docx')
    # PDF report
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    from reportlab.lib.styles import getSampleStyleSheet
    from xml.sax.saxutils import escape
    styles=getSampleStyleSheet(); story=[Paragraph(escape(title),styles['Title']),Paragraph('DESHCS-DATA-ANALYTICS-SYSTEM | Phase 16',styles['Normal']),Spacer(1,14),Paragraph('Executive summary',styles['Heading2']),Paragraph(summary['interpretation'],styles['BodyText']),Spacer(1,10)]
    rows=[['Metric','Value'],['Rows',f'{len(df):,}'],['Columns',str(len(df.columns))],['Duplicate rows',str(duplicate_count)],['Missing cells',str(summary['missing_cells'])]]
    tb=Table(rows,hAlign='LEFT'); tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#233b5d')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.grey),('PADDING',(0,0),(-1,-1),6)])); story += [tb,Spacer(1,12),Paragraph('Recommendations',styles['Heading2'])]
    for x in rec: story.append(Paragraph('• '+x,styles['BodyText']))
    story += [Spacer(1,10),Paragraph('Column profile',styles['Heading2'])]
    pr=[['Column','Type','Missing','Unique']]+[[p['column'][:35],p['dtype'],str(p['missing']),str(p['unique'])] for p in profile[:100]]
    tb=Table(pr,repeatRows=1); tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#233b5d')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.grey),('FONTSIZE',(0,0),(-1,-1),7),('PADDING',(0,0),(-1,-1),4)])); story.append(tb)
    story += [Spacer(1,12),Paragraph('Method note: descriptive first-pass analysis only. No causal inference or guarantee of data quality is implied.',styles['Italic'])]
    SimpleDocTemplate(str(out/'executive_report.pdf'),pagesize=A4,rightMargin=36,leftMargin=36,topMargin=36,bottomMargin=36).build(story)
    return summary

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--file',required=True); ap.add_argument('--out-dir',required=True); ap.add_argument('--title',default='Executive Data Analytics Report'); a=ap.parse_args()
    try: print(json.dumps({'success':True,'result':build_report(Path(a.file),Path(a.out_dir),a.title)},ensure_ascii=False))
    except Exception as ex: print(json.dumps({'success':False,'error':str(ex)},ensure_ascii=False)); sys.exit(1)
if __name__=='__main__': main()
