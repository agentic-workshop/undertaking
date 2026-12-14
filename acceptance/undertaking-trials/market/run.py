#!/usr/bin/env python3
"""Build and run the native Exchange trial in a temporary directory."""

from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent

with tempfile.TemporaryDirectory(prefix="ono-market-trial-") as scratch:
    subprocess.run(
        ["make", "-s", "-C", str(HERE.parents[2] / "mine"),
         "-f", "Makefile", "-f", str(HERE / "market.mk"),
         "campaign-market-trial-evidence", f"COUT={scratch}"],
        check=True,
    )
