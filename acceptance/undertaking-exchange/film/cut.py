#!/usr/bin/env python3
"""Render the Exchange cut of The Salt Line and check it against the cartridge."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from colour_check import main as measure

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "undertaking-reach/campaign"))
import film


def align_walk(tape):
    """Locate the walk from Physic Row to Engine Hall even if the menus change."""
    election = next(b for b in tape["boots"] if b["name"] == "election")
    keys = {frame:key for frame,key,*_ in election["pad"]}
    turns = sorted(keys)
    stop = turns.index(election["captures"]["borough"]["frame"])
    path = ["right"]*7 + ["up"]*6 + ["a"]
    walk = [keys[n] for n in turns[:stop]]
    start = max(i for i in range(stop) if walk[i:i+len(path)] == path)
    for _, shots in film.REEL:
        for i, shot in enumerate(shots):
            if shot[0] == "borough" and shot[3][0] < 0:
                shots[i] = shot[:3] + ((start-stop, start-stop+len(path)-1),)
                return
    raise ValueError("Missing Engine Hall shot")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=film.BUILD/"undertaking.gbc")
    parser.add_argument("--proof", type=Path, default=film.BUILD/"playtest/capital")
    parser.add_argument("--fonts", type=Path, default=film.FONTS)
    parser.add_argument("--out", type=Path, required=True, help="Destination for the MP4 and film/ reports")
    args = parser.parse_args()
    args.tape = args.proof / "capital.json"
    align_walk(json.loads(args.tape.read_bytes()))
    args.movie = args.out / "the-salt-line.mp4"
    args.out = args.out / "film"
    args.manifest = args.out / "the-salt-line.json"
    film.main(args)
    (args.out / args.movie.name).replace(args.movie)
    measure(args)
