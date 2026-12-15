#!/usr/bin/env python3
"""Play the Hours menu contract using the CGB cartridge and pad input."""
import argparse
import json
import os
import sys
from pathlib import Path

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ.setdefault("UNDERTAKING_HOURS", "1")

from playtest import E, ROM, Run, digest


def reading_position(run):
    return tuple(run.u(field) for field in ("page", "ref", "tab", "leaf", "cursor"))


def accounts(run):
    return tuple(run.r(field) for field in ("turn", "cash", "receipts", "expenses"))


def station_directory(run):
    run.desk()
    run.nav("LINES")
    assert run.u("tabs") == 2 and run.u("leaf") == 0 and not run.u("bar")
    run.tab(1)
    assert run.u("leaves") == 3 and run.u("bar")
    crop = (155, run.u("first_row"), 160, 136)
    start = run.p.screen.image.crop(crop).tobytes()
    top = run.u("scroll")
    run.capture("stations-first")
    run.leaf(1)
    assert run.u("scroll") > top
    assert run.p.screen.image.crop(crop).tobytes() != start
    run.key("up", "LINES")
    assert run.u("leaf") == 0 and run.u("cursor") == run.u("choices") - 1
    run.leaf(2)
    assert run.u("marker") == 136
    run.key("down", "LINES")
    assert run.options()[run.u("cursor")][0] == E["PG_LINK"]
    bookmark = reading_position(run)
    tag = run.options()[run.u("cursor")][1]
    run.capture("stations-last")
    run.key("a", "LINK")
    assert run.u("ref") == tag
    run.tab(1)
    run.back("LINES")
    assert reading_position(run) == bookmark
    run.desk()
    run.back("LINES")
    assert reading_position(run) == bookmark
    run.tab(0)
    assert not run.u("bar") and not run.u("scroll")


def interview(run):
    run.desk()
    run.nav("OFFICERS")
    run.nav("CANDIDATES")
    run.tab(1)
    run.leaf(1)
    assert run.u("bar")
    candidates = [ref for op, ref in run.options() if op == E["PG_CANDIDATE"]]
    candidate = candidates[1]
    run.highlight("PG_CANDIDATE", candidate)
    list_position = reading_position(run)
    run.key("a", "CANDIDATE")
    state = accounts(run)
    topics = [ref for op, ref in run.options() if op == E["PG_MANUAL"]]
    run.highlight("PG_MANUAL", topics[1])
    position = reading_position(run)
    run.key("a", "MANUAL")
    run.capture("information")
    run.back("CANDIDATE")
    assert reading_position(run) == position and accounts(run) == state
    run.highlight(E["OP_REVIEW"] + E["ACT_RECRUIT"], candidate)
    position = reading_position(run)
    run.key("a", "CONFIRM")
    run.capture("retainer-unsigned")
    run.back("CANDIDATE")
    assert reading_position(run) == position and accounts(run) == state
    run.back("CANDIDATES")
    assert reading_position(run) == list_position


def spatial_and_quantity(run):
    run.desk()
    run.nav("WORLD")
    before = run.r("focus")
    run.key("right", "WORLD")
    assert run.r("focus") != before and not run.u("tab")
    run.key("left", "WORLD")
    assert run.r("focus") == before
    run.travel(E["CITY"])
    run.district(4)
    run.nav("GOOD", E["CINDER"])
    run.shifts(earn=2 * run.r("price", E["CINDER"]))
    state = accounts(run)
    run.highlight(E["OP_ACTION"] + E["ACT_BUY_GOOD"], E["CINDER"])
    for direction in ("left", "right"):
        position = reading_position(run)
        run.key(direction, "GOOD")
        assert reading_position(run) == position and not run.u("mark")
    run.key("a", "GOOD")
    assert run.u("mark") == 1
    run.key("up", "GOOD")
    assert run.u("mark") > 1
    run.capture("lot-unsigned")
    run.back("GOOD")
    assert not run.u("mark") and accounts(run) == state


def replay(folder):
    run = Run(folder)
    try:
        run.launch()
        station_directory(run)
        interview(run)
        spatial_and_quantity(run)
    finally:
        result, _ = run.stop()
    result["rom_sha256"] = digest(ROM)
    (folder / "navigation.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Hours navigation passed in {result['frames']} frames and {len(result['pad'])} button presses")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    replay(parser.parse_args().folder)
