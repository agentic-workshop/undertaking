"""Replay the opening-shift baseline in PyBoy 2.9.0 using joypad input only."""

import argparse
from hashlib import sha256
from pathlib import Path

from PIL import Image
from pyboy import PyBoy


BASELINE_SHA256 = "6e8035b7847d1474acf489efd667ae7ebaa4ac840e2c9641a0a58f0804c0e1f6"

COLD = """
    wait:240 @title a/30 select/30 @new-deed a/90 down/30 @stay a/90
"""
REPAIR = """
    wait:1500 @02-drum-burst a/60 @pit-station up/30 @bank-location
    a/60 @loan-purpose a/60 @loan-review a/60 @drum-owned
    a/60 @returned-to-lift a/30 @fitting-selected a/30 @03-fitting-review
"""
FIXED = COLD + REPAIR + "a/30 @repaired-reticle"
CORE = " select @04-core "
CORE_MINE = " down/20 down/20 down/20 down/20 down/20 a @nine-bells down/20 down/20 "
CORE_WORK = " right/20 right/20 "
DRILL = """
    left/10 left/10 left/10 down/10 down/10 down/10 down/30 @drill-reticle
    a/30 @drill-menu
"""

ROUTES = {
    "tutorial": """
        wait:240 a/30 select/30 b/30 a/90 @quill-new-deed b/30
        down/30 a/90 @quill-find-your-drill down/30 @quill-next-link
        b/60 @tutorial-reticle
    """,
    "repair": FIXED,
    "repair-cancel": COLD + REPAIR + "b/30 @fitting-cancelled",
    "inspect": COLD
    + """
        wait:1500 down/30 a/60 @broken-reticle a/30 @repair-blocked
        a/30 @repair-blocked-retry down/20 down/20 down/30 a/30 @broken-info
        b/30 b/30 b/30 @credit-ledger
    """,
    "reticle": COLD
    + """
        @01-first-reticle select/30 @before-repair-command b/30
        a/30 down/10 down/30 a/30 @lift-info b/30 @lift-info-back b/30
    """,
    "rail": COLD + DRILL + "down/30 a/30 @09-rail-review b/30 @rail-cancelled",
    "journal": FIXED
    + CORE
    + """
        start @05-journal down/20 down/20 a @menu-controls
        down/20 down/20 @menu-controls-page-two b @back-to-journal b @back-to-core
    """,
    "tile": FIXED
    + """
        a @lift-tile select @core-from-tile b @back-to-lift-tile
        start @06-tile-pause down/20 a @pause-journal
        b @back-to-pause b @back-to-tile b @back-to-reticle
        a+b/30 @zoomed a+b/30 @zoom-restored
    """,
    "mine": FIXED
    + CORE
    + CORE_MINE
    + " @07-take-command a @entered-reticle b @08-return-to-house select @core-again",
    "mine-from-house": FIXED
    + " b @portrait-house"
    + CORE
    + CORE_MINE
    + " a @mine-from-house b @returned-to-nine-bells",
    "commands": FIXED
    + CORE
    + " down/20 down/20 down/20 down/20 a @core-mine-command b @core-command-back",
    "holding": FIXED
    + CORE
    + """
        down/20 a @holdings a @holding-statement right/20 down/20 down/20
        down/20 @visit-in-person a @visit-destination b @visit-return
    """,
    "coal": FIXED
    + CORE
    + CORE_WORK
    + """
        down/20 down/20 down/20 down/20 a @bunker
        a @fuel-details b @closed-fuel-details
        down/20 a @10-coal-review right/30 @coal-terms b @coal-cancelled
    """,
    "transfer": FIXED
    + CORE
    + CORE_WORK
    + " down/20 down/20 a @mine-works down/20 a @transfer-review b @transfer-cancelled",
}


def play(rom_path, output, route, capture_all):
    with rom_path.open("rb") as rom:
        boy = PyBoy(rom, window="null", no_input=True, sound_emulated=False)
        boy.set_emulation_speed(0)
        try:
            for step in ROUTES[route].split():
                if step.startswith("@"):
                    name = step[1:]
                    if capture_all or name[:2].isdigit():
                        frame = boy.screen.image.resize((480, 432), Image.Resampling.NEAREST)
                        frame.save(output / f"{name}.png")
                    print(f"{route:16} {boy.frame_count:4} {name}")
                    continue
                if step.startswith("wait:"):
                    boy.tick(int(step.removeprefix("wait:")), True)
                    continue
                buttons, _, delay = step.partition("/")
                keys = buttons.split("+")
                for key in keys:
                    boy.button_press(key)
                boy.tick(4, True)
                for key in keys:
                    boy.button_release(key)
                boy.tick(5 + int(delay or 40), True)
        finally:
            boy.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--route", choices=ROUTES, action="append")
    parser.add_argument("--all-frames", action="store_true")
    args = parser.parse_args()
    checksum = sha256(args.rom.read_bytes()).hexdigest()
    print(f"ROM SHA-256 {checksum}")
    if checksum != BASELINE_SHA256:
        print("This ROM differs from the baseline. Check each replay against its LCD.")
    args.out.mkdir(parents=True, exist_ok=True)
    for route in args.route or ROUTES:
        play(args.rom, args.out, route, args.all_frames)


if __name__ == "__main__":
    main()
