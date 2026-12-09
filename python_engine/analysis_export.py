#!/usr/bin/env python3
"""Render a saved DESHCS statistical analysis as DOCX, PDF, CSV or XLSX."""
import argparse
import csv
import io
import json
import sys
from pathlib import Path


def cell_text(value):
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'Yes' if value else 'No'
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def spreadsheet_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(('=', '+', '-', '@')):
        return "'" + value
    return value


def chart_spec(result):
    table = result.get('table')
    if isinstance(table, dict) and table:
        labels, values = [], []
        for name, value in table.items():
            number = (value.get('mean', value.get('count')) if isinstance(value, dict) else value)
            try:
                number = float(number)
            except (TypeError, ValueError):
                continue
            labels.append(str(name)); values.append(number)
        if labels:
            return {'title': 'Variable summaries' if isinstance(next(iter(table.values())), dict) else 'Frequency distribution',
                    'labels': labels, 'datasets': [{'label': 'Value', 'data': values}], 'stacked': False}

    group_means = result.get('group_means')
    if isinstance(group_means, dict) and group_means:
        return {'title': 'Outcome means by group', 'labels': list(map(str, group_means)),
                'datasets': [{'label': 'Mean', 'data': [float(v) for v in group_means.values()]}], 'stacked': False}

    groups = result.get('groups')
    if isinstance(groups, dict) and groups:
        rows = [(str(name), values.get('mean')) for name, values in groups.items()
                if isinstance(values, dict) and values.get('mean') is not None]
        if rows:
            return {'title': 'Mean by group', 'labels': [name for name, _ in rows],
                    'datasets': [{'label': 'Mean', 'data': [float(value) for _, value in rows]}], 'stacked': False}

    contingency = result.get('contingency_table')
    if isinstance(contingency, dict) and contingency:
        labels = list(dict.fromkeys(str(label) for values in contingency.values()
                                    if isinstance(values, dict) for label in values))
        datasets = [{'label': str(name), 'data': [float(values.get(label, 0)) for label in labels]}
                    for name, values in contingency.items() if isinstance(values, dict)]
        if labels and datasets:
            return {'title': 'Contingency table', 'labels': labels, 'datasets': datasets, 'stacked': True}

    matrix = result.get('matrix')
    if isinstance(matrix, dict) and matrix:
        first = next(iter(matrix)); row = matrix.get(first) or {}
        entries = [(str(name), float(value)) for name, value in row.items()
                   if str(name) != str(first) and isinstance(value, (int, float))]
        if entries:
            return {'title': f'Correlation with {first}', 'labels': [name for name, _ in entries],
                    'datasets': [{'label': 'Pearson r', 'data': [value for _, value in entries]}], 'stacked': False}

    if result.get('slope') is not None:
        return {'title': 'Regression coefficients', 'labels': ['Intercept', 'Slope'],
                'datasets': [{'label': 'Estimate', 'data': [float(result.get('intercept') or 0), float(result['slope'])]}], 'stacked': False}

    sizes = result.get('group_sizes')
    if isinstance(sizes, list) and sizes:
        return {'title': 'Records per ANOVA group', 'labels': [f'Group {i + 1}' for i in range(len(sizes))],
                'datasets': [{'label': 'Records', 'data': [float(value) for value in sizes]}], 'stacked': False}
    return None


def render_chart(result):
    spec = chart_spec(result)
    if not spec:
        return None
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt

    labels = spec['labels']; datasets = spec['datasets']; count = len(datasets)
    width = max(8.0, min(13.0, 4.5 + len(labels) * 0.22))
    fig, ax = plt.subplots(figsize=(width, 4.5), dpi=160)
    colors = ['#528df0', '#41b9b0', '#e6a84b', '#b27ae4', '#e16b7a']
    if spec.get('stacked'):
        bottom = [0.0] * len(labels)
        for index, dataset in enumerate(datasets):
            ax.bar(labels, dataset['data'], bottom=bottom, label=dataset['label'], color=colors[index % len(colors)])
            bottom = [a + b for a, b in zip(bottom, dataset['data'])]
    else:
        n = max(1, count); total_width = 0.78; bar_width = total_width / n
        positions = list(range(len(labels)))
        for index, dataset in enumerate(datasets):
            offset = (index - (n - 1) / 2) * bar_width
            ax.bar([p + offset for p in positions], dataset['data'], width=bar_width * .92,
                   label=dataset['label'], color=colors[index % len(colors)])
        ax.set_xticks(positions, labels)
    ax.set_title(spec['title'], fontsize=14, pad=14, color='#17263a')
    ax.set_ylabel('Value')
    ax.grid(axis='y', alpha=.2)
    ax.set_axisbelow(True)
    ax.spines[['top', 'right']].set_visible(False)
    ax.tick_params(axis='x', labelrotation=25)
    if count > 1:
        ax.legend(frameon=False, ncol=min(count, 4))
    fig.tight_layout()
    image = io.BytesIO()
    fig.savefig(image, format='png', bbox_inches='tight', facecolor='white')
    plt.close(fig)
    image.seek(0)
    return image


def method_recommendation(kind, result):
    outcome = result.get('outcome', 'the numeric outcome')
    group = result.get('grouping_variable', 'the grouping variable')
    predictor = result.get('predictor', 'the numeric predictor')
    variables = result.get('variables', ['the selected categorical variables', 'the second categorical variable'])
    recommendations = {
        'descriptive': ('Descriptive statistics', 'This is the best fit when the goal is to summarize the dataset’s numeric variables using counts, averages, spread and quartiles. It describes the data but does not test group differences or relationships.'),
        'frequency': ('Frequency distribution', f"This is the best fit when the goal is to see how often each value occurs in {result.get('variable', 'the selected variable')}. It describes one variable; use chi-square when the question is whether two categorical variables are associated."),
        'correlation': ('Pearson correlation', 'This is the best fit for measuring the direction and strength of linear association between numeric variables. It does not establish causation; use regression when the goal is to estimate an outcome from a predictor.'),
        'ttest': ('Welch independent-samples t-test', f'This is the best fit for comparing the mean of numeric outcome {outcome} between the two independent groups in {group}. Welch’s version allows group variances to differ. If the groups are paired or there are more than two groups, a different test is needed.'),
        'chi_square': ('Chi-square test of independence', f'This is the best fit for testing whether the two categorical variables {variables[0] if len(variables) > 0 else "X"} and {variables[1] if len(variables) > 1 else "Y"} are associated. It uses category counts; check expected cell counts before interpreting the p-value.'),
        'regression': ('Simple linear regression', f'This is the best fit for estimating the linear relationship between numeric predictor {predictor} and numeric outcome {outcome}. The slope and R-squared summarize the fitted relationship; this method alone does not show that the predictor causes the outcome.'),
        'anova': ('One-way ANOVA', f'This is the best fit for comparing the mean of numeric outcome {outcome} across the groups in {group} when the groups are independent. A significant overall result needs post-hoc comparisons to identify which groups differ.'),
    }
    title, explanation = recommendations.get(kind, (str(result.get('title', kind or 'Selected analysis')), 'This method is appropriate when its assumptions and variable types match the research question.'))
    return title, explanation


def section_explanation(title, result):
    if title == 'Variables analyzed':
        return 'These are the columns passed into this analysis. Their roles determine what the reported estimates and tests refer to.'
    if title == 'Descriptive statistics':
        return 'Each row summarizes one numeric variable. Count is the number of usable values; mean and median describe its center; standard deviation and quartiles describe spread; minimum and maximum show the observed range.'
    if title == 'Frequency distribution':
        total = int(result.get('total') or 0)
        return f'Count is the number of records in each category. Divide a category count by {total:,} (the displayed total) and multiply by 100 to get its percentage.' if total else 'Count is the number of records observed in each category.'
    if title == 'Correlation matrix':
        return 'Each cell is Pearson’s r for the row and column variables. Values near +1 indicate a strong positive linear association, values near -1 a strong negative association, and values near 0 little linear association. Correlation is not causation.'
    if title == 'Contingency table':
        return 'Each cell is the observed number of records in the corresponding pair of categories. The chi-square statistic compares these observed counts with counts expected if the variables were independent.'
    if title == 'Group summaries':
        method = str(result.get('title', '')).lower()
        return ('Each row is one independent group. n is its usable sample size and mean is the selected numeric outcome average; standard deviation describes within-group spread.'
                if 'anova' in method else 'Each row is one of the two groups. n is its usable sample size and mean is the selected numeric outcome average; mean difference is reported separately.')
    if title == 'Group means':
        return 'Each value is the average of the selected numeric outcome for that grouping category. ANOVA compares these means overall; it does not by itself identify which pairs differ.'
    if title == 'Regression coefficients':
        return 'The intercept is the model’s estimated outcome when the predictor is zero. The slope is the estimated change in outcome for a one-unit increase in the predictor, within the fitted linear model.'
    if title.startswith('Visualization data:'):
        return 'These are the exact values plotted in the visualization. The categories appear on the horizontal axis and each named series is a plotted data series.'
    if title == 'Additional results':
        explanations = {
            'n': 'Number of complete records used by the analysis.',
            'statistic': 'Test statistic used to compute the reported significance probability.',
            'statistic_F': 'ANOVA F statistic: between-group variation relative to within-group variation.',
            'p_value': 'Probability, under the test’s null hypothesis and assumptions, of a result at least this extreme; it is not the probability that the null hypothesis is true.',
            'p_value_slope': 'Significance probability for testing whether the regression slope is zero, under the model assumptions.',
            'r_squared': 'Share of the observed outcome variation accounted for by the fitted linear model in this sample.',
            'r': 'Pearson correlation coefficient; its sign gives direction and its magnitude indicates linear association strength.',
            'intercept': 'Estimated outcome value when the predictor equals zero.',
            'slope': 'Estimated outcome change for each one-unit increase in the predictor.',
            'mean_difference': 'Difference between the first group mean and the second group mean in the order shown.',
            'degrees_freedom': 'Degrees of freedom used by the chi-square test.',
            'group_count': 'Number of grouping categories included in the one-way ANOVA.',
            'group_sizes': 'Number of usable records in each ANOVA group, in the order returned by the analysis.',
            'expected_minimum': 'Smallest expected cell count under independence; low expected counts can make the chi-square approximation unreliable.',
            'standard_error_slope': 'Estimated sampling variability of the fitted regression slope.',
        }
        present = [key for key in explanations if key in result]
        return ' '.join(f'{key}: {explanations[key]}' for key in present) or 'These are the test estimates reported for this analysis.'
    return 'Read these values in the context of the selected variables, the method assumptions and the study design.'


def result_sections(result):
    sections = []
    selected = result.get('selected_variables')
    if not isinstance(selected, list) and result.get('variable'):
        selected = [result['variable']]
    if not isinstance(selected, list):
        selected = result.get('numeric_columns') or result.get('variables')
    if isinstance(selected, list) and selected:
        if result.get('predictor'):
            roles = ['Predictor', 'Outcome']
        elif result.get('grouping_variable'):
            roles = ['Numeric outcome', 'Grouping variable']
        elif result.get('variable'):
            roles = ['Analyzed variable']
        else:
            roles = [f'Variable {index + 1}' for index in range(len(selected))]
        sections.append(('Variables analyzed', ['Role', 'Variable'],
                         [[roles[index] if index < len(roles) else f'Variable {index + 1}', name]
                          for index, name in enumerate(selected)]))
    table = result.get('table')
    if isinstance(table, dict) and table:
        first = next(iter(table.values()))
        if isinstance(first, dict):
            keys = list(dict.fromkeys(str(k) for values in table.values() if isinstance(values, dict) for k in values))
            sections.append(('Descriptive statistics', ['Variable'] + keys,
                             [[str(name)] + [values.get(key) for key in keys] for name, values in table.items()]))
        else:
            sections.append(('Frequency distribution', ['Category', 'Count'], [[str(k), v] for k, v in table.items()]))

    matrix = result.get('matrix')
    if isinstance(matrix, dict) and matrix:
        variables = list(matrix)
        sections.append(('Correlation matrix', ['Variable'] + variables,
                         [[str(name)] + [values.get(column) if isinstance(values, dict) else None for column in variables]
                          for name, values in matrix.items()]))

    contingency = result.get('contingency_table')
    if isinstance(contingency, dict) and contingency:
        row_names = list(dict.fromkeys(str(name) for values in contingency.values() if isinstance(values, dict) for name in values))
        sections.append(('Contingency table', ['Category'] + list(contingency),
                         [[name] + [values.get(name, 0) if isinstance(values, dict) else 0 for values in contingency.values()]
                          for name in row_names]))

    groups = result.get('groups')
    if isinstance(groups, dict) and groups:
        keys = list(dict.fromkeys(str(k) for values in groups.values() if isinstance(values, dict) for k in values))
        sections.append(('Group summaries', ['Group'] + keys,
                         [[str(name)] + [values.get(key) if isinstance(values, dict) else None for key in keys]
                          for name, values in groups.items()]))

    group_means = result.get('group_means')
    if isinstance(group_means, dict) and group_means:
        sections.append(('Group means', ['Group', 'Mean'], [[str(name), mean] for name, mean in group_means.items()]))

    if result.get('predictor') and result.get('outcome'):
        sections.append(('Regression coefficients', ['Term', 'Estimate'], [
            ['Intercept', result.get('intercept')],
            [f"{result['predictor']} slope", result.get('slope')],
        ]))

    spec = chart_spec(result)
    if spec:
        categories = spec['labels']
        rows = [[label] + [dataset['data'][index] for dataset in spec['datasets']]
                for index, label in enumerate(categories)]
        sections.append(('Visualization data: ' + spec['title'], ['Category'] + [dataset['label'] for dataset in spec['datasets']], rows))

    excluded = {'title', 'method', 'interpretation', 'discussion', 'table', 'matrix', 'contingency_table', 'groups', 'group_means', 'selected_variables',
                'predictor', 'outcome', 'grouping_variable', 'variable',
                'variables', 'numeric_columns', 'actual_sample', 'predicted_sample', 'labels', 'values',
                'forecast', 'history'}
    metrics = []
    for key, value in result.items():
        if key in excluded:
            continue
        if value is None or isinstance(value, (str, int, float, bool)):
            metrics.append([key, value])
        elif isinstance(value, list):
            metrics.append([key, ', '.join(cell_text(item) for item in value)])
    if metrics:
        sections.append(('Additional results', ['Measure', 'Value'], metrics))
    return sections


def write_csv(payload, output):
    recommendation_title, recommendation_text = method_recommendation(payload.get('analysis_type', ''), payload.get('result', {}))
    with output.open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream)
        writer.writerow([spreadsheet_cell(payload.get('title', 'DESHCS Analysis'))])
        writer.writerow(['Dataset', spreadsheet_cell(payload.get('dataset_name', ''))])
        writer.writerow(['Analysis', spreadsheet_cell(payload.get('analysis_type', ''))])
        writer.writerow(['Created', spreadsheet_cell(payload.get('created_at', ''))])
        interpretation = payload.get('result', {}).get('interpretation')
        if interpretation:
            writer.writerow(['Interpretation', spreadsheet_cell(interpretation)])
        discussion = payload.get('result', {}).get('discussion')
        if discussion:
            writer.writerow(['Discussion', spreadsheet_cell(discussion)])
        writer.writerow(['Best-fit analysis method', recommendation_title])
        writer.writerow(['Why this method fits', recommendation_text])
        for title, columns, rows in result_sections(payload.get('result', {})):
            writer.writerow([])
            writer.writerow([title])
            writer.writerow([spreadsheet_cell(value) for value in columns])
            for row in rows:
                writer.writerow([spreadsheet_cell(value) if not isinstance(value, (dict, list)) else spreadsheet_cell(cell_text(value)) for value in row])
            writer.writerow(['Explanation', spreadsheet_cell(section_explanation(title, payload.get('result', {})))])


def write_xlsx(payload, output):
    from openpyxl import Workbook
    from openpyxl.drawing.image import Image as XLImage
    from openpyxl.styles import Alignment, Font
    book = Workbook()
    info = book.active
    info.title = 'Analysis'
    info.append([spreadsheet_cell(payload.get('title', 'DESHCS Analysis'))])
    info.append(['Dataset', spreadsheet_cell(payload.get('dataset_name', ''))])
    info.append(['Analysis', spreadsheet_cell(payload.get('analysis_type', ''))])
    info.append(['Created', spreadsheet_cell(payload.get('created_at', ''))])
    info.append(['Interpretation', spreadsheet_cell(payload.get('result', {}).get('interpretation', ''))])
    info.append(['Discussion', spreadsheet_cell(payload.get('result', {}).get('discussion', ''))])
    recommendation_title, recommendation_text = method_recommendation(payload.get('analysis_type', ''), payload.get('result', {}))
    info.append(['Best-fit analysis method', recommendation_title])
    info.append(['Why this method fits', spreadsheet_cell(recommendation_text)])
    info.column_dimensions['A'].width = 28
    info.column_dimensions['B'].width = 100
    for row in info.iter_rows():
        for cell in row:
            cell.alignment = Alignment(vertical='top', wrap_text=True)
    info['A7'].font = Font(bold=True)
    info['A8'].font = Font(bold=True)
    for title, columns, rows in result_sections(payload.get('result', {})):
        sheet_name = ''.join(c for c in title if c not in '[]:*?/\\')[:31] or 'Results'
        base, suffix = sheet_name, 1
        while sheet_name in book.sheetnames:
            tail = f' {suffix}'
            sheet_name = base[:31-len(tail)] + tail
            suffix += 1
        sheet = book.create_sheet(sheet_name)
        sheet.append([spreadsheet_cell(value) for value in columns])
        for row in rows:
            sheet.append([spreadsheet_cell(value) if not isinstance(value, (dict, list)) else spreadsheet_cell(cell_text(value)) for value in row])
        sheet.freeze_panes = 'A2'
        sheet.auto_filter.ref = sheet.dimensions
        for col in sheet.columns:
            letter = col[0].column_letter
            width = min(40, max(12, max(len(str(cell.value or '')) for cell in col) + 2))
            sheet.column_dimensions[letter].width = width
        explanation_row = sheet.max_row + 2
        sheet.merge_cells(start_row=explanation_row, start_column=1, end_row=explanation_row, end_column=max(1, len(columns)))
        explanation_cell = sheet.cell(explanation_row, 1, 'Explanation: ' + section_explanation(title, payload.get('result', {})))
        explanation_cell.alignment = Alignment(wrap_text=True, vertical='top')
        explanation_cell.font = Font(italic=True, color='44546A')
        sheet.row_dimensions[explanation_row].height = 48
    chart = render_chart(payload.get('result', {}))
    if chart:
        sheet = book.create_sheet('Visualization')
        sheet['A1'] = chart_spec(payload.get('result', {}))['title']
        image = XLImage(chart)
        image.anchor = 'A3'
        sheet.add_image(image)
    book.save(output)


def write_docx(payload, output):
    from docx import Document
    from docx.shared import Inches, Pt
    doc = Document()
    doc.add_heading(payload.get('title') or 'DESHCS Analysis Result', 0)
    doc.add_paragraph(f"Dataset: {payload.get('dataset_name', '')}")
    doc.add_paragraph(f"Analysis: {payload.get('analysis_type', '')}")
    doc.add_paragraph(f"Created: {payload.get('created_at', '')}")
    result = payload.get('result', {})
    recommendation_title, recommendation_text = method_recommendation(payload.get('analysis_type', ''), result)
    if result.get('method'):
        doc.add_paragraph(f"Method: {result['method']}")
    if result.get('interpretation'):
        doc.add_heading('Interpretation', level=1)
        doc.add_paragraph(str(result['interpretation']))
    if result.get('discussion'):
        doc.add_heading('Discussion', level=1)
        doc.add_paragraph(str(result['discussion']))
    doc.add_heading('Best-fit analysis method', level=1)
    doc.add_paragraph(f'{recommendation_title}: {recommendation_text}')
    chart = render_chart(result)
    if chart:
        doc.add_heading('Visualization', level=1)
        doc.add_picture(chart, width=Inches(6.7))
        doc.add_paragraph(chart_spec(result)['title'])
    for title, columns, rows in result_sections(result):
        doc.add_heading(title, level=1)
        table = doc.add_table(rows=1, cols=max(1, len(columns)))
        table.style = 'Light Shading Accent 1'
        for cell, value in zip(table.rows[0].cells, columns):
            cell.text = str(value)
        for row in rows:
            cells = table.add_row().cells
            for cell, value in zip(cells, row):
                cell.text = cell_text(value)
        explanation = doc.add_paragraph()
        explanation.add_run('Explanation: ').bold = True
        explanation.add_run(section_explanation(title, result))
        doc.add_paragraph()
    for section in doc.sections:
        section.top_margin = Inches(0.65)
        section.bottom_margin = Inches(0.65)
    for paragraph in doc.paragraphs:
        for run in paragraph.runs:
            run.font.size = Pt(10)
    doc.save(output)


def write_pdf(payload, output):
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import landscape, letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image
    from xml.sax.saxutils import escape

    doc = SimpleDocTemplate(str(output), pagesize=landscape(letter), rightMargin=0.45*inch,
                            leftMargin=0.45*inch, topMargin=0.5*inch, bottomMargin=0.5*inch)
    styles = getSampleStyleSheet()
    story = [Paragraph(escape(payload.get('title') or 'DESHCS Analysis Result'), styles['Title']),
             Paragraph('Dataset: ' + escape(str(payload.get('dataset_name', ''))), styles['Normal']),
             Paragraph('Analysis: ' + escape(str(payload.get('analysis_type', ''))), styles['Normal']),
             Paragraph('Created: ' + escape(str(payload.get('created_at', ''))), styles['Normal']), Spacer(1, 10)]
    result = payload.get('result', {})
    recommendation_title, recommendation_text = method_recommendation(payload.get('analysis_type', ''), result)
    if result.get('interpretation'):
        story.extend([Paragraph('Interpretation', styles['Heading2']),
                      Paragraph(escape(str(result['interpretation'])), styles['BodyText']), Spacer(1, 8)])
    if result.get('discussion'):
        story.extend([Paragraph('Discussion', styles['Heading2']),
                      Paragraph(escape(str(result['discussion'])), styles['BodyText']), Spacer(1, 8)])
    story.extend([Paragraph('Best-fit analysis method', styles['Heading2']),
                  Paragraph('<b>' + escape(recommendation_title) + ':</b> ' + escape(recommendation_text), styles['BodyText']), Spacer(1, 8)])
    chart = render_chart(result)
    if chart:
        story.extend([Paragraph('Visualization', styles['Heading2']),
                      Image(chart, width=7.2*inch, height=3.8*inch, kind='proportional'), Spacer(1, 8)])
    for title, columns, rows in result_sections(result):
        story.append(Paragraph(escape(title), styles['Heading2']))
        data = [[Paragraph(escape(cell_text(value)), styles['BodyText']) for value in columns]]
        data.extend([[Paragraph(escape(cell_text(value)), styles['BodyText']) for value in row] for row in rows])
        table = Table(data, repeatRows=1, hAlign='LEFT')
        table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#dce6f1')),
            ('TEXTCOLOR', (0,0), (-1,0), colors.HexColor('#17263a')),
            ('GRID', (0,0), (-1,-1), 0.35, colors.HexColor('#8795a5')),
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('FONTSIZE', (0,0), (-1,-1), 7),
            ('BOTTOMPADDING', (0,0), (-1,-1), 4),
            ('TOPPADDING', (0,0), (-1,-1), 4),
        ]))
        explanation = escape(section_explanation(title, result))
        story.extend([table, Spacer(1, 4), Paragraph('<b>Explanation:</b> ' + explanation, styles['BodyText']), Spacer(1, 10)])
    doc.build(story)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--format', required=True, choices=['docx', 'pdf', 'csv', 'xlsx'])
    parser.add_argument('--output', required=True)
    args = parser.parse_args()
    payload = json.load(sys.stdin)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    {'docx': write_docx, 'pdf': write_pdf, 'csv': write_csv, 'xlsx': write_xlsx}[args.format](payload, output)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=True))
        sys.exit(1)
