#!/usr/bin/env python3
"""Run a disposable SDCC arithmetic probe against the three campaign objects."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from shutil import copyfile
from subprocess import run
from tempfile import TemporaryDirectory
import os

from pyboy import PyBoy

HERE = Path(__file__).resolve().parent
MINE = HERE.parents[2] / "mine"


def main():
    sdk = os.getenv("GBDK_HOME")
    lcc = Path(sdk).resolve() / "bin/lcc" if sdk else "lcc"
    objects = [MINE / "build/campaign" / f"{part}.o" for part in ("trade", "survey", "streets")]
    if not all(p.is_file() for p in objects):
        raise SystemExit("Build the campaign objects first with make -C mine campaign")
    with TemporaryDirectory() as scratch:
        folder = Path(scratch)
        copyfile(HERE / "probe.c", folder / "probe.c")
        run([lcc, "-DMINE_CAMPAIGN", "-DMINE_HOUSE", "-DMINE_BANKED_ROM",
             *(f"-I{MINE / name}" for name in ("src", "house", "campaign")),
             "-Wm-yC", "-Wm-yt0x1B", "-Wm-yo64", "-Wm-ya1", "-o", "probe.gbc",
             "probe.c", *objects], cwd=folder, check=True)
        rom = (folder / "probe.gbc").read_bytes()
    gb = PyBoy(BytesIO(rom), window="null", sound_emulated=False)
    try:
        gb.set_emulation_speed(0)
        gb.tick(300, False, False)
        start, line, unexpected, done = gb.memory[0xc500:0xc504]
    finally:
        gb.stop(save=False)
    if (start, done) != (0xa7, 0x51) or line or unexpected:
        raise SystemExit(f"Probe failed. Start {start}, done {done}, line {line}, unexpected calls {unexpected}")
    print("PASS Exchange arithmetic in SDCC test ROM", sha256(rom).hexdigest())


if __name__ == "__main__":
    main()
