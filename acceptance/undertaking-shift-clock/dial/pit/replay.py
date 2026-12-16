#!/usr/bin/env python3
"""Check the Hours dial, reticle clearance and eight meters on CGB scanout."""

from argparse import ArgumentParser
from hashlib import sha256
import json
import os
from pathlib import Path
from struct import iter_unpack
import sys

MINE = Path(__file__).resolve().parents[4] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"

from deep_test import Deep
from playtest import ROM, TABLE, intro

DIAL_X = 136
DIAL_W = 24
DIAL_TOP = 4
DIAL_LOW = 104
METER_Y = 128
WIN_MAP = 0x9C00


def palette(data):
    return [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10))
            for color, in iter_unpack("<H", data)]


def tile_pixels(ink, colors, attr):
    for y in range(8):
        lo, hi = ink[2 * y:2 * y + 2]
        for x in range(8):
            bit = x if attr & 0x20 else 7 - x
            shade = (lo >> bit & 1) | ((hi >> bit & 1) << 1)
            yield (x, y), shade, colors[(attr & 7) * 4 + shade]


def sprite_pixels(game, colors):
    pixels = {}
    sprites, _ = game.lens.oam()
    for _, x, y, tile, attr in sprites:
        base = 0x8000 + tile * 16
        data = game.m[(attr >> 3) & 1, base:base + 16]
        for (u, v), shade, rgb in tile_pixels(data, colors, attr):
            if shade:
                v = 7 - v if attr & 0x40 else v
                pixels.setdefault((x + u, y + v), (rgb, attr))
    return pixels


def window_tiles(game, image, ink, x, y, row, width, height, sprites):
    memory = game.m
    patterns = bytearray()
    covered = 0
    for j in range(height):
        for i in range(width):
            pos = WIN_MAP + 32 * (row + j) + i
            tile, attr = memory[0, pos], memory[1, pos]
            pattern = 0x8800 + 16 * (tile ^ 128)
            data = memory[(attr >> 3) & 1, pattern:pattern + 16]
            patterns.extend(data)
            assert not attr & 0x40
            for (u, v), shade, rgb in tile_pixels(data, ink, attr):
                point = (x + 8 * i + u, y + 8 * j + v)
                actual = image.getpixel(point)[:3]
                if actual == rgb:
                    continue
                sprite_color, sprite_attr = sprites.get(point, (None, 0))
                assert actual == sprite_color and (not shade or not sprite_attr & 0x80), (
                    point, tile, attr, actual, rgb)
                covered += 1
    return sha256(patterns).hexdigest(), covered


def check_reticle(game, image, ink, view, dial_y):
    memory = game.m
    parts = 1 if view["scale"] == 1 else 4
    expected_x = view["reticle"][0] * 8 * view["scale"] - view["x"]
    expected_y = view["reticle"][1] * 8 * view["scale"] - view["y"]
    positions = {(expected_x, expected_y)}
    if parts == 4:
        positions |= {(expected_x + 16, expected_y), (expected_x, expected_y + 16),
                      (expected_x + 16, expected_y + 16)}
    checked = 0
    for index in range(parts):
        oy, ox, tile, attr = memory[0xFE00 + 4 * index:0xFE04 + 4 * index]
        x, y = ox - 8, oy - 16
        assert (x, y) in positions, (view, index, x, y)
        positions.remove((x, y))
        base = 0x8000 + tile * 16
        data = memory[(attr >> 3) & 1, base:base + 16]
        for (u, v), shade, rgb in tile_pixels(data, ink, attr):
            if not shade:
                continue
            if attr & 0x40:
                v = 7 - v
            point = (x + u, y + v)
            assert point[0] < DIAL_X or not dial_y <= point[1] < dial_y + DIAL_W
            assert image.getpixel(point)[:3] == rgb, (point, tile, attr, view)
            checked += 1
    assert not positions and checked
    return checked


def snapshot(game, out, name, scale, dial_y, panel):
    game.advance(2)
    game.wait(game.settled_mine, 180)
    view = game.lens.view()
    assert view["scale"] == scale and view["panel"] == panel
    screen = game.p.screen
    positions = screen.tilemap_position_list
    assert all(p[2:] == [DIAL_X, dial_y] for p in positions[dial_y:dial_y + DIAL_W])
    assert all(p[2:] == [0, METER_Y] for p in positions[METER_Y:])
    if dial_y == DIAL_TOP:
        assert all(p[2] == 160 for p in positions[dial_y + DIAL_W:METER_Y])
    else:
        assert all(p[3] == METER_Y for p in positions[:dial_y])
    image = screen.image
    bg = palette(game.lens.rom_span("_mine_bg_palettes", 64))
    obj = palette(game.lens.rom_span("_mine_obj_palettes", 56) +
                  game.lens.rom_span("_settlement_sky_obj_palette", 8))
    sprites = sprite_pixels(game, obj)
    dial, sprite_overlap = window_tiles(game, image, bg, DIAL_X, dial_y, 0, 3, 3, sprites)
    assert sprite_overlap < DIAL_W * DIAL_W // 10
    window_tiles(game, image, bg, 0, METER_Y, 3, 20, 2, {})
    game.lens.previous = game.lens.snapshot()
    meters = game.lens.verify_hud()
    reticle = 0 if panel else check_reticle(game, image, obj, view, dial_y)
    if panel:
        assert game.lens.menu_text()[0].strip() == "MINE COMMAND"
    picture = out / (name + ".png")
    image.save(picture)
    hours = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    return dict(view=view, turn=game.r("turn"), quarter=game.read("Hours", hours, "quarter"),
                dial_y=dial_y, dial_sha256=dial, meter_values=meters, reticle_pixels=reticle,
                sprite_overlap_pixels=sprite_overlap, image=picture.name,
                image_sha256=intro.digest(picture))


def switch(game, target):
    start = game.p.frame_count
    game.p.button("a", delay=4)
    game.p.button("b", delay=4)
    dial_positions = []
    for _ in range(180):
        game.advance(1)
        scanout = game.p.screen.tilemap_position_list
        anchors = [y for y in (DIAL_TOP, DIAL_LOW)
                   if all(p[2:] == [DIAL_X, y] for p in scanout[y:y + DIAL_W])]
        assert len(anchors) == 1, (target, game.p.frame_count, anchors)
        assert all(p[2:] == [0, METER_Y] for p in scanout[METER_Y:])
        dial_positions.append(anchors[0])
        if game.settled_mine() and game.lens.view()["scale"] == target:
            return dict(target=target, start=start, frames=len(dial_positions), dial_positions=dial_positions)
    raise AssertionError((target, "lens did not settle", start))


def replay(out):
    game = Deep(out)
    result = {}
    try:
        game.launch()
        game.enter()
        game.goto(10, 0)
        result["overview-upper"] = snapshot(game, out, "overview-upper", 1, DIAL_TOP, 0)
        game.goto(19, 0)
        result["overview-lower"] = snapshot(game, out, "overview-lower", 1, DIAL_LOW, 0)
        game.pad("select")
        result["overview-panel"] = snapshot(game, out, "overview-panel", 1, DIAL_LOW, 4)
        game.pad("select")
        into_detail = switch(game, 3)
        result["detail-lower"] = snapshot(game, out, "detail-lower", 3, DIAL_LOW, 0)
        game.pad("select")
        result["detail-panel"] = snapshot(game, out, "detail-panel", 3, DIAL_LOW, 4)
        game.pad("select")
        game.goto(16, 3)
        result["detail-upper"] = snapshot(game, out, "detail-upper", 3, DIAL_TOP, 0)
        assert len({sample["dial_sha256"] for sample in result.values()}) == 1
        previous = result["detail-upper"]
        assert game.r("looking")
        game.wait(lambda: game.r("turn") > previous["turn"] and game.settled_mine(), 40 * 64)
        result["detail-rollover"] = snapshot(game, out, "detail-rollover", 3, DIAL_TOP, 0)
        current = result["detail-rollover"]
        assert current["turn"] == previous["turn"] + 1
        assert current["dial_sha256"] != previous["dial_sha256"]
        into_overview = switch(game, 1)
        result["overview-return"] = snapshot(game, out, "overview-return", 1, DIAL_LOW, 0)
        assert result["overview-return"]["dial_sha256"] == current["dial_sha256"]
    finally:
        game.p.stop(save=False)
    return dict(rom_sha256=intro.digest(ROM), symbols_sha256=intro.digest(ROM.with_suffix(".noi")),
                scenes=result, lens_switches=[into_detail, into_overview])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    output = parser.parse_args().out
    report = replay(output)
    (output / "replay.json").write_text(json.dumps(report, indent=2) + "\n")
