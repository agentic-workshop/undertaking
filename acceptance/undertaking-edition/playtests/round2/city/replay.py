#!/usr/bin/env python3
"""Replay the blind Undertaking city route using PyBoy and native LCD images."""
import argparse
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops
from pyboy import PyBoy

BUTTONS = {
    "a": "a",
    "b": "b",
    "d": "down",
    "e": "select",
    "l": "left",
    "r": "right",
    "s": "start",
    "u": "up",
}

# A number waits for that many frames. A * suffix repeats a button tap.
# Adjacent letters press a chord. An ! token captures the native LCD.
OPENING_TO_BANK = """
150
a
120
b !01-tutorial-on
e a 120
b
90
a 90
d
70
b 90 !02-opening-map
500
950 !03-inez-report
a 90
b 90 r !04-opening-bank-marker
"""

BANK_TO_FULL_CITY = """
a 90
a 90
d 90
b 90 !05-bank-terms
d a 90
b 90 u !06-opening-well-marker a 90
a 90
d 90 b 90
b 90 b 90 l !07-opening-club-marker a 90
a 90
b 90 b 90 d r
a 90 a 90 a 90
a 120 !08-fit-the-drum
d 90
d 90 d 90
b 90
a 90
a 90 !09-review-repair
a 90
d 60 d 60 d 60 d 60
d 60
b 90 a 90 !10-repaired-lift-menu
d*4
a 90
d*3 90
b 90
d*3 a 90
d*4 90
b 90
a 90
d 90 !11-city-tutorial b 90 !12-full-city-arrival
"""

STATION_ROUTE = """
r a 90
b 90 l d !13-central-station a 90
r
a 90 !14-logistics
b 90 l d a 90
d 90 b 90 !18-rail-plot
d
l a 90
d*3 90 b 90 !15-rail-estimate
r r
r 90
b 90
b 90
b 90
b 90 u u
a 90
b 90 d a 90
d*4 a 90
d*6
d*5 !16-street-directory
u*3 a 90
"""

OPENING_STATION_CHECK = """
b 90 !probe-opening-B-selects-station
a 90 !probe-opening-A-enters-station
"""

CITY_CONTROL_CHECK = """
ab 90 !17-full-city-overview
ab 90 !probe-city-lens-back
b 90 d 90 b 90 !probe-city-B-opens-region
"""


def replay(rom_path, directory, sequence):
    copy = directory / "undertaking.gbc"
    copyfile(rom_path, copy)
    pyboy = PyBoy(str(copy), window="null", sound_emulated=False)
    pyboy.set_emulation_speed(0)
    screens = {}
    try:
        for step in sequence.split():
            if step.startswith("!"):
                screens[step[1:]] = pyboy.screen.image.copy().convert("RGB")
                continue
            if step.isdecimal():
                pyboy.tick(int(step), True)
                continue

            chord, _, times = step.partition("*")
            for _ in range(int(times or 1)):
                for button in chord:
                    pyboy.button_press(BUTTONS[button])
                pyboy.tick(2, True)
                for button in chord:
                    pyboy.button_release(BUTTONS[button])
                pyboy.tick(10, True)
    finally:
        pyboy.stop(save=False)
    return screens


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path, help="Path to the Undertaking ROM")
    parser.add_argument("--output", type=Path, required=True,
                        help="Directory for replay captures")
    parser.add_argument("--verify", action="store_true",
                        help="Compare the 18 evidence captures with bundled PNGs")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    evidence = Path(__file__).resolve().parent
    if args.output.resolve() == evidence:
        parser.error("Use a separate output directory to preserve the evidence PNGs.")

    screenshots = {}
    routes = (
        OPENING_TO_BANK + BANK_TO_FULL_CITY + STATION_ROUTE,
        OPENING_TO_BANK + OPENING_STATION_CHECK,
        OPENING_TO_BANK + BANK_TO_FULL_CITY + CITY_CONTROL_CHECK,
    )
    for sequence in routes:
        with TemporaryDirectory(prefix="fresh-rom-", dir=args.output) as directory:
            for name, screen in replay(args.rom, Path(directory), sequence).items():
                screenshots.setdefault(name, screen)

    verified = 0
    for name, screen in screenshots.items():
        filename = f"{name}.png"
        screen.save(args.output / filename)
        if args.verify and not name.startswith("probe-"):
            with Image.open(evidence / filename) as expected:
                if (screen.size != expected.size
                        or ImageChops.difference(screen, expected.convert("RGB")).getbbox()):
                    raise SystemExit(f"LCD mismatch in {filename}")
            verified += 1
    if args.verify and verified != 18:
        raise SystemExit(f"Expected 18 evidence captures, verified {verified}")
    print(f"Captured {len(screenshots)} LCDs. Verified {verified} evidence captures.")


if __name__ == "__main__":
    main()
