#!/usr/bin/env python3
"""Follow live patent captions and purchase terms using the Game Boy pad."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

from PIL import ImageChops


sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
MINE = ROOT / "mine"
sys.path[:0] = [str(path) for path in (MINE / "campaign", MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, Run, TABLE  # noqa: E402


JOURNAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-house-patent.sav"
INFO = "\x87"
TAB_LABELS = ["Eng", "Wks", "Ind", "Cap", "Svc", "State"]
BRASS, GILT, PLUM = (232, 160, 80), (248, 224, 176), (104, 64, 80)
# Packed MenuCanvas from menu/layout.h.
LINK_X, LINK_WIDTH, TAB_WIDTH, TAB_X = 84, 96, 308, 314
TOP, FOCUS, TAB_TEXT, TABS_Y = 321, 72, 188, 320
MENU_STATE = {"offset": 136, "details": 137, "paint": 138, "tab_wave": 140}
POSITION = ("ref", "tab", "leaf", "leaves", "cursor", "choices", "depth", "start", "bar")


def digest(data):
    return sha256(data).hexdigest()


class PatentReplay(Run):
    def __init__(self, out, journal, rom, report):
        super().__init__(out, journal, rom=rom)
        self.report = report
        self.baseline = None

    def ready(self):
        return self.settled() and not self.u("first")

    def settle(self, expected):
        stable = 0
        for _ in range(480):
            self.advance(1)
            stable = stable + 1 if self.ready() and not self.menu_byte("tab_wave") else 0
            if stable == 10:
                self.check(expected)
                if self.baseline is not None:
                    assert self.account() == self.baseline, (expected, self.baseline, self.account())
                return
        raise AssertionError(("pad input did not settle", expected, self.dump()))

    def send(self, button, hold=4):
        frame = self.p.frame_count
        self.report["inputs"].append(dict(frame=frame, key=button, held_frames=hold,
                                          page=self.page, tab=self.u("tab"),
                                          wave=self.menu_byte("tab_wave")))
        self.buttons.append((frame, button))
        self.p.button(button, delay=hold)

    def tap(self, button, expected=None, hold=4):
        self.send(button, hold)
        self.advance(hold + 1)
        self.settle(expected or self.page)

    def focus(self, opcode, arg=None, row=None):
        if isinstance(opcode, str):
            opcode = E[opcode]
        targets = [i for i, (op, param) in enumerate(self.options())
                   if op == opcode and (arg is None or arg == param)
                   and (row is None or row == self.u("row", i))]
        assert len(targets) == 1, (opcode, arg, row, self.dump())
        target = targets[0]
        folio = self.u("tab"), self.u("leaf")
        while self.u("cursor") != target:
            old = self.u("cursor")
            direction = 1 if old < target else -1
            self.tap("down" if direction == 1 else "up", self.page)
            assert self.u("cursor") == old + direction, self.dump()
            assert (self.u("tab"), self.u("leaf")) == folio and not self.menu_byte("tab_wave"), self.dump()

    def choose(self, opcode, expected, arg=None, row=None):
        self.focus(opcode, arg, row)
        self.tap("a", expected)

    def line(self, row):
        start = self.s["_album"] + TABLE["Album"]["line"][0] + 40 * row
        return bytes(self.m[2, start:start + 40]).split(b"\0", 1)[0].decode("latin-1")

    def menu_byte(self, key):
        return self.m[2, self.s["_menu_state"] + MENU_STATE[key]]

    def canvas_bytes(self, offset, size):
        start = self.s["_album"] + TABLE["Album"]["printed"][0]
        return bytes(self.m[2, start + offset:start + offset + size])

    def canvas_byte(self, offset, index=0):
        return self.canvas_bytes(offset + index, 1)[0]

    def account(self):
        hours = self.s["_realm"] + TABLE["Realm"]["hours"][0]
        ranks = [self.read("Hours", hours, "science", i) for i in range(E["HX_TOTAL"])]
        sram = bytes(self.m[0, 0xa000:0xbfff] + [self.m[0, 0xbfff]])
        return {**{k: self.r(k) for k in ("cash", "turn", "research")},
                "quarter": self.read("Hours", hours, "quarter"),
                "ranks": ranks, "journal_sha256": digest(sram)}

    def position(self):
        state = {k: self.u(k) for k in POSITION}
        cursor = state["cursor"]
        paint = self.menu_byte("paint")
        options = self.options()
        state.update(page=self.page, offset=self.menu_byte("offset"), details=self.menu_byte("details"),
                     paint=paint, art=self.u("art"), selected=options[cursor] if options else None,
                     row=self.u("row", cursor),
                     selected_text=self.line(self.u("row", cursor)), footer=self.line(17))
        if state["bar"]:
            state["scrollbar"] = [self.u(k) for k in ("first_row", "scroll", "marker")]
        if paint in (1, 5) and options:
            top, focus = self.canvas_byte(TOP), self.canvas_byte(FOCUS, cursor)
            assert state["start"] <= top <= focus < 17, (top, focus, state)
            state.update(top=top, focus=focus)
        elif paint == 2:
            state["link_span"] = [self.canvas_byte(offset, cursor) for offset in (LINK_X, LINK_WIDTH)]
        return state

    def witness(self, label):
        state = self.position()
        image = self.p.screen.image.convert("RGB")
        name = f"{label}.png"
        image.save(self.out / name)
        self.report["captures"][label] = dict(frame=self.p.frame_count, lcd=name, position=state,
                                              lines=[self.line(y) for y in range(18)])
        return state, image

    def back(self, label, before):
        expected, old_image = before
        self.tap("b", expected["page"])
        actual, image = self.witness(label)
        assert actual == expected, (label, expected, actual)
        # The list's illustration can animate while a nested page is open.
        top = actual["start"] * 8 if actual["paint"] == 1 else 0
        box = (0, top, 160, 144)
        delta = ImageChops.difference(old_image.crop(box), image.crop(box)).getbbox()
        self.report["returns"][label] = dict(compared_lcd=box, difference=delta)
        assert delta is None, (label, "restored LCD differs", delta)

    def tab_shape(self, image, y, active):
        left = self.canvas_byte(TAB_X, active)
        end = left + self.canvas_byte(TAB_WIDTH, active)
        assert image.getpixel((left + 2, y)) != GILT, ("left tab corner", active, y)
        assert image.getpixel((left + 3, y)) == GILT, ("tab top starts", active, y)
        assert image.getpixel((end - 5, y)) == GILT, ("tab top ends", active, y)
        assert image.getpixel((end - 4, y)) != GILT, ("right tab corner", active, y)
        assert image.getpixel((left, y + 12)) == BRASS, ("active tab fill", active, y)
        for tab in range(self.u("tabs")):
            if tab != active:
                x = self.canvas_byte(TAB_X, tab)
                assert image.getpixel((x, y + 4)) == PLUM, ("inactive tab fill", tab, y)
        return left, end

    def tab_motion(self):
        assert self.u("tabs") == 6 and self.u("tab") == 0, self.dump()
        labels = [self.canvas_bytes(TAB_TEXT + 20 * i, 20).split(b"\0")[0].decode("ascii") for i in range(6)]
        assert labels == TAB_LABELS, self.dump()
        y = 8 * self.canvas_byte(TABS_Y)
        box = (0, y, 160, y + 16)
        _, engineering = self.witness("engineering-tab")
        self.tab_shape(engineering, y, 0)
        start = self.p.frame_count
        self.send("right")
        frames = []
        for _ in range(100):
            self.advance(1)
            if self.ready() and self.u("tab") == 1:
                wave = self.menu_byte("tab_wave")
                if not wave:
                    break
                frames.append((self.p.frame_count, wave, self.p.screen.image.convert("RGB")))
        self.settle("SCIENCE")
        assert self.u("tab") == 1 and self.u("cursor") == 0, self.dump()
        _, settled = self.witness("workings-settled")
        left, end = self.tab_shape(settled, y, 1)
        stages = []
        seen = set()
        for frame, wave, image in frames:
            strip = image.crop(box)
            delta = ImageChops.difference(strip, settled.crop(box)).getbbox()
            inset = next((n for n in range(3) if image.getpixel((left + 4, y + n)) == GILT), None)
            if delta and inset in (1, 2) and inset not in seen:
                assert left <= delta[0] < delta[2] <= end, (frame, delta)
                name = f"workings-frame-{frame - start}.png"
                image.save(self.out / name)
                stages.append(dict(lcd=name, frame=frame, wave=wave, top_inset=inset, difference=delta))
                seen.add(inset)
        assert [stage["top_inset"] for stage in stages] == [2, 1], ("missing tab rise stages", stages)
        self.report["tab_animation"] = dict(strip=box, stages=stages)

        # Send the next pad edge on the first settled-layout frame of each wave.
        for key, tab in (("left", 0), ("right", 1), ("left", 0)):
            self.send(key)
            for _ in range(100):
                self.advance(1)
                if self.ready() and self.u("tab") == tab and self.menu_byte("tab_wave"):
                    break
            else:
                raise AssertionError((key, tab, self.dump()))
        self.tap("down", "SCIENCE")
        assert (self.u("tab"), self.u("leaf"), self.u("cursor")) == (0, 0, 1), self.dump()

        # A vertical move on the now-settled tab leaves all of its pixels in place.
        self.send("up")
        tab_pixels = engineering.crop(box).tobytes()
        for _ in range(20):
            self.advance(1)
            assert not self.menu_byte("tab_wave"), ("vertical tab wave", self.dump())
            assert self.p.screen.image.convert("RGB").crop(box).tobytes() == tab_pixels, (
                "vertical move altered the tab strip", self.dump())
        self.settle("SCIENCE")
        assert (self.u("tab"), self.u("leaf"), self.u("cursor")) == (0, 0, 0), self.dump()

    def follow_manual(self, label, ref, row, title):
        self.focus("PG_MANUAL", ref, row)
        original = self.witness(f"{label}-selected")
        self.tap("a", "MANUAL")
        assert self.u("ref") == ref and self.line(1) == title, (label, self.dump())
        self.witness(f"{label}-opened")
        self.back(f"{label}-returned", original)

    def replay(self, ids):
        self.tap("start", "RESUME")
        self.tap("a", "TOWN")

        self.baseline = self.report["account_before"] = self.account()
        self.tap("select", "DESK")
        self.tap("right", "DESK")
        self.tap("right", "DESK")
        self.choose("PG_SCIENCE", "SCIENCE")
        self.tab_motion()
        armour = E["HX_ARMOUR"]
        haulage = E["HX_HAULAGE"]
        armour_term = ids["HI_TECH_BASE"] + armour
        haulage_term = ids["HI_TECH_BASE"] + haulage

        self.focus("PG_TECHNIQUE", armour)
        science = self.witness("armour-list-selected")
        self.tap("a", "TECHNIQUE")
        armour_sheet = self.witness("armour-sheet")
        assert self.u("ref") == armour and self.find("PG_TECHNIQUE", haulage) is not None, self.dump()
        assert self.find(E["OP_REVIEW"] + E["ACT_RESEARCH"]) is None, self.dump()
        self.choose("OP_READ", "TECHNIQUE")
        self.focus("PG_MANUAL", haulage_term)
        inline_prerequisite = self.witness("armour-details-prerequisite-selected")
        self.tap("a", "MANUAL")
        assert self.u("ref") == haulage_term and self.line(1) == "Haulage", self.dump()
        self.witness("armour-details-prerequisite-opened")
        self.back("armour-details-prerequisite-returned", inline_prerequisite)

        row = next(y for y in range(17) if self.line(y) == INFO + "Study notes")
        self.focus("PG_MANUAL", armour_term, row)
        details = self.witness("armour-study-notes-selected")
        self.tap("a", "MANUAL")
        assert self.u("ref") == armour_term and self.line(1) == "Armour", self.dump()
        assert self.line(2) == INFO + "Rank 0/5    Next $28"
        assert self.line(15) == "Requires " + INFO + "Haulage rank 1"
        self.follow_manual("rank", ids["HI_TECH"], 2, "Patent level")
        self.follow_manual("prerequisite-first-folio", haulage_term, 15, "Haulage")
        self.tap("down", "MANUAL")
        assert self.u("leaf") == 1 and self.u("bar"), self.dump()
        self.follow_manual("prerequisite-second-folio", haulage_term, 15, "Haulage")
        self.back("study-notes-returned", details)
        self.back("details-returned", armour_sheet)
        self.back("armour-list-returned", science)

        self.choose("PG_TECHNIQUE", "TECHNIQUE", haulage)
        self.focus(E["OP_REVIEW"] + E["ACT_RESEARCH"], haulage)
        quote_command = self.witness("purchase-review-selected")
        assert quote_command[0]["footer"].startswith("A Review"), self.dump()
        self.tap("a", "CONFIRM")
        assert (self.u("code"), self.u("arg")) == (E["ACT_RESEARCH"], haulage), self.dump()
        quote = self.witness("purchase-quote-opened")
        assert "B Cancel" in quote[0]["footer"], self.dump()
        quote_lines = {" ".join(self.line(y).split()) for y in range(17)}
        assert {"House pays $18", "House after fee $21", "Time 1/4 shift"} <= quote_lines, self.dump()
        self.back("purchase-quote-canceled", quote_command)
        self.report["account_after_cancel"] = self.account()

        self.tap("a", "CONFIRM", hold=45)
        self.focus("OP_ACCEPT")
        self.witness("purchase-signature-selected")
        before, self.baseline = self.baseline, None
        self.tap("a", "NEWS", hold=45)
        self.witness("purchase-receipt")
        expected = {**before, "cash": before["cash"] - 18, "quarter": before["quarter"] + 1,
                    "ranks": before["ranks"][:]}
        expected["ranks"][haulage] += 1
        self.report["account_after_purchase"] = self.account()
        assert self.report["account_after_purchase"] == expected, (expected, self.account())
        receipt = {" ".join(self.line(y).split()) for y in range(17)}
        assert {"New rank 1", "House paid $18"} <= receipt, self.dump()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="Linked Hours ROM with adjacent .noi")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    args.rom = args.rom.resolve()
    symbols = args.rom.with_suffix(".noi")
    journal = JOURNAL.read_bytes()
    manifest = args.rom.parent / "menu/reader.json"
    ids = json.loads(manifest.read_text())["ids"]
    report = dict(rom=args.rom.name, rom_sha256=digest(args.rom.read_bytes()),
                  symbols_sha256=digest(symbols.read_bytes()), reader_sha256=digest(manifest.read_bytes()),
                  checkpoint=JOURNAL.name, checkpoint_sha256=digest(journal),
                  pyboy=version("pyboy"), inputs=[], captures={}, returns={})
    game = PatentReplay(args.out, journal, args.rom, report)
    try:
        game.replay(ids)
    except AssertionError as error:
        report["failure"] = str(error) or repr(game.dump())
        game.p.screen.image.save(game.out / "failure.png")
        print(report["failure"], file=sys.stderr)
    finally:
        game.p.stop(save=False)
    report["passed"] = "failure" not in report
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    if not report["passed"]:
        raise SystemExit(1)
    print(f"Patent captions, tab motion, canceled quote and signed purchase passed in {args.out}")


if __name__ == "__main__":
    main()
