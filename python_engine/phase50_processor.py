#!/usr/bin/env python3
"""Phase 50 deterministic event-rule processor for Phase 49 JSONL streams."""
from __future__ import annotations
import argparse, json, math, os, time, uuid
from pathlib import Path
from typing import Any


def _read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError, json.JSONDecodeError):
        return default


def _atomic_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    os.replace(tmp, path)


def process_stream(events_file: str | Path, rules_file: str | Path, state_file: str | Path,
                   alerts_file: str | Path, deadletter_file: str | Path | None = None) -> dict:
    events, rules, state, alerts = map(Path, (events_file, rules_file, state_file, alerts_file))
    deadletter = Path(deadletter_file) if deadletter_file else alerts.parent / 'deadletter.jsonl'
    config = _read_json(rules, {'rules': []})
    rule_list = config.get('rules', []) if isinstance(config, dict) else []
    if not isinstance(rule_list, list): rule_list = []
    state_data = _read_json(state, {'offset': 0, 'cooldowns': {}, 'processed': 0, 'failed': 0})
    offset = max(0, int(state_data.get('offset', 0)))
    cooldowns = state_data.setdefault('cooldowns', {})
    processed = failed = emitted = 0
    if not events.exists():
        return {'processed': 0, 'alerts': 0, 'failed': 0, 'offset': offset}
    alerts.parent.mkdir(parents=True, exist_ok=True)
    deadletter.parent.mkdir(parents=True, exist_ok=True)
    with events.open('rb') as stream, alerts.open('a', encoding='utf-8') as alert_out, deadletter.open('a', encoding='utf-8') as dead_out:
        stream.seek(offset)
        while True:
            start = stream.tell()
            raw = stream.readline()
            if not raw:
                break
            if not raw.endswith(b'\n'):
                stream.seek(start)
                break  # The ingester may still be appending this final event.
            try:
                event = json.loads(raw.decode('utf-8'))
                if not isinstance(event, dict):
                    raise ValueError('Event must be a JSON object')
                metrics = event.get('metrics', {})
                if not isinstance(metrics, dict):
                    metrics = {}
                now = int(time.time())
                for rule in rule_list:
                    if not isinstance(rule, dict) or not rule.get('enabled', True):
                        continue
                    metric = str(rule.get('metric', ''))
                    if metric not in metrics:
                        continue
                    wanted_type = str(rule.get('event_type', '*'))
                    if wanted_type not in ('', '*') and wanted_type != str(event.get('event_type', '')):
                        continue
                    try:
                        value, threshold = float(metrics[metric]), float(rule.get('threshold'))
                    except (TypeError, ValueError):
                        continue
                    if not (math.isfinite(value) and math.isfinite(threshold)):
                        continue
                    op = rule.get('operator', 'gt')
                    matched = {'gt': value > threshold, 'gte': value >= threshold,
                               'lt': value < threshold, 'lte': value <= threshold,
                               'eq': value == threshold}.get(op, False)
                    rid = str(rule.get('id', ''))
                    cooldown = max(0, min(86400, int(rule.get('cooldown_seconds', 300))))
                    if matched and now - int(cooldowns.get(rid, 0)) >= cooldown:
                        alert = {'alert_id': uuid.uuid4().hex, 'rule_id': rid,
                                 'rule_name': str(rule.get('name', 'Alert rule'))[:80],
                                 'severity': str(rule.get('severity', 'warning')),
                                 'event_id': str(event.get('event_id', '')),
                                 'event_type': str(event.get('event_type', 'event')),
                                 'metric': metric, 'value': value, 'operator': op,
                                 'threshold': threshold, 'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}
                        alert_out.write(json.dumps(alert, ensure_ascii=False, allow_nan=False) + '\n')
                        cooldowns[rid] = now
                        emitted += 1
                alert_out.flush()
                processed += 1
            except Exception as exc:  # malformed records are isolated and moved to dead letter
                dead_out.write(json.dumps({'offset': start, 'error': str(exc)[:300],
                                           'raw': raw.decode('utf-8', errors='replace')[:4000]}) + '\n')
                dead_out.flush()
                failed += 1
            offset = stream.tell()
            _atomic_json(state, {'offset': offset, 'cooldowns': cooldowns,
                                 'processed': int(state_data.get('processed', 0)) + processed,
                                 'failed': int(state_data.get('failed', 0)) + failed})
    return {'processed': processed, 'alerts': emitted, 'failed': failed, 'offset': offset}


def main() -> None:
    ap = argparse.ArgumentParser(description='Process Phase 49 events against Phase 50 alert rules')
    ap.add_argument('--uid', type=int, required=True)
    ap.add_argument('--workspace', required=True)
    ap.add_argument('--root', default=str(Path(__file__).resolve().parents[1]))
    args = ap.parse_args()
    if args.uid < 1 or len(args.workspace) != 24 or any(c not in '0123456789abcdef' for c in args.workspace):
        ap.error('Invalid user or workspace identifier')
    root = Path(args.root).resolve()
    base = root / 'storage' / 'phase50' / str(args.uid) / args.workspace
    events = root / 'storage' / 'phase49' / str(args.uid) / args.workspace / 'events.jsonl'
    result = process_stream(events, base / 'rules.json', base / 'state.json',
                            base / 'alerts.jsonl', base / 'deadletter.jsonl')
    print(json.dumps({'ok': True, **result}, allow_nan=False))

if __name__ == '__main__':
    main()
