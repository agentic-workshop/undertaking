#!/usr/bin/env python3
"""Verify a new Undertaking campaign through the Warden using controller input."""

import argparse
from collections import defaultdict
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path

from pyboy import PyBoy


HERE = Path(__file__).resolve().parent
ROM_DEFAULT = HERE.parents[1] / "release" / "undertaking.gbc"
BUTTONS = {"a", "b", "up", "down", "left", "right", "start", "select"}


def verify(data, expected, name):
    actual = sha256(data).hexdigest()
    if expected != actual:
        raise ValueError(f"{name} SHA-256 {actual}, expected {expected}")


def journal_turns(battery):
    if len(battery) != 8192:
        raise ValueError(f"Expected 8192 bytes of battery RAM, received {len(battery)}")
    turns = []
    for start in (0, 4096):
        header = battery[start + 4080:start + 4093]
        if header[:3] == b"UT\x07":
            turns.append(int.from_bytes(header[7:9], "little"))
    return turns


def check_state(game, fields, state, label):
    for name, expected in state.items():
        bank, address, width = fields[name]
        address = int(address, 16)
        value = bytes(
            game.memory[bank, byte] if bank is not None else game.memory[byte]
            for byte in range(address, address + width)
        )
        actual = int.from_bytes(value, "little")
        if actual != expected:
            raise ValueError(f"{label} {name} is {actual}, expected {expected}")


def replay(rom, source, stage, hold_frames, fields, output):
    if source is not None:
        verify(source, stage["source"], f'{stage["name"]} input journal')
    elif stage["source"] is not None:
        raise ValueError(f'{stage["name"]} requires the prior stage journal')

    timeline = defaultdict(lambda: {"pad": [], "lcd": []})
    timeline[stage["frames"]]
    for frame, button in stage["pad"]:
        if not 0 <= frame < stage["frames"] or button not in BUTTONS:
            raise ValueError(f"{stage['name']} invalid pad input {(frame, button)}")
        timeline[frame]["pad"].append(button)
    for name, (frame, checksum) in stage["lcd"].items():
        if not 0 <= frame <= stage["frames"]:
            raise ValueError(f"{stage['name']} invalid LCD frame {frame}")
        timeline[frame]["lcd"].append((name, checksum))

    if output is not None:
        output.mkdir()
    initial = BytesIO(source) if source is not None else None
    game = PyBoy(BytesIO(rom), window="null", sound_emulated=False, ram_file=initial)
    game.set_emulation_speed(0)
    try:
        for frame, events in sorted(timeline.items()):
            if frame > game.frame_count:
                game.tick(frame - game.frame_count, True, False)
            for name, checksum in events["lcd"]:
                label = f"{stage['name']} frame {frame} ({name})"
                screen = game.screen.image
                if screen.size != (160, 144):
                    raise ValueError(f"{label} expected a 160×144 LCD")
                verify(screen.convert("RGBA").tobytes(), checksum, f"{label} LCD")
                check_state(game, fields, stage["state"].get(name, {}), label)
                if output is not None:
                    screen.save(output / f"{name}.png")
            for button in events["pad"]:
                game.button(button, delay=hold_frames)
    except BaseException:
        game.stop(save=False)
        raise

    saved = BytesIO()
    game.stop(save=True, ram_file=saved)
    result = saved.getvalue()
    verify(result, stage["result"], f"{stage['name']} output journal")
    turns = journal_turns(result)
    if turns != stage["journal_turns"]:
        raise ValueError(f"{stage['name']} journal slots hold shifts {turns}")
    if output is not None:
        (output / "book.sav").write_bytes(result)
    print(
        f"PASS {stage['name']} · {len(stage['pad'])} presses · {len(stage['lcd'])} LCDs"
        f" · journal shifts {turns}", flush=True
    )
    return result


def main():
    manifest = json.loads((HERE / "controller.json").read_text(encoding="utf-8"))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM_DEFAULT, help="Pinned ROM with matching .noi beside it")
    parser.add_argument("--out", type=Path, help="New directory for verified LCDs and disposable journals")
    args = parser.parse_args()
    if version("pyboy") != manifest["pyboy"]:
        parser.error(f"Install PyBoy {manifest['pyboy']} for this fixture")
    try:
        rom = args.rom.read_bytes()
        verify(rom, manifest["rom"], "Cartridge")
        verify(args.rom.with_suffix(".noi").read_bytes(), manifest["symbols"], "Linked symbols")
        if args.out is not None:
            args.out.mkdir(parents=True, exist_ok=False)
        source = None
        for stage in manifest["stages"]:
            output = args.out / stage["name"] if args.out is not None else None
            source = replay(rom, source, stage, manifest["hold_frames"], manifest["fields"], output)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"FAIL {exc}\n")


if __name__ == "__main__":
    main()
