"""Record controller actions and unmodified LCD frames from the linked cartridge."""

from collections import defaultdict
import json
from importlib.util import module_from_spec, spec_from_file_location
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
sys.path[:0] = [str(REPO / folder) for folder in ("mine/campaign", "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

import deep_test as deep
from native import ore_stock
from playtest import E, Run, TABLE, intro, journal_records

opening_spec = spec_from_file_location("opening_replay", REPO / "acceptance/undertaking-hours/opening/replay.py")
opening = module_from_spec(opening_spec)
opening_spec.loader.exec_module(opening)


class Game(deep.Deep):
    def __init__(self, out, rom, ram=None):
        Run.__init__(self, out, ram=ram, rom=rom)
        deep.ROM = rom
        self.lens = deep.Lens(self)
        self.orders = []
        self.checkpoints = {}
        self.steps = []
        self.saved = {}
        self.hours_base = self.s["_realm"] + TABLE["Realm"]["hours"][0]

    def press(self, button):
        self.buttons.append((self.p.frame_count, button))
        self.p.button(button, delay=4)

    def tip(self):
        return any("Tips off" in line for line in self.lines())

    def key(self, button, expected=None, allow_error=False):
        before = dict(frame=self.p.frame_count, button=button,
                      page=self.page, selected=self.selected())
        self.press(button)
        if expected == "field":
            self.advance(12)
            self.wait(self.settled_mine, 240)
        else:
            self.advance(48)
            for _ in range(6):
                self.wait(lambda: self.settled() or self.tip(), 800)
                self.advance(4)
                if not self.tip():
                    break
                self.mark(f"quill-{self.p.frame_count}")
                self.press("a")
                self.advance(48)
            if expected:
                self.check(expected)
            assert allow_error or self.page != "BAD", self.dump()
        self.steps.append(dict(before, after=self.page))

    def labels(self):
        if not self.settled():
            return []
        lines = self.lines()
        return [lines[self.u("row", i)] for i in range(self.u("choices"))]

    def selected(self):
        labels = self.labels()
        return labels[self.u("cursor")] if labels else ""

    def choose(self, label, expected=None, press=True):
        for _ in range(40):
            labels = self.labels()
            target = next((i for i, text in enumerate(labels) if text.startswith(label)), None)
            if target is not None:
                while self.u("cursor") != target:
                    self.key("up" if self.u("cursor") > target else "down", self.page)
                if press:
                    self.key("a", expected)
                return
            if not labels or self.u("leaf")+1 >= self.u("leaves"):
                break
            self.leaf(self.u("leaf")+1)
        raise AssertionError((label, self.dump()))

    def credit(self, name):
        return self.read("Hours", self.hours_base, name)

    def stamp(self):
        return (self.r("turn"), self.credit("quarter"), self.r("cash"),
                self.r("seed"), self.r("where"))

    def backup(self, name):
        # PyBoy's banked slice excludes its end. Include the last byte explicitly.
        battery = bytes(self.m[0, 0xA000:0xBFFF] + [self.m[0, 0xBFFF]])
        records = journal_records(battery)
        assert any(record["turn"] == self.r("turn") for record in records), records
        self.saved[name] = battery

    def mark(self, name):
        self.capture(name)
        row = opening.observe(self, self.lens)
        field = self.lens.snapshot()
        row.update(seed=f'{self.r("seed"):04X}', clock=self.r("clock"),
                   ending=self.r("ending"), resolve=self.r("strength"),
                   elected=self.r("victory"), where=self.r("where"),
                   inventory=[self.r("inventory", i) for i in range(7)],
                   votes=[self.r("votes", i) for i in range(E["WARDS"])],
                   reticle=[field.ui["x"], field.ui["y"]],
                   hands=self.read("HoursCrew", self.hours_base+TABLE["Hours"]["crew"][0], "hands"),
                   east_face=ore_stock(self.lens.topology(), 12, 8),
                   frame=self.p.frame_count, selected=self.selected(),
                   sha256=self.captures[name]["sha256"])
        if not row.get("text") and self.page=="opening-0" and self.m[self.ui+4] == 2:
            row["text"] = self.lens.menu_text()
        self.checkpoints[name] = row
        print(f'{self.out.name} {name:<33} {self.page:>12} {row["shift"]:2}.{row["quarter"]} cash {row["house_cash"]:3}', flush=True)

    def boot(self):
        timeline = defaultdict(list)
        opening = json.loads((HERE / "opening.json").read_text())
        for name, frame in opening["lcd"].items():
            timeline[frame].append(("capture", name))
        for frame, button in opening["pad"]:
            timeline[frame].append(("button", button))
        timeline[opening["end"]]
        for frame, actions in sorted(timeline.items()):
            self.advance(frame - self.p.frame_count)
            for kind, value in actions:
                if kind == "capture":
                    self.mark(value)
                else:
                    self.press(value)
        assert self.r("seed") == 0x51A7 and self.r("tutor", 0) == 1
        assert self.checkpoints["first-sale"]["sold"] == 6

    def resume(self):
        self.mark("title")
        self.key("a", "RESUME")
        self.mark("resume-menu")
        self.choose("Resume the House", "MINE")
        self.mark("nine-bells-resumed")
        assert self.r("tutor", 0) == 1

    def journal(self):
        self.key("start","GUIDE")
        self.mark("save-menu")
        self.choose("Save to cartridge","FILE")
        self.mark("signed-and-sealed")

    def buy_small(self, tag):
        self.choose("Buy coal x4","CONFIRM")
        self.mark(tag+"-quote")
        self.choose("Sign","NEWS")
        self.mark(tag+"-receipt")
        self.key("b","SUPPLY")

    def pit_books(self):
        self.key("select","DESK")
        self.tab(0)
        self.choose("Here   Nine Bells","MINE")
