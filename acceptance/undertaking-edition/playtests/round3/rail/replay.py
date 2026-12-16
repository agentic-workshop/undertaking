#!/usr/bin/env python3
"""Repeat the recorded button presses and capture the native LCDs."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from pyboy import PyBoy


# Integers wait for frames. "down:2" presses Down twice. "!" captures an LCD.
INPUTS = """
60 a start 60 a 60 180 b 120 start 120 b 60 select 120 down:2 a 120 a 60 down:4 a 60
down:7 down:7 !01-directory a 120 !02-central-on-map a 60 !03-original-fares right down:2
a 60 !04-research-effects b up:2 a 60 !05-logistics a 60 b b down a 60 !06-haulage b left
down a 60 right 90 a 60 down a 60 !07-petition right 60 down a 60 !08-route-details b
right a 60 b 30 120 left:2 down a 120 !09-unsigned a 90 a 120 b 120 !10-commissioned a 90
down:2 a 90 right 60 down:4 a 90 !11-iron-petition down:2 a 120 a 90 a 120 a 90 down:3 a
90 !12-fares-and-connections b up a 90 down a 90 !13-freight-actions down a 90
!14-express-quote b up a 90 !15-freight-terms b b b 90 up:2 a 90 right 60 down:3 a right
down a 90 b 120 left 60 !16-orra-petition
""".split()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    acceptance = Path(__file__).resolve().parents[4]
    checkpoint = (
        acceptance / "undertaking-first-shift" / "lessons" / "checkpoints"
        / "one-more-vote.sav"
    )
    args.output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=args.output) as temp:
        rom = Path(temp) / "undertaking.gbc"
        copyfile(args.rom, rom)
        copyfile(checkpoint, rom.with_suffix(".gbc.ram"))
        game = PyBoy(str(rom), window="null", sound_emulated=False)
        game.set_emulation_speed(0)
        try:
            game.tick(120)
            for token in INPUTS:
                if token.startswith("!"):
                    game.screen.image.save(args.output / f"{token[1:]}.png")
                elif token.isdecimal():
                    game.tick(int(token))
                else:
                    button, separator, count = token.partition(":")
                    for _ in range(int(count) if separator else 1):
                        game.button_press(button)
                        game.tick(5)
                        game.button_release(button)
                        game.tick(8)
        finally:
            game.stop(save=False)


if __name__ == "__main__":
    main()
