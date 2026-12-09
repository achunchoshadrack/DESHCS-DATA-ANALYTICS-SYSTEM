#!/usr/bin/env python3
"""JSON-line entry point for the DESHCS Python engine."""
import contextlib, json, sys
from pathlib import Path
def handle(payload):
    action = payload.get('action', 'health')
    if action == 'health': return {'ok': True, 'engine': 'DESHCS Python Analysis Engine', 'version': '0.2.0'}
    if action == 'capabilities': return {'ok': True, 'capabilities': ['health', 'capabilities', 'profile'], 'phase': 2}
    if action == 'profile':
        from profile_dataset import profile
        return profile(Path(payload['path']).resolve())
    return {'ok': False, 'error': f'Unsupported action: {action}'}

if __name__ == '__main__':
    try:
        payload = json.load(sys.stdin)
        # Keep diagnostic prints from imported libraries off the JSON protocol
        # stream; PHP expects stdout to contain exactly one JSON document.
        with contextlib.redirect_stdout(sys.stderr):
            result = handle(payload)
        # ASCII escaping avoids Windows console-code-page failures for Unicode data.
        print(json.dumps(result, ensure_ascii=True, allow_nan=False))
    except Exception as exc:
        print(json.dumps({'ok': False, 'error': str(exc)}, ensure_ascii=True)); sys.exit(1)
