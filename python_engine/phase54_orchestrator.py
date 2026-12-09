#!/usr/bin/env python3
"""Phase 54: file-backed, workspace-scoped stream pipeline orchestration.

Delivery is at-least-once across process crashes. Each output carries a stable
pipeline_event_id so downstream consumers can deduplicate safely.
"""
from __future__ import annotations
import argparse, hashlib, json, math, os, re, time, uuid
from pathlib import Path
from typing import Any

PARTITIONS = 8
PIPELINE_ID = re.compile(r'^[a-f0-9]{12,32}$')
OPS = {'eq', 'ne', 'gt', 'gte', 'lt', 'lte', 'contains', 'exists'}
STAGES = {'filter', 'rename_metric', 'multiply_metric', 'derive_metric', 'drop_metric', 'tag'}


def read_json(path: Path, default: Any) -> Any:
    try: return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError): return default


def atomic_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)


class FileLock:
    def __init__(self, path: Path): self.path, self.handle = path, None
    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True); self.handle = self.path.open('a+b')
        if os.name == 'nt':
            import msvcrt
            self.handle.seek(0); msvcrt.locking(self.handle.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return self
    def __exit__(self, *_):
        if self.handle:
            if os.name == 'nt':
                import msvcrt
                self.handle.seek(0); msvcrt.locking(self.handle.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                import fcntl
                fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
            self.handle.close()


def validate_pipeline(pipeline: Any) -> dict:
    if not isinstance(pipeline, dict): raise ValueError('pipeline must be an object')
    pid = str(pipeline.get('id', ''))
    if not PIPELINE_ID.fullmatch(pid): raise ValueError('pipeline id must be 12–32 lowercase hexadecimal characters')
    name = str(pipeline.get('name', '')).strip()
    if not name or len(name) > 80: raise ValueError('pipeline name must be 1–80 characters')
    stages = pipeline.get('stages', [])
    if not isinstance(stages, list) or len(stages) > 20: raise ValueError('stages must be a list of at most 20 items')
    clean = []
    for i, stage in enumerate(stages):
        if not isinstance(stage, dict) or stage.get('type') not in STAGES: raise ValueError(f'invalid stage at position {i + 1}')
        s = dict(stage)
        if s['type'] == 'filter':
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,39}', str(s.get('metric', ''))): raise ValueError('filter metric is invalid')
            if s.get('op') not in OPS: raise ValueError('filter operator is invalid')
            if s['op'] not in ('exists', 'contains'):
                try: s['value'] = float(s['value'])
                except (KeyError, TypeError, ValueError): raise ValueError('filter value must be numeric')
                if not math.isfinite(s['value']): raise ValueError('filter value must be finite')
        elif s['type'] in ('rename_metric', 'multiply_metric', 'drop_metric'):
            key = 'metric' if s['type'] == 'drop_metric' else 'source'
            if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,39}', str(s.get(key, ''))): raise ValueError(f'{key} is invalid')
            if s['type'] == 'rename_metric' and not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,39}', str(s.get('target', ''))): raise ValueError('rename target is invalid')
            if s['type'] == 'multiply_metric':
                try: s['factor'] = float(s['factor'])
                except (KeyError, TypeError, ValueError): raise ValueError('multiply factor must be numeric')
                if not math.isfinite(s['factor']): raise ValueError('multiply factor must be finite')
        elif s['type'] == 'derive_metric':
            for key in ('source', 'target'):
                if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,39}', str(s.get(key, ''))): raise ValueError(f'derive {key} is invalid')
            if s.get('operation') not in ('add', 'subtract', 'multiply', 'divide'):
                raise ValueError('derive operation must be add, subtract, multiply or divide')
            try: s['operand'] = float(s['operand'])
            except (KeyError, TypeError, ValueError): raise ValueError('derive operand must be numeric')
            if not math.isfinite(s['operand']): raise ValueError('derive operand must be finite')
        elif s['type'] == 'tag':
            if not isinstance(s.get('key'), str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9_]{0,39}', s['key']): raise ValueError('tag key is invalid')
            if not isinstance(s.get('value'), (str, int, float, bool)) or len(str(s['value'])) > 120: raise ValueError('tag value is invalid')
        clean.append(s)
    return {'id': pid, 'name': name, 'enabled': bool(pipeline.get('enabled', True)), 'stages': clean,
            'updated_at': int(pipeline.get('updated_at', time.time()))}


def _compare(actual: Any, op: str, expected: Any) -> bool:
    if op == 'exists': return actual is not None
    if op == 'contains': return str(expected) in str(actual if actual is not None else '')
    try: a = float(actual); b = float(expected)
    except (TypeError, ValueError): return False
    if not math.isfinite(a): return False
    return {'eq': a == b, 'ne': a != b, 'gt': a > b, 'gte': a >= b, 'lt': a < b, 'lte': a <= b}[op]


def apply_stages(event: dict, stages: list[dict]) -> dict | None:
    out = json.loads(json.dumps(event))
    metrics = out.setdefault('metrics', {})
    for stage in stages:
        typ = stage['type']
        if typ == 'filter':
            if not _compare(metrics.get(stage['metric']), stage['op'], stage.get('value')): return None
        elif typ == 'rename_metric':
            src, dst = stage['source'], stage['target']
            if src in metrics: metrics[dst] = metrics.pop(src)
        elif typ == 'multiply_metric' and stage['source'] in metrics:
            value = float(metrics[stage['source']]) * stage['factor']
            if not math.isfinite(value): raise ValueError('multiply stage produced a non-finite value')
            metrics[stage['source']] = value
        elif typ == 'derive_metric' and stage['source'] in metrics:
            a, b = float(metrics[stage['source']]), stage['operand']; op = stage['operation']
            if op == 'divide' and b == 0: raise ValueError('derive stage cannot divide by zero')
            value = {'add': a+b, 'subtract': a-b, 'multiply': a*b, 'divide': a/b}[op]
            if not math.isfinite(value): raise ValueError('derive stage produced a non-finite value')
            metrics[stage['target']] = value
        elif typ == 'drop_metric': metrics.pop(stage['metric'], None)
        elif typ == 'tag': out.setdefault('tags', {})[stage['key']] = stage['value']
    return out


def pipeline_root(base: Path) -> Path: return base / 'pipelines'


def save_pipeline(base: Path, pipeline: dict) -> dict:
    item = validate_pipeline(pipeline); root = pipeline_root(base); root.mkdir(parents=True, exist_ok=True)
    registry = read_json(root / 'registry.json', {'pipelines': []})
    items = [x for x in registry.get('pipelines', []) if x.get('id') != item['id']]
    item['updated_at'] = int(time.time()); items.append(item)
    atomic_json(root / 'registry.json', {'pipelines': items})
    return item


def run_pipeline_partition(base: Path, pipeline: dict, partition: int, batch_size: int = 500) -> dict:
    if not 0 <= partition < PARTITIONS: raise ValueError('partition out of range')
    p = validate_pipeline(pipeline)
    if not p['enabled']: return {'partition': partition, 'processed': 0, 'filtered': 0, 'failed': 0, 'disabled': True}
    root = pipeline_root(base) / p['id']; state_dir = root / 'state'; output_dir = root / 'output'
    state_file = state_dir / f'partition-{partition:02d}.json'
    source = base / f'partition-{partition:02d}.jsonl'; target = output_dir / f'partition-{partition:02d}.jsonl'
    lock = FileLock(state_dir / f'partition-{partition:02d}.lock')
    try: lock.__enter__()
    except (BlockingIOError, OSError): return {'partition': partition, 'locked': True, 'processed': 0, 'filtered': 0, 'failed': 0}
    try:
        state = read_json(state_file, {'offset': 0, 'processed': 0, 'filtered': 0, 'failed': 0})
        offset = max(0, int(state.get('offset', 0))); processed = filtered = failed = 0
        if not source.exists(): return {'partition': partition, 'processed': 0, 'filtered': 0, 'failed': 0, 'offset': offset}
        target.parent.mkdir(parents=True, exist_ok=True); (root / 'dead-letter').mkdir(parents=True, exist_ok=True)
        dlq = (root / 'dead-letter') / f'partition-{partition:02d}.jsonl'
        with source.open('rb') as inp, target.open('a', encoding='utf-8') as out, dlq.open('a', encoding='utf-8') as dead:
            inp.seek(offset); count = 0
            while count < max(1, min(batch_size, 5000)):
                start = inp.tell(); raw = inp.readline()
                if not raw: break
                if not raw.endswith(b'\n'): break
                count += 1
                transformed = None; was_filtered = False; was_failed = False
                try:
                    event = json.loads(raw.decode('utf-8'))
                    if not isinstance(event, dict): raise ValueError('source event is not an object')
                    transformed = apply_stages(event, p['stages'])
                    if transformed is None: filtered += 1; was_filtered = True
                    else:
                        identity = str(event.get('event_id', '')) + '|' + str(partition) + '|' + str(start)
                        transformed['_phase54'] = {'pipeline_id': p['id'], 'pipeline_event_id': hashlib.sha256((p['id']+'|'+identity).encode()).hexdigest(), 'source_partition': partition, 'source_offset': start}
                        out.write(json.dumps(transformed, ensure_ascii=False, allow_nan=False) + '\n')
                    processed += 1
                except Exception as exc:
                    failed += 1; was_failed = True
                    dead.write(json.dumps({'partition': partition, 'offset': start, 'error': str(exc)[:240], 'raw': raw.decode('utf-8', errors='replace')[:3000], 'failed_at': int(time.time())}, ensure_ascii=False) + '\n')
                # Persist output/dead-letter bytes before committing the source cursor.
                out.flush(); os.fsync(out.fileno()); dead.flush(); os.fsync(dead.fileno())
                offset = inp.tell(); state['offset'] = offset
                state['processed'] = int(state.get('processed', 0)) + 1
                state['filtered'] = int(state.get('filtered', 0)) + (1 if was_filtered else 0)
                state['failed'] = int(state.get('failed', 0)) + (1 if was_failed else 0)
                atomic_json(state_file, state)
            out.flush(); os.fsync(out.fileno()); dead.flush(); os.fsync(dead.fileno())
        state['last_run'] = int(time.time()); atomic_json(state_file, state)
        return {'partition': partition, 'processed': processed, 'filtered': filtered, 'failed': failed, 'offset': offset}
    finally: lock.__exit__(None, None, None)


def run_once(base: Path, pipeline: dict, batch_size: int = 500) -> dict:
    results = [run_pipeline_partition(base, pipeline, part, batch_size) for part in range(PARTITIONS)]
    return {'pipeline_id': pipeline['id'], 'partitions': results,
            'processed': sum(x.get('processed', 0) for x in results), 'filtered': sum(x.get('filtered', 0) for x in results),
            'failed': sum(x.get('failed', 0) for x in results), 'locked_partitions': sum(bool(x.get('locked')) for x in results)}


def main() -> None:
    ap = argparse.ArgumentParser(description='Phase 54 stream pipeline worker')
    ap.add_argument('--uid', type=int, required=True); ap.add_argument('--workspace', required=True)
    ap.add_argument('--root', default=str(Path(__file__).resolve().parents[1])); ap.add_argument('--pipeline', default='')
    ap.add_argument('--watch', action='store_true'); ap.add_argument('--once', action='store_true'); ap.add_argument('--interval', type=float, default=2.0); ap.add_argument('--batch-size', type=int, default=500)
    args = ap.parse_args()
    if args.uid < 1 or not re.fullmatch(r'[a-f0-9]{24}', args.workspace): ap.error('invalid user or workspace identifier')
    base = Path(args.root).resolve() / 'storage' / 'phase52' / str(args.uid) / args.workspace
    registry = read_json(pipeline_root(base) / 'registry.json', {'pipelines': []})
    pipelines = [p for p in registry.get('pipelines', []) if p.get('enabled', True) and (not args.pipeline or p.get('id') == args.pipeline)]
    if not pipelines: ap.error('no enabled pipeline found; create and enable one in Phase 54')
    def tick():
        results = []
        for pipeline in pipelines:
            results.append(run_once(base, pipeline, args.batch_size))
        print(json.dumps({'ok': True, 'pipelines': results}, allow_nan=False), flush=True)
    if args.watch:
        while True: tick(); time.sleep(max(.5, min(60, args.interval)))
    else: tick()

if __name__ == '__main__': main()
