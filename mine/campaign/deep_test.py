#!/usr/bin/env python3
"""ONO-068. Work a single mine from cold boot to bedrock using only the pad.

Run from mine with python -B campaign/deep_test.py OUTPUT_DIRECTORY.
The replay saves the native LCD frames, pad timing and read-only snapshots.
"""
import json
import re
import sys
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

if __package__:
    from .playtest import Run, ROM, E, intro, digest
else:
    from playtest import Run, ROM, E, intro, digest
from native import (GAUGE_TEXT_SPANS, Replay, UI_FIELDS, FIELD, CONTEXT, BUILD, DISPATCH,
                    TECH, CONFIRM_BUILD, CONFIRM_SITE, CONFIRM_TECH, CONFIRM_REPAIR)
from zoom_economy import EconomyReplay


class Lens(Replay):
    """Share the running emulator with the field probes and native text decoder."""
    panel_map = EconomyReplay.panel_map
    view = EconomyReplay.view

    def __init__(self, campaign):
        self.rom = ROM
        self.labels = campaign.s
        self.boy = campaign.p
        self.ui_fields = UI_FIELDS
        self.drill_salvage = self.packed_world = self.floating_panel = True
        self.frame_settled = self.labels["_mine_frame_settled"]
        self.pad_sample = self.labels["_mine_pad_sample"]
        self.framed_hud = True
        self.hud_text_spans = GAUGE_TEXT_SPANS
        font = self.rom_span("_mine_panel_font", 95 * 6)
        self.panel_glyphs = {tuple(font[i:i+6]): chr(32 + i//6) for i in range(0, len(font), 6)}


class Deep(Run):
    def __init__(self, out):
        super().__init__(out)
        self.lens = Lens(self)
        self.orders = []
        self.mine_views = {}

    def settled_mine(self):
        return (self.lens.ready() and not self.house(intro.PAGE)
                and self.lens.panel_phase() == (4 if self.m[self.ui+5] else 0)
                and not self.m[self.s["_mine_panel_rows_pending"]]
                and self.lens.pad_matches(""))

    def pad(self, button):
        self.wait(self.settled_mine, 180)
        self.buttons.append((self.p.frame_count, button))
        self.p.button(button, delay=4)
        self.advance(5)
        self.wait(self.settled_mine, 180)
        return self.m[self.ui+5]

    def enter(self):
        self.pick("OP_ENTER", target="field")
        self.wait(self.settled_mine)
        assert self.lens.view()["scale"] == 1

    def shot(self, name):
        """Verify the reticle, all eight HUD values, and every unit of ore."""
        self.wait(self.settled_mine, 180)
        self.advance(2)
        self.wait(self.settled_mine, 180)
        s, view = self.lens.snapshot(), self.lens.view()
        assert view["tick"] == s.mine["tick"] and not view["fallback_reason"]
        assert view["reticle"] == [s.ui["x"], s.ui["y"]]
        assert self.m[0xff4a] == view["hud"] == 128
        self.lens.previous = s
        self.lens.verify_hud()
        freight = (sum(m["ore"] for m in s.machines) + sum(c["load"] for c in s.carts)
                   + s.lift["load"] + s.mine["crane_load"] + s.mine["truck_load"])
        assert s.mine["sold"] + freight == s.mine["extracted"], name
        self.capture(name)
        self.captures[name].update(page="FIELD", scale=view["scale"], mine_cash=s.mine["cash"],
                                   origin=[view["x"], view["y"]])
        self.mine_views[name] = dict(view=view, depth=self.depth(), **asdict(s))
        print(name, "tick", s.mine["tick"], "depth", self.depth(), "machines",
              len(s.machines), "cash", s.mine["cash"], "sold", s.mine["sold"], flush=True)
        return s

    def focus(self, name, try_build=False):
        """Read the highlighted panel label, including site-specific submenus."""
        seen = set()
        while self.m[self.ui+3] not in seen:
            seen.add(self.m[self.ui+3])
            row, = self.lens.focused_menu_rows()
            text = self.lens.read_menu(row).lstrip(">+*!- ")
            if re.match(rf"^{re.escape(name)}(?: {{2,}}| +[+$0-9]|$)", text):
                return
            if try_build and text.startswith("BUILD"):
                assert self.pad("a") == BUILD
                return self.focus(name)
            self.pad("down")
        raise AssertionError((name, self.lens.snapshot().ui, self.lens.menu_text()))

    def goto(self, x, y):
        for i, dest, inc, dec in [(0, x, "right", "left"), (1, y, "down", "up")]:
            delta = dest - self.m[self.ui+i]
            for _ in range(abs(delta)):
                assert self.pad(inc if delta > 0 else dec) == FIELD
            assert self.m[self.ui+i] == dest, self.lens.snapshot()

    def buy(self, name, x=None, y=None):
        if x is None:
            assert self.pad("select") == DISPATCH
            self.focus("RESEARCH")
            assert self.pad("a") == TECH
        else:
            self.goto(x, y)
            assert self.pad("a") == CONTEXT
        self.focus(name, x is not None)
        before = self.state(intro.ORDERS)
        review = self.pad("a")
        if review not in (CONFIRM_BUILD, CONFIRM_TECH, CONFIRM_REPAIR, CONFIRM_SITE):
            raise AssertionError((name, self.lens.snapshot(), self.lens.menu_text()))
        if x is None:
            assert self.pad("a") == TECH
            assert self.pad("b") == DISPATCH
            assert self.pad("select") == FIELD
        else:
            assert self.pad("a") == FIELD, name
        price = self.state(intro.ORDERS) - before
        assert price > 0, (name, price)
        self.orders.append((self.p.frame_count, self.state(intro.CLOCK), name, x, y, price))

    def retire(self, x, y):
        self.goto(x, y)
        assert self.pad("a") == CONTEXT
        self.focus("SELL DRILL")
        salvage = self.lens.snapshot().mine["salvage"]
        assert self.pad("a") == CONFIRM_SITE
        assert self.pad("a") == FIELD
        credit = self.lens.snapshot().mine["salvage"] - salvage
        assert credit > 0
        self.orders.append((self.p.frame_count, self.state(intro.CLOCK), "SELL DRILL", x, y, -credit))

    def zoom(self):
        scale = self.lens.view()["scale"]
        assert self.pad("select") == DISPATCH
        self.focus(f"ZOOM TO {4-scale}X")
        assert self.pad("a") == FIELD
        assert self.lens.view()["scale"] == 4 - scale

    def depth(self):
        return self.m[self.s["_world_shaft_depth"]]

    def sink(self, y):
        while self.depth() < y:
            self.buy("SINK", 10, self.depth())

    def drift(self, y, start, end, lamps, rail_end, items):
        """Excavate outward from the shaft, light the pads and connect the rails."""
        side = 1 if end > 10 else -1
        for x in range(start, end+side, side):
            self.buy("TUNNEL", x, y)
            if x in lamps:
                self.buy("LAMP", x, y)
        for x in range(start, rail_end+side, side):
            self.buy("RAIL", x, y)
        for x, name in items:
            self.buy(name, x, y)

    def capitalize(self, amount):
        """Top up the House with paid work and deposit the proceeds at the pit."""
        while self.r("cash") < amount:
            self.shifts(earn=min(self.r("cash") + 160, amount))
        self.here()
        if self.lease(0, "fault") not in (0, E["DRY"]):
            self.fix(0)
        self.nav("WORKS")
        while self.r("cash") >= 24:
            self.act("DEPOSIT")
        self.enter()

    def detail(self, label, x, y):
        self.goto(x, y)
        self.zoom()
        self.shot(label)
        self.zoom()

    def tick(self, tick):
        self.wait(lambda: self.state(intro.CLOCK) >= tick and self.settled_mine(),
                  40 * max(1, tick - self.state(intro.CLOCK)) + 300)

    def until(self, condition, budget):
        """Leave the cartridge running until an observed field event."""
        limit = self.state(intro.CLOCK) + budget
        while self.state(intro.CLOCK) <= limit:
            s = self.lens.snapshot()
            if condition(s):
                return s
            self.tick(s.mine["tick"] + 1)
        raise AssertionError(("event missed", limit, s))

    def management(self):
        """Let the posted officer work the seams. Check for faults every three shifts."""
        for _ in range(30):
            self.here()
            if self.lease(0, "fault") == E["DRY"]:
                break
            self.fix(0)
            self.shifts(3)
        self.here()

    def run(self):
        self.launch()
        self.enter()
        self.drift(8, 11, 12, [12], 11, [(12, "DRILL")])
        self.tick(220)
        assert self.shot("first-cargo").mine["sold"] > 0

        # Move proceeds into the House, post Inez and take the pit to rank three.
        self.key("b", "MINE")
        self.nav("WORKS")
        self.act("WITHDRAW")
        self.shifts(earn=92)
        self.recruit(0, 0)
        self.here()
        self.nav("UPKEEP", 0)
        self.act("UPGRADE", 0)
        self.act("UPGRADE", 0)
        self.management()
        self.capitalize(415)
        for tech in ("EXTRACTION", "GUNNERY", "HAULAGE", "ARMOUR"):
            self.buy(tech)
        self.buy("ARMOUR LIFT", 10, 4)
        self.buy("TURRET", 9, 8)
        self.buy("ARC TURRET", 9, 8)
        self.buy("RAIL", 7, 8)
        self.buy("RAIL", 12, 8)
        self.buy("FAST CART", 8, 8)
        self.sink(12)
        self.drift(8, 13, 16, [15], 15, [(13, "BOILER"), (14, "HEAVY DRILL")])
        self.drift(8, 6, 3, [5], 4, [(5, "HEAVY DRILL")])
        self.detail("east", 13, 8)
        self.detail("west", 7, 8)
        self.goto(10, 10)
        self.tick(360)
        self.shot("eight")

        # Release two exhausted starter pads and build four more working levels.
        self.key("b", "MINE")
        self.management()
        self.capture("upper-statement")
        self.capitalize(760)
        self.retire(7, 8)
        self.retire(12, 8)
        self.drift(12, 9, 3, [8, 5], 4, [(3, "HEAVY DRILL")])
        self.sink(24)
        self.drift(16, 11, 16, [12, 15], 15, [(15, "HEAVY DRILL")])
        self.drift(16, 9, 6, [8], 7, [])
        self.drift(12, 11, 15, [12, 15], 14, [])
        self.drift(20, 11, 15, [12, 15], 14, [(11, "TURRET"), (15, "HEAVY DRILL")])
        self.drift(24, 9, 4, [8, 5], 5, [(4, "HEAVY DRILL")])
        self.drift(24, 11, 16, [12, 15], 15, [(16, "HEAVY DRILL")])
        self.goto(10, 26)
        self.shot("mid")

        # Reach bedrock, stock the lower branches and splice in express track.
        self.key("b", "MINE")
        self.management()
        self.capture("middle-statement")
        self.capitalize(1420)
        self.sink(56)
        self.drift(56, 11, 16, [12, 15], 15, [(12, "HEAVY DRILL"), (13, "BOILER"), (15, "HEAVY DRILL")])
        self.drift(56, 9, 4, [8, 5], 6, [(9, "TURRET"), (9, "ARC TURRET"), (6, "HEAVY DRILL")])
        self.drift(52, 9, 4, [8, 5], 5, [(8, "BOILER"), (5, "HEAVY DRILL")])
        self.drift(52, 11, 16, [12, 15], 14, [(11, "TURRET"), (14, "HEAVY DRILL")])
        self.drift(48, 11, 18, [12, 15, 18], 17, [(18, "HEAVY DRILL")])
        self.drift(48, 9, 4, [8, 5], 5, [(4, "HEAVY DRILL")])
        self.drift(44, 9, 6, [8], 8, [(8, "HEAVY DRILL")])
        self.drift(44, 11, 16, [12, 15], 15, [])
        for y in (48, 52, 56):
            self.buy("FAST CART", 11, y)
            self.buy("FAST CART", 9, y)
        self.goto(10, 58)
        deep = self.shot("deep")
        assert self.depth() == 56 and deep.mine["tech"] == 15
        assert len(deep.machines) == deep.mine["machine_count"] == 24
        self.detail("bottom", 13, 56)
        self.detail("foxfire", 16, 56)
        self.detail("bottom-west", 7, 56)
        self.detail("violet", 13, 52)

        # Watch the next incursion until both defences fire and the creature falls.
        self.goto(9, 57)
        self.zoom()
        self.until(lambda s: s.mine["wave"] > deep.mine["wave"], 200)
        breach = self.shot("breach")
        assert any(e["hp"] and e["y"] == 56 for e in breach.enemies)
        self.tick(breach.mine["tick"] + 3)
        fire = self.shot("counterfire")
        assert {m["kind"] for m in fire.machines if m["y"] >= 52 and m["phase"] == 2} >= {4, 7}
        self.tick(fire.mine["tick"] + 1)
        impact = self.shot("impact")
        assert any(e["phase"] == 4 and not e["hp"] for e in impact.enemies)
        self.zoom()
        self.goto(12, 58)
        self.tick(900)
        self.shot("after")

        # Follow a full load of grade-three ore from the deep lift to the sale.
        self.goto(10, 51)
        self.zoom()
        self.until(lambda s: s.lift["tier"] == 3 and 50 <= s.lift["y"] <= 52, 1600)
        lift = self.shot("gem-hoist")
        assert lift.lift["tier"] == 3 and lift.lift["load"] == 6
        self.zoom()
        self.goto(12, 0)
        self.goto(12, 4)
        self.shot("dawn")
        self.zoom()
        self.until(lambda s: s.mine["truck_tier"] == 3 and s.mine["truck_load"] == 6, 160)
        self.shot("gem-crane")
        self.zoom()
        self.goto(16, 4)
        self.zoom()
        truck = self.shot("gem-truck")
        assert truck.mine["truck_load"] == 6 and truck.mine["truck_tier"] == 3
        assert truck.mine["sold"] == lift.mine["sold"]
        self.zoom()
        self.goto(15, 7)
        self.tick(self.state(intro.CLOCK) + 24)
        final = self.shot("payday")
        assert final.mine["sold"] == truck.mine["sold"] + 6
        assert final.mine["revenue"] == truck.mine["revenue"] + 72
        assert final.mine["wave"] >= 5 and not final.mine["debt"]
        assert final.lift["hp"] == final.lift["max_hp"] == 32
        assert all(m["hp"] == m["max_hp"] for m in final.machines)
        assert {m["y"] for m in final.machines} == {4, 8, 12, 16, 20, 24, 44, 48, 52, 56}


def qualify(folder):
    hashes = (digest(ROM), digest(ROM.with_suffix(".noi")))
    t = Deep(folder)
    try:
        t.run()
    finally:
        result, _ = t.stop()
    assert hashes == (digest(ROM), digest(ROM.with_suffix(".noi")))
    result.update(rom_sha256=hashes[0], symbols_sha256=hashes[1], probe_sha256=digest(Path(__file__)),
                  pyboy=version("pyboy"), seed="51A7", loan=2, passed=True,
                  method="Cold boot with pad input. Native 160 by 144 LCD frames and read-only probes.",
                  order_fields=["frame", "tick", "label", "x", "y", "cost"],
                  orders=t.orders, mine_views=t.mine_views)
    return result


if __name__ == "__main__":
    assert __debug__, "The controller replay requires Python assertions"
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else ROM.parent / "deep"
    evidence = qualify(output)
    (output / "pad.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print("PASS", evidence["frames"], "frames,", len(evidence["pad"]), "inputs,", output)
