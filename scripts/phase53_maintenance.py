#!/usr/bin/env python3
"""Phase 53 broker status and retention maintenance CLI."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python_engine'))
from phase53_stream import main
if __name__ == '__main__': main()
