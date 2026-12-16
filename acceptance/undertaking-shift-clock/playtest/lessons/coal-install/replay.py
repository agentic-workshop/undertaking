#!/usr/bin/env python3
"""Reproduce the six coal installation LCDs and the save-before-town branch."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from shutil import copyfile
import sys

HERE = Path(__file__).resolve().parent
ACCEPTANCE = HERE.parents[3]
FIRST_SHIFT = HERE.parents[1] / "first-shift"
sys.path.insert(0, str(FIRST_SHIFT))
from driver import E, Game, TABLE, deep, ore_stock
from native import INFO

DEFAULT_ROM = HERE.parents[2] / "release" / "undertaking.gbc"
STARTER = ACCEPTANCE / "undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav"
QUALIFIED = HERE / "qualified.json"
INSTALL_FRAMES = ("fuel-quote", "work-on-file", "fuel-progress-1", "work-finished", "hew-receipt")
FIELD_FRAME = "coal-face-at-3x"


class CoalInstallation(Game):
    @property
    def plan(self):
        base = self.hours_base + TABLE["Hours"]["plan"][0]
        return {key: self.read("HoursPlanData", base, key) for key in
                ("mode", "result", "spent", "budget", "target_x", "target_y")}

    @property
    def seam(self):
        return ore_stock(self.lens.topology(), 8, 12)

    def record(self, label):
        self.mark(label)
        state = self.checkpoints[label]
        state["coal_face"] = self.seam
        state["plan"] = self.plan
        return state

    def has(self, *terms):
        lines = [" ".join(line.split()) for line in self.lines()]
        assert all(any(term in line for line in lines) for term in terms), (terms, self.dump())

    def works(self, choice, page):
        self.key("select", "DESK")
        self.tab(2)
        if self.u("leaf"):
            self.leaf(0)
        self.choose(choice, page)

    def install(self):
        self.resume()
        initial = self.record("starter")
        assert self.r("seed") == 0x51A7 and self.plan["mode"] == 0
        assert (initial["shift"], initial["quarter"], initial["house_cash"],
                initial["pit_cash"], initial["coal"], initial["hands"]) == (2, 0, 27, 28, 10, 2)
        self.choose("Hands, rigs and coal", "CREWS")
        self.has("Idle 1")
        self.key("b", "MINE")
        self.choose("Mine works", "WORKS")
        self.choose("Survey and work orders", "PLANS")
        self.choose("Fuel  /  find coal", "CONFIRM")
        self.has("Sink shaft", "First job $8", "Whole survey $31", "$80",
                 "$12 House, $28 pit", "Time 1/4")
        self.record("fuel-quote")
        self.choose("Sign", "NEWS")
        self.choose("Read the work order", "ORDERS")
        self.has("Survey due next shift", "House spent $0 of $80")
        signed = self.record("work-on-file")
        assert (signed["shift"], signed["quarter"], signed["house_cash"], self.plan["spent"]) == (2, 1, 27, 0)
        self.works("Run the works", "SHIFT")

        expected = [
            ("Sink shaft", 8, 30, 8),
            ("Cut gallery", 10, 39, 6),
            ("Hang lamp", 13, 47, 4),
            ("Lay rails", 17, 54, 2),
            ("Cut gallery", 19, 63, 0),
            ("Fit drill", 31, 58, 1),
        ]
        for index, (job, spent, cash, bunker) in enumerate(expected, 1):
            self.choose("Work a gang", "SHIFT")
            self.works("Works orders", "ORDERS")
            self.has(f"Last {job}", "Column 8 Depth 12", f"House spent ${spent} of $80")
            label = "work-finished" if index == len(expected) else f"fuel-progress-{index}"
            state = self.record(label)
            assert (state["shift"], state["quarter"], state["house_cash"], state["coal"],
                    state["plan"]["spent"]) == (2 + index, 1, cash, bunker, spent), state
            if index < len(expected):
                self.key("b", "DESK")
                self.choose("Run the works", "SHIFT")
        self.has("Instruction completed")
        self.works("Crew & stations", "CREWS")
        self.key("right", "CREWS")
        self.has("Drill 7,8 Posted", "Drill 8,12 Posted", "Condition 12/12")
        self.record("coal-rig-posted")
        self.key("left", "CREWS")
        self.choose("Fuel locker", "SUPPLY")
        before = self.record("bunker-before-hewing")
        self.choose("Hew coal by hand", "CONFIRM")
        self.has("Coal to deliver 4", "House pays $0", "Time 2/4")
        self.record("hew-quote")
        self.choose("Sign", "NEWS")
        self.has("Coal delivered 4", "Bunker now 5")
        receipt = self.record("hew-receipt")
        assert (before["coal"], before["coal_face"], receipt["coal"], receipt["coal_face"]) == (1, 20, 5, 16)
        assert (receipt["shift"], receipt["quarter"], receipt["house_cash"]) == (8, 3, 58)
        self.journal()

    def resume_coal_house(self):
        self.resume()
        state = self.record("coal-house-resumed")
        assert (state["shift"], state["quarter"], state["house_cash"], state["pit_cash"],
                state["coal"], state["coal_face"]) == (8, 3, 58, 28, 5, 16), state
        self.works("Crew & stations", "CREWS")
        self.key("right", "CREWS")
        self.has("Drill 7,8 Posted", "Drill 8,12 Posted")
        self.key("select", "DESK")
        self.tab(0)
        self.choose("Here   Nine Bells", "MINE")

    def inspect(self):
        self.resume_coal_house()
        self.choose("Take command", "field")
        self.goto(8, 12)
        self.zoom()
        view = self.record(FIELD_FRAME)
        assert view["reticle"] == [8, 12] and self.lens.view()["scale"] == 3
        assert self.lens.snapshot().machine(8, 12)["hp"] == 12 and self.seam == 16
        assert self.pad("a") == deep.CONTEXT
        self.focus("INFO")
        assert self.pad("a") == INFO
        rows = self.lens.menu_text()
        assert "COAL LEFT 16" in rows and "STAFFED" in rows[1], rows
        self.record("coal-drill-info")

    def visit_town(self):
        self.resume_coal_house()
        self.choose("Regional map", "WORLD")
        self.point(self.r("posts", E["CITY"]))
        self.key("a", "RIDE")
        self.has("Arrive 9", "Set out")
        self.choose("Set out", "TOWN")
        self.has("F7 Exchange")
        arrival = self.record("saint-orra-arrival")
        assert arrival["shift"] == 9 and self.r("where") == E["CITY"]


def digest(data):
    return sha256(data).hexdigest()


def qualification(report):
    identity = {key: report[key] for key in ("rom_sha256", "symbols_sha256", "starter_sha256",
                                            "saved_sha256", "pyboy", "lcd_sha256")}
    routes = {}
    for label, route in report["routes"].items():
        pad = json.dumps(route["pad"], separators=(",", ":")).encode("ascii")
        routes[label] = {"presses": len(route["pad"]), "pad_sha256": digest(pad),
                         "hold_frames": route["hold_frames"]}
    return {**identity, "routes": routes}


def run(out, rom, source, method):
    game = CoalInstallation(out, rom, source)
    try:
        getattr(game, method)()
        trace, battery = game.stop()
    except BaseException:
        game.p.screen.image.save(out / "failure.png")
        game.p.stop(save=False)
        raise
    trace["readings"] = game.checkpoints
    return trace, battery


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=DEFAULT_ROM)
    parser.add_argument("--starter", type=Path, default=STARTER)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()

    starter = args.starter.read_bytes()
    assert len(starter) == 8192
    install, saved = run(args.out / "install", args.rom, starter, "install")
    assert starter != saved and any(r["turn"] == 8 for r in install["journal_records"])
    (args.out / "nine-bells-coal-rig-shift-8.sav").write_bytes(saved)
    field, after_inspection = run(args.out / "inspect", args.rom, saved, "inspect")
    town, after_town = run(args.out / "town", args.rom, saved, "visit_town")
    assert saved == after_inspection == after_town

    overlay = args.out / "training/second/fuel"
    overlay.mkdir(parents=True, exist_ok=True)
    frames = {}
    for labels, name, trace in ((INSTALL_FRAMES, "install", install),
                                ((FIELD_FRAME,), "inspect", field)):
        for label in labels:
            path = args.out / name / f"{label}.png"
            copyfile(path, overlay / path.name)
            frames[label] = trace["captures"][label]["sha256"]

    report = {"rom_sha256": digest(args.rom.read_bytes()),
              "symbols_sha256": digest(args.rom.with_suffix(".noi").read_bytes()),
              "starter_sha256": digest(starter), "saved_sha256": digest(saved),
              "pyboy": version("pyboy"), "lcd_sha256": frames,
              "routes": {"install": install, "inspect": field, "town": town}}
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    expected = json.loads(QUALIFIED.read_text())
    actual = qualification(report)
    assert actual == expected, [key for key, value in actual.items() if value != expected.get(key)]
    print("PASS six LCDs. Saved and resumed the coal rig before travelling to Saint Orra.")


if __name__ == "__main__":
    main()
