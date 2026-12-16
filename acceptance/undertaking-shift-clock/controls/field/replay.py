#!/usr/bin/env python3
"""Read both lenses and the opening freight against native state with PyBoy."""
import argparse
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

MINE = Path(__file__).resolve().parents[4] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from deep_test import Deep, Lens
from native import CONTEXT, DISPATCH, FIELD
from playtest import E, ROM, Run, digest, intro

INSPECT, STATUS = 4, 5
TILL_ICON = 0x8000 + 16 * 149
TILL_NORMAL, TILL_GLINT = 0x80, 0xF0


class FieldRun(Deep):
    def __init__(self, out, rom, ram=None):
        Run.__init__(self, out, rom=rom, ram=ram)
        self.lens = Lens(self)
        self.orders = []
        self.readings = {}

    def settled_mine(self):
        phase = self.lens.panel_phase()
        return (self.lens.ready() and not self.house(intro.PAGE)
                and (phase == 4 or (phase == 0 and self.m[self.ui+5] == FIELD))
                and not self.m[self.s["_mine_panel_rows_pending"]]
                and self.lens.pad_matches(""))

    def enter(self):
        self.pick("OP_ENTER", target="field")
        self.wait(self.settled_mine, 240)

    def screen(self, name, *parts):
        self.wait(lambda: self.settled_mine() and self.lens.panel_phase() == 4, 160)
        self.advance(2)
        lines = self.lens.menu_text()
        for part in parts:
            assert any(part in line for line in lines), (part, lines)
        self.capture(name)
        self.readings[name] = lines
        return lines

    def see(self, x, y):
        self.goto(x, y)
        assert self.pad("a") == CONTEXT
        self.focus("INFO")
        assert self.pad("a") == INSPECT

    def close_info(self):
        assert self.pad("b") == CONTEXT
        assert self.pad("b") == FIELD

    def open_status(self):
        assert self.pad("select") == DISPATCH
        assert self.pad("a") == STATUS

    def close_status(self):
        assert self.pad("b") == DISPATCH
        assert self.pad("b") == FIELD

    def change_lens(self):
        before = self.lens.view()["scale"]
        frame = self.p.frame_count
        self.buttons.extend([(frame, "a"), (frame, "b")])
        self.p.button("a", delay=4)
        self.p.button("b", delay=4)
        self.advance(5)
        self.wait(self.settled_mine, 240)
        assert self.lens.view()["scale"] == 4 - before


def first_receipt(run, note):
    run.launch(note=note)
    run.key("start", "GUIDE")
    run.pick("OP_SOUND")
    assert run.r("muted")
    run.back("MINE")
    run.enter()
    initial_sold = run.state(intro.SOLD)
    assert initial_sold == 0
    run.wait(lambda: run.state(intro.SOLD) > initial_sold, 4500)
    assert run.state(intro.SOLD) == 6
    lender, net = (7, 23) if note == 1 else (30, 0)
    run.wait(lambda: run.settled_mine() and run.m[1, TILL_ICON] == TILL_GLINT, 160)
    run.capture("first-load-live")
    assert run.m[run.ui+5] == FIELD and run.lens.panel_phase() == 0
    run.open_status()
    for _ in range(3):
        assert run.pad("right") == STATUS
    run.screen("first-load-account", "FIRST LOAD", "ORE 6", "GROSS $30",
               f"LENDER ${lender}", f"TO PIT ${net}", "PIT TILL NOW")
    run.close_status()
    assert run.state(intro.SOLD) == 6


def drill_and_watch(run):
    # Fit the east recovery drill while the existing west face keeps cutting.
    for x in (11, 12):
        run.buy("TUNNEL", x, 8)
    run.buy("LAMP", 11, 8)
    run.buy("RAIL", 11, 8)
    run.buy("DRILL", 12, 8)
    run.screen("built-vacant", "BUILT", "NEEDS A HAND", "INFO OPENS CREW BOOK")
    east = 12

    def rig(x):
        return next(m for m in run.lens.snapshot().machines if m["x"] == x and m["y"] == 8)

    assert rig(east)["ore"] == 0
    early = run.state(intro.SOLD)
    run.wait(lambda: run.state(intro.SOLD) > early, 6400)
    assert rig(east)["ore"] == 0 and run.state(intro.EXTRACTED) > early
    run.see(east, 8)
    run.screen("vacant-overview", "NEEDS A HAND", "A CREW BOOK")
    run.change_lens()
    run.screen("vacant-detail", "NEEDS A HAND", "A CREW BOOK")
    run.key("a", "CREWS")
    text = " ".join(run.lines())
    assert "Drill 12,8" in text and "Hire a hand for this post." in text, run.dump()
    run.capture("matching-crew-post")
    # Draw available pit surplus so the new House can pay the hiring fee.
    run.back("field")
    run.close_info()
    run.key("b", "MINE")
    run.nav("WORKS")
    run.act("WITHDRAW")
    run.back("MINE")
    run.enter()
    run.see(east, 8)
    run.key("a", "CREWS")
    run.act("CREW", 48)
    assert "Post a hand here" in " ".join(run.lines()), run.dump()
    run.act("CREW", 3)
    assert "Posted" in " ".join(run.lines()), run.dump()
    run.capture("crew-post-filled")
    run.back("field")
    run.close_info()
    run.wait(lambda: rig(east)["ore"] > 0, 4800)
    run.wait(lambda: rig(east)["powered"], 1000)
    run.see(east, 8)
    run.screen("cutting-detail", "STAFFED", "CUTTING")
    run.change_lens()
    run.screen("cutting-overview", "STAFFED", "CUTTING")
    run.close_info()

    def hostiles():
        return sum(enemy["hp"] > 0 for enemy in run.lens.snapshot().enemies)

    run.wait(lambda: hostiles() > 0, 11500)
    run.open_status()
    for _ in range(2):
        assert run.pad("right") == STATUS
    run.screen("watch-active", "WAVE 1", "HOSTILES")
    run.close_status()
    run.wait(lambda: hostiles() == 0, 5600)
    run.open_status()
    for _ in range(2):
        assert run.pad("right") == STATUS
    run.screen("watch-passed", "WAVE 1", "PASSED")
    run.close_status()
    # With the last scoop still firing, a spare boiler is waiting for demand.
    run.buy("BOILER", 6, 4)
    run.see(6, 4)
    run.screen("boiler-standby", "COAL TICKS 0", "STANDBY")
    run.close_info()

    west = 7
    run.wait(lambda: rig(west)["phase"] == 3 and not rig(west)["powered"], 1700)
    run.see(west, 8)
    run.screen("steam-short", "STAFFED", "STEAM SHORT")


def cold_resume(run, turn):
    run.resume(turn)
    if run.page != "MINE":
        run.here()
    run.enter()
    assert run.state(intro.SOLD) == 6 and run.m[1, TILL_ICON] == TILL_NORMAL
    run.wait(lambda: run.state(intro.SOLD) > 6, 6000)
    run.wait(run.settled_mine, 160)
    assert run.m[1, TILL_ICON] == TILL_NORMAL
    run.open_status()
    for _ in range(3):
        assert run.pad("right") == STATUS
    run.screen("later-load-no-first-receipt", "MINE READINGS", "3/3")
    run.close_status()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    output = {"rom_sha256": digest(args.rom), "pyboy": version("pyboy")}
    for label, note in (("repair", 1), ("tithe", 4)):
        run = FieldRun(args.out / label, args.rom)
        try:
            first_receipt(run, note)
            if note == 1:
                drill_and_watch(run)
            else:
                run.key("b", "MINE")
                turn = run.r("turn")
                run.save()
        finally:
            result, battery = run.stop()
            result["panels"] = run.readings
            output[label] = result
            (args.out / "observed.json").write_text(json.dumps(output, indent=2) + "\n")
    run = FieldRun(args.out / "resume", args.rom, ram=battery)
    try:
        cold_resume(run, turn)
    finally:
        result, _ = run.stop()
        result["panels"] = run.readings
        output["resume"] = result
        (args.out / "observed.json").write_text(json.dumps(output, indent=2) + "\n")
    print("Hours field replay passed")


if __name__ == "__main__":
    main()
