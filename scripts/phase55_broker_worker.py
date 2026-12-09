#!/usr/bin/env python3
"""DESHCS Phase 55 external broker connection test / consumer worker."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path: sys.path.insert(0,str(ROOT))
from python_engine.phase55_brokers import main
if __name__=='__main__': raise SystemExit(main())
