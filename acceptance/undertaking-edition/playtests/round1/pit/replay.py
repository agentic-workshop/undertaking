#!/usr/bin/env python3
"""Replay controller inputs and export the captured Game Boy Color LCD frames."""

import argparse
from io import BytesIO
from pathlib import Path
import sys

from pyboy import PyBoy


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("save", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("transcript", type=argparse.FileType("r"), nargs="?", default=sys.stdin)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    cart_ram = BytesIO(args.save.read_bytes())
    emulator = PyBoy(str(args.rom), ram_file=cart_ram, window="null", sound_emulated=False)
    emulator.set_emulation_speed(0)
    frame = 0
    try:
        for line in args.transcript:
            fields = line.partition("#")[0].split()
            if not fields:
                continue
            action, *values = fields
            if action == "wait":
                duration = int(values[0])
                emulator.tick(duration)
                frame += duration
            elif action == "press":
                held = int(values[1]) if len(values) >= 2 else 2
                after = int(values[2]) if len(values) >= 3 else 10
                emulator.button_press(values[0])
                emulator.tick(held)
                emulator.button_release(values[0])
                emulator.tick(after)
                frame += held + after
            elif action == "lcd":
                emulator.screen.image.save(args.output / f"{values[0]}.png")
                print(f"{frame:5d} {values[0]}", flush=True)
            else:
                raise ValueError(f"Unknown action {action!r}")
    finally:
        emulator.stop(save=False)


if __name__ == "__main__":
    main()
