"""Reproduce the fresh-controller route and save reload in headless PyBoy."""
import argparse
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

from pyboy import PyBoy


# Bare numbers wait in frames. Buttons are pressed for 2 frames, or for the
# given duration, and then released for 12. + joins simultaneous presses.
# @name captures the 160×144 LCD.
INTRO_PROBE = """
a 90 a 120 b 65 @probe-inez-b
select 65 @probe-inez-select b 65 a 120 @probe-town-before-chord
a+b 65 @probe-town-after-chord
select 65 down down a 75 @probe-city-before-repair
"""
ROUTE = """
@01-boot
a 90 @02-deed
a 120 @03-inez
start 75 @05-journal-before-repair
a 65 @06-menu-controls
b 55 right 55 @07-journal-options
b 65 down @08-inez-other-choice up a 120 @09-saint-orra
up @10-street-up right @11-street-right b 65 @12-street-b
up right a 80 @13-cinder-club
b 60 select 65 @14-core-before-repair
up a 60 @16-house-ledger
b 65 @17-house-b
select 65 down down down down down a 65 @18-street-directory
right b 60 @20-directory-b b b up a 90
b 55 left a 85 @23-bank-before-post
b 60 b a 80 @24-station
down a 300 @25-post
a 65 @26-map-lender up a 65 @27-loan-purpose
a 70 @28-loan-terms
b 65 @29-loan-b a 65
a 70 @31-loan-signed
a 150 @32-mine-before-repair
a 65 @33-lift-menu
a 65 @34-repair-review b 65 @35-repair-canceled
a 65 a 100 @36-repair-complete
start 85 @37-journal-after-repair
a 150 @39-save-confirmation
a 65 @40-close-the-journal
down:20 b 65 @42-mine-after-journal
down:20 @43-cursor-in-shaft
down:20 left:20 a 65 @46-rail-depth-8
down 65 @47-fast-cart-prerequisite a 65
b 65 b 65 @51-underground-b
a 85 @52-mine-works
b 65 b 65 select 75 @55-core-after-repair
right right 65 @56-core-work
right 65 @58-core-trade
left left left down a 75 @59-holdings
a 75 @60-nine-bells-statement
b 65 b 65 b 65
select 65 up a 75 @65-house-after-repair
b 65 b 65 b 65 down down a 90 @66-take-command
select 65 down down a 75 @probe-city-after-repair
a+b 75 @probe-city-after-repair-chord
"""
RELOAD = """
@67-reboot
a 90 @68-resume-menu
a 150 @69-resumed
down down a 90 a 65 @70-resumed-lift
"""


def run(rom, output, actions, preserve_cartridge):
    game = PyBoy(str(rom), window="null", sound_emulated=False)
    game.set_emulation_speed(0)
    game.tick(150)
    try:
        for action in actions.split():
            if action.startswith("@"):
                game.screen.image.save(output / f"{action[1:]}.png")
            elif action.isdecimal():
                game.tick(int(action))
            else:
                chord, _, hold = action.partition(":")
                for button in chord.split("+"):
                    game.button_press(button)
                game.tick(int(hold) if hold else 2)
                for button in chord.split("+"):
                    game.button_release(button)
                game.tick(12)
    finally:
        game.stop(save=preserve_cartridge)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("output", type=Path, help="Destination for LCD captures")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)

    with TemporaryDirectory(prefix="undertaking-fresh-") as temp:
        rom = Path(temp) / "undertaking.gbc"
        shutil.copyfile(args.rom, rom)
        run(rom, args.output, INTRO_PROBE, preserve_cartridge=False)
        run(rom, args.output, ROUTE, preserve_cartridge=True)
        run(rom, args.output, RELOAD, preserve_cartridge=False)


if __name__ == "__main__":
    main()
