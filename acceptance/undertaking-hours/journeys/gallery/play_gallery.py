#!/usr/bin/env python3
"""Extend the Nine Bells mine with paid orders and sign a playable checkpoint."""

from argparse import ArgumentParser
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from play import E, Owner, ROM, TABLE, run_stage

import deep_test
from deep_test import Deep, Lens, intro
from native import FIELD, ore_stock


COAL_FACE = (8, 12)
TOWER = (9, 12)
EAST_DRILL = (12, 8)
GALLERY_VIEW = (9, 10)
PAN_PRESS_INTERVAL = 8  # Deep.pad holds four frames. Leave at least four released.
HIRE = 48
RELIEVE = 24
COAL_DELIVERY = 4  # Large delivery, Nine Bells pit.


class Gallery(Deep, Owner):
    def __init__(self, out, ram, rom):
        Owner.__init__(self, out, ram, rom)
        deep_test.ROM = rom
        self.lens = Lens(self)
        self.orders = []

    def crew_read(self, name, index=0):
        crew = self.s["_realm"] + TABLE["Realm"]["hours"][0] + TABLE["Hours"]["crew"][0]
        return self.read("HoursCrew", crew, name, index)

    def station_index(self, site):
        return next(
            i
            for i, machine in enumerate(self.lens.snapshot().machines)
            if (machine["x"], machine["y"]) == site
        )

    def fund_pit(self, minimum):
        self.ready(75)
        self.here()
        fault = self.lease(E["HOME_PIT"], "fault")
        if fault not in (0, E["DRY"]):
            self.nav("UPKEEP", E["HOME_PIT"])
            self.choose("RELIEVE" if fault == E["STRIKE"] else "REPAIR")
            self.here()
        self.nav("WORKS")
        # A producing office shift remits the surplus to the House. The
        # field orders need the operating cash in the till before we enter.
        for _ in range(7):
            if self.state(intro.CASH) >= minimum:
                break
            self.choose("DEPOSIT")
        assert self.state(intro.CASH) >= minimum, self.dump()
        self.here()

    def staff(self, sites):
        indices = [self.station_index(site) for site in sites]
        self.nav("CREWS", E["HOME_PIT"])
        self.tab(0)
        for _ in range(4 - self.crew_read("hands")):
            self.choose("CREW", HIRE)
        self.tab(1)
        for index in indices:
            byte, bit = index // 8, 1 << (index % 8)
            if not self.crew_read("assigned", byte) & bit:
                self.choose("CREW", index)
            assert self.crew_read("assigned", byte) & bit
        self.capture("posted-hands")

    def fuel(self, minimum, capture):
        self.ready(65)
        self.here()
        self.nav("CREWS", E["HOME_PIT"])
        self.tab(0)
        self.nav("SUPPLY", E["HOME_PIT"])
        while self.crew_read("bunker") < minimum:
            before = self.crew_read("bunker")
            self.choose("FUEL", COAL_DELIVERY)
            assert self.crew_read("bunker") > before
        self.capture(capture)
        self.here()

    def view_gallery(self, name):
        self.pick("OP_ENTER", target="field")
        self.wait(self.settled_mine, 180)
        if self.lens.view()["scale"] != 1:
            self.zoom()
        assert self.lens.view()["reticle"] == [10, 4]
        for button in ("left",) + ("down",) * 6:
            assert self.pad(button) == FIELD
            elapsed = self.p.frame_count - self.buttons[-1][0]
            self.advance(max(0, PAN_PRESS_INTERVAL - elapsed))
        assert self.lens.view()["reticle"] == list(GALLERY_VIEW)
        self.zoom()
        view = self.lens.view()
        assert view["scale"] == 3 and view["reticle"] == list(GALLERY_VIEW)
        assert not view["fallback_reason"]
        snapshot = self.lens.snapshot()
        for site in (COAL_FACE, TOWER, EAST_DRILL):
            machine = snapshot.machine(*site)
            assert machine and machine["hp"], (site, snapshot.machines)
        assert snapshot.machine(*COAL_FACE)["connected"]
        coal_left = ore_stock(self.lens.topology(), *COAL_FACE)
        assert coal_left and snapshot.mine["steam_service"]
        self.capture(name)
        self.captures[name].update(
            page="FIELD", scale=view["scale"], origin=[view["x"], view["y"]], reticle=view["reticle"]
        )
        self.pending.append(
            dict(
                event=name,
                frame=self.p.frame_count,
                view=view,
                depth=self.depth(),
                machines=snapshot.machines,
                pit=snapshot.mine,
                lift=snapshot.lift,
                bunker=self.crew_read("bunker"),
                coal_face_stock=coal_left,
            )
        )
        return snapshot

    def expand(self):
        self.ready(84)
        self.cabinet("ORDERS", E["HOME_PIT"])
        assert "Instruction completed" in self.lines()
        assert "Column 8  Depth 12" in self.lines()
        self.capture("shaw-fuel-order")
        # Keep coal in the seam while the owner raises the field funds.
        self.cabinet("CREWS", E["HOME_PIT"])
        self.tab(1)
        self.choose("CREW", self.station_index(COAL_FACE) + RELIEVE)
        self.ready(155)
        self.fuel(9, "fuel-for-construction")
        self.fund_pit(75)
        self.enter()
        assert self.depth() == 12 and self.lens.snapshot().machine(*COAL_FACE)["connected"]
        self.drift(8, 11, 12, [12], 11, [(12, "DRILL")])
        self.buy("LAMP", *COAL_FACE)
        self.buy("RAIL", *COAL_FACE)
        self.buy("TURRET", *TOWER)
        self.pending.append(dict(event="paid field orders", orders=self.orders))
        self.key("b", "MINE")
        self.staff((EAST_DRILL, COAL_FACE, TOWER))
        self.fuel(25, "bunker-register")
        self.fund_pit(75)
        self.view_gallery("working-gallery")
        self.key("b", "MINE")
        self.save("signed-gallery")

    def cold_visit(self):
        self.check("MINE")
        assert self.depth() == 12 and self.crew_read("hands") == 4
        assert self.crew_read("bunker") > 8
        before = self.view_gallery("cold-gallery")
        self.tick(before.mine["tick"] + 40)
        after = self.lens.snapshot()
        assert after.mine["extracted"] > before.mine["extracted"]
        assert after.mine["steam_service"] and not after.mine["debt"]
        self.pending.append(
            dict(
                event="ore extracted after cold resume",
                frame=self.p.frame_count,
                ticks=[before.mine["tick"], after.mine["tick"]],
                extracted=[before.mine["extracted"], after.mine["extracted"]],
                sold=[before.mine["sold"], after.mine["sold"]],
                coal_face_stock=ore_stock(self.lens.topology(), *COAL_FACE),
            )
        )
        self.key("b", "MINE")
        self.nav("CREWS", E["HOME_PIT"])
        self.tab(1)
        assert sum(line.endswith("Posted") for line in self.lines()) == 4
        self.capture("cold-posts")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    output, rom = args.output.resolve(), args.rom.resolve()
    run_stage(output, rom, "gallery", "commission", "expand", owner_class=Gallery)
    run_stage(output, rom, "gallery-check", "gallery", "cold_visit", owner_class=Gallery, read_only=True)


if __name__ == "__main__":
    main()
