#!/usr/bin/env python3
"""Create PDF, DOCX or XLSX analytical reports from a JSON payload."""
import json, sys, os
from datetime import datetime

def excel_safe(value):
    text = str(value)
    if text.lstrip(' \t\r\n').startswith(('=', '+', '-', '@')):
        return "'" + text
    return text

def main():
    if len(sys.argv) != 4: raise SystemExit('Usage: phase7_report.py payload.json output_path format')
    with open(sys.argv[1], encoding='utf-8') as f: p=json.load(f)
    out, fmt=sys.argv[2], sys.argv[3].lower()
    title=str(p.get('title','DESHCS Analytical Report'))
    sections=p.get('sections',[])
    if fmt=='pdf':
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib import colors
        from reportlab.lib.units import mm
        styles=getSampleStyleSheet(); story=[Paragraph(title,styles['Title']),Paragraph('DESH COMPUTER SOLUTION · DESHCS-DATA-ANALYTICS-SYSTEM',styles['Normal']),Spacer(1,8*mm)]
        for s in sections:
            story.append(Paragraph(str(s.get('heading','')),styles['Heading2']))
            for line in s.get('lines',[]): story.append(Paragraph(str(line).replace('&','&amp;').replace('<','&lt;').replace('>','&gt;'),styles['BodyText']))
            if s.get('rows'):
                data=[[str(x) for x in row] for row in s['rows']]
                t=Table(data,repeatRows=1); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#26364d')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.3,colors.grey),('VALIGN',(0,0),(-1,-1),'TOP'),('FONTSIZE',(0,0),(-1,-1),8)])); story.extend([t,Spacer(1,4*mm)])
        SimpleDocTemplate(out,pagesize=A4,rightMargin=18*mm,leftMargin=18*mm,topMargin=18*mm,bottomMargin=18*mm).build(story)
    elif fmt=='docx':
        from docx import Document
        d=Document(); d.add_heading(title,0); d.add_paragraph('DESH COMPUTER SOLUTION · DESHCS-DATA-ANALYTICS-SYSTEM')
        for s in sections:
            d.add_heading(str(s.get('heading','')),level=1)
            for line in s.get('lines',[]): d.add_paragraph(str(line))
            if s.get('rows'):
                rows=s['rows']; table=d.add_table(rows=0, cols=max(1,max(len(r) for r in rows))); table.style='Light Shading Accent 1'
                for r in rows:
                    cells=table.add_row().cells
                    for i,v in enumerate(r): cells[i].text=str(v)
        d.save(out)
    elif fmt=='xlsx':
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill, Alignment
        from openpyxl.utils import get_column_letter
        w=Workbook(); cover=w.active; cover.title='Report Summary'; cover.append([excel_safe(title)]); cover.append(['Organization','DESH COMPUTER SOLUTION']); cover.append(['Generated',datetime.now().isoformat(timespec='seconds')])
        cover['A1'].font=Font(bold=True,size=16,color='FFFFFF'); cover['A1'].fill=PatternFill('solid',fgColor='26364D')
        for s in sections:
            name=''.join(c for c in str(s.get('heading','Data')) if c.isalnum() or c in ' _-')[:31] or 'Data'
            name=name[:27]; base=name; n=1
            while name in w.sheetnames: name=f'{base[:27]}{n}'; n+=1
            sh=w.create_sheet(name)
            for line in s.get('lines',[]): sh.append([excel_safe(line)])
            if s.get('rows'):
                for row in s['rows']: sh.append([excel_safe(x) for x in row])
            for cell in sh[1]: cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='26364D')
            for col in sh.columns:
                letter=get_column_letter(col[0].column); sh.column_dimensions[letter].width=min(48,max(14,max(len(str(c.value or '')) for c in col)+2))
                for c in col: c.alignment=Alignment(vertical='top',wrap_text=True)
        w.save(out)
    else: raise SystemExit('Unsupported format')
    print(json.dumps({'ok':True,'output':out,'format':fmt}))
if __name__=='__main__': main()
