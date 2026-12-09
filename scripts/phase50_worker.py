#!/usr/bin/env python3
"""CLI entry point for the Phase 50 workspace event processor."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'python_engine'))
from phase50_processor import main
if __name__ == '__main__':
    main()
