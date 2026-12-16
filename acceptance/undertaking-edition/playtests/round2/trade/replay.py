#!/usr/bin/env python3
"""Replay the recorded Undertaking controller inputs and verify the raw LCDs."""

import argparse
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from PIL import Image
from pyboy import PyBoy

HERE = Path(__file__).resolve().parent
CHECKPOINT = (
    HERE / "../../../../undertaking-first-shift/lessons/checkpoints"
    / "glass-for-white-stair.sav"
).resolve()
BUTTONS = {
    "a": "a",
    "b": "b",
    "u": "up",
    "d": "down",
    "l": "left",
    "r": "right",
    "st": "start",
    "se": "select",
}
ROM_SHA256 = "66b4ab17b3b59e895bcdde469bdac2b87155c976141fefcb04e8e1a8f7521a86"
ACTIONS = """
100 a st 60 a 120 a 45 @01-exchange-actions d d d a 45 b 45 a 45 d d d a 45 a 45 b 45 d
a 45 a 45 b 45 b 45 b 45 b 45 u u u a 45 d d d a 45 a 45 @02-cancelable-buy b 45 d a 45
a 45 @03-sold-one b 45 d d d a 45 d a 45 r 45 @04-express-terms a 45 d d d d d b 45 d d
d d d b 45 d d d d a 50 a 50 r 45 l 45 a 75 @05-outbound-journey a 80 d d d d a 50 u u u
u l l l l l a 50 @06-city-actions a 50 @07-return-journey r 45 a 45 @08-routes-entry d d
d d d b 45 l 45 a 90 @09-returned-to-city se 50 r r r @10-core-trade a 50 d d d a 45 a
45 r l a 50 @11-bought-one b 45 b 45 b 45 d d d d d a 45 r 45 d d d d a 45
@12-tender-dates d a 45 d d d d d d d
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="Path to the exact ROM used in the playtest")
    parser.add_argument("--scratch", type=Path, help="Directory for the disposable ROM and journal")
    args = parser.parse_args()
    if sha256(args.rom.read_bytes()).hexdigest() != ROM_SHA256:
        parser.error("ROM hash differs from the playtest build")

    verified = 0
    with TemporaryDirectory(dir=args.scratch) as directory:
        trial_rom = Path(directory) / "undertaking.gbc"
        copyfile(args.rom, trial_rom)
        copyfile(CHECKPOINT, trial_rom.with_suffix(".gbc.ram"))
        game = PyBoy(str(trial_rom), window="null", sound_emulated=False)
        game.set_emulation_speed(0)
        try:
            for action in ACTIONS.split():
                if action.startswith("@"):
                    target = HERE / f"{action[1:]}.png"
                    with Image.open(target) as expected:
                        frame = game.screen.image.convert("RGB")
                        if frame.size != (160, 144) or frame.tobytes() != expected.convert("RGB").tobytes():
                            raise AssertionError(f"LCD differs at {target.name}")
                    verified += 1
                elif action.isdecimal():
                    game.tick(int(action), render=True)
                else:
                    game.button(BUTTONS[action])
                    game.tick(18, render=True)
        finally:
            game.stop(save=False)
    print(f"Verified {verified} raw 160×144 LCDs.")


if __name__ == "__main__":
    main()
