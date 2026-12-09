#!/usr/bin/env python3
"""Phase 53 stream governance: schemas, transforms, windows, replay and retention."""
from __future__ import annotations
import argparse, json, math, os, time, uuid
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable

PARTITIONS = 8


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return default


def atomic_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)


def validate_schema(event: dict, schema: dict | None = None) -> dict:
    if not isinstance(event, dict):
        raise ValueError('event must be an object')
    schema = schema or {}
    required = schema.get('required', ['event_id', 'event_type', 'epoch', 'metrics'])
    for key in required:
        if key not in event:
            raise ValueError(f'missing required field: {key}')
    if not isinstance(event.get('event_id'), str) or not event['event_id'] or len(event['event_id']) > 80:
        raise ValueError('event_id must be a non-empty string up to 80 characters')
    if not isinstance(event.get('event_type'), str) or not event['event_type'] or len(event['event_type']) > 40:
        raise ValueError('event_type must be a non-empty string up to 40 characters')
    if not isinstance(event.get('metrics'), dict) or len(event['metrics']) > 20:
        raise ValueError('metrics must be an object containing at most 20 values')
    metric_types = schema.get('metric_types', {})
    for name, value in event['metrics'].items():
        if not isinstance(name, str) or not name or len(name) > 40:
            raise ValueError('invalid metric name')
        if metric_types.get(name, 'number') == 'number':
            try: number = float(value)
            except (TypeError, ValueError): raise ValueError(f'metric {name} must be numeric')
            if not math.isfinite(number): raise ValueError(f'metric {name} must be finite')
    return event


def transform_event(event: dict, config: dict | None = None) -> dict:
    """Apply explicit, deterministic field/metric transformations to a copy."""
    config = config or {}
    out = dict(event)
    out['metrics'] = dict(event.get('metrics') or {})
    for old, new in (config.get('rename_metrics') or {}).items():
        if old in out['metrics'] and isinstance(new, str) and new:
            out['metrics'][new] = out['metrics'].pop(old)
    for name, factor in (config.get('multiply_metrics') or {}).items():
        if name in out['metrics']:
            out['metrics'][name] = float(out['metrics'][name]) * float(factor)
            if not math.isfinite(out['metrics'][name]):
                raise ValueError(f'transformation produced non-finite metric: {name}')
    for field in config.get('drop_fields', []):
        if field not in ('event_id', 'event_type', 'epoch', 'metrics'):
            out.pop(field, None)
    out['phase53_transformed'] = True
    return out


def aggregate_windows(events: Iterable[dict], window_seconds: int = 60) -> dict:
    if not 1 <= int(window_seconds) <= 86400:
        raise ValueError('window_seconds must be between 1 and 86400')
    windows: dict[str, dict] = defaultdict(dict)
    for event in events:
        epoch = int(event.get('epoch', 0))
        start = (epoch // window_seconds) * window_seconds
        bucket = windows[str(start)]
        for name, raw in (event.get('metrics') or {}).items():
            try: value = float(raw)
            except (TypeError, ValueError): continue
            if not math.isfinite(value): continue
            m = bucket.setdefault(name, {'count': 0, 'sum': 0.0, 'min': value, 'max': value})
            m['count'] += 1; m['sum'] += value
            m['min'] = min(m['min'], value); m['max'] = max(m['max'], value)
    result = {}
    for start, metrics in sorted(windows.items(), key=lambda x: int(x[0])):
        result[start] = {k: {**v, 'average': v['sum'] / v['count']} for k, v in metrics.items()}
    return result


def retry_delay(attempt: int, base_seconds: float = 2.0, max_seconds: float = 300.0) -> float:
    attempt = max(1, min(int(attempt), 30))
    return min(max_seconds, base_seconds * (2 ** (attempt - 1)))


def read_dead_letters(path: Path, limit: int = 100) -> list[dict]:
    if not path.exists(): return []
    rows = []
    with path.open(encoding='utf-8', errors='replace') as fh:
        for line_no, line in enumerate(fh, 1):
            if len(rows) >= max(1, min(limit, 1000)): break
            try:
                item = json.loads(line)
                item['_line'] = line_no
                rows.append(item)
            except json.JSONDecodeError:
                rows.append({'_line': line_no, 'error': 'Malformed dead-letter record', 'raw': line[:1000]})
    return rows


def replay_dead_letter(base: Path, line_number: int, schema: dict | None = None) -> dict:
    """Append one validated dead-letter event to its original partition; retain DLQ audit record."""
    dlq = base / 'dead-letter.jsonl'
    if line_number < 1 or not dlq.exists(): raise ValueError('dead-letter entry not found')
    selected = None
    with dlq.open(encoding='utf-8', errors='replace') as fh:
        for n, line in enumerate(fh, 1):
            if n == line_number:
                selected = json.loads(line); break
    if selected is None: raise ValueError('dead-letter entry not found')
    raw = selected.get('raw', '')
    try: event = json.loads(raw)
    except (TypeError, json.JSONDecodeError): raise ValueError('dead-letter payload is not valid JSON')
    validate_schema(event, schema)
    partition = int(selected.get('partition', 0))
    if not 0 <= partition < PARTITIONS: raise ValueError('invalid source partition')
    target = base / f'partition-{partition:02d}.jsonl'
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open('a', encoding='utf-8') as fh:
        if os.name == 'nt':
            import msvcrt
            fh.seek(0, 2); msvcrt.locking(fh.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        fh.write(json.dumps(event, ensure_ascii=False, allow_nan=False) + '\n'); fh.flush(); os.fsync(fh.fileno())
        if os.name == 'nt':
            fh.seek(0); msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else: fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    audit = base / 'phase53-replay-audit.jsonl'
    with audit.open('a', encoding='utf-8') as fh:
        fh.write(json.dumps({'source_line': line_number, 'event_id': event.get('event_id'), 'partition': partition, 'replayed_at': int(time.time())}) + '\n')
    return {'ok': True, 'partition': partition, 'event_id': event.get('event_id')}


def compact_partitions(base: Path, retention_seconds: int, now: int | None = None, dry_run: bool = True) -> dict:
    """Retain events newer than cutoff. On commit reset offsets/aggregates so groups rebuild safely."""
    if not 60 <= int(retention_seconds) <= 31536000:
        raise ValueError('retention_seconds must be between 60 and one year')
    cutoff = int(now if now is not None else time.time()) - int(retention_seconds)
    report = {'cutoff_epoch': cutoff, 'dry_run': dry_run, 'partitions': [], 'removed': 0, 'retained': 0}
    for part in range(PARTITIONS):
        path = base / f'partition-{part:02d}.jsonl'
        kept, removed = [], 0
        if path.exists():
            with path.open('r', encoding='utf-8', errors='replace') as fh:
                for line in fh:
                    try: ev = json.loads(line)
                    except json.JSONDecodeError: kept.append(line); continue
                    if int(ev.get('epoch', 0) or 0) >= cutoff: kept.append(line if line.endswith('\n') else line + '\n')
                    else: removed += 1
        report['partitions'].append({'partition': part, 'removed': removed, 'retained': len(kept)})
        report['removed'] += removed; report['retained'] += len(kept)
        if not dry_run and path.exists() and removed:
            tmp = path.with_suffix('.jsonl.compact')
            tmp.write_text(''.join(kept), encoding='utf-8')
            os.replace(tmp, path)
    if not dry_run and report['removed']:
        groups = base / 'groups'
        if groups.exists():
            for state_file in groups.glob('*/partition-*.json'):
                state = read_json(state_file, {})
                state.update({'offset': 0, 'processed': 0, 'failed': 0, 'dead_lettered': 0, 'seen_ids': [], 'metrics': {}})
                atomic_json(state_file, state)
            for agg in groups.glob('*/aggregate-*.json'):
                agg.unlink(missing_ok=True)
    return report


def broker_status(base: Path) -> dict:
    result = {'consumer_groups': [], 'dead_letters': 0, 'partitions': [], 'total_events': 0, 'total_pending': 0}
    dlq = base / 'dead-letter.jsonl'
    if dlq.exists(): result['dead_letters'] = sum(1 for _ in dlq.open(encoding='utf-8', errors='replace'))
    groups_dir = base / 'groups'
    if groups_dir.exists(): result['consumer_groups'] = sorted(p.name for p in groups_dir.iterdir() if p.is_dir())
    for p in range(PARTITIONS):
        src = base / f'partition-{p:02d}.jsonl'
        if src.exists():
            with src.open(encoding='utf-8', errors='replace') as stream:
                events = sum(1 for _ in stream)
        else:
            events = 0
        states = {}
        for group in result['consumer_groups']:
            state = read_json(groups_dir / group / f'partition-{p:02d}.json', {})
            states[group] = {'processed': int(state.get('processed', 0)), 'offset_bytes': int(state.get('offset', 0)), 'failed': int(state.get('failed', 0))}
        done = states.get('analytics', {}).get('processed', 0)
        pending = max(0, events - done)
        result['partitions'].append({'partition': p, 'events': events, 'analytics_processed': done, 'analytics_lag': pending, 'groups': states})
        result['total_events'] += events; result['total_pending'] += pending
    return result


def main() -> None:
    ap = argparse.ArgumentParser(description='Phase 53 stream governance and maintenance')
    ap.add_argument('--uid', type=int, required=True); ap.add_argument('--workspace', required=True)
    ap.add_argument('--root', default=str(Path(__file__).resolve().parents[1]))
    ap.add_argument('--window-seconds', type=int, default=60)
    ap.add_argument('--retention-seconds', type=int, default=604800)
    ap.add_argument('--window-report', action='store_true')
    ap.add_argument('--compact', action='store_true'); ap.add_argument('--commit', action='store_true')
    args = ap.parse_args()
    if args.uid < 1 or len(args.workspace) != 24 or any(c not in '0123456789abcdef' for c in args.workspace): ap.error('Invalid user/workspace')
    base = Path(args.root).resolve() / 'storage' / 'phase52' / str(args.uid) / args.workspace
    if args.compact: print(json.dumps(compact_partitions(base, args.retention_seconds, dry_run=not args.commit), allow_nan=False)); return
    if args.window_report:
        events = []
        for part in range(PARTITIONS):
            src = base / f'partition-{part:02d}.jsonl'
            if src.exists():
                with src.open(encoding='utf-8', errors='replace') as fh:
                    for line in fh:
                        try: events.append(validate_schema(json.loads(line), None))
                        except (ValueError, json.JSONDecodeError): continue
        report = aggregate_windows(events, args.window_seconds)
        atomic_json(base / 'phase53-window-report.json', {'generated_at': int(time.time()), 'window_seconds': args.window_seconds, 'windows': report})
        print(json.dumps({'ok': True, 'events': len(events), 'windows': len(report), 'output': 'phase53-window-report.json'})); return
    print(json.dumps(broker_status(base), allow_nan=False))

if __name__ == '__main__': main()
