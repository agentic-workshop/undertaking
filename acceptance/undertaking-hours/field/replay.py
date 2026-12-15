#!/usr/bin/env python3
"""Replay the signed mine's shortcuts through the Hours cartridge."""

import argparse
import json
import os
import sys
from pathlib import Path

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ.setdefault("UNDERTAKING_HOURS", "1")

from playtest import E, ROM, Run, digest, intro

FIELD, CONTEXT, STATUS, DISPATCH = 0, 1, 5, 9


def field_press(run, key, interaction):
    run.tap(key, duration=24)
    run.wait(lambda: run.m[run.s["_mine_frame_settled"]], 90)
    assert run.m[run.ui + 5] == interaction


def viewpoint(run):
    return tuple(run.m[run.ui:run.ui + 3])


def excursion(run, register, selection, ref=None):
    before = (run.r("active"), run.r("where"), run.r("turn"), run.r("cash"), viewpoint(run))
    assert run.m[run.ui + 3] == selection
    run.key("a", register)
    if ref is not None:
        assert run.u("ref") == ref
    run.capture(register.lower() + "-from-field")
    if register == "SCIENCE":
        assert run.u("tabs") == 6
        run.tab(3)
        run.desk()
        run.back("SCIENCE")
        assert run.u("tab") == 3
    run.back("field")
    assert run.m[run.ui + 5] == DISPATCH and run.m[run.ui + 3] == selection
    after = (run.r("active"), run.r("where"), run.r("turn"), run.r("cash"), viewpoint(run))
    assert after == before


def replay(folder):
    run = Run(folder)
    try:
        run.launch()
        run.pick("OP_ENTER", target="field")
        field_press(run, "down", FIELD)
        field_press(run, "down", FIELD)
        saved_viewpoint = viewpoint(run)
        field_press(run, "select", DISPATCH)
        run.capture("command-open")
        field_press(run, "a", STATUS)
        run.capture("paid-posts-and-bunker")
        field_press(run, "right", STATUS)
        field_press(run, "right", STATUS)
        run.capture("fuel-readings")
        field_press(run, "b", DISPATCH)
        field_press(run, "down", DISPATCH)
        excursion(run, "SCIENCE", 1, 0)
        field_press(run, "down", DISPATCH)
        excursion(run, "CREWS", 2, E["HOME_PIT"])
        field_press(run, "down", DISPATCH)
        excursion(run, "MANUAL", 3)
        field_press(run, "down", DISPATCH)
        run.capture("command-scrolled")
        excursion(run, "SUPPLY", 4, E["HOME_PIT"])
        field_press(run, "up", DISPATCH)
        assert run.m[run.ui + 3] == 3
        field_press(run, "b", FIELD)
        assert viewpoint(run) == saved_viewpoint
        field_press(run, "a", CONTEXT)
        field_press(run, "b", FIELD)

        # A enters the physical controls if pressed on its own. With B
        # one frame later, the same press changes only the lens.
        run.buttons.append((run.p.frame_count, "a+b (one-frame skew)"))
        run.p.button_press("a")
        run.advance(1)
        run.p.button_press("b")
        run.advance(10)
        run.p.button_release("a")
        run.p.button_release("b")
        run.wait(lambda: run.m[run.s["_mine_frame_settled"]], 90)
        assert run.house(intro.PAGE) == intro.FIELD and run.m[run.ui + 5] == FIELD
        assert run.m[run.s["_mine_zoom_request"]] == 3 and viewpoint(run) == saved_viewpoint
        run.capture("field-lens-chord")
    finally:
        result, _ = run.stop()
    result["rom_sha256"] = digest(ROM)
    (folder / "field.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Hours field controller replay passed in {result['frames']} frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    replay(parser.parse_args().folder)
