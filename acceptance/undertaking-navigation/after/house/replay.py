#!/usr/bin/env python3
"""Replay the House, staff and protection playtest through the Game Boy pad."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path

from pyboy import PyBoy


CHECKPOINTS = (
    Path(__file__).resolve().parents[3] / "undertaking-first-shift/lessons/checkpoints"
)
HOUSE = (
    ("a 100 a 240", "city"),
    ("start", "journal"),
    ("down down a", "menu controls"),
    ("b b select", "core go"),
    ("right", "core staff"),
    ("a", "roster"),
    ("a a", "inez skills"),
    ("down down down down down a", "practical term"),
    ("b", "return to practical"),
    ("b down a", "inez working posts"),
    ("down down a", "working posts reader"),
    ("b b b b down a", "hiring hall"),
    ("down a", "ansel candidate"),
    ("down a", "ansel quote"),
    ("b", "cancel retainer"),
    ("b b left a", "house"),
    ("down down down down", "house rules row"),
    ("a", "house rules"),
    ("b down down down a", "house to roster"),
    ("down down down a", "posts and status"),
    ("a", "working post term"),
    ("b b b down down down down down right right", "house politics"),
    ("b down a", "holdings"),
    ("a right", "steward tab"),
    ("down down a", "nine bells appointment"),
    ("down a", "open roster from appointment"),
    ("b down down a", "nine bells qualifications"),
    ("a", "steward term at nine bells"),
    ("down down down down a", "holdings term"),
    ("b b b b b down a right down down a", "red abbey vacant"),
    ("down a down a", "elsa candidate"),
    ("down a", "elsa quote"),
    ("a", "elsa hired"),
    ("a", "choose appointment direct"),
    ("down a", "red abbey forecast quote"),
    ("a", "red abbey signed"),
    ("a", "red abbey forecast front"),
    ("a", "red abbey risk"),
    ("b right a", "red abbey darkness defence"),
    ("b down a", "red abbey incumbent"),
    ("down down down a", "red abbey qualifications"),
    ("a", "steward term at red abbey"),
    ("b", "steward term return"),
    ("b up up a up up a", "elsa card"),
    ("a", "elsa skills"),
    ("down down a", "service level"),
    ("a", "xp definition"),
    ("down down down down down down a", "mentoring"),
    ("b", "return to mentoring term"),
    ("b b b down a", "elsa working posts"),
    ("down down a", "elsa post details"),
    ("b b down down down a", "personnel sheet"),
    ("a", "authority at post"),
    ("b right a", "authority by workplace"),
    ("b right a", "personnel risk"),
    ("b right", "personnel orders"),
    ("down down down a", "training and conduct"),
    ("a down down down a", "officer training"),
    ("b b", "return to training options"),
    ("down a", "crisis command quote"),
    ("b", "cancel training"),
    ("b b b b b b down down a", "find iron depot"),
    ("b b b", "return to city"),
)
PATROL = (
    ("100 a 240", "return ticket"),
    ("a 240", "nine bells"),
    ("down down down a", "keeping order tip"),
    ("b right", "protection tab"),
    ("down down down", "patrol row"),
    ("a", "patrol review"),
    ("b", "cancel patrol"),
    ("b", "return to nine bells"),
    ("a", "service reentry"),
    ("up up a", "forecast front"),
    ("a", "nine bells risk"),
    ("a", "shifts term"),
    ("b", "return to shifts"),
    ("b right a", "nine bells darkness defence"),
    ("b b b up a", "take command"),
    ("select", "core over live mine"),
    ("b", "return to live mine"),
)
AUTHORITY = (
    ("down down down down a", "authority definition"),
    ("a", "earned talent definition"),
    ("b", "return to specialty link"),
    ("b", "return to authority stats link"),
    ("b/40", "hold B exit transition"),
    ("left/0", "restored live city"),
)
AUTHORITY_PREFIX_END = next(
    index for index, (_, label) in enumerate(HOUSE, start=1) if label == "authority by workplace"
)


def capture(game, out, index, event, start, label=None):
    image = game.screen.image.convert("RGB")
    name = f"{index:03}.png"
    image.save(out / name)
    return {
        "lcd": name,
        "label": label,
        "event": event,
        "start_frame": start,
        "capture_frame": game.frame_count,
        "lcd_sha256": sha256(image.tobytes()).hexdigest(),
    }


def tick(game, frames):
    game.tick(frames, True, False)


def play(rom, checkpoint, route, out, first_index=0, capture_from=0):
    journal = (CHECKPOINTS / f"{checkpoint}.sav").read_bytes()
    game = PyBoy(BytesIO(rom), window="null", sound_emulated=False, ram_file=BytesIO(journal))
    game.set_emulation_speed(0)
    index = first_index
    events = []
    try:
        tick(game, 110)
        if index >= capture_from:
            events.append(capture(game, out, index, "boot 110", 0, "title"))
        for keys, label in route:
            actions = keys.split()
            for action_index, action in enumerate(actions, start=1):
                start = game.frame_count
                if action.isdecimal():
                    tick(game, int(action))
                else:
                    key, _, held = action.partition("/")
                    duration = int(held) if held else 5
                    game.button(key, delay=duration)
                    tick(game, max(44, duration + 5))
                index += 1
                if index >= capture_from:
                    events.append(capture(game, out, index, action, start,
                                          label if action_index == len(actions) else None))
    finally:
        game.stop(save=False)
    return {
        "checkpoint": checkpoint,
        "checkpoint_sha256": sha256(journal).hexdigest(),
        "events": events,
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.read_bytes()
    args.out.mkdir(parents=True, exist_ok=True)
    authority_out = args.out / "authority-exit"
    authority_out.mkdir(exist_ok=True)
    routes = {
        "house": play(rom, "a-house-patent", HOUSE, args.out),
        "patrol": play(rom, "a-spare-hand", PATROL, args.out, first_index=194),
        "authority-exit": play(rom, "a-house-patent",
                               HOUSE[:AUTHORITY_PREFIX_END] + AUTHORITY, authority_out,
                               capture_from=163),
    }
    log = {
        "rom": args.rom.name,
        "rom_sha256": sha256(rom).hexdigest(),
        "pyboy": version("pyboy"),
        "routes": routes,
    }
    (args.out / "controller.json").write_text(json.dumps(log, indent=2) + "\n")
    print(f"Captured House, patrol and authority routes in {args.out}")


if __name__ == "__main__":
    main()
