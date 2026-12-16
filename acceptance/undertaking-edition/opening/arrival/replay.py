#!/usr/bin/env python3
"""Visit each illustrated Saint Orra address on the first-shift cartridge."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import Run, intro

BANK, CLUB, CENTRAL, WELL = range(4)
PLACES = ("bank", "cinder-club", "central-station", "saints-well")
CORNERS = ((0, 1), (15, 3), (0, 8), (15, 8))
PICTURE_TILES = (0, 25, 50, 96)
CLOCK = (136, 0, 160, 24)
SEEDS = (0x51A7, 0x51A8, 0x1629, 0xC31D)


def digest(data):
    return sha256(data).hexdigest()


def window_cell(game, x, y):
    address = 0x9C00 + 32 * y + x
    return game.m[0, address], game.m[1, address]


def window_pattern(game, x, y):
    tile, attr = window_cell(game, x, y)
    assert not game.m[0xFF40] & 16  # The city uses signed pattern indices.
    address = 0x9000 + 16 * (tile if tile < 128 else tile - 256)
    return bytes(game.m[(attr >> 3) & 1, address:address + 16]) + bytes([attr & ~8])


def plate_sites(game):
    corners = []
    for x, y in CORNERS:
        tile, attr = window_cell(game, x, y)
        assert attr & 8
        corners.append(PICTURE_TILES.index(tile))
    assert sorted(corners) == list(range(4)), corners
    return corners


def visible_plan(game):
    return {(x, y): window_pattern(game, x + 3, y + 1)
            for y in range(11) for x in range(13)
            if not window_cell(game, x + 3, y + 1)[1] & 8}


def picture(game, name, site, corners, lots, clock_hash=None):
    game.advance(3)
    assert game.house(intro.PAGE) == intro.TOWN and game.house(intro.SITE) == site
    assert game.m[game.v + intro.READY] and not game.m[game.v + intro.INVALID]
    assert not game.m[game.v + intro.PATCHES]
    assert plate_sites(game) == corners
    image = game.p.screen.image.convert("RGB")
    assert image.size == (160, 144)
    dial = image.crop(CLOCK)
    assert len(dial.getcolors()) >= 4
    current_clock = digest(dial.tobytes())
    if clock_hash:
        assert current_clock == clock_hash

    portraits = set()
    for corner, place in enumerate(corners):
        x, y = CORNERS[corner]
        card = image.crop((8 * x, 8 * y, 8 * (x + 5), 8 * (y + 3)))
        assert len(card.getcolors()) >= 4, (place, name)
        portraits.add(digest(card.tobytes()))
        caption = image.crop((8 * x, 8 * (y + 3), 8 * (x + 5), 8 * (y + 4)))
        assert len(caption.getcolors()) >= 3, (place, name)
        offset = 20 if place == site else 15
        assert [window_cell(game, x + i, y + 3) for i in range(5)] == [
            (PICTURE_TILES[place] + offset + i, 8) for i in range(5)]
    assert len(portraits) == 4
    assert len(image.crop((0, 112, 160, 144)).getcolors()) >= 3

    lot = lots[site]
    x, y = lot % 13 + 3, lot // 13 + 1
    oam = game.m[0xFE00:0xFEA0]
    visible = [tuple(oam[i:i+4]) for i in range(0, 160, 4) if 8 < oam[i] < 160]
    assert visible and len(visible) == 1
    sy, sx, _, _ = visible[0]
    assert (sx, sy) == (x * 8 + 8, y * 8 + 16)
    assert not window_cell(game, x, y)[1] & 8
    path = game.out / f"{name}.png"
    image.save(path)
    return dict(image=path.name, frame=game.p.frame_count, focus=PLACES[site],
                cell=lot, lcd_sha256=digest(image.tobytes()), dial_sha256=current_clock)


def select(game, corners, site):
    current = corners.index(game.house(intro.SITE))
    target = corners.index(site)
    if (current ^ target) & 1:
        game.tap("right" if target & 1 else "left", intro.TOWN)
    if (current ^ target) & 2:
        game.tap("down" if target & 2 else "up", intro.TOWN)
    assert game.house(intro.SITE) == site


def check_payment(game, drum, after):
    """Read the two brass amounts from the native offer row."""
    source = ROOT / "mine/assets/glyphs.txt"
    glyphs = {key: rows for key, *rows in map(str.split, source.read_text().splitlines())
              if key.isdecimal()}
    tiles = [window_pattern(game, x, 14) for x in range(20)]
    gold = set()
    for x in range(160):
        tile = tiles[x // 8]
        bit = 128 >> (x % 8)
        for y in range(8):
            if tile[2*y+1] & bit and not tile[2*y] & bit:
                gold.add((x, y))
    for left, right, amount in ((0, 90, drum), (90, 160, after)):
        ink = {(x, y) for x, y in gold if left <= x < right}
        first = min(x for x, _ in ink)
        # The dollar sign and trailing space occupy six pixels.
        start = first + 6
        expected = {(start + 6*i + x, y)
                    for i, digit in enumerate(str(amount))
                    for y, row in enumerate(glyphs[digit])
                    for x, bit in enumerate(row) if bit == "1"}
        assert {(x, y) for x, y in ink if x >= start} == expected, (amount, ink)


def preview_offers(game, corners):
    choices = (("repair-note", BANK, intro.BANK, 0, 64),
               ("growth-note", BANK, intro.BANK, 1, 80),
               ("club-note", CLUB, intro.CLUB, 0, 88),
               ("tithe", WELL, intro.WELL, 0, 80))
    drum = game.house(intro.DRUM)
    till = game.word(game.h + intro.TILL)
    cash = game.state(intro.CASH)
    results = {}
    for note, (name, site, page, row, advance) in enumerate(choices, 1):
        select(game, corners, site)
        game.tap("a", page)
        if row:
            game.tap("down", page)
        game.tap("a", intro.OFFER)
        assert game.house(intro.OFFER_ID) == note
        after = min(65535, till + advance - drum)
        check_payment(game, drum, after)
        game.capture(f"offer-{name}")
        game.tap("b", page)
        game.tap("b", intro.TOWN)
        assert game.state(intro.CASH) == cash and not game.house(intro.LOAN)
        assert game.word(game.h + intro.TILL) == till
        results[name] = dict(advance=advance, supplier_now=drum, till_left=after)
    return results


def repair_and_compare(game, corners, opening):
    select(game, corners, BANK)
    game.tap("a", intro.BANK)
    game.tap("a", intro.OFFER)
    after = game.word(game.h + intro.TILL) + 64 - game.house(intro.DRUM)
    game.tap("a", intro.SIGNED)
    assert game.house(intro.LOAN) == 1
    assert game.word(game.h + intro.TILL) == after == game.state(intro.CASH)
    game.tap("a", duration=68)
    game.tap("a", duration=25)
    game.tap("a")
    game.tap("a", duration=32)
    assert game.house(intro.CONDITION) == 4 and game.r("ready")
    assert game.m[game.sim + intro.LIFT_HP] == 20
    game.key("b", "INTRO")
    game.pick("OP_HERE", target="MINE")
    game.desk()
    game.nav("TOWN", 0)
    if not game.u("overlay"):
        game.overlay()
    normal = {(x, y): window_pattern(game, x + 1, y + 1) for x, y in opening}
    assert opening == normal, [cell for cell in opening if opening[cell] != normal[cell]]
    game.p.screen.image.save(game.out / "campaign-city-plan.png")
    return {"repaired_lift_hp": 20, "matching_plan_cells": len(opening)}


def run_seed(rom, out, seed):
    game = Run(out, rom=rom)
    try:
        game.key("a", "ORIGIN")
        game.pick_seed(seed)
        game.tap("a", intro.TOWN, duration=40)
        assert game.house(intro.CONDITION) == 1 and not game.r("ready")
        assert game.house(intro.SITE) == CENTRAL
        lots = [game.address(7), game.address(8), 84, 58]
        corners = plate_sites(game)
        plan = visible_plan(game)
        assert len(plan) == 119
        for lot in lots:
            assert (lot % 13, lot // 13) in plan
        initial = picture(game, "first-arrival", CENTRAL, corners, lots)
        if seed == SEEDS[0]:
            game.tap("a", intro.STATION)
            game.capture("waiting-at-central")
            game.tap("b", intro.TOWN)
            select(game, corners, BANK)
            game.tap("a", intro.VISIT)
            game.capture("bank-before-post")
            game.tap("a", intro.TOWN)
        game.news()
        game.tap("a", intro.TOWN)
        assert visible_plan(game) == plan

        graph = {}
        keys = (("left", lambda c: c & 2), ("right", lambda c: c | 1),
                ("up", lambda c: c & 1), ("down", lambda c: c | 2))
        captures = [initial]
        for corner, site in enumerate(corners):
            start = PLACES[site]
            graph[start] = {}
            for key, destination in keys:
                select(game, corners, site)
                game.tap(key, intro.TOWN)
                actual = game.house(intro.SITE)
                assert actual == corners[destination(corner)], (seed, start, key, actual)
                graph[start][key] = PLACES[actual]
            select(game, corners, site)
            captures.append(picture(game, start, site, corners, lots, initial["dial_sha256"]))
        select(game, corners, BANK)
        game.tap("b", intro.TOWN)
        assert game.house(intro.SITE) == CENTRAL
        assert visible_plan(game) == plan
        assert game.r("seed") == seed and not game.r("ready")
        facts = dict(corners=[PLACES[site] for site in corners], lots=dict(zip(PLACES, lots)),
                     routes=graph, captures=captures, visible_plan_cells=len(plan))
        if seed == SEEDS[0]:
            facts["offers"] = preview_offers(game, corners)
            facts["after_repair"] = repair_and_compare(game, corners, plan)
        return facts
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    report = dict(rom_sha256=digest(args.rom.read_bytes()), pyboy=version("pyboy"), seeds={})
    for seed in SEEDS:
        label = f"{seed:04X}"
        report["seeds"][label] = run_seed(args.rom, args.out / label, seed)
    plans = {tuple(proof["lots"].values()) for proof in report["seeds"].values()}
    assert len(plans) >= 3
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
