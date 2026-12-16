#!/usr/bin/env python3
"""Reproduce the supplemental native LCDs for Undertaking: Your First Shift."""

import argparse
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path

from pyboy import PyBoy


HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
DEFAULT_ROM = HERE.parents[1] / "release" / "undertaking.gbc"
BUTTONS = {"a", "b", "up", "down", "left", "right", "start", "select"}


def digest(data):
    return sha256(data).hexdigest()


def replay(name, route, rom_path, output):
    starter = route["starter"]
    source = (HERE if starter.startswith("starters/") else REPO) / starter
    initial = source.read_bytes()
    if len(initial) != 8192 or digest(initial) != route["starter_sha256"]:
        raise ValueError(f"{name}: journal differs from the recorded starter")

    inputs = defaultdict(list)
    captures = defaultdict(list)
    for frame, button in route["pad"]:
        if frame < 200 or button not in BUTTONS:
            raise ValueError(f"{name}: invalid controller input at frame {frame}")
        inputs[frame].append(button)
    for label, frame in route["frames"].items():
        captures[frame].append(label)

    game = PyBoy(BytesIO(rom_path.read_bytes()), window="null", sound_emulated=False,
                 ram_file=BytesIO(initial))
    game.set_emulation_speed(0)
    pixels = {}
    try:
        for frame in sorted(inputs.keys() | captures.keys()):
            if frame > game.frame_count:
                game.tick(frame - game.frame_count, True, False)
            for label in captures[frame]:
                image = game.screen.image
                if image.size != (160, 144):
                    raise ValueError(f"{name} / {label}: expected a native 160 × 144 LCD")
                pixels[label] = digest(image.convert("RGB").tobytes())
                if output is not None:
                    target = output / "training" / f"{label}.png"
                    target.parent.mkdir(parents=True, exist_ok=True)
                    image.save(target)
            for button in inputs[frame]:
                game.button(button, delay=route["hold_frames"])
    finally:
        game.stop(save=False)
    return pixels


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=DEFAULT_ROM)
    parser.add_argument("--out", type=Path, help="Write the native images to this directory")
    parser.add_argument("--controller", type=Path, default=HERE / "controller.json",
                        help="Use a staged controller manifest")
    parser.add_argument("--record", action="store_true",
                        help="Capture a candidate ROM for review without comparing existing hashes")
    parser.add_argument("--jobs", type=int, default=1)
    parser.add_argument("routes", nargs="*")
    args = parser.parse_args()

    recording = json.loads(args.controller.read_text())
    routes = recording["routes"]
    names = args.routes or list(routes)
    if set(names).difference(routes):
        parser.error("Unknown route: " + ", ".join(sorted(set(names).difference(routes))))
    if args.record and args.out is None:
        parser.error("--record requires --out")
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    if version("pyboy") != recording["pyboy"]:
        parser.error(f'Use PyBoy {recording["pyboy"]} for this controller recording')

    rom_sha = digest(args.rom.read_bytes())
    symbols_sha = digest(args.rom.with_suffix(".noi").read_bytes())
    if not args.record and (rom_sha != recording["rom_sha256"]
                            or symbols_sha != recording["symbols_sha256"]):
        parser.error("ROM or linked symbols differ from the verified recording")

    outcome = {}
    tasks = [(name, routes[name], args.rom, args.out) for name in names]
    if args.jobs == 1:
        outcomes = (replay(*task) for task in tasks)
        for name, result in zip(names, outcomes, strict=True):
            outcome[name] = result
    else:
        with ProcessPoolExecutor(max_workers=args.jobs) as pool:
            futures = [pool.submit(replay, *task) for task in tasks]
            for name, future in zip(names, futures, strict=True):
                outcome[name] = future.result()

    for name, images in outcome.items():
        if not args.record and images != recording["rgb_sha256"][name]:
            changed = [label for label, actual in images.items()
                       if actual != recording["rgb_sha256"][name].get(label)]
            raise SystemExit(f"{name}: LCD differs at {', '.join(changed)}")
        status = "CAPTURE" if args.record else "PASS"
        print(f"{status} {name}: {len(routes[name]['pad'])} inputs, {len(images)} LCDs")

    if args.out is not None:
        args.out.mkdir(parents=True, exist_ok=True)
        proof = {"rom_sha256": rom_sha, "symbols_sha256": symbols_sha, "rgb_sha256": outcome}
        (args.out / "capture-log.json").write_text(json.dumps(proof, indent=2) + "\n")


if __name__ == "__main__":
    main()
