#!/usr/bin/env python3
"""Buy Haulage I and time the same loaded cart on the native cartridge."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import sys

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from native import BYTE_FIELDS, CART_FIELDS, MACHINE_FIELDS, MAX_MACHINES, WORD_FIELDS
from playtest import ROM, Run, digest, intro

CART_OFFSET = len(WORD_FIELDS) * 2 + len(BYTE_FIELDS) + len(MACHINE_FIELDS) * MAX_MACHINES
LOADING, RETURNING, UNLOADING = 2, 3, 4


def loaded_run(run, next_trip=False):
    def cart():
        start = run.sim + CART_OFFSET
        return dict(zip(CART_FIELDS, run.m[start:start + len(CART_FIELDS)]))

    if next_trip:
        run.wait(lambda: cart()["phase"] == LOADING, 4000)
    run.wait(lambda: cart()["phase"] == RETURNING, 2000)
    departure = cart()
    depart_tick = run.state(intro.CLOCK)
    run.wait(lambda: cart()["phase"] == UNLOADING, 2000)
    arrival = cart()
    arrive_tick = run.state(intro.CLOCK)
    assert departure["x"] == 8 and arrival["x"] == 10
    assert departure["y"] == arrival["y"] == 8
    assert departure["load"] == arrival["load"] == 6
    assert departure["tier"] == arrival["tier"] == 1
    return dict(departure=departure, arrival=arrival, depart_tick=depart_tick,
                arrive_tick=arrive_tick, travel=arrive_tick - depart_tick)


def replay(rom, out):
    run = Run(out, rom=rom)
    try:
        run.launch()
        run.pick("OP_ENTER", target="field")
        before = loaded_run(run)
        run.key("b", "MINE")
        run.shifts(earn=20)

        run.desk()
        run.tab(3)
        run.leaf(1)
        run.nav("SCIENCE")
        run.nav("TECHNIQUE", 0)
        cost = 18
        cash = run.r("cash")
        run.act("RESEARCH", 0)
        assert run.r("cash") == cash - cost
        assert "Held I" in run.lines() and "Cart speed +10%" in run.lines()
        run.capture("haulage-I")

        run.back("SCIENCE")
        run.back("DESK")
        run.back("MINE")
        run.pick("OP_ENTER", target="field")
        after = loaded_run(run, next_trip=True)
        assert before["travel"] == 8 and after["travel"] == 7
    finally:
        trace, _ = run.stop()
    data = dict(edition="House of Hours", seed="51A7", rom_sha256=digest(rom),
                cost=cost, rank_zero=before, rank_one=after,
                frames=trace["frames"], buttons=run.buttons)
    (out / "native.json").write_text(json.dumps(data, indent=2) + "\n")
    print(f"The loaded trip took 8 ticks at rank 0 and 7 at rank I in {trace['frames']} frames")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    replay(args.rom, args.out)
