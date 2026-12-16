#!/usr/bin/env python3
"""Replay the Hours guided opening on a fresh cartridge using only the pad."""

import argparse
import hashlib
import json
import os
import sys
from importlib.metadata import version
from pathlib import Path

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"

from playtest import E, Run, digest, intro

LESSON = E["PG_HOURS_REVIEW"]
MANUAL = E["PG_MANUAL"]
DEED, RIDER, CREDIT, NOTE, FIT, FREIGHT, HOUSE = 1, 3, 5, 6, 9, 10, 11
# Glossary references exposed by these lessons.
TERM = {"Mine": 57, "Mine till": 9, "Holdings": 92}


class Opening(Run):
    def pad(self, key, frames=8):
        self.buttons.append((self.p.frame_count, key))
        self.p.button(key, delay=4)
        self.advance(frames)

    def room(self, page):
        self.wait(
            lambda: self.m[0xff70] & 7 == 1
            and self.house(intro.PAGE) == page
            and self.m[self.v + intro.READY],
            200,
        )
        self.advance(3)

    def menu(self, key, page):
        self.pad(key)
        self.wait(lambda: self.page == page and self.settled(), 240)
        self.advance(3)
        self.check(page)

    def reader(self, page, ref, leaf=None):
        self.wait(
            lambda: self.m[0xff70] & 7 == 2
            and self.u("ready")
            and self.u("page") == page
            and self.u("ref") == ref
            and (leaf is None or self.u("leaf") == leaf),
            240,
        )
        self.advance(3)
        assert not self.u("invalid"), self.dump()

    def reading_position(self):
        focus = tuple(self.u(field) for field in ("page", "ref", "leaf", "cursor"))
        # The book only draws a scrollbar for multi-leaf entries.
        return focus + ((self.u("scroll"), self.u("marker")) if self.u("bar") else (None, None))

    def accounts(self):
        return {
            "tick": self.state(intro.CLOCK),
            "mine_cash": self.state(intro.CASH),
            "mine_orders": self.state(intro.ORDERS),
            "note_due": self.house(intro.DUE),
            "lift_hp": self.m[self.sim + intro.LIFT_HP],
            "turn": self.r("turn"),
            "house_cash": self.r("cash"),
        }

    def read_link(self, title):
        ref = TERM[title]
        assert self.options()[self.u("cursor")] == (MANUAL, ref), self.dump()
        self.pad("a")
        self.reader(MANUAL, ref)
        assert title == self.lines()[1], self.dump()

    def focus_link(self, title, occurrence=0):
        page, ref, leaf, cursor, _, _ = self.reading_position()
        matches = [i for i, link in enumerate(self.options()) if link == (MANUAL, TERM[title])]
        assert len(matches) > occurrence, (title, self.dump())
        row = matches[occurrence]
        for _ in range(abs(row - cursor)):
            self.pad("up" if row < cursor else "down")
            self.reader(page, ref, leaf)
        assert self.u("cursor") == row, self.dump()

    def capture(self, name):
        super().capture(name)
        self.captures[name].update(
            house_page=self.house(intro.PAGE), tutored=self.r("tutor"),
            accounts=self.accounts(), reader_position=self.reading_position(),
            lines=self.lines() if self.m[0xff70] & 7 == 2 else [],
        )

    def open_deed(self):
        self.capture("title")
        self.key("a", "ORIGIN")
        assert not self.u("intro")
        self.key("b", "ORIGIN")
        assert self.u("intro")
        self.key("select", "ORIGIN")
        assert self.u("draft") == 0x51a7
        self.capture("origin-tutorial-on")
        self.pad("a")
        self.reader(LESSON, DEED, 0)
        assert self.house(intro.PAGE) == intro.DEED and self.r("tutor")
        assert self.state(intro.SEED) == 0x51a7
        self.capture("quill-new-deed")

    def result(self):
        return {
            "frames": self.p.frame_count, "min_sp": hex(self.min_sp),
            "pad": self.buttons, "hold_frames": 4, "captures": self.captures,
            "accounts": self.accounts(),
        }


def guided(run):
    run.open_deed()
    deed = run.reading_position()
    before = run.accounts()
    portraits = set()
    for _ in range(24):
        run.advance(4)
        portrait = run.p.screen.image.crop((0, 0, 40, 40))
        assert len(portrait.getcolors()) >= 3
        portraits.add(hashlib.sha256(portrait.tobytes()).hexdigest())
    assert len(portraits) > 1, "Quill's portrait did not animate"
    run.capture("quill-new-deed-animated")
    assert (run.reading_position(), run.accounts()) == (deed, before)
    run.pad("b")
    run.room(intro.DEED)
    assert run.accounts() == before and run.r("tutor")
    run.capture("inez-opening")

    run.pad("a")
    run.reader(LESSON, RIDER, 0)
    assert run.house(intro.PAGE) == intro.TOWN
    run.capture("quill-rider-illustration")
    before = run.accounts()
    assert run.u("leaves") == 1 and "News travels by horse" in run.lines()
    run.focus_link("Mine", occurrence=1)
    lesson = run.reading_position()
    run.capture("quill-rider-links")
    run.read_link("Mine")
    run.focus_link("Mine till")
    mine = run.reading_position()
    run.capture("mine-focus-till")
    run.read_link("Mine till")
    run.capture("mine-till-definition")
    run.pad("b")
    run.reader(MANUAL, mine[1], mine[2])
    assert run.reading_position() == mine
    run.pad("b")
    run.reader(LESSON, RIDER, 0)
    assert run.reading_position() == lesson, (lesson, run.reading_position(), run.dump())
    run.focus_link("Mine", occurrence=2)
    second = run.reading_position()
    assert second[3] != lesson[3]
    run.read_link("Mine")
    run.pad("b")
    run.reader(LESSON, RIDER, 0)
    assert run.reading_position() == second
    run.capture("quill-rider-return-to-mine-link")
    run.advance(64)
    assert run.accounts() == before, (before, run.accounts())
    run.pad("b")
    run.room(intro.TOWN)
    run.capture("street-before-news")
    run.news()
    assert run.state(intro.CLOCK) == 42
    run.capture("broken-lift-dispatch")

    run.pad("a")
    run.reader(LESSON, CREDIT, 0)
    run.capture("quill-credit")
    run.pad("b")
    run.room(intro.TOWN)
    assert run.house(intro.SITE) == 2  # Central Station
    run.pad("right")
    assert run.house(intro.SITE) == 0  # Exchange Bank
    run.pad("a")
    run.room(intro.BANK)
    run.pad("a")
    run.reader(LESSON, NOTE, 0)
    run.capture("quill-repair-note")
    before = run.accounts()
    run.focus_link("Mine till")
    run.read_link("Mine till")
    run.pad("b")
    run.reader(LESSON, NOTE, 0)
    assert run.accounts() == before
    run.pad("b")
    run.room(intro.OFFER)
    assert run.house(intro.OFFER_ID) == 1
    run.capture("repair-note-offer")
    drum_bill = run.house(intro.DRUM)
    run.pad("a")
    run.room(intro.SIGNED)
    assert run.house(intro.LOAN) == 1 and run.house(intro.DUE) == 76
    assert run.state(intro.CASH) == before["mine_cash"] + 64 - drum_bill
    assert run.state(intro.ORDERS) == before["mine_orders"] + drum_bill
    run.capture("repair-note-receipt")

    run.pad("a")
    run.reader(LESSON, FIT, 0)
    run.capture("quill-fit-drum")
    run.pad("b", 64)
    assert run.house(intro.PAGE) == intro.FIELD and run.u("page") == 0
    assert run.m[run.ui:run.ui + 2] == [10, 4]
    assert run.m[run.sim + intro.LIFT_HP] == 0
    before = run.accounts()
    run.pad("a", 24)
    assert run.m[run.ui + 5] == 1  # Lift orders
    run.pad("a", 24)
    assert run.m[run.ui + 5] == 8  # Price and confirmation
    run.capture("fitting-quote")
    run.pad("b", 24)
    assert run.m[run.ui + 5] == 1 and run.accounts() == before
    run.pad("a", 24)
    run.pad("a")
    run.reader(LESSON, FREIGHT, 0)
    assert run.house(intro.CONDITION) == 4 and run.r("ready")
    after = run.accounts()
    assert after["mine_orders"] == before["mine_orders"] + 12
    assert after["mine_cash"] == before["mine_cash"] - 12
    assert after["lift_hp"] == 20 and after["note_due"] == before["note_due"]
    run.capture("quill-follow-freight")
    run.advance(64)
    assert run.accounts() == after

    run.pad("b", 64)
    assert run.house(intro.PAGE) == intro.FIELD
    run.capture("repaired-lift")
    assert not run.r("shown")
    run.menu("select", "DESK")
    assert "Core" in run.lines() and not run.r("shown")
    run.capture("core-before-inez")
    core = run.accounts()
    run.tab(2)
    run.capture("work-before-inez")
    run.advance(64)
    assert run.accounts() == core
    run.pad("b", 64)
    assert run.house(intro.PAGE) == intro.FIELD and not run.r("shown")

    run.pad("b")
    run.reader(LESSON, HOUSE, 0)
    run.focus_link("Holdings")
    run.capture("quill-your-house")
    before = run.accounts()
    lesson = run.reading_position()
    run.read_link("Holdings")
    run.pad("b")
    run.reader(LESSON, HOUSE, 0)
    assert run.reading_position() == lesson and run.accounts() == before
    run.menu("b", "INTRO")
    run.capture("inez-campaign")
    run.pick("OP_HERE", target="MINE")
    assert run.r("where") == 0 and run.lease(0, "owned") and run.r("turn") == 0
    assert run.accounts() == before
    run.capture("first-mine-books")
    run.menu("select", "DESK")
    assert "Core" in run.lines()
    run.capture("first-core")
    run.menu("b", "MINE")
    assert run.accounts() == before
    run.pad("b", 64)
    assert run.house(intro.PAGE) == intro.FIELD
    run.menu("select", "DESK")
    assert "Core" in run.lines() and run.r("turn") == 0
    run.capture("core-from-live-mine")
    return {"animated_portrait_frames": len(portraits), "drum_bill": drum_bill}


def tips_off(run):
    run.open_deed()
    before = run.accounts()
    run.pad("start")
    run.room(intro.DEED)
    assert run.accounts() == before and not run.r("tutor")
    run.capture("start-return-to-deed")
    run.pad("a")
    run.room(intro.TOWN)
    assert run.u("page") == 0 and not run.r("tutor")
    assert run.r("tutor", 1) & 0x04 == 0  # Rider lesson never offered.
    run.capture("street-without-rider-lesson")
    return {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="Hours ROM with an adjacent .noi")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    report = {
        "rom_sha256": digest(args.rom), "symbols_sha256": digest(args.rom.with_suffix(".noi")),
        "emulator": f"PyBoy {version('pyboy')}", "runs": {},
    }
    for name, replay in (("guided", guided), ("tips-off", tips_off)):
        run = Opening(args.out / name, ram=bytes(8192), rom=args.rom)
        try:
            details = replay(run)
            report["runs"][name] = run.result() | details
        finally:
            run.p.stop(save=False)
    (args.out / "opening.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Guided opening and Start tips-off passed")


if __name__ == "__main__":
    main()
