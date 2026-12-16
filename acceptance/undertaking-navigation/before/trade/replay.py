#!/usr/bin/env python3
"""Replay visible controller input against the retail Clock Edition cartridge."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import sys
from pyboy import PyBoy

parser = ArgumentParser()
parser.add_argument("--root", type=Path, default=Path.cwd())
parser.add_argument("--checkpoint", default="glass-for-white-stair")
parser.add_argument("--trace", type=Path, help="Read frame counts, pad input and capture labels from a trace")
parser.add_argument("--record", type=Path, help="Save labeled frames here")
parser.add_argument("inputs", nargs="*")
args = parser.parse_args()
rom = (args.root / "acceptance/undertaking-shift-clock/release/undertaking.gbc").read_bytes()
save = (args.root / "acceptance/undertaking-first-shift/lessons/checkpoints" /
        (args.checkpoint + ".sav")).read_bytes()
assert sha256(rom).hexdigest().startswith("546c5bca")

def capture(label):
    if args.record is not None:
        args.record.mkdir(parents=True, exist_ok=True)
        game.screen.image.save(args.record / (label + ".png"))

def execute(command):
    if command.startswith("@"):
        return capture(command[1:])
    if command.isdecimal():
        game.tick(int(command), render=True, sound=False)
    else:
        buttons = dict(u=("up",), d=("down",), l=("left",), r=("right",),
                       a=("a",), b=("b",), s=("start",), e=("select",),
                       m=("a", "b"))[command]
        for button in buttons:
            game.button_press(button)
        game.tick(4, render=True, sound=False)
        for button in buttons:
            game.button_release(button)
        game.tick(8, render=True, sound=False)
    return None

game = PyBoy(BytesIO(rom), ram_file=BytesIO(save), window="null", sound_emulated=False)
game.set_emulation_speed(0)
game.tick(160, render=True, sound=False)
if args.trace is not None:
    for line in args.trace.read_text().splitlines():
        for command in line.partition("#")[0].split():
            execute(command)
elif args.inputs:
    for command in args.inputs:
        execute(command)
else:
    print("Ready. Input u d l r a b s e m, frame counts or @capture labels.", flush=True)
    for line in sys.stdin:
        try:
            for command in line.split():
                execute(command)
            print("Ready.", flush=True)
        except Exception as error:
            print(error, flush=True)
