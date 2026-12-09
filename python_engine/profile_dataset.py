#!/usr/bin/env python3
"""Safe, bounded dataset profiling for DESHCS Data Analytics System."""
import json, math, sys
from pathlib import Path
import pandas as pd

MAX_ROWS = 250_000
PREVIEW_ROWS = 12

def load_excel_table(path: Path, nrows: int = MAX_ROWS):
    """Load the most tabular worksheet, skipping title/disclaimer rows above its header."""
    book = pd.ExcelFile(path)
    best = None
    best_score = -1
    for sheet in book.sheet_names:
        preview = pd.read_excel(book, sheet_name=sheet, header=None, nrows=30)
        if preview.empty:
            continue
        populated = preview.notna().sum(axis=1)
        header_row = int(populated.idxmax())
        if int(populated.max()) == 0:
            continue
        sample = pd.read_excel(book, sheet_name=sheet, header=header_row, nrows=250)
        sample = sample.dropna(axis=1, how='all').dropna(how='all')
        score = int(sample.notna().sum().sum())
        if score > best_score:
            best, best_score = (sheet, header_row), score
    if best is None:
        raise ValueError('The Excel workbook contains no readable worksheets.')
    sheet, header_row = best
    return pd.read_excel(book, sheet_name=sheet, header=header_row, nrows=nrows).dropna(axis=1, how='all'), sheet

def clean(v):
    if v is None: return None
    try:
        if pd.isna(v): return None
    except (TypeError, ValueError): pass
    if hasattr(v, 'item'):
        try: v = v.item()
        except Exception: pass
    if hasattr(v, 'isoformat'):
        try: return v.isoformat()
        except Exception: pass
    if isinstance(v, float) and (math.isnan(v) or math.isinf(v)): return None
    if isinstance(v, (str, int, float, bool)): return v
    return str(v)

def load_file(path: Path):
    ext = path.suffix.lower()
    if ext in {'.csv', '.txt'}:
        try: return pd.read_csv(path, nrows=MAX_ROWS, sep=None, engine='python', on_bad_lines='warn')
        except Exception:
            return pd.read_csv(path, nrows=MAX_ROWS, on_bad_lines='warn')
    if ext == '.tsv': return pd.read_csv(path, sep='\t', nrows=MAX_ROWS, on_bad_lines='warn')
    if ext in {'.xlsx', '.xls'}: return load_excel_table(path)[0]
    if ext in {'.json', '.jsonl', '.ndjson'}:
        try: return pd.read_json(path, lines=ext in {'.jsonl', '.ndjson'}).head(MAX_ROWS)
        except ValueError: return pd.read_json(path).head(MAX_ROWS)
    if ext == '.xml': return pd.read_xml(path).head(MAX_ROWS)
    raise ValueError('Unsupported file format')

def profile(path: Path):
    if not path.is_file(): raise ValueError('Dataset file not found')
    df = load_file(path)
    df.columns = [str(c) for c in df.columns]
    columns = []
    for name in df.columns:
        s = df[name]
        dtype = str(s.dtype)
        if pd.api.types.is_bool_dtype(s): kind = 'boolean'
        elif pd.api.types.is_numeric_dtype(s): kind = 'numeric'
        elif pd.api.types.is_datetime64_any_dtype(s): kind = 'datetime'
        else:
            nonnull = s.dropna().astype(str)
            # Mixed date formats are expected in imported files. Explicit mixed
            # parsing avoids pandas' format-inference warning and keeps profiling
            # from flooding the PHP worker's stderr pipe.
            parsed = pd.to_datetime(nonnull.head(1000), errors='coerce', format='mixed') if len(nonnull) else pd.Series([], dtype='datetime64[ns]')
            kind = 'datetime' if len(parsed) and parsed.notna().mean() > .85 else 'text'
        col = {'name': name, 'inferred_type': kind, 'dtype': dtype,
               'missing_count': int(s.isna().sum()), 'unique_count': int(s.nunique(dropna=True))}
        if kind == 'numeric':
            n = pd.to_numeric(s, errors='coerce').dropna()
            if len(n): col['summary'] = {'min': clean(n.min()), 'max': clean(n.max()), 'mean': clean(n.mean()), 'median': clean(n.median())}
        elif kind == 'text':
            vals = s.dropna().astype(str)
            col['summary'] = {'most_common': vals.value_counts().head(5).to_dict()}
        columns.append(col)
    preview = [{str(k): clean(v) for k, v in row.items()} for row in df.head(PREVIEW_ROWS).to_dict(orient='records')]
    return {'ok': True, 'row_count': int(len(df)), 'column_count': int(len(df.columns)),
            'duplicate_rows': int(df.duplicated().sum()), 'missing_cells': int(df.isna().sum().sum()),
            'preview': preview, 'columns': columns,
            'note': 'Profile is limited to the first 250,000 rows for large files.' if len(df) >= MAX_ROWS else None}

if __name__ == '__main__':
    try:
        req = json.load(sys.stdin)
        result = profile(Path(req['path']).resolve())
        # ASCII escaping keeps the subprocess JSON safe on Windows code pages.
        print(json.dumps(result, ensure_ascii=True, allow_nan=False))
    except Exception as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=True))
        sys.exit(1)
