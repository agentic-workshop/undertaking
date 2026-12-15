#!/usr/bin/env python3
"""Sign Nine Bells before its first giant and replay the incursion from a cold boot."""

from argparse import ArgumentParser
from pathlib import Path
import sys

JOURNEYS = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(JOURNEYS), str(JOURNEYS / "gallery")]
from play_gallery import Gallery, RELIEVE, ROM, E, intro, run_stage
from native import CONFIRM_REPAIR, CONTEXT, FIELD, ore_stock, packed_floor

PIT = E["HOME_PIT"]
FLOOR = 24
SENTRY = (9, FLOOR)
COPPER_DRILL = (14, FLOOR)
WET_FACE = (8, FLOOR)
WATCH_VIEW = (11, FLOOR)
COPPER_VIEW = (13, FLOOR)
GIANT_FUNGUS = 6
SIGNAL_WINDOW = 58


class Depths(Gallery):
    def pad(self, button):
        interaction = super().pad(button)
        # Release for at least four frames between four-frame button holds.
        elapsed = self.p.frame_count - self.buttons[-1][0]
        self.advance(max(0, 8 - elapsed))
        self.wait(self.settled_mine, 180)
        return interaction

    def overview(self):
        self.pick("OP_ENTER", target="field")
        self.wait(self.settled_mine, 180)
        if self.lens.view()["scale"] == 3:
            self.zoom()
        assert self.lens.view()["reticle"] == [10, 4]

    def close_view(self, site):
        self.goto(*site)
        self.zoom()
        view = self.lens.view()
        assert view["scale"] == 3 and view["reticle"] == list(site) and not view["fallback_reason"]

    def set_post(self, site, posted):
        index = self.station_index(site)
        self.choose("CREW", index if posted else index + RELIEVE)
        assert self.posted(index) == posted

    def posted(self, index):
        return bool(self.crew_read("assigned", index // 8) & (1 << (index % 8)))

    def station_book(self):
        self.nav("CREWS", PIT)
        self.tab(1)

    def countdown(self):
        return self.m[self.s["_wave_countdown"]]

    def copper_stock(self):
        return ore_stock(self.lens.topology(), *COPPER_DRILL)

    def observe(self, event, capture=False):
        state = self.lens.snapshot()
        view = self.lens.view() if self.settled_mine() else None
        if capture:
            assert view and view["tick"] == state.mine["tick"] and not view["fallback_reason"]
            self.capture(event)
            self.captures[event].update(
                page="FIELD", scale=view["scale"], origin=[view["x"], view["y"]], reticle=view["reticle"]
            )
        self.pending.append(
            dict(
                event=event, frame=self.p.frame_count, depth=self.depth(), view=view,
                countdown=self.countdown(), bunker=self.crew_read("bunker"), copper=self.copper_stock(),
                machinery=state.machines, mine=state.mine, lift=state.lift, enemies=state.enemies,
            )
        )
        return state

    def raise_build_funds(self):
        self.ready(308)
        for patent in ("EXTRACTION", "GUNNERY", "DRAINAGE"):
            self.study(E["HX_" + patent])
        self.fuel(32, "fuel-for-deep-works")
        self.here()
        self.station_book()
        # A producing office shift sweeps the surplus into the House. Relieve
        # the stations while financing one continuous set of construction orders.
        for i, machine in enumerate(self.lens.snapshot().machines):
            if self.posted(i):
                self.set_post((machine["x"], machine["y"]), False)
        self.here()
        self.nav("WORKS")
        for _ in range(8):
            if self.state(intro.CASH) >= 156:
                break
            self.choose("DEPOSIT")
        assert self.state(intro.CASH) >= 156, self.dump()
        self.here()

    def build_works(self):
        self.overview()
        assert self.depth() == 12
        self.sink(FLOOR)
        # The deed opens the chamber at x14 when the shaft reaches depth 24.
        assert packed_floor(self.lens.topology()["cells"][FLOOR][COPPER_DRILL[0]])
        assert self.copper_stock() == 60
        for x in (11, 12, 13):
            self.buy("TUNNEL", x, FLOOR)
        self.buy("LAMP", 13, FLOOR)
        for x in (11, 12, 13):
            self.buy("RAIL", x, FLOOR)
        self.buy("HEAVY DRILL", *COPPER_DRILL)
        self.buy("TUNNEL", *SENTRY)
        self.buy("LAMP", *SENTRY)
        self.buy("TURRET", *SENTRY)
        self.buy("LAMP", 16, FLOOR)
        assert len(self.orders) == 15 and sum(order[-1] for order in self.orders) == 124
        self.pending.append(dict(event="paid construction", orders=self.orders.copy()))
        self.key("b", "MINE")
        self.staff(((9, 12), (12, 8), SENTRY, COPPER_DRILL))
        self.fuel(32, "working-bunker")
        self.fund_pit(40)

    def repair_sentry(self):
        self.goto(*SENTRY)
        before = self.state(intro.ORDERS)
        assert self.pad("a") == CONTEXT
        self.focus("REPAIR")
        assert self.pad("a") == CONFIRM_REPAIR
        self.capture("sentry-repair-quote")
        assert self.pad("a") == FIELD
        sentry = self.lens.snapshot().machine(*SENTRY)
        assert self.state(intro.ORDERS) > before and sentry["hp"] == sentry["max_hp"]

    def sign_before_giant(self):
        self.raise_build_funds()
        self.build_works()
        self.overview()
        self.close_view(WATCH_VIEW)
        self.until(lambda state: state.mine["wave"] == 1 and state.hostiles(), 260)
        self.observe("first-natural-wave", capture=True)
        # Temporarily halt the copper rig while its stock is still worth
        # defending. The watch stays posted through the first three waves.
        self.tick(422)
        stock = self.copper_stock()
        assert stock > 20
        self.key("b", "MINE")
        self.station_book()
        self.set_post(COPPER_DRILL, False)
        self.here()
        self.overview()
        self.until(lambda state: state.mine["wave"] == 3 and state.hostiles(), 300)
        self.until(lambda state: not state.hostiles(), 65)
        assert self.copper_stock() == stock
        self.observe("third-wave-cleared")
        self.key("b", "MINE")
        self.station_book()
        self.set_post(COPPER_DRILL, True)
        assert sum(self.crew_read("assigned", i).bit_count() for i in range(3)) == 4
        self.capture("restored-roster")
        self.fuel(32, "signed-bunker")
        self.fund_pit(72)
        self.overview()
        self.repair_sentry()
        self.close_view(WATCH_VIEW)
        delay = self.countdown() - SIGNAL_WINDOW
        assert delay > 0
        self.tick(self.state(intro.CLOCK) + delay)
        state = self.observe("pre-giant", capture=True)
        tower = state.machine(*SENTRY)
        assert state.mine["wave"] == 3 and not state.hostiles() and self.countdown() == SIGNAL_WINDOW
        assert tower["hp"] == tower["max_hp"] and state.lift["hp"] == state.lift["max_hp"]
        assert self.copper_stock() > 12 and self.crew_read("bunker") >= 24
        assert state.machine(*COPPER_DRILL)["connected"] and state.mine["steam_service"]
        assert not state.mine["debt"]
        self.key("b", "MINE")
        self.save("signed-depths")

    def cold_visit(self):
        self.check("MINE")
        state = self.observe("working mine restored")
        assert self.depth() == FLOOR and state.mine["wave"] == 3 and self.countdown() == SIGNAL_WINDOW
        assert state.lift["hp"] and self.crew_read("hands") == 4
        assert all(self.posted(self.station_index(site)) for site in (COPPER_DRILL, SENTRY))
        self.overview()
        self.close_view(WATCH_VIEW)
        before = self.observe("cold-workings", capture=True)
        stock = self.copper_stock()
        arrival = self.until(
            lambda state: state.mine["wave"] == 4 and
            any(enemy["kind"] == GIANT_FUNGUS and enemy["hp"] for enemy in state.enemies),
            SIGNAL_WINDOW + 60,
        )
        self.tick(arrival.mine["tick"] + 11)
        attack = self.observe("cavern-watch", capture=True)
        assert any(enemy["kind"] == GIANT_FUNGUS and enemy["hp"] and enemy["y"] == FLOOR
                   for enemy in attack.enemies)
        assert attack.machine(*SENTRY)["powered"]
        assert attack.mine["extracted"] > before.mine["extracted"] and self.copper_stock() < stock
        self.until(lambda state: not state.hostiles(), 75)
        after = self.observe("giant-repelled", capture=True)
        assert 0 < after.machine(*SENTRY)["hp"] < before.machine(*SENTRY)["hp"]
        assert after.lift["hp"] == before.lift["hp"]
        self.zoom()
        self.close_view(COPPER_VIEW)
        self.observe("copper-face", capture=True)
        self.zoom()

        # Check the visit's alternate investment with a real paid field order.
        self.goto(*WET_FACE)
        cells = self.lens.topology()["cells"]
        assert not packed_floor(cells[FLOOR][WET_FACE[0]]) and self.hh("science", E["HX_DRAINAGE"])
        self.buy("TUNNEL", *WET_FACE)
        assert packed_floor(self.lens.topology()["cells"][FLOOR][WET_FACE[0]])
        assert self.orders[-1][-1] == 4
        self.pending.append(dict(event="paid aquifer cut", order=self.orders[-1]))
        self.close_view(WET_FACE)
        self.observe("west-cut", capture=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    output, rom = args.output.resolve(), args.rom.resolve()
    run_stage(output, rom, "depths", "gallery", "sign_before_giant", owner_class=Depths)
    run_stage(output, rom, "depths-check", "depths", "cold_visit", owner_class=Depths, read_only=True)


if __name__ == "__main__":
    main()
