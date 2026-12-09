#!/usr/bin/env python3
"""Phase 48 deterministic executive report generator for Phase 43 CSV workspaces."""
import argparse, csv, json, math, os, statistics, sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape


def load_rows(path):
    with open(path, newline='', encoding='utf-8-sig') as f:
        reader = csv.DictReader(f)
        fields = reader.fieldnames or []
        rows = []
        for row in reader:
            rows.append(row)
            if len(rows) >= 250000: break
    if not fields:
        raise ValueError('The dataset has no header row.')
    return fields, rows


def summarize(fields, rows):
    cols=[]
    for name in fields:
        vals=[(r.get(name) or '').strip() for r in rows]
        nonempty=[v for v in vals if v!='']
        numeric=[]
        for v in nonempty:
            try:
                n=float(v)
                if math.isfinite(n): numeric.append(n)
            except (ValueError, TypeError): pass
        is_num=bool(nonempty) and len(numeric)/len(nonempty)>=0.8
        item={'name':name,'non_empty':len(nonempty),'missing':len(rows)-len(nonempty),'type':'numeric' if is_num else 'categorical'}
        if is_num:
            item.update({'sum':sum(numeric) if numeric else 0,'average':statistics.mean(numeric) if numeric else None,'minimum':min(numeric) if numeric else None,'maximum':max(numeric) if numeric else None})
        else:
            item['distinct_values']=len(set(nonempty))
            item['top_values']=Counter(nonempty).most_common(5) if nonempty else []
        cols.append(item)
    missing=sum(c['missing'] for c in cols)
    return {'rows':len(rows),'columns':len(fields),'missing_cells':missing,'duplicate_rows':len(rows)-len({tuple((r.get(k) or '') for k in fields) for r in rows}),'column_summary':cols}


def create_pdf(path, title, summary, source_name):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import mm
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
    doc=SimpleDocTemplate(path,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=17*mm,bottomMargin=17*mm)
    styles=getSampleStyleSheet(); story=[]
    story += [Paragraph(xml_escape(title),styles['Title']),Paragraph('DESH COMPUTER SOLUTION · DESHCS DATA ANALYTICS',styles['Heading2']),Paragraph('Source dataset: '+xml_escape(source_name),styles['Normal']),Paragraph('Generated: '+datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC'),styles['Normal']),Spacer(1,10)]
    story.append(Paragraph('Executive summary',styles['Heading1']))
    story.append(Paragraph(f"The dataset contains <b>{summary['rows']:,}</b> records across <b>{summary['columns']}</b> columns. Analysis identified <b>{summary['missing_cells']:,}</b> missing cells and <b>{summary['duplicate_rows']:,}</b> duplicate rows.",styles['BodyText']))
    story += [Spacer(1,10),Paragraph('Column analysis',styles['Heading1'])]
    data=[['Column','Type','Non-empty','Missing','Key statistic']]
    for c in summary['column_summary']:
        key=(f"Average: {c['average']:.4g}" if c['type']=='numeric' and c['average'] is not None else f"Distinct: {c.get('distinct_values',0)}")
        data.append([c['name'][:32],c['type'],str(c['non_empty']),str(c['missing']),key])
    t=Table(data,repeatRows=1,colWidths=[48*mm,24*mm,25*mm,22*mm,45*mm])
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17365D')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#B8C5D6')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F0F4F8')]),('FONTSIZE',(0,0),(-1,-1),8),('VALIGN',(0,0),(-1,-1),'MIDDLE'),('BOTTOMPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),6)]))
    story.append(t)
    doc.build(story)


def excel_text(value):
    text=str(value) if value is not None else ''
    return chr(39)+text if text.lstrip().startswith(('=', '+', '-', '@')) else text

def create_xlsx(path, title, summary, rows, fields):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter
    wb=Workbook(); ws=wb.active; ws.title='Executive Summary'
    ws.append([title]); ws.append(['DESH COMPUTER SOLUTION · DESHCS DATA ANALYTICS']); ws.append(['Generated UTC',datetime.now(timezone.utc).isoformat()]); ws.append([])
    ws.append(['Metric','Value'])
    for k,label in [('rows','Records'),('columns','Columns'),('missing_cells','Missing cells'),('duplicate_rows','Duplicate rows')]: ws.append([label,summary[k]])
    ws.append([]); ws.append(['Column','Type','Non-empty','Missing','Average / Distinct','Minimum','Maximum'])
    for c in summary['column_summary']:
        ws.append([c['name'],c['type'],c['non_empty'],c['missing'],c.get('average',c.get('distinct_values')),c.get('minimum'),c.get('maximum')])
    raw=wb.create_sheet('Data'); raw.append([excel_text(v) for v in fields])
    for r in rows: raw.append([excel_text(r.get(k,'')) for k in fields])
    for sheet in wb.worksheets:
        sheet.freeze_panes='A2'; sheet.auto_filter.ref=sheet.dimensions
        for cell in sheet[1]: cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='17365D')
        for col in sheet.columns:
            letter=get_column_letter(col[0].column); width=min(42,max(12,max((len(str(c.value or '')) for c in col[:150]),default=10)+2)); sheet.column_dimensions[letter].width=width
    wb.save(path)


def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--file',required=True); ap.add_argument('--output',required=True); ap.add_argument('--title',default='Executive Analytics Report'); ap.add_argument('--format',choices=['pdf','xlsx','both'],default='both'); ap.add_argument('--json',action='store_true'); args=ap.parse_args()
    try:
        fields,rows=load_rows(args.file); summary=summarize(fields,rows); out=Path(args.output); out.mkdir(parents=True,exist_ok=True); base=datetime.now().strftime('report_%Y%m%d_%H%M%S_%f')
        result={'ok':True,'summary':summary,'files':[]}
        if args.format in ('pdf','both'):
            p=out/(base+'.pdf'); create_pdf(str(p),args.title,summary,Path(args.file).name); result['files'].append({'name':p.name,'path':str(p),'format':'pdf','bytes':p.stat().st_size})
        if args.format in ('xlsx','both'):
            p=out/(base+'.xlsx'); create_xlsx(str(p),args.title,summary,rows,fields); result['files'].append({'name':p.name,'path':str(p),'format':'xlsx','bytes':p.stat().st_size})
        print(json.dumps(result,ensure_ascii=False))
    except Exception as exc:
        print(json.dumps({'ok':False,'error':str(exc)})); return 1
    return 0
if __name__=='__main__': sys.exit(main())
