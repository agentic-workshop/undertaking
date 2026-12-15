#!/usr/bin/env python3
"""Sweep released-frame spacing at the Nine Bells gallery in PyBoy and Binjgb."""

from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
GALLERY_ROOM = [9, 10]
GALLERY_START = [10, 4]
PAN_KEYS = ("left", *("down",) * 6)


def read_json(source):
    return json.loads(source.read_text())


def identity(path):
    return sha256(path.read_bytes()).hexdigest()


def locate_pan(trace):
    capture = trace["captures"]["working-gallery"]["frame"]
    buttons = trace["pad"]
    for i, (frame, key, *hold) in enumerate(buttons):
        if frame >= capture:
            break
        phrase = tuple(item[1] for item in buttons[i:i + len(PAN_KEYS) + 1])
        if phrase == (*PAN_KEYS, "select"):
            return i, frame
    raise ValueError("The working gallery trace has no Left, six Downs and Select sequence")


def replay(job):
    engine, tag, rom, args, trace_file, boundary, stop, phase, released = job
    if engine == "Binjgb":
        driver = ["node", str(HERE / "replay-bin.cjs"), str(args.runtime)]
    else:
        driver = [sys.executable, "-B", str(HERE / "replay-py.py")]
    verb = [str(rom), str(trace_file), str(args.book), str(stop), str(max(0, boundary - 2))]
    run = subprocess.run(driver + verb, capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError(run.stdout + run.stderr)
    rows = [json.loads(line) for line in run.stdout.splitlines() if line.startswith("{")]
    frames = [row for row in rows if "frame" in row]
    initial = next(row for row in frames if row["frame"] == boundary)
    if initial["ui"][:2] != GALLERY_START or initial["ui"][4:6] != [1, 0] or initial["zoom"][1] != 1:
        raise ValueError(f"{engine} {tag}: phase {phase} did not begin in the expected 1x field: {initial}")
    moves = []
    ticks = []
    for before, after in zip(frames, frames[1:]):
        if after["frame"] <= boundary:
            continue
        if before["ui"][:2] != after["ui"][:2]:
            moves.append([after["frame"], after["ui"][:2]])
        if before["zoom"][12:14] != after["zoom"][12:14]:
            ticks.append([after["frame"], int.from_bytes(bytes(after["zoom"][12:14]), "little")])
    final = frames[-1]["ui"][:2]
    return dict(rom=tag, engine=engine, phase=phase, released=released, reticle=final,
                moves=moves, observed_ticks=ticks, pass_=final == GALLERY_ROOM)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="Hours ROM with adjacent .noi")
    parser.add_argument("--baseline", type=Path, help="Optional baseline Hours ROM with adjacent .noi")
    parser.add_argument("--trace", type=Path, required=True, help="Working gallery trace.json")
    parser.add_argument("--book", type=Path, required=True, help="Parent commission book.sav")
    parser.add_argument("--runtime", type=Path, required=True, help="Directory with binjgb.js and binjgb.wasm")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--first-phase", type=int, default=-2, help="First start offset in LCD frames")
    parser.add_argument("--phases", type=int, default=19, help="Count of consecutive start offsets to try")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.phases < 1 or args.jobs < 1:
        parser.error("--phases and --jobs must be positive")
    trace = read_json(args.trace)
    if trace.get("source_sha256") and trace["source_sha256"] != identity(args.book):
        parser.error("--book is not the source battery from this trace")
    index, origin = locate_pan(trace)
    editions = [("candidate", args.rom)]
    if args.baseline:
        editions.insert(0, ("baseline", args.baseline))
    with TemporaryDirectory(prefix="hours-pulse-") as temporary:
        jobs = []
        for phase in range(args.first_phase, args.first_phase + args.phases):
            for released in (1, 4):
                start = origin + phase
                spacing = 4 + released
                pads = [[start + i * spacing, key, 4] for i, key in enumerate(PAN_KEYS)]
                stop = pads[-1][0] + 15
                derived = dict(pad=trace["pad"][:index] + pads, hold_frames=trace["hold_frames"], captures={})
                path = Path(temporary, f"{phase}-{released}.json")
                path.write_text(json.dumps(derived))
                jobs.extend((engine, tag, rom, args, path, start, stop, phase, released)
                            for tag, rom in editions for engine in ("Binjgb", "PyBoy"))
        with ThreadPoolExecutor(max_workers=args.jobs) as pool:
            results = list(pool.map(replay, jobs))
    counts = Counter((row["rom"], row["engine"], row["released"], row["pass_"]) for row in results)
    summary = [dict(rom=tag, engine=engine, released=released,
                    successes=counts[tag, engine, released, True], attempts=args.phases)
               for tag, _ in editions for engine in ("Binjgb", "PyBoy") for released in (1, 4)]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(dict(roms={tag: identity(rom) for tag, rom in editions},
                                           trace=identity(args.trace), book=identity(args.book),
                                           summary=summary, results=results), indent=2) + "\n")
    for row in summary:
        print("{rom} {engine} {released} released frames {successes}/{attempts}".format(**row))
    return not all(row["pass_"] for row in results if row["rom"] == "candidate")


if __name__ == "__main__":
    sys.exit(main())
