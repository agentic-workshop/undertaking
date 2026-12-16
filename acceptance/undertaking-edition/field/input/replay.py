#!/usr/bin/env python3
"""Check field shortcuts, order cancellations and creature cards through the native pad."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "undertaking-navigation" / "clock"))
from replay import DialRun, switch
from native import (ACTIVE, FIELD, CONTEXT, BUILD, INFO,
                    CONFIRM_BUILD, CONFIRM_SITE, WORD_FIELDS, BYTE_FIELDS,
                    MAX_MACHINES, MACHINE_FIELDS, CART_COUNT, CART_FIELDS,
                    LIFT_FIELDS, ENEMY_FIELDS)
from playtest import E, intro


BEAST_OFFSET = (2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
                + MAX_MACHINES * len(MACHINE_FIELDS)
                + CART_COUNT * len(CART_FIELDS) + len(LIFT_FIELDS))
FIRST_CREATURE_REF = 222


class InputRun(DialRun):
    def field_identity(self):
        view = self.lens.view()
        return dict(site=view["reticle"], lens=view["scale"], origin=[view["x"], view["y"]],
                    mode=self.m[self.ui + 4], interaction=self.m[self.ui + 5],
                    selection=self.m[self.ui + 3], pit=self.r("active"))

    def book(self, button, page):
        self.press(button)
        self.wait(lambda: self.page == page and (self.settled() or self.tip()), 180)
        if self.tip():
            self.key("a", page)

    def resume(self):
        self.press("b")
        self.wait(self.settled_mine, 180)

    def field_clock(self):
        return self.state(intro.CLOCK), self.r("field_timer"), self.clock()

    def capture_lcd(self, name):
        if self.house(intro.PAGE):
            # The bookkeeping ready flag can precede the first complete LCD
            # scanout. Leave time for the visible page to replace the shutter.
            self.advance(5)
        self.p.screen.image.save(self.out / f"{name}.png")

    def long_back(self, name):
        before = self.field_identity()
        tick = self.state(intro.CLOCK)
        order = self.state(intro.ORDERS)
        start = self.p.frame_count
        self.p.button("b", delay=40)
        self.advance(20)
        assert self.field_identity() == before and self.state(intro.CLOCK) == tick
        self.wait(lambda: self.m[self.ui + 4:self.ui + 6] == [ACTIVE, FIELD], 45)
        held = self.p.frame_count - start
        assert 29 <= held <= 40, held
        self.wait(self.settled_mine, 90)
        self.advance(5)
        after = self.field_identity()
        assert not self.house(intro.PAGE) and self.state(intro.ORDERS) == order
        assert not self.m[self.s["_ui_cash_warning"]]
        assert all(before[key] == after[key] for key in ("site", "lens", "origin", "pit"))
        self.capture_lcd(name)
        return dict(before=before, after=after, close_frames=held)

    def beast(self, slot, kind, hp, dx=0, dy=0):
        x, y = self.m[self.ui:self.ui + 2]
        width = len(ENEMY_FIELDS)
        address = self.sim + BEAST_OFFSET + width * slot
        self.m[address:address + width] = [x + dx, y + dy, kind, hp, 100, 2, 0]


def excursion(game, button, page, label):
    before = game.field_identity()
    opening = game.field_clock()
    game.book(button, page)
    clock = game.field_clock()
    game.capture_lcd(label)
    game.advance(70)
    assert game.field_clock() == clock
    game.resume()
    assert game.field_identity() == before, (before, game.field_identity())
    if before["interaction"] != FIELD:
        assert game.field_clock() == opening == clock
    return dict(identity=before, clock=clock, static_frames=70)


def core_links(game, scale):
    before = game.field_identity()
    game.book("select", "DESK")
    clock = game.field_clock()
    accounts = game.r("cash"), game.state(intro.CASH), game.state(intro.ORDERS)
    pit = before["pit"]
    assert game.u("tab") == 0
    game.pick("PG_MINE", pit, "MINE")
    assert game.find("OP_ENTER", 0) is not None
    game.capture_lcd(f"go-mine-books-{scale}x")
    game.key("b", "DESK")
    assert game.options()[game.u("cursor")] == (E["PG_MINE"], pit)

    game.tab(2)
    for page in ("WORKS", "CREWS", "SUPPLY", "PLANS", "UPKEEP"):
        assert game.find("PG_" + page, pit) is not None, game.dump()
    game.pick("PG_WORKS", pit, "WORKS")
    game.capture_lcd(f"local-mine-works-{scale}x")
    game.pick(E["OP_REVIEW"] + E["ACT_DEPOSIT"], pit, "CONFIRM")
    quote = (game.u("ref"), game.u("cursor"), game.options(), game.lines())
    game.key("start", "GUIDE")
    assert game.find("OP_SAVE", 0) is not None
    game.pick("OP_CODEX", 0, "CODEX")
    game.capture_lcd(f"codex-{scale}x")
    game.advance(70)
    assert game.field_clock() == clock
    game.key("b", "GUIDE")
    game.key("b", "CONFIRM")
    assert (game.u("ref"), game.u("cursor"), game.options(), game.lines()) == quote
    game.capture_lcd(f"mine-works-quote-{scale}x")
    game.p.button("b", delay=40)
    game.advance(20)
    assert game.page == "CONFIRM" and game.field_clock() == clock
    game.wait(game.settled_mine, 180)
    assert game.field_identity() == before, (before, game.field_identity())
    assert (game.r("cash"), game.state(intro.CASH), game.state(intro.ORDERS)) == accounts
    return dict(identity=before, clock=clock, cancelled_quote=True)


def confirm_warning(game, scale):
    game.goto(12, 4)
    assert game.pad("a") == CONTEXT
    game.focus("BOILER", try_build=True)
    row, = game.lens.focused_menu_rows()
    price = int(game.lens.read_menu(row).rsplit("$", 1)[1])
    cash_addr = slice(game.sim, game.sim + 2)
    original_cash = game.m[cash_addr]
    payroll = game.m[game.s["_hours_field_pay"]]
    assert price > 0 and payroll > 0
    expense = payroll + game.lens.snapshot().mine["debt"]
    game.m[cash_addr] = list((price + expense).to_bytes(2, "little"))
    assert game.pad("a") in (CONFIRM_SITE, CONFIRM_BUILD)
    assert not game.m[game.s["_ui_cash_warning"]]
    quote = game.field_identity()
    parent_menu = BUILD if quote["interaction"] == CONFIRM_BUILD else CONTEXT
    orders = game.state(intro.ORDERS)
    visits = {}
    for button, page in (("select", "DESK"), ("start", "GUIDE")):
        visits[page] = excursion(game, button, page, f"field-quote-{page.lower()}-{scale}x")
        assert game.state(intro.ORDERS) == orders and not game.m[game.s["_ui_cash_warning"]]
    assert game.pad("b") == parent_menu
    # Fund the boiler exactly. Preserve the actual crew payroll across a
    # trip through Core or Journal so the warning can be opened again.
    game.m[cash_addr] = list(price.to_bytes(2, "little"))
    assert game.pad("a") == quote["interaction"]
    assert game.m[game.s["_ui_cash_warning"]] == 1
    game.capture_lcd(f"warning-{scale}x")
    quoted = game.field_identity()
    for button, page in (("select", "DESK"), ("start", "GUIDE")):
        assert game.pad("down") == quoted["interaction"]
        assert game.m[game.s["_ui_cash_warning"]] == 2
        excursion(game, button, page, f"warning-{page.lower()}-{scale}x")
        assert game.state(intro.ORDERS) == orders
        assert game.m[game.s["_ui_cash_warning"]] == 1
    assert game.pad("down") == quoted["interaction"]
    assert game.m[game.s["_ui_cash_warning"]] == 2
    to_other = switch(game, 4 - scale)
    assert game.state(intro.ORDERS) == orders and game.m[game.s["_ui_cash_warning"]] == 1
    to_same = switch(game, scale)
    after_chord = game.field_identity()
    assert all(after_chord[key] == quoted[key] for key in quoted if key != "origin")
    assert game.state(intro.ORDERS) == orders
    assert game.pad("b") == parent_menu and not game.m[game.s["_ui_cash_warning"]]
    assert game.pad("a") == quoted["interaction"] and game.m[game.s["_ui_cash_warning"]] == 1
    assert game.state(intro.ORDERS) == orders
    result = game.long_back(f"warning-held-back-{scale}x")
    game.m[cash_addr] = original_cash
    result["ordinary_quote"] = visits
    result["chord_switch_frames"] = [to_other, to_same]
    result["tap_back_interaction"] = parent_menu
    return result


def bestiary(game, scale, integrated):
    game.goto(8, 1)
    results = {}
    plates = set()
    plate_pixels = set()
    for kind, name in enumerate(("fungus", "vine", "ooze", "bell-mite", "flintback",
                                  "giant-fungus", "giant-ooze"), start=1):
        health = 3 if kind == 4 else 5
        game.beast(1, kind, health, dy=int(kind >= 6))
        assert game.pad("a") == CONTEXT
        game.focus("INFO")
        rows = game.lens.menu_text()
        if integrated:
            label = name.replace("-", " ").upper()
            assert any(" ".join(row.split()) == "INFO " + label for row in rows), rows
            assert "A READ CARD  B BACK" in rows, rows
            game.capture_lcd(f"{name}-order-{scale}x")
        before = game.field_identity()
        game.book("a", "MANUAL")
        assert game.u("ref") == FIRST_CREATURE_REF + kind - 1, (kind, game.dump())
        if integrated:
            assert any(f"Health {health}/" in line for line in game.lines()), game.dump()
            plates.add(game.u("art"))
        clock = game.field_clock()
        game.capture_lcd(f"{name}-{scale}x")
        if integrated:
            pixels = game.p.screen.image.convert("RGB").crop((8, 8, 56, 56))
            assert len(pixels.getcolors()) >= 6, (name, "creature picture missing from LCD")
            plate = sha256(pixels.tobytes()).hexdigest()
            plate_pixels.add(plate)
        leaves = game.u("leaves")
        for leaf in range(1, leaves):
            for _ in range(len(game.options()) + 1):
                game.key("down", "MANUAL")
                if game.u("leaf") == leaf:
                    break
            assert (game.u("ref"), game.u("leaf")) == (FIRST_CREATURE_REF + kind - 1, leaf)
            game.capture_lcd(f"{name}-page-{leaf + 1}-{scale}x")
        game.advance(38)
        assert game.field_clock() == clock
        game.resume()
        results[name] = dict(ref=FIRST_CREATURE_REF + kind - 1, active_hp=health, pages=leaves,
                             before=before, after=game.field_identity())
        if integrated:
            results[name]["site_menu"] = rows
            results[name]["plate_lcd_sha256"] = plate
        assert results[name]["after"] == before
        assert game.pad("b") == FIELD
        game.beast(1, 0, 0)
    if integrated:
        assert len(plates) == 7 and 0 not in plates and len(plate_pixels) == 7
    assert any(card["pages"] > 1 for card in results.values())
    game.goto(10, 4)
    game.beast(0, 2, 2)
    game.beast(2, 7, 8)
    assert game.pad("a") == CONTEXT
    game.focus("INFO")
    if integrated:
        shared = game.lens.menu_text()
        assert any("GROUND OR CREATURE" in row for row in shared), shared
        assert "A CHOOSE SUBJECT  B BACK" in shared, shared
        game.capture_lcd(f"shared-site-order-{scale}x")
    assert game.pad("a") == INFO
    rows = game.lens.menu_text()
    assert any("GROUND AND PLANT" in row for row in rows), rows
    assert any("VINE  HP 2" in row for row in rows), rows
    assert any("GIANT OOZE  HP 8" in row for row in rows), rows
    game.capture_lcd(f"shared-site-{scale}x")
    assert game.pad("a") == INFO
    assert not any("GROUND AND PLANT" in row for row in game.lens.menu_text())
    assert game.pad("b") == INFO
    game.focus("GIANT OOZE")
    game.book("a", "MANUAL")
    assert game.u("ref") == FIRST_CREATURE_REF + 6
    game.resume()
    assert game.m[game.ui + 5] == INFO
    assert game.pad("b") == CONTEXT and game.pad("b") == FIELD
    game.beast(0, 0, 0)
    game.beast(2, 0, 0)
    results["shared_site"] = dict(rows=rows, selected_ref=FIRST_CREATURE_REF + 6)
    # Opening a panel stops the field. Both occupants must be in
    # position before it decides which contextual actions to offer.
    game.beast(0, 2, 2)
    game.beast(2, 2, 5)
    assert game.pad("a") == CONTEXT
    game.focus("INFO")
    assert game.pad("a") == INFO
    twins = game.lens.menu_text()
    assert any("VINE #1  HP 2" in row for row in twins), twins
    assert any("VINE #2  HP 5" in row for row in twins), twins
    game.capture_lcd(f"twin-creatures-{scale}x")
    game.focus("VINE #2")
    game.book("a", "MANUAL")
    assert game.u("ref") == FIRST_CREATURE_REF + 1
    if integrated:
        assert any("Health 5/" in line for line in game.lines()), game.dump()
    game.resume()
    assert game.m[game.ui + 5] == INFO
    game.long_back(f"twin-creature-held-back-{scale}x")
    game.beast(0, 0, 0)
    game.beast(2, 0, 0)
    results["shared_species"] = dict(rows=twins, inspected_hp=5)
    return results


def run(rom, out, integrated, save=None):
    game = InputRun(out, rom, ram=save.read_bytes() if save else None)
    try:
        if save:
            game.key("a", "RESUME")
            game.choose("Resume the House", "MINE")
        else:
            game.cold_opening()
        game.take_command()
        runs = {}
        for scale in (1, 3):
            if scale == 3:
                switch(game, 3)
            game.goto(11, 6)
            result = dict(live_core=excursion(game, "select", "DESK", f"live-core-{scale}x"),
                          live_journal=excursion(game, "start", "GUIDE", f"live-journal-{scale}x"),
                          pit_books=excursion(game, "b", "MINE", f"live-books-{scale}x"),
                          core_links=core_links(game, scale))
            assert game.pad("a") == CONTEXT
            game.focus("INFO")
            result["site_core"] = excursion(game, "select", "DESK", f"site-core-{scale}x")
            result["site_journal"] = excursion(game, "start", "GUIDE", f"site-journal-{scale}x")
            assert game.pad("b") == FIELD
            game.goto(12, 4)
            assert game.pad("a") == CONTEXT
            game.focus("BUILD")
            assert game.pad("a") == BUILD
            game.focus("BOILER")
            result["build_core"] = excursion(game, "select", "DESK", f"build-core-{scale}x")
            result["build_journal"] = excursion(game, "start", "GUIDE", f"build-journal-{scale}x")
            result["build_long_back"] = game.long_back(f"build-held-back-{scale}x")
            result["warning_long_back"] = confirm_warning(game, scale)
            result["bestiary"] = bestiary(game, scale, integrated)
            runs[str(scale)] = result
        return dict(rom_sha256=sha256(rom.read_bytes()).hexdigest(), integrated=integrated,
                    save_sha256=sha256(save.read_bytes()).hexdigest() if save else None, lenses=runs)
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--integrated", action="store_true", help="Also verify integrated creature art and captions")
    parser.add_argument("--save", type=Path, help="Start from a Nine Bells battery checkpoint")
    args = parser.parse_args()
    report = run(args.rom.resolve(), args.out, args.integrated, args.save)
    (args.out / "observations.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
