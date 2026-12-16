#!/usr/bin/env python3
"""Replay the two Nine Bells journeys using saved journals and cartridge pad input."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
from runpy import run_path
import sys

from PIL import ImageChops


ACCEPTANCE = Path(__file__).resolve().parents[3]
CHECKPOINTS = ACCEPTANCE / "undertaking-first-shift/lessons/checkpoints"
sys.path.insert(0, str(ACCEPTANCE.parent / "mine/campaign"))
os.environ.setdefault("UNDERTAKING_HOURS", "1")

from deep_test import Lens
from native import ACTIVE, CONFIRM_SITE, CONTEXT, FIELD, INFO
from playtest import E, Run, TABLE, intro

BUTTONS = dict(zip("lrudseab", ("left", "right", "up", "down", "start", "select", "a", "b")))
PRESS_FRAMES = 4
RELEASE_FRAMES = 18
PORTRAIT_BOUNDS = (8, 10, 56, 56)
CORE_GO = ("House", "Holdings", "City", "Region", "Mine books", "Street directory")
CORE_DESTINATIONS = tuple(E[name] for name in (
    "PG_CABINET", "PG_TITLES", "PG_TOWN", "PG_WORLD", "PG_MINE", "PG_ADDRESSES"
))
STAMP_PIXELS = run_path(str(ACCEPTANCE / "undertaking-edition/title/replay.py"))["stamp_pixels"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def build_number(image):
    for build in (1, 2):
        bounds, stamp = STAMP_PIXELS(f"Build {build:03}")
        if image.crop(bounds).tobytes() == stamp.tobytes():
            return build
    raise AssertionError("Expected Build 001 or 002 on the title screen")


class Pad(Run):
    """Observe labels, focus and clock without writing cartridge state."""

    def __init__(self, out, rom, journal):
        super().__init__(out, journal.read_bytes(), rom=rom)
        self.build_number = build_number(self.p.screen.image.convert("RGB"))
        self.lens = Lens(self)
        self.lcd = {}
        self.observed = {}
        self.controller = []
        self.checks = {}
        self.hours_base = self.s["_realm"] + TABLE["Realm"]["hours"][0]

    def tick(self, frames):
        assert self.p.tick(frames, True, False), "emulator stopped"

    def settled_field(self, interaction):
        phase = 0 if interaction == FIELD else 4
        return (self.house(intro.PAGE) == intro.FIELD
                and self.m[self.ui + 4:self.ui + 6] == [ACTIVE, interaction]
                and self.lens.ready() and self.lens.panel_phase() == phase
                and not self.m[self.s["_mine_panel_rows_pending"]]
                and self.lens.pad_matches(""))

    def show(self, name, keys="", *, wait=0, page=None, cursor=None, tab=None,
             leaf=None, cell=None, interaction=FIELD, focus=None, text=()):
        for key in keys:
            self.p.button_press(BUTTONS[key])
            self.tick(PRESS_FRAMES)
            self.p.button_release(BUTTONS[key])
            self.tick(RELEASE_FRAMES)
        if wait:
            self.tick(wait)

        assert name not in self.observed, name
        before_settle = self.p.frame_count
        state = {}
        if page is not None:
            assert self.settled() and not self.u("invalid"), (name, self.dump())
            assert self.page == page, (name, page, self.dump())
            lines = self.lines()
            state.update(page=page, ref=self.u("ref"), tab=self.u("tab"),
                         leaf=self.u("leaf"), cursor=self.u("cursor"))
            for key, expected in (("cursor", cursor), ("tab", tab), ("leaf", leaf)):
                if expected is not None:
                    assert state[key] == expected, (name, key, expected, state, lines)
            if page == "DESK" and tab == 0:
                assert tuple(op for op, _ in self.options()) == CORE_DESTINATIONS, (name, lines)
        elif cell is not None:
            # A camera redraw can cross the capture frame during a live wait.
            # The following press still starts from the same reticle position.
            for _ in range(30):
                if self.settled_field(interaction):
                    break
                self.tick(1)
            assert self.settled_field(interaction), (name, self.m[self.ui:self.ui + 10])
            x, y = self.m[self.ui:self.ui + 2]
            assert (x, y) == cell, (name, cell, (x, y))
            lines = self.lens.menu_text() if interaction != FIELD else []
            if focus is not None:
                row, = self.lens.focused_menu_rows()
                assert " ".join(lines[row].split()) == focus, (name, focus, lines, row)
                state["focus"] = focus
            request = self.s["_mine_zoom_request"]
            state.update(page="FIELD", cell=[x, y], interaction=interaction,
                         selection=self.m[self.ui + 3], scale=self.m[request],
                         origin=self.m[request + 1:request + 3])
        else:
            assert self.house(intro.PAGE) == 0 and self.m[self.ui + 4] == 6, name
            lines = []
            state["page"] = "TITLE"

        normal = [" ".join(line.replace("\ufffd", "").split()) for line in lines]
        for words in text:
            assert any(words in line for line in normal), (name, words, normal)
        state.update(frame=self.p.frame_count, lines=normal, house=self.r("cash"),
                     till=self.state(intro.CASH), spent=self.state(intro.ORDERS),
                     sold=self.state(intro.SOLD), shift=self.r("turn"),
                     tick=self.state(intro.CLOCK),
                     quarter=self.read("Hours", self.hours_base, "quarter"))
        self.observed[name] = state

        image = self.p.screen.image.convert("RGB")
        assert image.size == (160, 144) and len(image.getcolors(160 * 144)) > 3, name
        path = self.out / f"{name}.png"
        image.save(path)
        self.lcd[name] = image
        inputs = [BUTTONS[key] for key in keys]
        if wait:
            inputs.append(str(wait))
        event = {"inputs": inputs, "frame": self.p.frame_count,
                 "lcd": str(path.relative_to(self.out.parent)), "sha256": digest(path)}
        extra = self.p.frame_count - before_settle
        if extra:
            event["settled_frames"] = extra
        self.controller.append(event)

    def same(self, before, after, fields, *, pixels=False):
        previous, current = self.observed[before], self.observed[after]
        for field in fields:
            assert previous[field] == current[field], (before, after, field, previous, current)
        if pixels:
            assert ImageChops.difference(self.lcd[before], self.lcd[after]).getbbox() is None, (
                before, after, "returned LCD changed"
            )
        self.checks[f"{before} → {after}"] = {"fields": fields, "pixels": pixels, "passed": True}

    def return_to(self, before, after, *, pixels=False):
        previous = self.observed[before]
        fields = ("page", "cell", "interaction", "selection", "scale", "origin") if (
            previous["page"] == "FIELD"
        ) else ("page", "ref", "tab", "leaf", "cursor", "lines")
        self.same(before, after, fields, pixels=pixels)

    def holds(self, before, after):
        self.same(before, after, ("house", "till", "spent", "sold", "shift", "tick", "quarter"))

    def resume_checkpoint(self, shift, *, cavern=False):
        if cavern:
            self.show("c01-boot")
            self.show("c02-return-ticket", "s", wait=90, page="RESUME", cursor=0,
                      text=("A RETURN TICKET", f"Last entry Shift {shift}"))
            self.show("c03-resume", "a", wait=100, page="MINE", cursor=0,
                      text=("Nine Bells", "House $274", "Pit till $54"))
        else:
            self.show("01-boot")
            self.show("02-return-ticket", "a", wait=90, page="RESUME", cursor=0,
                      text=("A RETURN TICKET", f"Last entry Shift {shift}"))
            self.show("05-resume", "a", wait=100, page="MINE", cursor=0,
                      text=("Nine Bells", "House $27", "Pit till $28"))
        assert self.r("turn") == shift


def spare_hand(pad):
    show = pad.show
    pad.resume_checkpoint(2)
    show("06-mine-works", "a", wait=45, page="WORKS", cursor=0,
         text=("House $27 Mine $28", "Next bills $8", "Send spare cash $14", "Send all to House $28"))
    show("10-send-all-row", "ddd", page="WORKS", cursor=3, text=("A Review",))
    all_quote = ("Mine after $0", "Next payroll $8", "short by $8", "Cancel transfer", "Time 1/4 shift")
    show("11-all-review", "a", wait=40, page="CONFIRM", cursor=0, text=all_quote)
    assert pad.options()[0][0] == E["OP_BACK"], pad.options()
    show("12-all-decline", "b", wait=40, page="WORKS", cursor=3)
    pad.return_to("10-send-all-row", "12-all-decline", pixels=True)
    show("13-spare-review", "uua", wait=40, page="CONFIRM", cursor=0,
         text=("To House $14", "Mine after $14", "Next payroll $8", "one payroll", "plus $6",
               "Time 1/4 shift"))
    show("14-spare-decline", "b", wait=40, page="WORKS", cursor=1)
    show("15-all-review", "dda", wait=40, page="CONFIRM", cursor=0, text=all_quote)
    show("16-unsafe-default", "a", wait=40, page="WORKS", cursor=3)
    pad.return_to("10-send-all-row", "16-unsafe-default", pixels=True)
    for name in ("12-all-decline", "14-spare-decline", "16-unsafe-default"):
        pad.holds("06-mine-works", name)

    if pad.build_number == 1:
        show("18-survey", "uuua", wait=40, page="PLANS", cursor=0,
             text=("MINE PLANS", "No order on file", "Survey and plans"))
        show("19-survey-details", "a", wait=40, page="PLANS", cursor=0, text=("Details",))
        show("20-standing-plan", "a", wait=50, page="MANUAL", cursor=0,
             text=("Standing mine plan", "within a set budget"))
        show("21-standing-plan-page-two", "dd", wait=45, page="MANUAL", leaf=1, cursor=0,
             text=("FIELD NOTES 2 / 2", "budget elsewhere"))
        show("22-standing-plan-no-horizontal-turn", "r", wait=45, page="MANUAL", leaf=1, cursor=0)
        pad.return_to("21-standing-plan-page-two", "22-standing-plan-no-horizontal-turn")
        show("23-plan-steward", "a", wait=55, page="MANUAL", text=("Steward", "severity"))
        show("24-plan-page-return", "b", wait=45, page="MANUAL", leaf=1, cursor=0)
        pad.return_to("21-standing-plan-page-two", "24-plan-page-return", pixels=True)
        show("25-survey-details-return", "b", wait=45, page="PLANS", text=("Details",))
        pad.return_to("19-survey-details", "25-survey-details-return")
        show("26-survey-return", "b", wait=45, page="PLANS", cursor=0)
    else:
        show("18-steward-plans", "uuua", wait=40, page="PLANS", tab=0, cursor=0,
             text=("Steward plans", "[One project] Standing", "Nine Bells"))
        show("18-work-order-row", "ddddd", wait=40, page="PLANS", tab=0, cursor=5,
             text=("Read work order", "A Open"))
        show("19-work-order-ledger", "a", wait=40, page="ORDERS", cursor=0,
             text=("Nine Bells", "No order on file", "How work orders work", "A Read"))
        show("20-work-order-guide", "a", wait=50, page="MANUAL", leaf=0, cursor=0,
             text=("Mine work orders", "Press Right for Standing", "under one lifetime limit",
                   "Thrift, Yield, Safer mining or", "Safer mining guides the", "work underground."))
        show("20-work-order-steward-link", "d", wait=45, page="MANUAL", leaf=0, cursor=1)
        show("20-work-order-steward", "a", wait=55, page="MANUAL", text=("Steward", "severity"))
        show("20-work-order-steward-return", "b", wait=45, page="MANUAL", leaf=0, cursor=1)
        pad.return_to("20-work-order-steward-link", "20-work-order-steward-return", pixels=True)
        show("21-work-order-guide-page-two", "ddddd", wait=45, page="MANUAL", leaf=1, cursor=0,
             text=("FIELD NOTES 2 / 3", "permanent works, open Service", "and patrols at the holding",
                   "press Right.", "The House pays for work", "keeps $12"))
        show("21-work-order-hands-link", "ddddddd", wait=45, page="MANUAL", leaf=1, cursor=7,
             text=("keeps $12. Hire hands",))
        show("22-work-order-guide-no-horizontal-turn", "r", wait=45, page="MANUAL", leaf=1, cursor=7)
        pad.return_to("21-work-order-hands-link", "22-work-order-guide-no-horizontal-turn", pixels=True)
        show("23-work-order-hands", "a", wait=55, page="MANUAL", text=("Mine hands", "Hiring"))
        show("24-work-order-guide-return", "b", wait=45, page="MANUAL", leaf=1, cursor=7)
        pad.return_to("21-work-order-hands-link", "24-work-order-guide-return", pixels=True)
        show("24-work-order-guide-page-three", "ddddd", wait=45, page="MANUAL", leaf=2, cursor=0,
             text=("FIELD NOTES 3 / 3", "Completed work stays."))
        show("25-work-order-ledger-return", "b", wait=45, page="ORDERS", cursor=0)
        pad.return_to("19-work-order-ledger", "25-work-order-ledger-return", pixels=True)
        show("26-steward-plans-return", "b", wait=45, page="PLANS", tab=0, cursor=5)
        pad.return_to("18-work-order-row", "26-steward-plans-return", pixels=True)
    show("27-works-return", "b", wait=45, page="WORKS", cursor=0)
    show("28-mine-books-return", "b", wait=45, page="MINE", cursor=0)

    show("30-mine-status-row", "ddddddd", page="MINE", cursor=7)
    show("31-status", "a", wait=55, page="MINE", cursor=0,
         text=("Mine status", "Mine till $28", "Field payroll $8", "Expense line $8",
               "Cash above the line $20", "House cash $27", "Ore reserve 55 at shift 2",
               "Ichor 2", "Steward Inez Shaw"))
    show("32-status-no-horizontal-tabs", "rrr", wait=45, page="MINE", cursor=0)
    pad.return_to("31-status", "32-status-no-horizontal-tabs")
    show("33-field-cost-link", "dddddddddd", wait=40, page="MINE", cursor=10)
    show("34-field-cost-note", "a", wait=55, page="MANUAL", text=("Field order costs", "starts at $2"))
    show("35-status-cost-return", "b", wait=45, page="MINE", cursor=10)
    pad.return_to("33-field-cost-link", "35-status-cost-return")
    show("36-status-steward", "ua", wait=55, page="MANUAL", text=("Steward",))
    show("37-status-steward-return", "b", wait=45, page="MINE", cursor=9)
    show("38-mine-status-row-return", "b", wait=45, page="MINE", cursor=7)
    pad.return_to("30-mine-status-row", "38-mine-status-row-return")
    show("39-statement", "uua", wait=55, page="REPORT", cursor=0,
         text=("Filed shift 2", "Report age 0 shifts", "Mine till $28", "Ore under drills 55"))
    show("40-accounts", "a", wait=50, page="REPORT", cursor=0,
         text=(("Details", "Filed ore sold 2", "Filed shift gross $10", "Filed shift costs $5", "Net gain $5")
               if pad.build_number == 1 else
               ("Details", "Filed ore sold 2", "Reported sales $10", "Reported costs $5", "Net gain $5")))
    show("41-report-age-link", "d", wait=40, page="REPORT", cursor=1)
    show("42-mail-note", "a", wait=50, page="MANUAL", text=("Mail", "older report"))
    show("43-report-age-return", "b", wait=45, page="REPORT", cursor=1)
    pad.return_to("41-report-age-link", "43-report-age-return")
    show("44-statement-return", "b", wait=45, page="REPORT", cursor=0)
    pad.return_to("39-statement", "44-statement-return")
    show("44-sheet-direct", "dda", wait=55, page="SHEET", tab=0,
         text=("Mine lease", "At the site"))
    show("44-sheet-return", "b", wait=45, page="REPORT", cursor=2, leaf=0,
         text=("Mine sheet", "Filed shift 2"))
    show("45-house-record-reading", "da", wait=55, page="REPORT", cursor=0, leaf=1,
         text=("Current shift 2", "No mail in transit"))
    show("46-shift-clock", "a", wait=50, page="MANUAL", cursor=0,
         text=("Shift clock", "one quarter every 16 mine"))
    show("47-shift-quarter-link", "d", wait=40, page="MANUAL", cursor=1)
    show("48-quarter-note", "a", wait=50, page="MANUAL", text=("Order quarters", "ring the"))
    show("49-quarter-return", "b", wait=45, page="MANUAL", cursor=1)
    pad.return_to("47-shift-quarter-link", "49-quarter-return", pixels=True)
    show("50-house-record-detail-return", "b", wait=45, page="REPORT", cursor=0, leaf=1,
         text=("Details", "Current shift 2"))
    show("50-house-record-return", "b", wait=45, page="REPORT", cursor=0, leaf=1,
         text=("Read the statement", "Current shift 2"))
    show("50-mine-books-from-statement", "b", wait=45, page="MINE", cursor=5)
    show("51-mine-sheet", "da", wait=55, page="SHEET", tab=0, text=("Mine lease", "At the site"))
    show("52-worksheet-tab", "r", wait=42, page="SHEET", tab=1,
         text=(("Last statement", "Units this shift 2", "Costs this shift $5")
               if pad.build_number == 1 else
               ("Last statement", "Reported units 2", "Reported costs $5")))
    show("53-risk-tab", "r", wait=42, page="SHEET", tab=2, text=("Incident forecast",))
    show("54-orders-tab", "r", wait=42, page="SHEET", tab=3, text=("Survey and order work",))
    show("55-mine-sheet-back", "b", wait=45, page="MINE", cursor=6)
    pad.holds("06-mine-works", "55-mine-sheet-back")

    lift, drill = (10, 4), (7, 8)
    show("56-enter-mine", "uuuua", wait=55, cell=lift)
    show("57-journal", "s", wait=55, page="GUIDE", tab=0, cursor=0,
         text=("Journal", "Saved 2", "Illustrated Codex"))
    show("63-codex", "dddda", wait=55, page="CODEX", cursor=0,
         text=("Field Codex", "Mine works", "Threats"))
    show("67-codex-mine-works-row", "dddd", wait=35, page="CODEX", cursor=4)
    show("68-codex-work", "a", wait=55, page="CODEX", cursor=0, text=("Mine works", "Placement"))
    show("69-codex-shaft-row", "d", wait=35, page="CODEX", cursor=1, text=("Shaft",))
    show("70-codex-gallery-row", "d", wait=35, page="CODEX", cursor=2, text=("Gallery",))
    show("71-codex-work-back", "b", wait=45, page="CODEX", cursor=4)
    pad.return_to("67-codex-mine-works-row", "71-codex-work-back")
    show("72-codex-threat-row", "dd", wait=35, page="CODEX", cursor=6)
    show("73-codex-threats", "a", wait=55, page="CODEX", cursor=0, text=("Threats", "Cave creatures"))
    show("74-codex-creature-entry", "a", wait=55, page="CODEX", cursor=0,
         text=("Cave creatures", "Choose", "Info and press A."))
    show("75-codex-creature-next-link", "d", wait=35, page="CODEX", cursor=1)
    show("76-codex-creature-back", "b", wait=45, page="CODEX", cursor=0)
    pad.return_to("73-codex-threats", "76-codex-creature-back")
    show("77-codex-threat-back", "b", wait=45, page="CODEX", cursor=6)
    pad.return_to("72-codex-threat-row", "77-codex-threat-back")
    show("78-codex-back", "b", wait=45, page="GUIDE", tab=0, cursor=4)
    pad.holds("57-journal", "78-codex-back")
    show("79-journal-back", "b", wait=45, cell=lift)
    show("80-field-context", "a", wait=55, cell=lift, interaction=CONTEXT,
         focus="MINE COAL ORDERS", text=("LIFT X 10 DEPTH 4", "INSPECT"))
    show("81-lift-back", "b", wait=40, cell=lift)
    for depth in range(5, 11):
        show(f"{depth + 77:02d}-depth-{depth}", "d", cell=(10, depth))
    show("88-aim-drill", "uulll", cell=drill)
    show("89-drill-orders", "a", wait=45, cell=drill, interaction=CONTEXT,
         focus="RELIEVE THIS POST", text=("DRILL X 7 DEPTH 8", "INSPECT CUTTING",
                                         "MINE COAL ORDERS", "STUDY EXTRACTION"))
    show("90-rail-row", "ddddd", wait=35, cell=drill, interaction=CONTEXT, focus="RAIL $4")
    show("91-rail-quote", "a", wait=55, cell=drill, interaction=CONFIRM_SITE,
         text=("PLACE ORDER?", "RAIL $4", "CASH $28 AFTER $24"))
    show("92-rail-cancel", "b", wait=55, cell=drill, interaction=CONTEXT, focus="RAIL $4")
    pad.return_to("90-rail-row", "92-rail-cancel", pixels=True)
    pad.holds("90-rail-row", "92-rail-cancel")
    show("93-drill-lamp-row", "d", wait=35, cell=drill, interaction=CONTEXT, focus="LAMP $3")
    show("93-drill-last-order", "d", wait=35, cell=drill, interaction=CONTEXT, focus="LAMP $3")
    pad.return_to("93-drill-lamp-row", "93-drill-last-order")
    show("93-drill-inspect-focus", "uuuu", wait=35, cell=drill, interaction=CONTEXT,
         focus="INSPECT CUTTING")
    show("94-drill-inspect", "a", wait=55, cell=drill, interaction=INFO,
         text=("HP 12/12", "STAFFED", "IRONSTONE", "GRADE 1", "$5/ORE", "CUTTING", "A [i] CREWS"))
    show("95-drill-inspect-down", "d", wait=35, cell=drill, interaction=INFO)
    pad.return_to("94-drill-inspect", "95-drill-inspect-down")
    show("96-drill-info-read", "a", wait=55, page="MANUAL", cursor=0,
         text=("Staffed machine", "broken drill", "boiler, bunker and"))
    for cursor in range(1, 11):
        title = "staffed-bunker" if cursor == 10 else f"staffed-link-{cursor}"
        show(f"{96 + cursor:02d}-{title}", "d", wait=35, page="MANUAL", cursor=cursor)
    show("107-bunker-note", "a", wait=55, page="MANUAL", text=("Coal bunker", "hold 48 sacks"))
    show("108-bunker-boiler-focus", "d", wait=45, page="MANUAL", cursor=1)
    show("109-boiler-note", "a", wait=55, page="MANUAL", text=("Boiler", "burn time"))
    show("110-nested-select", "e", wait=55, page="DESK", tab=0, cursor=0, text=CORE_GO)
    show("111-nested-back", "b", wait=55, page="MANUAL", text=("Boiler",))
    pad.return_to("109-boiler-note", "111-nested-back", pixels=True)
    show("112-bunker-link-restored", "b", wait=55, page="MANUAL", cursor=1, text=("Coal bunker",))
    pad.return_to("108-bunker-boiler-focus", "112-bunker-link-restored", pixels=True)
    show("113-staffed-link-restored", "b", wait=55, page="MANUAL", cursor=10, text=("Staffed machine",))
    pad.return_to("106-staffed-bunker", "113-staffed-link-restored", pixels=True)
    show("115-drill-inspect-restored", "b", wait=55, cell=drill, interaction=INFO)
    pad.return_to("94-drill-inspect", "115-drill-inspect-restored", pixels=True)
    show("116-staffed-again", "a", wait=55, page="MANUAL", cursor=0, text=("Staffed machine",))
    show("118-drill-note", "a", wait=55, page="MANUAL", cursor=0, text=("Drill", "grade 1"))
    show("119-notes-core", "e", wait=55, page="DESK", tab=0, cursor=0, text=CORE_GO)
    show("120-home", "a", wait=55, page="CABINET", tab=0, text=("The House", "House $27"))
    show("121-home-back-to-core", "b", wait=75, page="DESK", tab=0, cursor=0)
    pad.return_to("119-notes-core", "121-home-back-to-core")
    show("122-core-back-to-drill-note", "b", wait=75, page="MANUAL", text=("Drill",))
    pad.return_to("118-drill-note", "122-core-back-to-drill-note", pixels=True)
    pad.holds("94-drill-inspect", "122-core-back-to-drill-note")


def cavern_watch(pad):
    show = pad.show
    lift, drill, giant = (10, 4), (8, 12), (10, 24)
    pad.resume_checkpoint(66, cavern=True)
    show("c04-enter-mine", "dda", wait=65, cell=lift)
    show("c05-follow-shaft", "dddd", cell=(10, 8))
    show("c06-aim-at-drill", "ddddll", cell=drill)
    show("c07-drill-orders", "a", wait=50, cell=drill, interaction=CONTEXT,
         focus="STAFF THIS POST", text=("DRILL X 8 DEPTH 12", "INSPECT NEEDS A HAND",
                                       "MINE COAL ORDERS"))
    show("c08-drill-return-to-field", "b", wait=45, cell=drill)
    show("c09-scout", "dddddddd", cell=(8, 20))
    show("c10-wait", wait=240, cell=(8, 20))
    show("c11-scout-deeper", "dddddddd", cell=(8, 28))
    show("c12-wait", wait=768, cell=(8, 28))
    show("c21-aim", "uuuurr", cell=giant)
    show("c22-creature-order", "a", wait=35, cell=giant, interaction=CONTEXT,
         focus="SINK $12", text=("SHAFT TIP X 10 DEPTH 24", "INFO GIANT FUNGUS"))
    show("c23-creature-info-row", "d", cell=giant, interaction=CONTEXT,
         focus="INFO GIANT FUNGUS", text=("A READ CARD",))
    witness = pad.lens.snapshot()
    hostile = [enemy for enemy in witness.enemies if enemy["hp"]]
    assert len(hostile) == 1 and hostile[0]["hp"] == 4, hostile
    # The old dispatch readings are no longer a player route. Preserve the
    # live encounter readings from settled cartridge state at the same pause.
    readings = {name: witness.mine[name] for name in ("fuel", "truck_load", "truck_timer", "truck_away")}
    assert readings["fuel"] > 0 and readings["truck_load"] > 0, readings
    pad.observed["c23-creature-info-row"].update(readings=readings, hostiles=hostile)

    plate = ("BESTIARY", "Giant fungus", "Health 4/13", "Hit strength 3", "Shove 1 square", "Page 1 of 2")
    show("c24-giant-fungus", "a", wait=45, page="MANUAL", cursor=2, leaf=0, text=plate)
    show("c25-giant-fungus-no-horizontal-turn", "r", wait=50, page="MANUAL", cursor=2, leaf=0)
    pad.return_to("c24-giant-fungus", "c25-giant-fungus-no-horizontal-turn")
    show("c26-giant-fungus-creature-link", "dd", wait=50, page="MANUAL", cursor=4, leaf=0)
    show("c27-giant-fungus-link", "a", wait=60, page="MANUAL", cursor=0,
         text=("FIELD NOTES", "Mine creature", "Creatures enter the mine"))
    show("c28-return-creature", "b", wait=80, page="MANUAL", cursor=4, leaf=0, text=plate)
    pad.return_to("c26-giant-fungus-creature-link", "c28-return-creature", pixels=True)
    show("c29-return-square", "b", wait=80, cell=giant, interaction=CONTEXT,
         focus="INFO GIANT FUNGUS")
    pad.return_to("c23-creature-info-row", "c29-return-square", pixels=True)
    pad.holds("c22-creature-order", "c29-return-square")
    show("c32-live-info", "a", wait=55, page="MANUAL", cursor=2, leaf=0, text=plate)
    pad.return_to("c24-giant-fungus", "c32-live-info", pixels=True)
    show("c33-page-two", "ddddd", wait=55, page="MANUAL", cursor=0, leaf=1,
         text=("FIELD NOTES 2 / 2", "Giant fungus", "turret hit can interrupt"))
    assert pad.observed["c33-page-two"]["ref"] == pad.observed["c24-giant-fungus"]["ref"]
    show("c34-return-to-square-orders", "b", wait=55, cell=giant, interaction=CONTEXT,
         focus="INFO GIANT FUNGUS")
    pad.return_to("c23-creature-info-row", "c34-return-to-square-orders", pixels=True)
    pad.holds("c22-creature-order", "c34-return-to-square-orders")
    show("c34-return-to-field", "b", wait=55, cell=giant)
    pad.same("c21-aim", "c34-return-to-field", ("page", "cell", "scale", "origin"))

    show("c36-journal", "s", wait=55, page="GUIDE", tab=0, cursor=0,
         text=("Journal", "Saved 66", "Save to cartridge"))
    show("c37-options", "r", wait=55, page="GUIDE", tab=1, cursor=0,
         text=("Options", "Load saved shift", "Start another deed"))
    pad.holds("c36-journal", "c37-options")
    show("c38-journal-back", "b", wait=55, cell=giant)
    pad.return_to("c34-return-to-field", "c38-journal-back")
    live = pad.lens.snapshot().mine
    after_journal = {name: live[name] for name in readings}
    assert after_journal["fuel"] > 0 and after_journal["truck_away"], after_journal
    pad.observed["c38-journal-back"]["readings"] = after_journal
    show("c39-core", "e", wait=55, page="DESK", tab=0, cursor=0, text=CORE_GO)
    show("c40-staff", "r", wait=55, page="DESK", tab=1, cursor=0,
         text=("Company roster", "Hiring hall"))
    show("c41-company-roster", "a", wait=55, page="OFFICERS", cursor=0,
         text=("Inez Shaw Nine Bells", "Retained"))
    show("c43-staff-restored", "b", wait=45, page="DESK", tab=1, cursor=0)
    pad.return_to("c40-staff", "c43-staff-restored")
    show("c44-core-go", "l", wait=45, page="DESK", tab=0, cursor=0, text=CORE_GO)
    show("c45-core-mine-books-row", "dddd", wait=40, page="DESK", tab=0, cursor=4)
    show("c46-mine-books", "a", wait=55, page="MINE", cursor=0, text=("Nine Bells", "Mine status and costs"))
    show("c52-live-status", "ddddddda", wait=55, page="MINE", cursor=0,
         text=("Mine status", "Field payroll $16", "Expense line $16", "Unpaid bills $0"))
    show("c53-mine-books-restored", "b", wait=55, page="MINE", cursor=7)
    show("c54-core-go-restored", "b", wait=55, page="DESK", tab=0, cursor=4, text=CORE_GO)
    pad.return_to("c45-core-mine-books-row", "c54-core-go-restored")
    show("c47-core-work", "rr", wait=55, page="DESK", tab=2, cursor=0,
         text=("Crew and stations", "Coal orders", "Plans and budget", "Service and patrols"))
    show("c48-crew-and-stations-row", "ddd", wait=40, page="DESK", tab=2, cursor=3)
    show("c49-crew", "a", wait=55, page="CREWS", tab=0, cursor=0,
         text=("Hands 4 Idle 0", "Vacant 2", "Field payroll $16"))
    show("c50-stations", "r", wait=55, page="CREWS", tab=1, cursor=0,
         text=("Drill 7,8 Vacant", "Drill 12,8 Posted", "Tower 9,12 Posted"))
    show("c51-register-back", "b", wait=55, page="DESK", tab=2, cursor=3)
    pad.return_to("c48-crew-and-stations-row", "c51-register-back", pixels=True)
    show("c55-coal-orders", "da", wait=55, page="SUPPLY", tab=0, cursor=0,
         text=("Bunker register", "Coal reserve 28/48", "A sack costs $2"))
    show("c55-coal-price-caps", "r", wait=55, page="SUPPLY", tab=1, cursor=0,
         text=("Manual orders only", "Up to $4 per sack"))
    show("c55-coal-orders-tab-restored", "l", wait=55, page="SUPPLY", tab=0, cursor=0)
    pad.return_to("c55-coal-orders", "c55-coal-orders-tab-restored")
    show("c55-coal-order-details", "a", wait=55, page="SUPPLY", cursor=0, text=("Details",))
    show("c55-bunker-guide", "a", wait=55, page="MANUAL", cursor=0, text=("Coal bunker",))
    show("c55-boiler-guide", "da", wait=55, page="MANUAL", cursor=0, text=("Boiler", "burn time"))
    show("c55-fuel-note", "dddddddda", wait=55, page="MANUAL", cursor=0, text=("Fuel", "32 field ticks"))
    show("c56-fuel-bunker-link", "d", wait=45, page="MANUAL", cursor=1)
    show("c57-fuel-link", "a", wait=55, page="MANUAL", cursor=0, text=("Coal bunker", "hold 48 sacks"))
    show("c58-bunker-page-two", "ddd", wait=55, page="MANUAL", cursor=0, leaf=1,
         text=("Coal bunker", "Read the bunker before sending"))
    show("c59-bunker-page-two-link", "d", wait=55, page="MANUAL", cursor=1, leaf=1)
    show("c60-core-from-help", "e", wait=55, page="DESK", tab=0, cursor=0, text=CORE_GO)
    show("c61-home", "a", wait=55, page="CABINET", tab=0, cursor=0, text=("The House", "House $274"))
    pad.holds("c39-core", "c61-home")


def portrait_check(plain_note, bestiary_lcd, article_lcd):
    """Use the plate-only colors as a mask and look for ink in its footprint."""
    plain = plain_note.crop(PORTRAIT_BOUNDS)
    plate = bestiary_lcd.crop(PORTRAIT_BOUNDS)
    article = article_lcd.crop(PORTRAIT_BOUNDS)
    plain_colors = {color: count for count, color in plain.getcolors()}
    background = max(plain_colors, key=plain_colors.get)
    note_ink = plain_colors.keys() - {background}
    portrait_colors = {color for _, color in plate.getcolors()} - plain_colors.keys()
    masked = [article.getpixel((x, y)) for y in range(plate.height) for x in range(plate.width)
              if plate.getpixel((x, y)) in portrait_colors]
    leaked = sum(count for count, color in article.getcolors() if color in portrait_colors)
    reclaimed_ink = sum(color in note_ink for color in masked)
    return {
        "bounds": PORTRAIT_BOUNDS,
        "portrait_pixels": len(masked),
        "leaked_portrait_pixels": leaked,
        "article_ink_pixels": reclaimed_ink,
        "passed": len(masked) >= 500 and leaked == 0 and reclaimed_ink > 0,
    }


def capture_journey(rom, out, checkpoint, route):
    journal = CHECKPOINTS / f"{checkpoint}.sav"
    before = digest(journal)
    pad = Pad(out / checkpoint, rom, journal)
    try:
        route(pad)
    finally:
        pad.p.stop(save=False)
    assert digest(journal) == before, f"Checkpoint changed during replay: {journal}"
    return pad.lcd, {"checkpoint_sha256": before, "controller": pad.controller,
                     "observed": pad.observed, "return_checks": pad.checks}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="linked GBC with its adjacent .noi")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    symbols = args.rom.with_suffix(".noi")
    if not symbols.is_file():
        parser.error(f"missing linked cartridge symbols: {symbols}")
    rom_before = digest(args.rom)
    symbols_before = digest(symbols)
    spare, spare_trace = capture_journey(args.rom, args.out, "a-spare-hand", spare_hand)
    cavern, cavern_trace = capture_journey(args.rom, args.out, "the-cavern-watch", cavern_watch)
    assert digest(args.rom) == rom_before, f"ROM changed during replay: {args.rom}"
    assert digest(symbols) == symbols_before, f"Symbols changed during replay: {symbols}"
    plain = spare["96-drill-info-read"]
    portrait_checks = {
        "cave_creature_article": portrait_check(plain, cavern["c24-giant-fungus"],
                                                cavern["c27-giant-fungus-link"]),
        "giant_fungus_page_two": portrait_check(plain, cavern["c32-live-info"],
                                                cavern["c33-page-two"]),
    }
    manifest = {
        "rom_sha256": rom_before,
        "symbols_sha256": symbols_before,
        "pad_timing": {"press_frames": PRESS_FRAMES, "release_frames": RELEASE_FRAMES},
        "a-spare-hand": spare_trace,
        "the-cavern-watch": cavern_trace,
        "portrait_checks": portrait_checks,
    }
    manifest_path = args.out / "replay.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(manifest_path)
    failed = [name for name, result in portrait_checks.items() if not result["passed"]]
    if failed:
        print(f"Portrait clearing checks failed: {', '.join(failed)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
