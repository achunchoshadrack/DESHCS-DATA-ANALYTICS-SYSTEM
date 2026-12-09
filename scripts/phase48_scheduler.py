#!/usr/bin/env python3
"""Manual Windows Task Scheduler runner: report schedules are stored per workspace."""
import argparse, json, subprocess, sys
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(); p.add_argument('--uid',type=int,required=True); p.add_argument('--workspace',required=True); p.add_argument('--title',default='Scheduled Executive Report'); p.add_argument('--format',choices=['pdf','xlsx','both'],default='both'); a=p.parse_args()
    if not (len(a.workspace)==24 and all(c in '0123456789abcdef' for c in a.workspace)): p.error('workspace must be a 24-character hexadecimal ID')
    source=ROOT/'storage'/'phase43'/str(a.uid)/a.workspace/'source.csv'; out=ROOT/'storage'/'phase48'/str(a.uid)/a.workspace
    if not source.is_file(): p.error('Workspace source CSV was not found for this user.')
    out.mkdir(parents=True,exist_ok=True)
    # Configure the Windows Task Scheduler action to use the same Python interpreter as PHP.
    cmd=[sys.executable,str(ROOT/'python_engine'/'phase48_reporting.py'),'--file',str(source),'--output',str(out),'--title',a.title,'--format',a.format]
    result=subprocess.run(cmd,capture_output=True,text=True,cwd=ROOT)
    print(result.stdout or result.stderr); return result.returncode
if __name__=='__main__': sys.exit(main())
