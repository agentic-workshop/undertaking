#!/usr/bin/env python3
"""Run the native 3× visual regression from the mine replay tools."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "mine/tools/replay"))

from zoom_visual import main

if __name__ == "__main__":
    sys.exit(main())
