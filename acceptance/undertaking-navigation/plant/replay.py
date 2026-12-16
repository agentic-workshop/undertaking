#!/usr/bin/env python3
"""Verify both plant signal layers on the linked Hours cartridge."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "undertaking-hours/crowding"))
from replay import SURFACE_ORDER, capture, digest

DRILL = (7, 8)
WINCH = (10, 4)
SIGNALS = ("strike", "chips", "broken", "stopped")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    mine = args.mine.resolve()
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay")]
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    from playtest import BUILD, ROM
    from deep_test import Deep
    from native import BYTE_FIELDS, CART_FIELDS, ENEMY_COUNT, ENEMY_FIELDS, LAYOUT_SIZE
    from native import LIFT_FIELDS, MACHINE_FIELDS, MAX_MACHINES, WORD_FIELDS

    signal_source = (BUILD / "hours_machinery.h").read_text()
    first = int(re.search(r"HOURS_PLANT_OVERVIEW = (\d+)", signal_source)[1])
    stop = first + 3 * SIGNALS.index("stopped")
    detail = signal_source.split("hours_plant_patterns[4][6] = {")[1].split("};")[0]
    tables = []
    for letter in "ab":
        source = (BUILD / f"obj/zoom_patterns_{letter}.c").read_text()
        body = source.split("patterns[]={", 1)[1].split("};", 1)[0]
        tables.extend(bytes(map(int, row.split(","))) for row in re.findall(r"\s+(\d+(?:,\d+){15}),", body))
    marks = {}
    for name, row in zip(SIGNALS, re.findall(r"\{ (.*?) \}", detail)):
        words = [int(word.removesuffix("u"), 16) for word in row.split(", ")]
        marks[name] = {(tables[word & 2047], (word >> 11) & 7) for word in words if word}
    assert set(marks) == set(SIGNALS)

    class Probe(Deep):
        def __init__(self, out):
            out.mkdir(parents=True, exist_ok=True)
            super().__init__(out)
            self.machine = self.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS)
            self.cart = self.machine + MAX_MACHINES * len(MACHINE_FIELDS)
            self.lift = self.cart + 4 * len(CART_FIELDS)
            self.enemy = self.sim + LAYOUT_SIZE - ENEMY_COUNT * len(ENEMY_FIELDS)
            self.cells = self.s["_world_terrain_cells"]
            self.record = {}

        def zoom(self):
            scale = self.lens.view()["scale"]
            self.wait(self.settled_mine, 180)
            self.buttons.append((self.p.frame_count, "a+b"))
            self.p.button("a", delay=4)
            self.p.button("b", delay=4)
            self.advance(6)
            self.wait(lambda: self.settled_mine() and self.lens.view()["scale"] == 4 - scale, 220)

        def fixture(self, address, fields, **values):
            for key, value in values.items():
                self.m[address + fields.index(key)] = value

        def attack(self, x, y, target, timer, kind=1):
            self.m[self.enemy:self.enemy + 7] = [x, y, kind, 6, timer, 3, target]

        def clear_enemies(self):
            self.m[self.enemy:self.enemy + 21] = [0] * 21

        def next(self, ticks=1):
            now = self.lens.snapshot().mine["tick"]
            start = self.p.frame_count
            self.tick(now + ticks)
            return self.p.frame_count - start

        def signal(self, cell, scale, obj=False):
            if scale == 1:
                tile, attr, _ = cell["tiles"][0]
                ids = {item[1] for item in cell["objects"]} if obj else ({tile} if not attr & 8 else set())
                return {SIGNALS[(i - first) // 3] for i in ids if first <= i < first + 12}
            patterns = {(pattern, attr & 7) for _, attr, pattern in cell["tiles"]}
            # Native pattern bytes may be leased to any VRAM slot.
            return {name for name, pieces in marks.items() if pieces <= patterns}

        def frame(self, name, site, expected=None, obj=False):
            frame, cells = capture(self, name, [site])
            signals = self.signal(cells[site], frame["view"]["scale"], obj)
            assert signals == ({expected} if expected else set()), (
                name, site, signals, expected, frame["view"]["tick"],
                frame["cells"][f"{site[0]},{site[1]}"], frame["carts"], frame["lift"])
            snapshot = self.lens.snapshot()
            frame.update(signal=expected, enemies=snapshot.enemies)
            self.record[name] = frame
            return frame

    def scene(game, scale):
        game.launch()
        game.enter()
        game.m[game.sim:game.sim+2] = [132, 0]
        game.goto(9, 8)
        if scale == 3:
            game.zoom()
        game.frame("ready-drill", DRILL)
        drill = game.machine + 2 * len(MACHINE_FIELDS)
        game.fixture(drill, MACHINE_FIELDS, hp=2)
        game.attack(8, 8, 2, timer=3)
        game.next()
        pre = game.frame("drill-windup", DRILL)
        assert pre["machines"][2]["hp"] == 2 and pre["enemies"][0]["timer"] == 2
        game.next(2)
        hit = game.frame("drill-impact", DRILL, "strike")
        assert hit["machines"][2]["hp"] == 0
        game.next(2)
        game.frame("drill-fragments", DRILL, "chips")
        game.next(2)
        game.frame("drill-offline", DRILL, "broken")
        game.clear_enemies()
        game.next(6)
        game.frame("drill-still-offline", DRILL, "broken")
        game.buy("REPAIR", *DRILL)
        game.goto(9, 8)
        repaired = game.frame("drill-repaired", DRILL)
        assert repaired["machines"][2]["hp"] == repaired["machines"][2]["max_hp"]

        # The machine is intact. With the rock exhausted it should show
        # a pause sign, never the repair cross. Refilling only the seam
        # must clear the badge on the next working tick.
        ground = game.cells + 20 * (DRILL[1] + 1) + DRILL[0]
        rock = game.m[ground]
        assert 0 < rock < 0x80
        game.m[ground] = 0
        game.next()
        dry = game.frame("drill-dry", DRILL, "stopped")
        assert dry["machines"][2]["hp"] == repaired["machines"][2]["hp"]
        game.m[ground] = rock
        game.next()
        game.frame("drill-working-again", DRILL)

        game.goto(11, 4)
        # Hoist head is the combat target even when the carriage is downshaft.
        game.fixture(game.lift, LIFT_FIELDS, y=8, phase=0, hp=2)
        game.attack(10, 5, 255, timer=2)
        game.next()
        game.frame("winch-windup", WINCH)
        game.next()
        hit = game.frame("winch-impact", WINCH, "strike")
        assert hit["lift"]["hp"] == 0 and hit["lift"]["y"] == 8
        game.next(4)
        game.frame("winch-offline", WINCH, "broken")
        game.goto(10, 8)
        game.frame("cage-offline", (10, 8), "broken", obj=True)
        game.clear_enemies()
        game.buy("REPAIR", *WINCH)
        game.goto(11, 4)
        repaired = game.frame("winch-repaired", WINCH)
        assert repaired["lift"]["hp"] == repaired["lift"]["max_hp"]

        # Stage a cart for each kind of attack through the real freight and combat paths.
        # Their timers and positions after combat come from the cartridge.
        game.goto(8, 8)
        for kind, target, enemy_xy, contact in ((4, 240, (8, 8), (9, 8)),
                                                (6, 247, (10, 8), (8, 8))):
            action = "mite" if kind == 4 else "shove"
            game.fixture(game.lift, LIFT_FIELDS, y=4, target=4, phase=0, load=0, timer=0)
            for i in range(1, 4):
                game.fixture(game.cart + i * len(CART_FIELDS), CART_FIELDS, y=64, phase=0, load=0)
            game.m[game.cart:game.cart + len(CART_FIELDS)] = [9, 8, 0, 0, 1, 0x80, 2]
            game.attack(*enemy_xy, target, timer=1, kind=kind)
            game.next()
            hit = game.frame(f"cart-{action}", contact, "strike", obj=True)
            assert hit["carts"][0]["x"] == contact[0]
            assert hit["carts"][0]["timer"] == (0x2c if kind == 4 else 0x28)
            game.clear_enemies()
            game.next(4)
            game.frame(f"cart-{action}-braked", contact, "stopped", obj=True)
            game.next(10)
            game.frame(f"cart-{action}-cleared", contact, obj=True)

    def crowd(game):
        game.launch()
        game.enter()
        game.goto(3, 4)
        # Layout from the stable 16-yard-plus-five-gallery density replay.
        # Leave the starter boiler, crane, drill and shaft exactly where they are.
        surface = game.s["_world_surface_buildings"]
        locations = [(x, 4) for x in SURFACE_ORDER] + [(x, 8) for x in range(2, 7)]
        for i, (x, y) in enumerate(locations, 3):
            addr = game.machine + i * len(MACHINE_FIELDS)
            game.m[addr:addr + len(MACHINE_FIELDS)] = [x, y, 4, 14, 14, 0, 0, 0, 0, 0, 0]
            if y == 4:
                game.m[surface + x] = 4
            else:
                game.m[game.cells + 7*20 + x] = 0xc0
                game.m[game.cells + 8*20 + x] = 0x8b
        game.m[game.sim + 2 * len(WORD_FIELDS) + BYTE_FIELDS.index("machine_count")] = 24
        game.next()
        frame, cells = capture(game, "crowded-yard-1x", [(x, 4) for x in SURFACE_ORDER])
        assert len(frame["machines"]) == 24
        assert all(cell["tiles"][0][0] == stop for cell in cells.values())
        assert all(game.signal(cell, 1) == {"stopped"} for cell in cells.values())
        game.record["crowded-yard-1x"] = frame
        game.zoom()
        seen = set()
        for x in (3, 6, 9, 12, 15, 19):
            game.goto(x, 4)
            view = game.lens.view()
            visible = [(col, 4) for col in SURFACE_ORDER if 0 <= col * 24 - view["x"] <= 136]
            frame, cells = capture(game, f"crowded-yard-3x-{x:02d}", visible)
            assert all(game.signal(cell, 3) == {"stopped"} for cell in cells.values())
            seen.update(cells)
            game.record[f"crowded-yard-3x-{x:02d}"] = frame
        assert seen == {(x, 4) for x in SURFACE_ORDER}
        game.zoom()
        gallery = [(x, 8) for x in range(2, 7)]
        game.goto(4, 8)
        frame, cells = capture(game, "crowded-gallery-1x", gallery)
        assert all(cell["tiles"][0][0] == stop + 1 for cell in cells.values())
        game.record["crowded-gallery-1x"] = frame
        game.zoom()
        game.goto(2, 8)
        frame, cells = capture(game, "crowded-gallery-3x", gallery)
        assert all(game.signal(cell, 3) == {"stopped"} for cell in cells.values())
        game.record["crowded-gallery-3x"] = frame
        hits = [(2, 8), (5, 8), (6, 8)]
        for i, (source, site, beast) in enumerate(zip((3, 4, 5), hits, (1, 6, 7))):
            target = 3 + locations.index(site)
            game.fixture(game.machine + target * len(MACHINE_FIELDS), MACHINE_FIELDS, hp=2)
            enemy = game.enemy + i * len(ENEMY_FIELDS)
            game.m[enemy:enemy + len(ENEMY_FIELDS)] = [source, 8, beast, 6, 1, 3, target]
        game.next()
        frame, cells = capture(game, "three-same-tick-strikes-3x", hits)
        assert all(game.signal(cell, 3) == {"strike"} for cell in cells.values())
        game.record["three-same-tick-strikes-3x"] = frame
        game.clear_enemies()
        # A posted, powered-capable turret waiting with no target has no marker.
        game.goto(7, 8)
        game.goto(8, 8)
        # Keep the entire turret clear of the dial and cash windows.
        view = game.lens.view()
        assert 0 <= DRILL[0] * 24 - view["x"] <= 136 - 24, view
        game.fixture(game.machine + 2 * len(MACHINE_FIELDS), MACHINE_FIELDS,
                     kind=4, phase=0, timer=0, connected=0, ore=0)
        game.m[game.cells + 8*20 + 7] = 0x8b
        game.next()
        quiet = game.frame("staffed-turret-waiting-3x", DRILL)
        assert not quiet["machines"][2]["powered"]
        game.zoom()
        game.frame("staffed-turret-waiting-1x", DRILL)
        # Measure ready-to-ready native cadence while the 24 machines are registered.
        for scale in (1, 3):
            game.record[f"cadence-{scale}x"] = [game.next() for _ in range(20)]
            if scale == 1:
                game.zoom()

    output = dict(rom_sha256=digest(ROM.read_bytes()), symbols_sha256=digest(ROM.with_suffix(".noi").read_bytes()))
    for name, check in (("overview", lambda game: scene(game, 1)),
                        ("detail", lambda game: scene(game, 3)), ("crowd", crowd)):
        game = Probe(args.out / name)
        try:
            check(game)
            output[name] = dict(captures=game.record, pad=game.buttons,
                                min_sp=hex(game.min_sp), orders=game.orders)
            print(name, "passed", flush=True)
        finally:
            game.p.stop(save=False)
    (args.out / "results.json").write_text(json.dumps(output, indent=2) + "\n")


if __name__ == "__main__":
    main()
