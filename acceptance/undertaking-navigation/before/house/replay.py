#!/usr/bin/env python3
"""Replay recorded controller presses and capture native LCD frames."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path

from pyboy import PyBoy

ROM = Path("acceptance/undertaking-shift-clock/release/undertaking.gbc")
SAVES = Path("acceptance/undertaking-first-shift/lessons/checkpoints")
BUTTONS = {
    "A": "a", "B": "b", "U": "up", "D": "down", "L": "left", "R": "right",
    "ST": "start", "SE": "select"
}


def play(save_name, steps, output):
    save = BytesIO((SAVES / f"{save_name}.sav").read_bytes())
    game = PyBoy(BytesIO(ROM.read_bytes()), ram_file=save, window="null", sound_emulated=False)
    game.set_emulation_speed(0)
    game.tick(320, True, False)
    output.mkdir(parents=True, exist_ok=True)
    for step in steps:
        if step.startswith("@"):
            game.screen.image.save(output / f"{step[1:]}.png")
        else:
            game.button(BUTTONS[step], delay=5)
            game.tick(105, True, False)
    game.stop(save=False)


def main():
    routes = json.loads(Path(__file__).with_name("routes.json").read_text())
    parser = ArgumentParser()
    parser.add_argument("route", nargs="?", choices=routes)
    parser.add_argument("--output", type=Path, default=Path(__file__).parent)
    args = parser.parse_args()
    for name in (args.route,) if args.route else routes:
        route = routes[name]
        play(route["save"], route["steps"].split(), args.output)


if __name__ == "__main__":
    main()
