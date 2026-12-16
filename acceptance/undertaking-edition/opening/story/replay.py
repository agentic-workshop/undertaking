#!/usr/bin/env python3
"""Follow the first deed, check its detours, and repair the lift on the LCD."""

import argparse
import json
import os
import sys
from collections import deque
from importlib.metadata import version
from pathlib import Path

MINE = Path(__file__).resolve().parents[4] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"

from playtest import E, Run, digest, intro

BANK, CLUB, STATION, WELL = range(4)


class OpeningStory(Run):
    def pad(self, key, hold=4, wait=10):
        self.buttons.append((self.p.frame_count, key, hold))
        for part in key.split("+"):
            self.p.button(part, delay=hold)
        self.advance(hold + wait)

    def room(self, page, limit=240):
        self.wait(lambda: self.m[0xff70] & 7 == 1 and self.house(intro.PAGE) == page
                  and self.m[self.v + intro.READY], limit)
        self.advance(2)

    def overlay(self, page):
        self.wait(lambda: self.m[0xff70] & 7 == 2 and self.u("page") == E[page]
                  and self.u("ready"), 360)
        self.advance(3)
        assert not self.u("invalid"), self.dump()

    def position(self):
        return tuple(self.house(offset) for offset in
                     (intro.PAGE, intro.SITE, intro.CURSOR, intro.OFFER_ID, intro.BACK))

    def accounts(self):
        return {
            "tick": self.state(intro.CLOCK), "turn": self.r("turn"),
            "till": self.state(intro.CASH), "orders": self.state(intro.ORDERS),
            "known_till": self.word(self.h + intro.TILL),
            "condition": self.house(intro.CONDITION), "loan": self.house(intro.LOAN),
            "note_due": self.house(intro.DUE), "drum": self.house(intro.DRUM),
            "lift": self.m[self.sim + intro.LIFT_HP],
        }

    def section(self):
        return self.p.screen.image.crop((0, 80, 160, 144)).tobytes()

    def dial(self):
        return self.p.screen.image.crop((136, 0, 160, 24)).tobytes()

    def capture(self, name):
        super().capture(name)
        self.captures[name].update(position=self.position(), accounts=self.accounts())

    def at_site(self, target):
        # Start each path at the physical station. Walk the actual map
        # links using pad input and replay the shortest discovered route.
        paths = deque([()])
        seen = set()
        while paths:
            path = paths.popleft()
            self.pad("b")
            assert self.house(intro.SITE) == STATION
            for key in path:
                self.pad(key)
            site = self.house(intro.SITE)
            if site == target:
                self.room(intro.TOWN)
                return
            if site in seen:
                continue
            seen.add(site)
            paths.extend(path + (key,) for key in ("up", "left", "right", "down"))
        raise AssertionError((target, seen))

    def deed(self):
        self.key("a", "ORIGIN")
        self.key("select", "ORIGIN")
        assert self.u("draft") == 0x51a7 and not self.u("intro")
        self.pad("a")
        self.room(intro.DEED)
        assert self.state(intro.SEED) == 0x51a7 and not self.r("tutor")

    def report(self):
        return {"captures": self.captures, "pad": self.buttons,
                "frames": self.p.frame_count, "minimum_stack": hex(self.min_sp),
                "maximum_objects": self.objects, "maximum_objects_per_line": self.scanline}


def follow_loan(run):
    run.deed()
    deed = run.section()
    run.pad("up")
    assert run.house(intro.CURSOR) == 0 and run.section() == deed
    run.pad("down")
    stay = run.section()
    assert run.house(intro.CURSOR) == 1 and stay != deed
    run.capture("inez-work-row")
    run.pad("down")
    run.pad("left")
    run.pad("right")
    run.pad("b", hold=42)
    assert run.house(intro.CURSOR) == 1 and run.house(intro.PAGE) == intro.DEED
    before = run.accounts()
    run.pad("select")
    run.overlay("PG_DESK")
    assert run.u("cursor") == 0 and run.u("tab") == 0
    assert run.options()[0][0] == E["PG_CABINET"]
    assert any("House" in line for line in run.lines())
    run.capture("opening-core")
    run.pad("a")
    run.room(intro.BOOK)
    assert run.accounts() == before
    run.capture("opening-ledger")
    run.pad("b")
    run.room(intro.DEED)
    assert run.house(intro.CURSOR) == 1 and run.section() == stay and run.accounts() == before
    run.pad("up")
    run.capture("inez-ride-row")
    run.pad("a")
    run.room(intro.TOWN)
    assert run.house(intro.SITE) == STATION
    run.capture("orra-before-news")
    run.pad("start")
    run.overlay("PG_GUIDE")
    road_accounts = run.accounts()
    run.advance(60)
    assert run.accounts() == road_accounts
    run.pad("b", hold=42)
    run.room(intro.TOWN)
    assert run.house(intro.SITE) == STATION
    run.news()
    assert run.state(intro.CLOCK) == 42
    run.capture("dispatch")
    run.pad("a")
    run.room(intro.TOWN)

    for site, page, loan_id, name in ((CLUB, intro.CLUB, 3, "club"), (WELL, intro.WELL, 4, "well")):
        run.at_site(site)
        run.capture(f"orra-{name}-selected")
        run.pad("a")
        run.room(page)
        run.capture(f"{name}-dialogue")
        run.pad("a")
        run.room(intro.OFFER)
        assert run.house(intro.OFFER_ID) == loan_id
        run.capture(f"{name}-quote")
        before = run.accounts()
        run.pad("b", hold=42)
        run.room(intro.TOWN)
        assert run.house(intro.SITE) == site and run.accounts() == before

    run.at_site(BANK)
    run.capture("orra-bank-selected")
    town = run.position(), run.section(), run.dial(), run.accounts()
    run.pad("start")
    run.overlay("PG_GUIDE")
    run.pad("b")
    run.room(intro.TOWN)
    assert (run.position(), run.section(), run.dial(), run.accounts()) == town
    run.capture("orra-bank-after-journal")
    run.pad("a")
    run.room(intro.BANK)
    run.capture("bank-dialogue")
    run.pad("down")
    run.pad("a")
    run.room(intro.OFFER)
    assert run.house(intro.OFFER_ID) == 2 and run.house(intro.LOAN) == 0
    run.pad("down")
    offer = run.position(), run.section(), run.dial(), run.accounts()
    run.capture("growth-quote")
    run.pad("a+b")
    assert (run.position(), run.section(), run.dial(), run.accounts()) == offer
    run.pad("start")
    run.overlay("PG_GUIDE")
    assert all(op not in (E["OP_SAVE"], E["OP_LOAD"]) for op, _ in run.options())
    run.capture("opening-journal")
    run.advance(45)
    assert run.accounts() == offer[3]
    run.pad("b")
    run.room(intro.OFFER)
    assert (run.position(), run.section(), run.dial(), run.accounts()) == offer
    run.pad("select")
    run.overlay("PG_DESK")
    run.pad("a")
    run.room(intro.BOOK)
    run.pad("b")
    run.room(intro.OFFER)
    assert (run.position(), run.section(), run.dial(), run.accounts()) == offer
    run.pad("b")
    run.room(intro.BANK)
    assert run.house(intro.CURSOR) == 1 and run.accounts() == offer[3]
    run.pad("up")
    run.pad("a")
    run.room(intro.OFFER)
    assert run.house(intro.OFFER_ID) == 1
    run.capture("repair-note-quote")
    before = run.accounts()
    run.pad("a+right")
    run.room(intro.OFFER)
    assert run.house(intro.CURSOR) == 0 and run.accounts() == before
    run.pad("a")
    run.room(intro.SIGNED)
    after = run.accounts()
    assert after["loan"] == 1 and after["note_due"] == 76
    assert after["till"] == before["till"] + 64 - before["drum"]
    assert after["orders"] == before["orders"] + before["drum"]
    assert not after["lift"] and not after["drum"] and after["tick"] == before["tick"]
    run.capture("signed-repair-note")

    run.pad("down")
    run.pad("a")
    run.room(intro.TOWN)
    run.pad("a")
    run.room(intro.VISIT)
    run.capture("bank-visit-after-signing")
    run.pad("b")
    run.room(intro.TOWN)
    run.at_site(STATION)
    run.capture("orra-station-selected")
    run.pad("a")
    run.room(intro.STATION)
    run.capture("station-return")
    run.pad("b")
    run.room(intro.TOWN)
    assert run.house(intro.SITE) == STATION and run.accounts() == after
    run.pad("a")
    run.room(intro.STATION)
    run.pad("a", wait=68)
    assert run.house(intro.PAGE) == intro.FIELD
    assert run.m[run.ui:run.ui+2] == [10,4]
    run.pad("a", wait=24)
    assert run.m[run.ui+5] == 1
    run.pad("a", wait=24)
    assert run.m[run.ui+5] == 8
    run.capture("fitting-quote")
    run.pad("b", wait=24)
    assert run.m[run.ui+5] == 1 and run.accounts() == after
    run.pad("a", wait=24)
    run.pad("a", wait=24)
    fixed = run.accounts()
    assert run.house(intro.PAGE) == intro.FIELD and run.r("ready")
    assert fixed["lift"] == 20 and fixed["note_due"] == 76
    assert fixed["orders"] == after["orders"] + 12 and fixed["till"] == after["till"] - 12
    run.capture("working-lift")


def stay_at_mine(run):
    run.deed()
    run.pad("down")
    run.pad("a", wait=68)
    assert run.house(intro.PAGE) == intro.FIELD and run.house(intro.LOAN) == 0
    run.pad("right")
    cell = run.m[run.ui:run.ui+2]
    run.pad("select")
    run.overlay("PG_DESK")
    run.pad("a")
    run.room(intro.BOOK)
    run.capture("field-ledger-before-break")
    assert run.house(intro.CONDITION) == 0
    run.pad("b", wait=40)
    assert run.house(intro.PAGE) == intro.FIELD and run.m[run.ui:run.ui+2] == cell
    run.pad("start")
    run.overlay("PG_GUIDE")
    run.pad("b", wait=40)
    assert run.house(intro.PAGE) == intro.FIELD and run.m[run.ui:run.ui+2] == cell
    run.room(intro.EARLY, limit=780)
    before = run.accounts()
    assert before["tick"] == 32 and not before["lift"] and before["drum"] > 0
    run.capture("inez-at-the-lift")
    run.pad("down")
    run.pad("b", hold=42, wait=68)
    assert run.house(intro.PAGE) == intro.FIELD and run.accounts() == before
    run.capture("held-back-to-lift")
    run.pad("select")
    run.overlay("PG_DESK")
    run.pad("a")
    run.room(intro.BOOK)
    run.capture("field-ledger-after-break")
    run.pad("a")
    run.room(intro.TOWN)
    assert run.house(intro.SITE) == STATION and run.accounts() == before
    run.capture("emergency-ride-from-ledger")


def ride_back_before_post(run):
    run.deed()
    run.pad("down")
    run.pad("a", wait=68)
    run.pad("right")
    assert run.m[run.ui:run.ui+2] != [10,4]
    run.pad("select")
    run.overlay("PG_DESK")
    run.pad("a")
    run.room(intro.BOOK)
    run.pad("a")
    run.room(intro.TOWN)
    run.wait(lambda: run.state(intro.CLOCK) == 33, 780)
    assert run.house(intro.CONDITION) == 2 and not run.house(intro.LOAN)
    run.pad("a")
    run.room(intro.STATION)
    run.pad("a")
    run.room(intro.EARLY)
    run.capture("back-before-the-rider")
    assert run.word(run.h + intro.BROKE) == 32 and run.word(run.h + intro.LEARNED) == 33
    assert run.m[run.ui:run.ui+2] == [10,4]
    run.pad("down")
    run.pad("a", wait=40)
    assert run.house(intro.PAGE) == intro.FIELD and not run.accounts()["lift"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="Hours ROM with an adjacent .noi")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    report = {"rom_sha256": digest(args.rom), "symbols_sha256": digest(args.rom.with_suffix(".noi")),
              "emulator": f"PyBoy {version('pyboy')}", "runs": {}}
    runs = (("ride-for-credit", follow_loan), ("stay-at-mine", stay_at_mine),
            ("return-before-post", ride_back_before_post))
    for name, trace in runs:
        run = OpeningStory(args.out / name, ram=bytes(8192), rom=args.rom)
        try:
            trace(run)
            report["runs"][name] = run.report()
        finally:
            run.p.stop(save=False)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print("First-deed focus, creditor visits, restored quotes and repaired lift passed")


if __name__ == "__main__":
    main()
