#!/usr/bin/env python3
"""Replay selected-cell orders through the native Hours pad in both lenses."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

ACCEPTANCE = Path(__file__).resolve().parents[3]
DRIVER = run_path(str(ACCEPTANCE / "undertaking-navigation/field/input/replay.py"))
InputRun, switch = DRIVER["InputRun"], DRIVER["switch"]
from native import (BUILD, CONFIRM_BUILD, CONFIRM_REPAIR, CONFIRM_SITE, CONTEXT, FIELD, INFO,
                    BYTE_FIELDS, MACHINE_FIELDS, PANEL_TEXT_Y, WORD_FIELDS)
from playtest import E, SIZE, TABLE, intro

SAVE = ACCEPTANCE / "undertaking-first-shift/lessons/checkpoints/four-ore-sold.sav"
CREW = E["OP_REVIEW"] + E["ACT_CREW"]
FUEL = E["OP_REVIEW"] + E["ACT_FUEL"]
COAL = "MINE COAL ORDERS"


class Pit(InputRun):
    def focus_text(self):
        row, = self.lens.focused_menu_rows()
        return self.lens.read_menu(row)

    def top(self):
        for _ in range(self.m[self.ui + 3]):
            self.pad("up")
        assert self.m[self.ui + 3] == 0

    def catalog(self, expected):
        self.top()
        before = self.field_identity()
        for button in ("up", "left", "right"):
            self.pad(button)
            assert self.field_identity() == before, (button, self.field_identity(), before)
        labels = []
        for _ in range(10):
            labels.append(self.focus_text())
            index = self.m[self.ui + 3]
            self.pad("down")
            if self.m[self.ui + 3] == index:
                break
        else:
            raise AssertionError("Context list exceeded its bound")
        assert labels[-1].startswith("INFO") or any(label.startswith("INSPECT") for label in labels), labels
        for text in expected:
            assert any(label.startswith(text) for label in labels), (text, labels)
        if len(labels) > 4:
            rail = [self.lens.panel_map(18, PANEL_TEXT_Y + row)[0] for row in range(1, 5)]
            assert all(tile in (4, 5, 11, 12) for tile in rail), rail
            assert sum(tile in (5, 12) for tile in rail) == 1, rail
        return labels

    def site(self, point):
        self.goto(*point)
        assert self.pad("a") == CONTEXT

    def follow(self, action, page, ref, label):
        self.top()
        self.focus(action)
        before = self.field_identity()
        self.key("a", page)
        assert self.u("ref") == ref, self.dump()
        self.capture_lcd(label)
        return before

    def close_site(self, expected):
        self.resume()
        assert self.field_identity() == expected, (self.field_identity(), expected)
        assert self.pad("b") == FIELD

    def slot(self, point):
        return next(i for i, machine in enumerate(self.lens.snapshot().machines)
                    if (machine["x"], machine["y"]) == point)

    def damage(self, index, hp):
        address = self.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS) + index * len(MACHINE_FIELDS)
        self.m[address + MACHINE_FIELDS.index("hp")] = hp

    def posted(self, index):
        return bool(self.m[self.s["_hours_field_posts"] + index // 8] & 1 << (index % 8))

    def begin(self):
        self.key("a", "RESUME")
        self.choose("Resume the House", "MINE")
        pit = self.r("active")
        address = self.hours_base + TABLE["Hours"]["crew"][0] + pit * SIZE["HoursCrew"]
        assigned = address + TABLE["HoursCrew"]["assigned"][0]
        # Establish no spare hands. All crew actions after this use the pad.
        posted = sum(self.m[2, assigned + i].bit_count() for i in range(3))
        self.m[2, address + TABLE["HoursCrew"]["hands"][0]] = posted
        self.take_command()
        return pit


def study(game, report, key, point, expected, action, tech):
    game.site(point)
    report[key] = game.catalog(expected)
    game.close_site(game.follow(action, "TECHNIQUE", tech, key))


def locked_fit(game, equipment, tech, patent_price, label):
    game.top()
    game.focus(equipment)
    fit = int(game.focus_text().rsplit("$", 1)[1])
    assert any(f"A PATENT  FIT +${fit}" in row for row in game.lens.menu_text()), game.lens.menu_text()
    spent = game.state(intro.ORDERS)
    cash = game.r("cash")
    before = game.field_identity()
    game.key("a", "TECHNIQUE")
    assert game.u("ref") == tech
    prices = f"Pit fit ${fit}   Fit + rank ${fit + patent_price}"
    assert prices in game.lines(), game.dump()
    assert game.state(intro.ORDERS) == spent and game.r("cash") == cash
    game.capture_lcd(label)
    game.resume()
    assert game.field_identity() == before
    assert game.state(intro.ORDERS) == spent
    return dict(tech=tech, fitting=fit, first_rank=patent_price, combined=fit + patent_price)


def routes(rom, out, scale):
    game = Pit(out, rom, ram=SAVE.read_bytes())
    report = {}
    try:
        pit = game.begin()
        if scale != game.lens.view()["scale"]:
            switch(game, scale)

        game.site((10, 4))
        report["lift"] = game.catalog((COAL, "INSPECT", "CITY MAP", "ARMOUR LIFT", "STUDY ARMOUR"))
        assert report["lift"].index("CITY MAP") < 4
        game.top()
        game.focus("CITY MAP")
        before = game.field_identity()
        game.key("a")
        if game.page == "HOURS_REVIEW":
            assert "Streets of Saint Orra" in game.lines()
            game.key("b")
        game.check("TOWN")
        game.capture_lcd("lift-city")
        assert game.r("where") == pit and game.u("city") == 71
        game.resume()
        assert game.field_identity() == before
        report["locked_armour"] = locked_fit(game, "ARMOUR LIFT", 2, 28, "locked-lift")
        before = game.follow("STUDY ARMOUR", "TECHNIQUE", 2, "armour")
        game.resume()
        assert game.field_identity() == before
        for key, page in (("select", "DESK"), ("start", "GUIDE")):
            game.key(key, page)
            game.resume()
            assert game.field_identity() == before
        game.key("start", "GUIDE")
        game.p.button("b", delay=40)
        game.advance(45)
        game.wait(game.settled_mine, 180)
        after = game.field_identity()
        assert after["interaction"] == FIELD, after
        assert all(after[k] == before[k] for k in ("site", "lens", "origin", "pit")), (before, after)
        report["journal"] = {"before": before, "hold_back": after}

        game.site((4, 1))
        report["ground"] = game.catalog(())
        assert report["ground"] == ["INFO"]
        ground = game.field_identity()
        spent = game.state(intro.ORDERS)
        assert game.pad("a") == INFO
        assert game.pad("b") == CONTEXT and game.field_identity() == ground
        assert game.state(intro.ORDERS) == spent
        assert game.pad("b") == FIELD

        for key, point in (("boiler", (8, 4)), ("coal_seam", (8, 13))):
            game.site(point)
            report[key] = game.catalog((COAL,))
            before = game.follow(COAL, "SUPPLY", pit, key)
            game.pick(FUEL, pit, "CONFIRM")
            assert (game.u("code"), game.u("arg")) == (E["ACT_FUEL"], pit)
            game.key("b", "SUPPLY")
            game.close_site(before)

        study(game, report, "rail", (9, 8), ("FAST CART", "STUDY HAULAGE", "BUILD"),
              "STUDY HAULAGE", 0)
        game.site((9, 8))
        report["locked_cart"] = locked_fit(game, "FAST CART", 0, 18, "locked-cart")
        assert game.pad("b") == FIELD

        point = (12, 4)
        game.site(point)
        report["empty_pad"] = game.catalog(("BUILD",))
        game.top()
        game.focus("BUILD")
        assert game.pad("a") == BUILD
        game.focus("TURRET")
        price = int(game.focus_text().rsplit("$", 1)[1])
        game.m[game.sim:game.sim + 2] = list(price.to_bytes(2, "little"))
        spent = game.state(intro.ORDERS)
        assert game.pad("a") == CONFIRM_BUILD
        assert game.m[game.s["_ui_cash_warning"]] == 1, game.lens.menu_text()
        game.capture_lcd("tower-payroll-warning")
        assert game.pad("right") == CONFIRM_BUILD
        assert game.m[game.s["_ui_cash_warning"]] == 1
        assert game.pad("down") == CONFIRM_BUILD
        assert game.m[game.s["_ui_cash_warning"]] == 2
        assert game.pad("left") == CONFIRM_BUILD
        assert game.m[game.s["_ui_cash_warning"]] == 2
        assert game.pad("up") == CONFIRM_BUILD
        assert game.pad("a") == BUILD and game.state(intro.ORDERS) == spent
        game.m[game.sim:game.sim + 2] = [244, 1]  # Fixture funds construction
        assert game.pad("a") == CONFIRM_BUILD
        assert game.pad("a") == FIELD
        station = game.slot(point)
        assert station > 0 and not game.posted(station)
        study(game, report, "tower", point, ("STAFF THIS POST", "ARC TURRET", "STUDY GUNNERY"),
              "STUDY GUNNERY", 3)

        game.site(point)
        game.follow("STAFF THIS POST", "CREWS", pit, "tower-needs-hand")
        post, relief = (pit << 6) | station, (pit << 6) | (24 + station)
        hire = (pit << 6) | 48
        assert game.find(CREW, post) is None
        assert any("Tower 12,4" in line for line in game.lines()), game.dump()
        assert any("Vacant" in line for line in game.lines()), game.dump()
        for order, next_order, label in ((hire, post, "hired"), (post, relief, "posted")):
            game.pick(CREW, order, "CONFIRM")
            assert (game.u("code"), game.u("arg")) == (E["ACT_CREW"], order), game.dump()
            game.pick("OP_ACCEPT", 0, "NEWS")
            game.key("b", "CREWS")
            assert game.options()[0] == (CREW, next_order), game.dump()
            game.capture_lcd("tower-" + label)
        assert game.posted(station)
        game.resume()
        assert game.focus_text() == "RELIEVE THIS POST", game.lens.menu_text()
        game.key("a", "CREWS")
        game.pick(CREW, relief, "CONFIRM")
        game.pick("OP_ACCEPT", 0, "NEWS")
        game.key("b", "CREWS")
        assert not game.posted(station)
        game.resume()
        assert game.focus_text() == "STAFF THIS POST", game.lens.menu_text()
        assert game.pad("b") == FIELD
        report["crew"] = dict(slot=station, hire=hire, post=post, relieve=relief)

        drill = (7, 8)
        game.goto(*drill)
        slot = game.slot(drill)
        game.damage(slot, 1)
        study(game, report, "damage", drill, ("REPAIR", COAL, "INSPECT", "STUDY EXTRACTION"),
              "STUDY EXTRACTION", 1)
        game.site(drill)
        report["locked_drill"] = locked_fit(game, "HEAVY DRILL", 1, 24, "locked-drill")
        game.top()
        game.focus("INSPECT")
        inspect = game.field_identity()
        assert game.pad("a") == INFO
        assert any("STAFFED" in line for line in game.lens.menu_text())
        assert game.pad("b") == CONTEXT and game.field_identity() == inspect
        game.top()
        game.focus("REPAIR")
        spent = game.state(intro.ORDERS)
        assert game.pad("a") == CONFIRM_REPAIR
        game.capture_lcd("drill-repair-quote")
        assert game.pad("b") == CONTEXT and game.state(intro.ORDERS) == spent
        assert game.lens.snapshot().machines[slot]["hp"] == 1
        assert game.pad("a") == CONFIRM_REPAIR
        assert game.pad("a") == FIELD and game.state(intro.ORDERS) > spent
        machine = game.lens.snapshot().machines[slot]
        assert machine["hp"] == machine["max_hp"], machine

        # Exhaust the drill's stock and layer a living creature on its reticle.
        game.m[game.s["_world_terrain_cells"] + (drill[1] + 1) * 20 + drill[0]] = 0
        game.beast(1, 2, 5)
        assert game.pad("a") == CONTEXT
        report["exhausted_drill"] = game.catalog(("SELL DRILL", COAL, "INSPECT"))
        before = game.field_identity()
        assert "GROUND OR CREATURE" in game.focus_text(), game.lens.menu_text()
        assert game.pad("a") == INFO
        assert any("GROUND AND PLANT" in text for text in game.lens.menu_text())
        game.focus("VINE")
        picker = game.field_identity()
        game.key("a", "MANUAL")
        assert game.u("ref") == DRIVER["FIRST_CREATURE_REF"] + 1, game.dump()
        game.capture_lcd("drill-with-vine")
        game.resume()
        assert game.field_identity() == picker
        assert game.pad("b") == CONTEXT and game.field_identity() == before
        assert game.pad("b") == FIELD
        report["layered_info"] = dict(site=before, picker=picker)

        # Open a real empty pad with ore underneath. Check the construction
        # list as well as an installed machine's site palette.
        game.site((13, 8))
        game.focus("TUNNEL")
        assert game.pad("a") == CONFIRM_SITE
        assert game.pad("a") == FIELD
        game.site((13, 8))
        game.focus("BUILD")
        assert game.pad("a") == BUILD
        report["locked_build"] = locked_fit(game, "HEAVY DRILL", 1, 24, "locked-construction")
        before = game.field_identity()
        spent = game.state(intro.ORDERS)
        game.key("a", "TECHNIQUE")
        game.pick(E["OP_REVIEW"] + E["ACT_RESEARCH"], 1, "CONFIRM")
        game.pick("OP_ACCEPT", 0, "NEWS")
        game.key("b", "TECHNIQUE")
        game.resume()
        assert game.field_identity() == before
        assert game.focus_text().startswith("HEAVY DRILL")
        assert game.state(intro.ORDERS) == spent
        assert game.pad("b") == CONTEXT and game.focus_text() == "BUILD"
        assert game.pad("b") == FIELD
        return report
    finally:
        game.p.stop(save=False)


def second_lease(rom, out):
    journal = SAVE.with_name("the-widows-claim.sav")
    game = Pit(out, rom, ram=journal.read_bytes())
    try:
        game.key("a", "RESUME")
        game.choose("Resume the House", "MINE")
        pit = game.r("active")
        assert game.r("where") == pit == 1
        home = game.hours_base + TABLE["Hours"]["crew"][0]
        home_posts = home + TABLE["HoursCrew"]["assigned"][0]
        before = game.m[2, home_posts:home_posts + 3]
        game.take_command()
        drill = (7, 8)
        game.site(drill)
        station = game.slot(drill)
        assert game.posted(station)
        game.follow("RELIEVE THIS POST", "CREWS", pit, "other-lease-post")
        relief = (pit << 6) | (24 + station)
        game.pick(CREW, relief, "CONFIRM")
        assert (game.u("code"), game.u("arg")) == (E["ACT_CREW"], relief)
        game.pick("OP_ACCEPT", 0, "NEWS")
        assert not game.posted(station) and game.m[2, home_posts:home_posts + 3] == before
        game.key("b", "CREWS")
        game.resume()
        assert game.focus_text() == "STAFF THIS POST"
        assert game.pad("b") == FIELD
        game.site((8, 4))
        resume = game.follow(COAL, "SUPPLY", pit, "other-lease-coal")
        game.pick(FUEL, pit, "CONFIRM")
        assert (game.u("code"), game.u("arg")) == (E["ACT_FUEL"], pit)
        game.key("b", "SUPPLY")
        game.close_site(resume)
        return dict(pit=pit, slot=station, relieve=relief, coal_order=pit,
                    home_assignments_unchanged=True)
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    lenses = {str(scale): routes(args.rom, args.out / f"{scale}x", scale) for scale in (1, 3)}
    report = dict(rom_sha256=sha256(args.rom.read_bytes()).hexdigest(), lenses=lenses,
                  second_lease=second_lease(args.rom, args.out / "second-lease"))
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
