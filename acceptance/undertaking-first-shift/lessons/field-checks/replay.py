#!/usr/bin/env python3
"""Replay the field checks with the archived pad schedules and disposable SRAM."""

import argparse
from collections import defaultdict
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from pyboy import PyBoy


HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "controller.json").read_text(encoding="utf-8"))
ROM_PATH = HERE.parents[1] / "release" / "undertaking.gbc"


def verify(data, expected, label):
    actual = sha256(data).hexdigest()
    if actual != expected:
        raise ValueError(f"{label} SHA-256 {actual}, expected {expected}")


def replay(rom, initial, route):
    buttons = defaultdict(list)
    for frame, button in route["pad"]:
        buttons[frame].append(button)
    screens = defaultdict(list)
    for label, (frame, checksum) in route["lcd"].items():
        screens[frame].append((label, checksum))

    game = PyBoy(BytesIO(rom), window="null", sound_emulated=False, ram_file=BytesIO(initial))
    game.set_emulation_speed(0)
    battery = BytesIO()
    try:
        for frame in sorted(buttons.keys() | screens.keys()):
            while game.frame_count < frame:
                game.tick(1, True, False)
            if frame in screens:
                png = BytesIO()
                game.screen.image.save(png, format="PNG")
                for label, expected in screens[frame]:
                    verify(png.getvalue(), expected, f"{label} at frame {frame}")
            for button in buttons[frame]:
                game.button(button, delay=DATA["hold_frames"])
    finally:
        game.stop(save=True, ram_file=battery)
    return battery.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM_PATH, help="Path to the verified ROM with its linked .noi")
    parser.add_argument("routes", nargs="*", help="Names from controller.json. Omit to replay all routes.")
    args = parser.parse_args()
    unknown = set(args.routes).difference(DATA["routes"])
    if unknown:
        parser.error(f"Unknown routes {', '.join(sorted(unknown))}")

    rom = args.rom.read_bytes()
    verify(rom, DATA["rom_sha256"], "Cartridge")
    verify(args.rom.with_suffix(".noi").read_bytes(), DATA["symbols_sha256"], "Linked symbols")
    saved = {}
    for name, starter in DATA["starters"].items():
        initial = (HERE / starter["path"]).read_bytes()
        if len(initial) != 8192:
            raise ValueError(f"{name} must have 8 KiB of SRAM")
        verify(initial, starter["sha256"], name)
        saved[name] = initial

    def run(name):
        if name in saved:
            return saved[name]
        route = DATA["routes"][name]
        pad = json.dumps(route["pad"], separators=(",", ":")).encode("ascii")
        verify(pad, route["pad_sha256"], f"{name} pad")
        try:
            battery = replay(rom, run(route["start"]), route)
            verify(battery, route["sram_sha256"], f"{name} SRAM")
        except ValueError as exc:
            raise SystemExit(f"{name}: {exc}") from exc
        print(f"PASS {name} · {len(route['pad'])} inputs · {len(route['lcd'])} LCDs")
        saved[name] = battery
        return battery

    for name in args.routes or DATA["routes"]:
        run(name)


if __name__ == "__main__":
    main()
