#!/usr/bin/env python3
"""Verify a held A only opens the canvass quote and a fresh press signs it."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "controls" / "decisions"))
from verify import CANVASS, E, LESSONS, Run, WARD, journal_records, snapshot, text
from playtest import SIZE

FIXTURE_SHA256 = "65a8a3fb90d4b59774206bbaeb2a18ef4264b8bf26690a65ae8c180402fd9c9e"
HOLD_FRAMES = 96


def play(run):
    run.resume(49)
    run.district(WARD)
    run.highlight(CANVASS, WARD)
    selected = tuple(run.u(key) for key in ("cursor", "ref", "depth"))
    address = run.s["_realm"]
    end = address + SIZE["Realm"]
    original_realm = bytes(run.m[2, address:end])
    before = snapshot(run)
    assert before[0][:5] == (49, 125, 94, 0, 0) and before[1][WARD] == 2
    run.capture("glassworks-before-quote")

    run.buttons.append((run.p.frame_count, "a", HOLD_FRAMES))
    run.p.button("a", delay=HOLD_FRAMES)
    run.advance(HOLD_FRAMES)
    run.check("CONFIRM")
    text(run, "House pays  $14", "$111 left", "Support  2/5 to 3/5",
         "The bell can change support.", "Tremors  94", "Threshold 95",
         "Sleeper may wake at the bell.", "1 shift", "B Cancel")
    assert bytes(run.m[2, address:end]) == original_realm
    run.capture("canvass-held-a")

    run.advance(4)
    run.key("b", "WARD")
    assert tuple(run.u(key) for key in ("cursor", "ref", "depth")) == selected
    assert bytes(run.m[2, address:end]) == original_realm
    run.capture("canvass-cancelled")

    run.key("a", "CONFIRM")
    assert bytes(run.m[2, address:end]) == original_realm
    run.pick("OP_ACCEPT", target="WOKE")
    after = snapshot(run)
    assert after[0][:5] == (50, 120, 95, 1, 28)
    assert after[1][WARD] == 3 and after[-1] == before[-1]
    assert run.r("act_cost") == 14
    run.capture("canvass-signed-wake")
    return {"before": before, "after": after, "cancelled_at_original_selection": selected}


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir()
    ram = (LESSONS / "checkpoints" / "one-more-vote.sav").read_bytes()
    assert sha256(ram).hexdigest() == FIXTURE_SHA256
    run = Run(args.output, ram, rom=args.rom)
    try:
        proof = play(run)
    except BaseException:
        run.p.stop(save=False)
        raise
    trace, battery = run.stop()
    assert journal_records(ram) == journal_records(battery)
    proof.update(
        source_sha256=FIXTURE_SHA256,
        rom_sha256=sha256(args.rom.read_bytes()).hexdigest(),
        symbols_sha256=sha256(args.rom.with_suffix(".noi").read_bytes()).hexdigest(),
        signed_slots_unchanged=True,
        trace=trace,
    )
    (args.output / "canvass.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("PASS held A, B cancellation, fresh A signature and awakening")


if __name__ == "__main__":
    main()
