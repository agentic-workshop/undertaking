"""Replay controller input from the original battery save in an isolated ROM copy."""

import argparse
import re
import shutil
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from pyboy import PyBoy


BUTTONS = set("a b start select left right up down".split())


def play(pyboy, steps, shots, record=None):
    pyboy.tick(120, sound=False)
    for line in steps:
        command = line.partition("#")[0].strip()
        if not command:
            continue
        inputs, _, label = command.partition("|")
        for token in inputs.lower().split():
            button, _, duration = token.partition(":")
            frames = int(duration or 1)
            if button == "wait":
                pyboy.tick(frames, sound=False)
            else:
                chord = button.split("+")
                if any(key not in BUTTONS for key in chord):
                    raise ValueError(f"Unknown controller input {token!r}")
                for key in chord:
                    pyboy.button(key, frames)
                pyboy.tick(frames + 12, sound=False)
        if label:
            label = label.strip()
            if not re.fullmatch(r"[a-z0-9-]+", label):
                raise ValueError(f"Invalid frame label {label!r}")
            path = shots / f"{label}.png"
            pyboy.screen.image.save(path)
            print(path, flush=True)
        if record:
            record.write(command + "\n")
            record.flush()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("save", type=Path)
    parser.add_argument("shots", type=Path)
    parser.add_argument("--transcript", type=Path, default=Path(__file__).with_name("pad.txt"))
    parser.add_argument("--record", type=Path, help="Read live input from stdin and record it")
    args = parser.parse_args()
    args.shots.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="undertaking-city-") as temp:
        rom = Path(temp) / "undertaking.gbc"
        shutil.copyfile(args.rom, rom)
        shutil.copyfile(args.save, rom.with_suffix(".gbc.ram"))
        pyboy = PyBoy(str(rom), window="null", log_level="CRITICAL")
        pyboy.set_emulation_speed(0)
        try:
            if args.record:
                with args.record.open("x") as record:
                    play(pyboy, sys.stdin, args.shots, record)
            else:
                with args.transcript.open() as transcript:
                    play(pyboy, transcript, args.shots)
        finally:
            pyboy.stop(save=False)


if __name__ == "__main__":
    main()
