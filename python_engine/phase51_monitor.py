#!/usr/bin/env python3
"""Phase 51 rolling-window monitoring, anomaly detection and event correlation."""
from __future__ import annotations
import argparse, json, math, os, statistics, time, uuid
from pathlib import Path
from typing import Any

DEFAULT_CONFIG = {
    'enabled': True, 'window_size': 50, 'min_samples': 8,
    'z_threshold': 3.0, 'correlation_window_seconds': 300,
    'max_history_per_metric': 500,
}

def read_json(path: Path, default: Any) -> Any:
    try:
        value = json.loads(path.read_text(encoding='utf-8'))
        return value
    except (OSError, json.JSONDecodeError):
        return default

def atomic_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + '.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False), encoding='utf-8')
    os.replace(tmp, path)

def _finite_number(value: Any) -> float | None:
    try:
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError, OverflowError):
        return None

def _score(value: float, baseline: list[float]) -> tuple[float, float, float, float]:
    mean = statistics.fmean(baseline)
    std = statistics.pstdev(baseline) if len(baseline) > 1 else 0.0
    median = statistics.median(baseline)
    deviations = [abs(x - median) for x in baseline]
    mad = statistics.median(deviations) if deviations else 0.0
    if std > 1e-12:
        z = abs(value - mean) / std
    elif mad > 1e-12:
        z = abs(value - median) / (1.4826 * mad)
    else:
        z = 0.0 if abs(value - mean) <= 1e-12 else 99.0
    return mean, std, median, z

def process_stream(events_file: str | Path, state_file: str | Path,
                   anomalies_file: str | Path, snapshot_file: str | Path,
                   config_file: str | Path) -> dict:
    events_path, state_path = Path(events_file), Path(state_file)
    anomalies_path, snapshot_path, config_path = map(Path, (anomalies_file, snapshot_file, config_file))
    config = {**DEFAULT_CONFIG, **(read_json(config_path, {}) if isinstance(read_json(config_path, {}), dict) else {})}
    window_size = max(5, min(500, int(config['window_size'])))
    min_samples = max(3, min(window_size, int(config['min_samples'])))
    z_threshold = max(1.5, min(10.0, float(config['z_threshold'])))
    corr_seconds = max(30, min(3600, int(config['correlation_window_seconds'])))
    max_history = max(window_size, min(2000, int(config['max_history_per_metric'])))
    state = read_json(state_path, {'offset': 0, 'processed': 0, 'failed': 0, 'history': {}, 'event_types': []})
    offset = max(0, int(state.get('offset', 0)))
    history = state.get('history') if isinstance(state.get('history'), dict) else {}
    event_types = state.get('event_types') if isinstance(state.get('event_types'), list) else []
    anomalies = read_json(anomalies_path, [])
    if not isinstance(anomalies, list): anomalies = []
    processed = failed = anomaly_count = correlation_count = 0
    if not events_path.exists():
        return {'processed': 0, 'failed': 0, 'anomalies': 0, 'correlations': 0, 'offset': offset}
    anomalies_path.parent.mkdir(parents=True, exist_ok=True)
    with events_path.open('rb') as stream:
        stream.seek(offset)
        while True:
            record_start = stream.tell()
            raw = stream.readline()
            if not raw: break
            if not raw.endswith(b'\n'):
                # Phase 49 may still be appending this JSONL record.
                stream.seek(record_start)
                break
            try:
                event = json.loads(raw.decode('utf-8'))
                if not isinstance(event, dict): raise ValueError('Event must be a JSON object')
                metrics = event.get('metrics', {})
                if not isinstance(metrics, dict): raise ValueError('Event metrics must be an object')
                epoch = _finite_number(event.get('epoch')) or time.time()
                event_type = str(event.get('event_type', 'event'))[:40]
                event_types.append({'type': event_type, 'epoch': int(epoch), 'event_id': str(event.get('event_id', ''))[:40]})
                event_types = [x for x in event_types if epoch - float(x.get('epoch', 0)) <= corr_seconds][-1000:]
                distinct = sorted({x['type'] for x in event_types if epoch - float(x.get('epoch', 0)) <= corr_seconds})
                if len(distinct) >= 2:
                    correlations = {'correlation_id': uuid.uuid4().hex, 'event_id': str(event.get('event_id', '')),
                                    'event_type': event_type, 'related_event_types': distinct,
                                    'window_seconds': corr_seconds, 'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(epoch))}
                    # Keep correlations in the anomaly stream with a distinct record type.
                    anomalies.append({'record_type': 'correlation', **correlations})
                    correlation_count += 1
                for metric, raw_value in metrics.items():
                    value = _finite_number(raw_value)
                    if value is None: continue
                    key = str(metric)[:40]
                    prior = history.get(key, [])
                    if not isinstance(prior, list): prior = []
                    baseline = [_finite_number(x.get('value') if isinstance(x, dict) else x) for x in prior]
                    baseline = [x for x in baseline if x is not None][-window_size:]
                    if config.get('enabled', True) and len(baseline) >= min_samples:
                        mean, std, median, score = _score(value, baseline)
                        if score >= z_threshold:
                            upper = mean + z_threshold * std
                            lower = mean - z_threshold * std
                            severity = 'critical' if score >= z_threshold * 2 else 'warning'
                            anomalies.append({'record_type': 'anomaly', 'anomaly_id': uuid.uuid4().hex,
                                'metric': key, 'value': value, 'baseline_mean': mean,
                                'baseline_median': median, 'baseline_stddev': std,
                                'dynamic_lower_bound': lower, 'dynamic_upper_bound': upper,
                                'anomaly_score': score, 'threshold': z_threshold, 'severity': severity,
                                'status': 'open', 'event_id': str(event.get('event_id', '')),
                                'event_type': event_type,
                                'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime(epoch))})
                            anomaly_count += 1
                    prior.append({'value': value, 'epoch': int(epoch)})
                    history[key] = prior[-max_history:]
                processed += 1
            except Exception as exc:
                failed += 1
                anomalies.append({'record_type': 'processing_error', 'offset': record_start,
                                  'error': str(exc)[:240], 'timestamp': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
            offset = stream.tell()
    # Keep a bounded audit trail; latest records remain visible in the UI.
    anomalies = anomalies[-2000:]
    atomic_json(anomalies_path, anomalies)
    atomic_json(state_path, {'offset': offset, 'processed': int(state.get('processed', 0)) + processed,
        'failed': int(state.get('failed', 0)) + failed, 'history': history, 'event_types': event_types,
        'last_processed_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())})
    metric_summary = {}
    for key, values in history.items():
        nums = [_finite_number(x.get('value') if isinstance(x, dict) else x) for x in values[-window_size:]]
        nums = [x for x in nums if x is not None]
        if nums:
            metric_summary[key] = {'count': len(nums), 'mean': statistics.fmean(nums),
                'min': min(nums), 'max': max(nums), 'latest': nums[-1], 'series': nums[-30:]}
    atomic_json(snapshot_path, {'generated_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()),
        'window_size': window_size, 'metrics': metric_summary,
        'open_anomalies': sum(1 for x in anomalies if x.get('record_type') == 'anomaly' and x.get('status') == 'open'),
        'processed_total': int(state.get('processed', 0)) + processed,
        'failed_total': int(state.get('failed', 0)) + failed})
    return {'processed': processed, 'failed': failed, 'anomalies': anomaly_count,
            'correlations': correlation_count, 'offset': offset, 'metrics': len(metric_summary)}

def main() -> None:
    parser = argparse.ArgumentParser(description='Phase 51 streaming monitor worker')
    parser.add_argument('--uid', type=int, required=True)
    parser.add_argument('--workspace', required=True)
    parser.add_argument('--root', default=str(Path(__file__).resolve().parents[1]))
    parser.add_argument('--watch', action='store_true')
    parser.add_argument('--interval', type=int, default=10)
    args = parser.parse_args()
    if args.uid < 1 or len(args.workspace) != 24 or any(c not in '0123456789abcdef' for c in args.workspace):
        parser.error('Invalid user or workspace identifier')
    root = Path(args.root).resolve()
    base = root / 'storage' / 'phase51' / str(args.uid) / args.workspace
    events = root / 'storage' / 'phase49' / str(args.uid) / args.workspace / 'events.jsonl'
    base.mkdir(parents=True, exist_ok=True)
    lock_path = base / 'worker.lock'
    with lock_path.open('a+') as lock:
        try:
            import fcntl
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except ImportError:
            # Windows: msvcrt locks one byte; create the byte first.
            import msvcrt
            lock.seek(0); lock.write('0'); lock.flush(); lock.seek(0)
            try: msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError: parser.error('A Phase 51 worker is already running for this workspace')
        except OSError:
            parser.error('A Phase 51 worker is already running for this workspace')
        while True:
            result = process_stream(events, base/'state.json', base/'anomalies.json', base/'snapshot.json', base/'config.json')
            print(json.dumps({'ok': True, **result}, allow_nan=False), flush=True)
            if not args.watch: break
            time.sleep(max(2, min(300, args.interval)))

if __name__ == '__main__': main()
