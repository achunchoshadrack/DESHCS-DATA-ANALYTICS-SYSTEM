#!/usr/bin/env python3
"""Phase 54 pipeline worker entry point."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python_engine'))
from phase54_orchestrator import main
if __name__ == '__main__': main()
