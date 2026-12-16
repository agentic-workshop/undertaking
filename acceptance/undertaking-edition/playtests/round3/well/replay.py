#!/usr/bin/env python3
"""Play the Well opening and first Stag testimony from a clean ROM boot."""

import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from pyboy import PyBoy

# Each step presses the listed buttons for the specified number of frames,
# then releases them for one frame. A dot waits, and a bare key holds 3 frames.
BUTTONS = dict(A="a", B="b", D="down", U="up", L="left", R="right", S="start", E="select")
MILESTONES = [
    ('.150 A1 .30 B1 .5 A1 .40 B1 .5 .35 D1 A1 .35 A .35 D .10 D .3 D .3 D .3 D .5 .40 B .35 D .3 D .3 D .3 D .3 L .3 L .3 L .4 A .20 B .3 R .3 R .3 R .3 U .3 U .3 U .3 U .6 A .12', '01-lift-context'),
    ('A .24 A .45 B .42 .600 .1800', '02-post'),
    ('A .45 B .40 U .8 L .8 A .45 A .30', '03-well-terms'),
    ('D .30 B .30 A .40', '04-well-signed'),
    ('A .45 B .40 A .15', '05-repair-lift'),
    ('A .12 A .55 D .4 D .4 D .4 D .4 D .24', '06-city-guidance'),
    ('B .40 A .15 D .4 D .4 A .50 D .3 D .10 .25', '07-street-directions'),
    ('B .55 U .12 A .24', '08-away-at-well'),
    ('A .28 B .45 A .55 A .24', '09-investigation-picker'),
    ('D .4 A .30 A .36', '10-first-stag-case'),
    ('A .40 D .5 D .5 A .30 D .30 B .20 B .20 D .8 A .25 A .55 D .8 A .35 A .55', '11-stag-first-testimony'),
    ('A .30 S .30 D .5 A .30 B .35 B .25 D .5 A .35', '12-journal-controls'),
    ('D .4 D .28 D .4 D .28 D .5 D .28 D .5 D .28 B .20 B .20 E .25 D .5 D .5 A .30 AB .22 .25', '13-city-overview'),
    ('S .30', None),
]
CONTROL_PROBE = [
    ('.150 A1 .30 B1 .5 A1 .40 B1 .5 .35 D1 A1 .35 A .35 D .10 D .3 D .3 D .3 D .5 .40 B .35 S .30 A .35 B .20 B .20 B .25 B .30 A .45 B .45 S .35', '14-journal-after-first-ride'),
    ('B .2400 .10 A .45 B .40 U .8 L .8 A .45 A .30 D .30 B .30 A .40 A .45 B .40 A .15 A .12 A .55 B .35 S .35 .5', '15-journal-after-drum'),
    ('B .20 B .30 B .35 B .35', '16-live-mine-b-opens-house'),
]


def play(rom, output, milestones):
    # Copy only the ROM so PyBoy starts with a blank cartridge save.
    with TemporaryDirectory(prefix="well-replay-") as directory:
        cart = Path(directory) / "undertaking.gbc"
        shutil.copyfile(rom, cart)
        game = PyBoy(str(cart), window="null", sound_emulated=False)
        game.set_emulation_speed(0)
        try:
            for sequence, capture in milestones:
                for step in sequence.split():
                    keys = step.rstrip("0123456789")
                    frames = int(step[len(keys):] or 3)
                    pressed = [BUTTONS[key] for key in keys if key != "."]
                    for button in pressed:
                        game.button_press(button)
                    game.tick(frames)
                    for button in pressed:
                        game.button_release(button)
                    game.tick(1)
                if capture:
                    game.screen.image.convert("RGB").save(output / f"{capture}.png")
        finally:
            game.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", type=Path, default=Path("well-replay-lcd"))
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    play(args.rom, args.out, MILESTONES)
    play(args.rom, args.out, CONTROL_PROBE)


if __name__ == "__main__":
    main()
