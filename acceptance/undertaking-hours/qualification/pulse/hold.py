#!/usr/bin/env python3
"""Compare continuous Down movement and foreground repeat in two emulators."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from check import HERE, identity, locate_pan


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="Hours ROM with adjacent .noi")
    parser.add_argument("--baseline", type=Path, help="Optional baseline ROM with adjacent .noi")
    parser.add_argument("--trace", type=Path, required=True)
    parser.add_argument("--book", type=Path, required=True)
    parser.add_argument("--runtime", type=Path, required=True, help="Directory with Binjgb JS and WASM")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    source = json.loads(args.trace.read_text())
    if source.get("source_sha256") != identity(args.book):
        parser.error("--book is not the parent battery recorded in the gallery trace")
    index, start = locate_pan(source)
    prefix = source["pad"][:index]
    derived = dict(pad=prefix + [[start, "left", 4], [start + 5, "down", 74], [start + 86, "down", 4]],
                   hold_frames=source["hold_frames"], captures={})
    expected = [[9, y] for y in range(4, 16)]
    roms = {"baseline": args.baseline, "candidate": args.rom} if args.baseline else {"candidate": args.rom}
    drivers = {
        "PyBoy": [sys.executable, "-B", str(HERE / "replay-py.py")],
        "Binjgb": ["node", str(HERE / "replay-bin.cjs"), str(args.runtime)],
    }
    report = {}
    with TemporaryDirectory(prefix="hours-hold-") as tmp:
        trace = Path(tmp, "trace.json")
        trace.write_text(json.dumps(derived))
        for edition, rom in roms.items():
            report[edition] = {}
            for engine, runner in drivers.items():
                params = [str(rom), str(trace), str(args.book), str(start + 114), str(start - 6)]
                run = subprocess.run(runner + params, check=True, capture_output=True, text=True)
                rows = [obj for line in run.stdout.splitlines() if line.startswith("{")
                        and "frame" in (obj := json.loads(line))]
                moves = [[b["frame"], b["ui"][:2]] for a, b in zip(rows, rows[1:])
                         if a["ui"][:2] != b["ui"][:2]]
                report[edition][engine] = dict(moves=moves, pass_=[m[1] for m in moves] == expected)
    if args.baseline:
        report["same_frames"] = {engine: report["baseline"][engine]["moves"] == report["candidate"][engine]["moves"]
                                 for engine in drivers}
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(dict(roms={k: identity(v) for k, v in roms.items()},
                                       trace=identity(args.trace), book=identity(args.book), report=report),
                                   indent=2) + "\n")
    for engine, result in report["candidate"].items():
        matching = f", baseline movement times match: {report['same_frames'][engine]}" if args.baseline else ""
        print(f"{engine} continuous Down {'passed' if result['pass_'] else 'failed'}{matching}")
    return not all(row["pass_"] for row in report["candidate"].values())


if __name__ == "__main__":
    sys.exit(main())
