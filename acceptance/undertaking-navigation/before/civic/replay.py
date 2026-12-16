#!/usr/bin/env python3
"""Replay literal Game Boy pad input and retain native LCD frames."""
from io import BytesIO
from pathlib import Path
import argparse
import hashlib
import json
from pyboy import PyBoy

OUT = Path(__file__).resolve().parent
ROM = Path("acceptance/undertaking-shift-clock/release/undertaking.gbc")
SAVES = Path("acceptance/undertaking-first-shift/lessons/checkpoints")
BUTTONS = {letter: button for letter, button in zip("abudlrtq", (
    "a", "b", "up", "down", "left", "right", "start", "select"
))}


def run(save, groups, prefix, expected=None):
    rom_bytes = ROM.read_bytes()
    save_bytes = (SAVES / f"{save}.sav").read_bytes()
    rom_sha256 = hashlib.sha256(rom_bytes).hexdigest()
    save_sha256 = hashlib.sha256(save_bytes).hexdigest()
    if expected and (rom_sha256, save_sha256) != (
        expected["rom_sha256"], expected["save_sha256"]
    ):
        raise SystemExit("ROM or checkpoint differs from the trace")
    emulator = PyBoy(BytesIO(rom_bytes), ram_file=BytesIO(save_bytes),
                     window="null", sound_emulated=False)
    emulator.set_emulation_speed(0)
    emulator.tick(200, True, False)
    log = []
    frame = 200

    for label, pad in groups:
        for key in pad:
            if key == '.':
                emulator.tick(120, True, False)
                frame += 120
                continue
            buttons = ("a", "b") if key == "p" else (BUTTONS[key],)
            for button in buttons:
                emulator.button(button, delay=4)
            log.append({"frame": frame, "buttons": buttons})
            emulator.tick(30, True, False)
            frame += 30
        filename = f"{prefix}-{label}.png"
        emulator.screen.image.save(OUT / filename)
        log.append({"frame": frame, "lcd": filename})

    emulator.stop(save=False)
    trace = {"save": save, "rom_sha256": rom_sha256,
             "save_sha256": save_sha256,
             "groups": groups, "events": log}
    (OUT / f"{prefix}-trace.json").write_text(json.dumps(trace, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--trace", type=Path, help="replay an existing trace JSON")
    parser.add_argument("save", nargs="?", choices=["one-more-vote", "the-widows-claim"])
    parser.add_argument("prefix", nargs="?")
    parser.add_argument("steps", nargs="*", help="label:pad, use abudlrtq, p for A+B, . for a pause")
    args = parser.parse_args()
    if args.trace:
        if args.save or args.prefix or args.steps:
            parser.error("--trace takes no pad arguments")
        original = json.loads(args.trace.read_text())
        prefix = args.trace.stem.removesuffix("-trace")
        run(original["save"], original["groups"], prefix, expected=original)
    elif args.save and args.prefix and args.steps:
        run(args.save, [item.split(":", 1) for item in args.steps], args.prefix)
    else:
        parser.error("provide --trace or a checkpoint, output prefix, and pad steps")
