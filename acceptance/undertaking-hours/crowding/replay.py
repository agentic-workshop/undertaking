#!/usr/bin/env python3
"""Replay the surface scanline limit and a cart passing through a working drill."""

import argparse
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
from struct import iter_unpack
import sys

SURFACE_ORDER = (5, 14, 1, 2, 3, 4, 6, 7, 9, 12, 13, 15, 17, 18, 19, 0)
DRILL = (7, 8)
CART_SOURCE = (5, 8)
TURRET_ART = {14, 15}
DRILL_ART = {4, 5, 6, 7}
CART_ART = {8, 9, 10}


def digest(data):
    return sha256(bytes(data)).hexdigest()


def palette(data):
    return [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10))
            for color, in iter_unpack("<H", bytes(data))]


def shade(tile, attr, x, y):
    bit = x if attr & 0x20 else 7 - x
    row = 7 - y if attr & 0x40 else y
    return ((tile[2 * row] >> bit) & 1) | (((tile[2 * row + 1] >> bit) & 1) << 1)


class LCD:
    """Decode the CGB map and the OAM sources for complete mine cells."""

    def __init__(self, game, view):
        self.view = view
        m = self.memory = game.m
        read = game.lens.rom_span
        self.bg_palette = palette(read("_mine_bg_palettes", 64))
        self.obj_palette = palette(read("_mine_obj_palettes", 56) +
                                   read("_settlement_sky_obj_palette", 8))
        self.control = m[0xFF40]
        assert self.control == 0xE3
        assert list(m[0xFF42:0xFF44]) == [view["scy"], view["scx"]]
        self.oam = []
        self.lines = [[] for _ in range(144)]
        tags = m[1, game.s["_mine_zoom_oam_roles"]:game.s["_mine_zoom_oam_roles"] + 40]
        raw = m[0xFE00:0xFEA0]
        for slot in range(40):
            y, x, tile, attr = raw[4 * slot:4 * slot + 4]
            x, y = x - 8, y - 16
            if not -8 < y < 144:
                continue
            art = tags[slot] if view["scale"] == 3 else tile
            addr = 0x8000 + tile * 16
            data = bytes(m[(attr >> 3) & 1, addr:addr + 16])
            self.oam.append((slot, x, y, tile, attr, art, data))
            for row in self.lines[max(0, y):min(144, y + 8)]:
                row.append(self.oam[-1])
        assert max(map(len, self.lines)) <= 10

    def cell(self, site):
        x, y = site
        size = self.view["scale"] * 8
        left, top = x * size - self.view["x"], y * size - self.view["y"]
        assert 0 <= left <= 160 - size and 0 <= top <= 128 - size, (site, self.view)
        m = self.memory
        tiles = []
        decoded, owner = [], []
        for v in range(0, size, 8):
            for u in range(0, size, 8):
                addr = 0x9800 + 32 * ((y * size + v) // 8 % 32) + (x * size + u) // 8 % 32
                tile, attr = m[0, addr], m[1, addr]
                pattern = 0x8800 + (tile ^ 128) * 16
                data = bytes(m[(attr >> 3) & 1, pattern:pattern + 16])
                tiles.append((tile, attr, data))
        for v in range(size):
            for u in range(size):
                _, bg_attr, data = tiles[(v // 8) * (size // 8) + u // 8]
                bg_shade = shade(data, bg_attr, u % 8, v % 8)
                pixel = self.bg_palette[(bg_attr & 7) * 4 + bg_shade]
                art = None
                for _, ox, oy, _, attr, tag, pattern in self.lines[top + v][:10]:
                    obj_x = left + u - ox
                    if not 0 <= obj_x < 8:
                        continue
                    obj_shade = shade(pattern, attr, obj_x, top + v - oy)
                    if obj_shade:
                        if not (bg_shade and (bg_attr | attr) & 0x80):
                            pixel = self.obj_palette[(attr & 7) * 4 + obj_shade]
                            art = tag
                        break
                decoded.append(pixel)
                owner.append(art)
        objects = [(slot, art) for slot, ox, oy, _, _, art, _ in self.oam
                   if ox < left + size and oy < top + size and ox + 8 > left and oy + 8 > top]
        return dict(tiles=tiles, box=(left, top, left + size, top + size),
                    objects=objects, pixels=decoded, owner=owner)


def capture(game, name, sites):
    game.wait(game.settled_mine, 180)
    view = game.lens.view()
    state = game.lens.snapshot()
    assert view["tick"] == state.mine["tick"] and not view["fallback_reason"] and not view["panel"]
    canonical = digest(game.m[game.sim:game.ui])
    world = game.lens.topology()
    world_digest = digest(json.dumps(world, sort_keys=True).encode())
    lcd = LCD(game, view)
    cells = {site: lcd.cell(site) for site in sites}
    # PyBoy supplies the composited pixels one LCD frame after the VRAM/OAM readback.
    game.advance(1)
    assert view["tick"] == game.lens.view()["tick"], (name, view)
    assert game.p.screen.tilemap_position_list[0][:2] == [view["scx"], view["scy"]]
    image = game.p.screen.image.convert("RGB")
    image.save(game.out / f"{name}.png")
    details = {}
    for site, cell in cells.items():
        actual = list(iter_unpack("BBB", image.crop(cell["box"]).tobytes()))
        assert actual == cell["pixels"], (name, site, sum(a != b for a, b in zip(actual, cell["pixels"])))
        details[",".join(map(str, site))] = dict(
            box=cell["box"], bg=[(tile, attr, data.hex()) for tile, attr, data in cell["tiles"]],
            oam=cell["objects"], obj_pixels=Counter(str(tag) for tag in cell["owner"] if tag is not None),
            lcd_pixels_matched=len(actual), lcd_sha256=digest(n for pixel in actual for n in pixel),
        )
    return dict(view=view, frame=game.p.frame_count, simulation_sha256=canonical, world_sha256=world_digest,
                machines=state.machines,
                carts=state.carts, lift=state.lift, power=state.mine["power"], cash=state.mine["cash"],
                peak_scanline=max(map(len, lcd.lines)), scanlines=list(map(len, lcd.lines)),
                oam=[item[:6] for item in lcd.oam], cells=details,
                image=f"{name}.png", image_sha256=digest((game.out / f"{name}.png").read_bytes())), cells


def pair(game, name, sites, detail_sites=None):
    overview, small = capture(game, name + "-1x", sites)
    game.zoom()
    detail, large = capture(game, name + "-3x", detail_sites or sites)
    assert overview["view"]["scale"] == 1 and detail["view"]["scale"] == 3
    assert overview["simulation_sha256"] == detail["simulation_sha256"], (name, overview["view"], detail["view"])
    assert overview["world_sha256"] == detail["world_sha256"], name
    game.zoom()
    return {"overview": overview, "detail": detail}, small, large


def depiction(cell):
    # Identical patterns can live in different VRAM slots and banks.
    return [(attr & 0xE7, data) for _, attr, data in cell["tiles"]]


def artwork(records, tags):
    return [(i, pixel) for i, (pixel, tag) in enumerate(zip(records["pixels"], records["owner"])) if tag in tags]


def surface(game):
    game.launch()
    game.capitalize(300)
    for x in SURFACE_ORDER[:2]:
        game.buy("TURRET", x, 4)
    game.goto(3, 4)
    game.tick(game.lens.snapshot().mine["tick"] + 1)
    sparse, small_ref, large_ref = pair(game, "surface-sparse", [(5, 4), (14, 4)], [(5, 4)])
    for x in SURFACE_ORDER[2:]:
        game.buy("TURRET", x, 4)
    game.goto(3, 4)
    game.tick(game.lens.snapshot().mine["tick"] + 1)
    sites = [(x, 4) for x in sorted(SURFACE_ORDER)]
    dense, small, large = pair(game, "surface-dense", sites, [(x, 4) for x in range(6)])
    map_row = game.lens.topology()["surface_buildings"]
    state = game.lens.snapshot()
    assert all(map_row[x] == 4 and state.machine(x, y)["kind"] == 4 and
               state.machine(x, y)["hp"] == 14 for x, y in sites)
    assert len(game.orders) == len(sites) and all(order[-1] == 16 for order in game.orders)
    visible = {}
    for x, y in sites:
        reference = small_ref[5 if x < 10 else 14, 4]
        body = artwork(reference, TURRET_ART)
        if not body and not reference["objects"]:
            # Allow a build that draws its turret directly into the map.
            visible[str(x)] = 64 if depiction(small[x, y]) == depiction(reference) else 0
            continue
        assert body, ("sparse reference has no recognised turret ink", x)
        visible[str(x)] = sum(small[x, y]["pixels"][i] == pixel for i, pixel in body)
    shown_at_detail = [x for x, y in large if depiction(large[x, y]) == depiction(large_ref[5, 4])]
    return dict(sparse=sparse, dense=dense, world_buildings=map_row, visible_turret_pixels_1x=visible,
                absent_1x=[int(x) for x, count in visible.items() if count == 0],
                matching_sparse_body_3x=shown_at_detail)


def gallery(game):
    game.launch()
    game.capitalize(290)
    for tech in ("EXTRACTION", "GUNNERY", "HAULAGE"):
        game.buy(tech)
    for name, x, y in (("BOILER", 12, 4), ("TURRET", 9, 8), ("ARC TURRET", 9, 8),
                       ("RAIL", 7, 8), ("FAST CART", 8, 8)):
        game.buy(name, x, y)
    game.sink(12)
    game.drift(8, 11, 13, [12], 12, [(12, "DRILL")])
    game.drift(12, 9, 8, [8], 8, [(8, "TURRET")])
    game.drift(12, 11, 12, [12], 11, [(11, "TURRET")])
    game.drift(8, 6, 5, [6], 5, [(5, "DRILL")])
    game.goto(8, 9)

    def on_route(state, x, phases=(1,)):
        drill = state.machine(*DRILL)
        return drill["hp"] and drill["powered"] and drill["phase"] == 1 and any(
            cart["x"] == x and cart["y"] == 8 and cart["phase"] in phases and not cart["load"] and
            (state.machines[cart["target"]]["x"], state.machines[cart["target"]]["y"]) == CART_SOURCE
            for cart in state.carts)

    game.until(lambda state: on_route(state, 8), 240)
    before, small_before, large_before = pair(game, "gallery-before", [DRILL, (8, 8)])
    game.until(lambda state: on_route(state, 7), 10)
    crossing, small, large = pair(game, "gallery-crossing", [DRILL])
    game.until(lambda state: on_route(state, 6, phases=(1, 2)), 10)
    after, _, large_after = pair(game, "gallery-after", [DRILL, (6, 8)])
    packed_floor = game.lens.topology()["cells"][8][7]
    assert packed_floor & 7 == 1
    assert depiction(large_before[DRILL]) == depiction(large_after[DRILL]), "drill pose did not restore"
    same_cart = depiction(large[DRILL]) == depiction(large_after[6, 8])
    same_lcd_as_cart = large[DRILL]["pixels"] == large_after[6, 8]["pixels"]
    visible_drill_ink = sum(cross == drill != cart for cross, drill, cart in
                            zip(large[DRILL]["pixels"], large_before[DRILL]["pixels"], large_after[6, 8]["pixels"]))
    drill_ink_1x = len(artwork(small[DRILL], DRILL_ART))
    cart_ink_1x = len(artwork(small[DRILL], CART_ART))
    return dict(before=before, crossing=crossing, after=after, packed_drill_pad=packed_floor,
                crossing_cell_has_cart_only_3x=same_cart and same_lcd_as_cart and not large[DRILL]["objects"],
                machine_pixels_before_1x=len(artwork(small_before[DRILL], DRILL_ART)),
                machine_pixels_during_1x=drill_ink_1x, cart_pixels_during_1x=cart_ink_1x,
                drill_distinct_pixels_during_3x=visible_drill_ink,
                replaced_3x_pixels=sum(a != b for a, b in zip(large_before[DRILL]["pixels"], large[DRILL]["pixels"])))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, required=True, help="source tree with campaign build ROM and symbols")
    parser.add_argument("--out", type=Path, required=True, help="directory for native PNG captures and results.json")
    parser.add_argument("--edition", choices=("v5", "v6"), default="v6")
    parser.add_argument("--expect", choices=("gap", "visible", "measure"), default="gap",
                        help="require the known gaps, require their absence, or only report")
    args = parser.parse_args()
    os.environ["UNDERTAKING_TRIAL"] = "1" if args.edition == "v6" else "0"
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(args.mine.resolve() / "campaign"))
    from deep_test import Deep, ROM

    class Probe(Deep):
        def launch(self):
            super().launch()
            assert self.trial == (args.edition == "v6")
            if self.trial:
                assert self.r("trial_rules") == 31

        def capture(self, name):
            # The shared launch driver uses this callback for opening pages.
            if name == "overview":
                super().capture("signed-opening")

    results = dict(edition=args.edition, rom_sha256=digest(ROM.read_bytes()),
                   symbols_sha256=digest(ROM.with_suffix(".noi").read_bytes()),
                   pyboy=version("pyboy"), seed="51A7", pad_hold_frames=4)
    for run in (surface, gallery):
        game = Probe(args.out)
        try:
            results[run.__name__] = dict(run(game), orders=game.orders, pad=game.buttons)
        finally:
            game.p.stop(save=False)
    surface_result, gallery_result = results["surface"], results["gallery"]
    lost = surface_result["absent_1x"]
    replaced = gallery_result["crossing_cell_has_cart_only_3x"]
    (args.out / "results.json").write_text(json.dumps(results, separators=(",", ":")) + "\n")
    print(f"{args.edition} {results['rom_sha256'][:8]} | 1x missing turret columns {lost} | 3x cart-only drill {replaced}")
    if args.expect == "gap":
        assert lost and surface_result["dense"]["overview"]["peak_scanline"] == 10
        assert surface_result["matching_sparse_body_3x"] == list(range(6))
        assert replaced and gallery_result["machine_pixels_during_1x"] > 0
        assert gallery_result["drill_distinct_pixels_during_3x"] == 0
    elif args.expect == "visible":
        assert not lost and not replaced and gallery_result["drill_distinct_pixels_during_3x"] > 0, (
            "machine visibility check failed; see results.json and native PNGs")


if __name__ == "__main__":
    main()
