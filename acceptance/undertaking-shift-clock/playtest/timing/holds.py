#!/usr/bin/env python3
"""Shift the original 74-frame gallery hold through the 38 release-test offsets.

This is a controller-only test. The Left press, continuous Down, and separate
Down tap stem from the historical hold fixture in qualification/pulse.
"""
from argparse import ArgumentParser
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[4]
PULSE = ROOT / "acceptance/undertaking-hours/qualification/pulse"
sys.path.insert(0, str(PULSE))
from check import locate_pan


def hashfile(path):
    return sha256(path.read_bytes()).hexdigest()


def measure(engine, rom, book, offset, pad, start):
    runner = ([sys.executable, "-B", str(PULSE / "replay-py.py")] if engine == "PyBoy"
              else ["node", str(PULSE / "replay-bin.cjs"), str(ROOT / "SignalLostResearchStation/build/web/js")])
    result = subprocess.run([*runner, str(rom), str(pad), str(book), str(start + 114),
                             str(start - 3)], capture_output=True, text=True, check=True)
    rows = [q for line in result.stdout.splitlines() if line.startswith("{")
            and "frame" in (q := json.loads(line))]
    assert len(rows) >= 115 and rows[0]["ui"][:2] == [10, 4]
    moves = [[b["frame"] - start, *b["ui"][:2]] for a, b in zip(rows, rows[1:])
             if b["ui"][:2] != a["ui"][:2]]
    assert len(moves) > 3
    return dict(engine=engine, relative_start=offset, moves=moves,
                first_response=moves[0][0], down_response=moves[1][0] - 5,
                repeat_onset=moves[2][0] - moves[1][0],
                final_depth=rows[-1]["ui"][1],
                pass_=[m[1:] for m in moves] == [[9, n] for n in range(4, 16)]
                and moves[-2][0] <= 80 and moves[-1][0] > 86)


def main():
    ap = ArgumentParser(description=__doc__)
    ap.add_argument("--rom", type=Path, required=True)
    ap.add_argument("--book", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--jobs", type=int, default=4)
    args = ap.parse_args()
    source = PULSE / "original-gallery.json"
    data = json.loads(source.read_text())
    if not __debug__ or hashfile(args.book) != data["source_sha256"]:
        raise ValueError("Use an interpreter with assertions and the original commission battery")
    index, original = locate_pan(data)
    engines = ("PyBoy", "Binjgb")
    work = []
    with TemporaryDirectory(prefix="clock-holds-") as td, ThreadPoolExecutor(max_workers=args.jobs) as pool:
        for offset in range(-2, 36):
            origin = original + offset
            tape = Path(td, f"gallery-{offset}.json")
            events = [[origin, "left", 4], [origin + 5, "down", 74], [origin + 86, "down", 4]]
            tape.write_text(json.dumps(dict(pad=data["pad"][:index] + events,
                                            hold_frames=data["hold_frames"], captures={})))
            for engine in engines:
                work.append(pool.submit(measure, engine, args.rom, args.book, offset, tape, origin))
        trials = [f.result() for f in work]
    summary = {}
    for engine in engines:
        group = [x for x in trials if x["engine"] == engine]
        summary[engine] = {k: dict(sorted(Counter(x[k] for x in group).items())) for k in
                           ("first_response", "down_response", "repeat_onset", "final_depth")}
        summary[engine]["passed"] = sum(x["pass_"] for x in group)
        print(engine, summary[engine])
    report = dict(rom_sha256=hashfile(args.rom),
                  symbols_sha256=hashfile(args.rom.with_suffix(".noi")),
                  trace_sha256=hashfile(source), book_sha256=hashfile(args.book),
                  summary=summary, trials=trials)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=1) + "\n")
    return not all(x["pass_"] for x in trials)


if __name__ == "__main__":
    sys.exit(main())
