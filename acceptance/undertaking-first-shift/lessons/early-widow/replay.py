#!/usr/bin/env python3
"""Replay the early Bread on the Tally verdict and return to Nine Bells."""

import argparse
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path

from pyboy import PyBoy


HERE = Path(__file__).resolve().parent
DEFAULT_ROM = HERE.parents[1] / "release/undertaking.gbc"
DEFAULT_CHECKPOINTS = HERE.parent / "checkpoints"
BUTTONS = {"a", "b", "down", "left", "right", "select", "start", "up"}


def verify(data, expected, label):
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"{label} SHA-256 differs")
    return data


def advance(game, frame):
    remaining = frame - game.frame_count
    if remaining < 0:
        raise ValueError(f"Frame {frame} already passed")
    if remaining:
        game.tick(remaining, True, False)


def replay(name, rom, battery, schedule):
    verify(battery, schedule["source_sha256"], f"{name} input journal")
    taps = [(frame, 1, button) for frame, button in schedule["pad"]]
    lcd = [(frame, 0, (label, digest)) for label, frame, digest in schedule["lcd"]]
    game = PyBoy(BytesIO(rom), window="null", sound_emulated=False,
                 ram_file=BytesIO(battery))
    game.set_emulation_speed(0)
    try:
        for frame, is_tap, item in sorted(taps + lcd):
            advance(game, frame)
            if is_tap:
                if item not in BUTTONS or frame >= schedule["frames"]:
                    raise ValueError(f"{name} has invalid input {item} at frame {frame}")
                game.button(item, delay=schedule["hold_frames"])
            else:
                label, digest = item
                screen = game.screen.image
                if screen.size != (160, 144):
                    raise ValueError(f"{name} {label} has unexpected LCD dimensions")
                verify(screen.convert("RGB").tobytes(), digest, f"{name} {label} LCD")
        advance(game, schedule["frames"])
    except BaseException:
        game.stop(save=False)
        raise
    signed = BytesIO()
    game.stop(save=True, ram_file=signed)
    result = signed.getvalue()
    if len(result) != 8192:
        raise ValueError(f"{name} returned {len(result)} bytes of battery RAM")
    verify(result, schedule["journal_sha256"], f"{name} output journal")
    print(f"PASS {name} · {len(taps)} pad presses · {len(lcd)} native LCDs · verified journal")
    return result


def main():
    plan = json.loads((HERE / "controller.json").read_text(encoding="utf-8"))
    routes = plan["routes"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=DEFAULT_ROM)
    parser.add_argument("--checkpoints", type=Path, default=DEFAULT_CHECKPOINTS)
    parser.add_argument("--route", choices=routes, help="Run one route. Defaults to all routes.")
    args = parser.parse_args()
    if version("pyboy") != plan["pyboy"]:
        parser.error(f'Install PyBoy {plan["pyboy"]} for these traces')
    try:
        rom = verify(args.rom.read_bytes(), plan["rom_sha256"], args.rom)
        symbols = args.rom.with_suffix(".noi")
        if symbols.exists():
            verify(symbols.read_bytes(), plan["symbols_sha256"], symbols)
        for path, hashes in plan["included_lcds"].items():
            verify((HERE / path).read_bytes(), hashes["file_sha256"], path)
        for name in [args.route] if args.route else routes:
            route = routes[name]
            source = (args.checkpoints / route["starter"]).read_bytes()
            saved = replay(name, rom, source, route["play"])
            replay(f"{name} cold resume", rom, saved, route["cold_resume"])
    except (OSError, ValueError) as exc:
        parser.exit(1, f"FAIL {exc}\n")


if __name__ == "__main__":
    main()
