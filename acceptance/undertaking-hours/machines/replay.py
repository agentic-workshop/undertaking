#!/usr/bin/env python3
"""Compare native machine cells and their OAM sources in the Hours renderer."""

import argparse
import json
import os
from pathlib import Path
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "crowding"))
from replay import SURFACE_ORDER, artwork, capture, depiction, digest


def visible(view, x, y):
    scale = view["scale"] * 8
    left, top = (x * scale - view["x"], y * scale - view["y"])
    return 0 <= left <= 160 - scale and 0 <= top <= 128 - scale


def frame(game, name, sites):
    game.wait(game.settled_mine, 180)
    view = game.lens.view()
    return capture(game, name, [(x, y) for x, y in sites if visible(view, x, y)])


def surface(game):
    sites = [(x, 4) for x in sorted(SURFACE_ORDER)]
    game.goto(3, 4)
    baseline, empty = frame(game, "yard-before", sites)
    # Bypass the repeated wage-and-deposit setup from ONO-190. Every machine
    # below still uses the normal controller order, validation and debit.
    game.m[game.sim:game.sim + 2] = list((500).to_bytes(2, "little"))
    for x in SURFACE_ORDER:
        game.buy("TURRET", x, 4)
    game.goto(3, 4)
    overview, small = frame(game, "yard-dense-1x", sites)
    assert len(game.orders) == len(sites) and all(order[-1] == 16 for order in game.orders)
    machine_cells, image_cells = [], []
    for site in sites:
        assert game.lens.snapshot().machine(*site)["kind"] == 4
        assert depiction(small[site]) != depiction(empty[site]), site
        assert not artwork(small[site], {14, 15, 49, 50}), site
        machine_cells.append(small[site]["tiles"][0][0])
        image_cells.append(len(set(small[site]["pixels"])))
    assert len(set(machine_cells)) == 1 and min(machine_cells) >= 128
    assert min(image_cells) >= 3

    game.zoom()
    detail, witnessed, references = [], set(), {}
    for x in (3, 6, 9, 12, 15, 19):
        game.goto(x, 4)
        sample, cells = frame(game, f"yard-dense-3x-{x:02d}", sites)
        for site, cell in cells.items():
            # The body is mirrored on either side of the shaft. Tile patterns
            # remain nonempty and match the stationary reference on that side.
            side = site[0] > 10
            key = depiction(cell)
            assert len(set(key)) >= 6 and not artwork(cell, {14, 15, 49, 50}), site
            assert references.setdefault(side, key) == key, site
            witnessed.add(site[0])
        detail.append(sample)
    assert witnessed == set(SURFACE_ORDER), sorted(set(SURFACE_ORDER) - witnessed)
    game.zoom()
    surface_orders = game.orders[:]

    # Fill the five spare registry slots with real, legal gallery orders.
    gallery_sites = [(x, 8) for x in range(2, 7)]
    for x in range(6, 1, -1):
        game.buy("TUNNEL", x, 8)
        if x in (5, 3):
            game.buy("LAMP", x, 8)
    for x, y in gallery_sites:
        game.buy("TURRET", x, y)
    game.goto(4, 8)
    full_small, cells = frame(game, "24-positions-1x", sites + gallery_sites)
    assert len(full_small["machines"]) == 24
    assert all(cells[site]["tiles"][0][0] >= 128 for site in gallery_sites)
    game.zoom()
    full_large, cells = frame(game, "24-positions-3x", gallery_sites)
    assert len(full_large["machines"]) == 24
    assert set(cells) == set(gallery_sites)
    assert all(len(set(depiction(cell))) >= 6 for cell in cells.values())
    game.zoom()

    # Move the starter's paid hand onto the first tower using its crew book.
    from playtest import E
    assert game.pad("select") == 9
    game.focus("CREW REGISTER")
    game.key("a", "CREWS")
    crew_argument = E["HOME_PIT"] << 6
    game.tab(1)
    game.act("CREW", crew_argument | 26)
    game.act("CREW", crew_argument | 3)
    game.back("field")
    game.pad("b")
    crew_sites = [(5, 4), (6, 4), (7, 8)]
    game.goto(5, 4)
    staffed_small, small_cells = frame(game, "post-moved-1x", crew_sites)
    assert small_cells[(5, 4)]["tiles"][0][0] == machine_cells[0] + 1
    assert small_cells[(6, 4)]["tiles"][0][0] == machine_cells[0]
    assert small_cells[(7, 8)]["tiles"][0][0] % 2 == 0
    game.zoom()
    staffed_large, large_cells = frame(game, "post-moved-3x", crew_sites)
    assert set(large_cells) >= {(5, 4), (6, 4)}
    assert depiction(large_cells[(5, 4)]) != depiction(large_cells[(6, 4)])
    assert depiction(large_cells[(6, 4)]) == references[False]
    game.zoom()

    # Use an exhausted seam fixture so retirement stays a pad operation.
    # Let the exact outstanding freight finish before asking for the sale.
    game.m[game.s["_world_terrain_cells"] + 9*20 + 7] = 0
    game.until(lambda s: not s.machine(7, 8)["ore"] and
               not any(c["phase"] and c["target"] == 2 for c in s.carts), 90)
    game.goto(7, 8)
    game.zoom()
    _, intact_drill = frame(game, "before-retirement-3x", [(7, 8)])
    game.zoom()
    game.retire(7, 8)
    game.goto(7, 8)
    sold_small, empty_drill = frame(game, "retired-drill-1x", [(7, 8), (5, 4)])
    assert len(sold_small["machines"]) == 23
    assert empty_drill[(7, 8)]["tiles"][0][0] < 128
    assert empty_drill[(5, 4)]["tiles"][0][0] == machine_cells[0] + 1
    game.zoom()
    sold_large, empty_drill = frame(game, "retired-drill-3x", [(7, 8)])
    assert len(sold_large["machines"]) == 23
    assert depiction(empty_drill[(7, 8)]) != depiction(intact_drill[(7, 8)])
    game.zoom()

    return dict(overview=overview, baseline=baseline, details=detail,
                visible_1x=len(machine_cells), visible_3x=len(witnessed),
                capacity=(full_small, full_large), posted=(staffed_small, staffed_large),
                retired=(sold_small, sold_large),
                surface_orders=surface_orders, orders=game.orders[:], book_orders=game.events)


def gallery(game, layout):
    """Inject a fixed passing-cart snapshot and leave render state untouched."""
    machine_base, cart_base = layout
    cells = game.s["_world_terrain_cells"]
    target = (7, 8)
    game.goto(8, 8)
    # Rail over the starting drill, plus two floor cells on the same route.
    for x in (5, 6):
        game.m[cells + 7*20 + x] = 0xc0
        game.m[cells + 8*20 + x] = 0x88
    game.m[cells + 8*20 + 7] |= 8
    before_after = []
    unchanged_pixels, wagon_pixels = [], 0
    samples = {}
    for scale in (1, 3):
        if scale == 3:
            game.zoom()
        rows = []
        for phase, cart in (("before", 8), ("passing", 7), ("after", 6), ("coal", 7)):
            # The game may run between pad samples. Start each capture at the
            # same running pose, put the cart on a short brake, and request a
            # redraw from two normal cursor moves.
            original_tick = game.lens.snapshot().mine["tick"]
            game.m[machine_base + 2*11 + 7] = 1
            game.m[machine_base + 2*11 + 9] = 1
            load, movement = (2, 3) if phase == "coal" else (0, 1)
            game.m[cart_base:cart_base + 7] = [cart, 8, load, 0, movement, 0x3f, 2]
            game.pad("down")
            game.pad("up")
            tick = game.lens.snapshot().mine["tick"]
            game.tick(max((original_tick | 1) + 1, tick + (tick & 1)))
            card, observed = frame(game, f"drill-{phase}-{scale}x", [target])
            assert observed and any(c["x"] == cart and c["y"] == 8 and c["load"] == load
                                    for c in card["carts"]), card
            rows.append(observed[target])
            samples[f"{scale}x_{phase}"] = card
        before, crossing, after, coal = rows
        unchanged_pixels.append(sum(a == b for a, b in zip(before["pixels"], crossing["pixels"])))
        current = [depiction(x) for x in rows[:3]]
        surviving = sum(a == b == c for a, b, c in zip(*current))
        if scale == 1:
            assert current[0][0][1] == current[1][0][1] == current[2][0][1]
            surviving = 1
            assert before["tiles"][0][0] == 131, "the default paid drill hand must own the inlay"
            assert not any(artwork(sample, {4, 5, 6, 7}) for sample in rows)
            wagon_pixels = len(artwork(crossing, {8, 9, 10}))
            assert wagon_pixels, "the cart must keep visible pixels"
            assert artwork(coal, {9}), "a loaded coal cart must keep its cargo pixels"
            assert any(oam[4] & 7 == 6 and oam[5] == 9 for oam in samples["1x_coal"]["oam"])
        else:
            assert current[0][:6] == current[1][:6] == current[2][:6]
            assert current[0][6:] == current[2][6:] and current[1][6:] != current[0][6:], [
                (record["view"]["tick"], record["cells"]["7,8"]["bg"][6:]) for record in
                (samples[f"3x_{phase}"] for phase in ("before", "passing", "after"))
            ]
            assert not artwork(crossing, {4, 5, 6, 7, 8, 9, 10})
            assert depiction(coal)[:6] == current[1][:6]
            assert depiction(coal)[7] != current[1][7] and coal["tiles"][7][1] & 7 == 4
        before_after.append(surviving)
    game.zoom()
    # The shaft's VRAM bank bit belongs to the original cable. It must
    # never be interpreted as a wagon or a surface crane payload.
    lift_base = cart_base + 4*7
    game.goto(10, 6)
    game.m[lift_base:lift_base + 6] = [8, 8, 0, 0, 0, 0]
    game.zoom()
    cable, cable_cells = frame(game, "shaft-cable-3x", [(10, 6)])
    assert cable["lift"]["y"] > 6
    tile, attr, _ = cable_cells[(10, 6)]["tiles"][1]
    patterns = game.s["_mine_zoom_cache"] + 0x520
    slot = tile + 254 - 160 if attr & 8 else tile - (2 if tile > 62 else 0)
    addr = patterns + 2*slot
    packed = int.from_bytes(bytes(game.m[1, addr:addr + 2]), "little")
    roles = game.lens.rom_span("_zoom_bg_roles", 160)
    offset = 18*roles[158] + 2
    atlas = game.lens.rom_span("_zoom_bg_cells", offset + 2)
    expected = int.from_bytes(atlas[offset:offset + 2],"little") & 2047
    assert packed == expected, (packed, expected)
    game.zoom()
    return dict(background_tiles_unchanged=before_after, unchanged_pixels=unchanged_pixels,
                compact_wagon_pixels=wagon_pixels, samples=samples, shaft_cable=cable)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--scene", choices=("surface", "gallery", "both"), default="both")
    args = parser.parse_args()
    mine = args.mine.resolve()
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay")]
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    from deep_test import Deep, ROM
    from native import BYTE_FIELDS, WORD_FIELDS, MACHINE_FIELDS, MAX_MACHINES

    scenes = [surface, gallery] if args.scene == "both" else [dict(surface=surface, gallery=gallery)[args.scene]]
    args.out.mkdir(parents=True, exist_ok=True)
    result = dict(rom_sha256=digest(ROM.read_bytes()), symbols_sha256=digest(ROM.with_suffix(".noi").read_bytes()))
    for scene in scenes:
        game = Deep(args.out / scene.__name__)
        try:
            game.launch()
            game.enter()
            machine_base = game.sim + 2*len(WORD_FIELDS) + len(BYTE_FIELDS)
            cart_base = machine_base + len(MACHINE_FIELDS)*MAX_MACHINES
            observed = scene(game, (machine_base, cart_base)) if scene is gallery else scene(game)
            result[scene.__name__] = dict(observed, pad=game.buttons, min_sp=hex(game.min_sp))
            print(scene.__name__, "passed", flush=True)
        finally:
            game.p.stop(save=False)
    (args.out / "results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
