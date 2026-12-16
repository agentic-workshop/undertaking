#!/usr/bin/env python3
"""Check the Hours field panel chrome on the native CGB LCD."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


HERE = Path(__file__).resolve().parent
ACCEPTANCE = HERE.parents[2]
FIELD = run_path(str(ACCEPTANCE / "undertaking-navigation/field/input/replay.py"))
SAVE = ACCEPTANCE / "undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav"

from animation import lcd_palette, verify_bg_pixels
from native import PANEL_PHASE_BOUNDS, PANEL_TEXT_Y

HOURS_REVEAL_FRAMES = 16


def open_site(game):
    game.wait(game.settled_mine, 180)
    game.press("a")
    phases = []
    for elapsed in range(1, HOURS_REVEAL_FRAMES + 1):
        game.advance(1)
        phase = game.lens.panel_phase()
        if phase and phase not in phases:
            phases.append(phase)
        if phase == 4:
            break
    assert phases == [1, 2, 3, 4], phases
    game.wait(game.settled_mine, 180)
    assert game.m[game.ui + 5] == FIELD["CONTEXT"]
    return elapsed


def panel(game, name, scroll=False):
    lens = game.lens
    assert lens.panel_phase() == 4, name
    game.advance(2)
    image = game.p.screen.image.convert("RGB")
    assert image.size == (160, 144), name
    path = game.out / f"{name}.png"
    image.save(path)
    colors = lcd_palette(lens)
    text = lens.menu_text()
    focus, = lens.focused_menu_rows()
    top = (PANEL_TEXT_Y + focus) * 8

    # At the outer corners the dark surround is visible. Across the full
    # label width the brass plate is continuous, including blank tile pairs.
    assert image.getpixel((16, top)) == colors[0], (name, "rounded left end")
    assert image.getpixel((23, top)) == colors[3], (name, "left cap joins plate")
    assert all(image.getpixel((x, top)) == colors[3] for x in range(24, 144)), (
        name, "brass must span the label")
    ink = image.crop((24, top + 1, 144, top + 7)).getcolors()
    assert {color for _, color in ink} == {colors[0], colors[3]}, (name, "cut lettering")
    assert image.getpixel((151, top)) == colors[0], (name, "rounded right end")
    assert text[focus], (name, "empty selected row")

    x0, y0, x1, y1 = PANEL_PHASE_BOUNDS[-1]
    for y in range(y0 // 8, y1 // 8):
        x, width = x0 // 8, (x1 - x0) // 8
        tiles = lens.panel_map(x, y, width)
        attrs = lens.panel_map(x, y, width, bank=1)
        assert all(attr & 0x88 == 0x88 for attr in attrs), (name, y, attrs)
        verify_bg_pixels(lens, image, tiles, attrs, x, y, colors)

    foot = max(i for i, line in enumerate(text) if line)
    assert lens.panel_map(2, PANEL_TEXT_Y) == [9], (name, "title rule")
    assert lens.panel_map(2, PANEL_TEXT_Y + foot) == [10], (name, "footer rule")
    rail = [lens.panel_map(18, PANEL_TEXT_Y + y)[0] for y in range(1, 5)]
    thumbs = [y for y, tile in enumerate(rail, 1) if tile in (5, 12)]
    if scroll:
        assert len(thumbs) == 1 and all(tile in (4, 5, 11, 12) for tile in rail), (name, rail)
    else:
        assert not thumbs, (name, rail)

    lens.previous = lens.snapshot()
    hud = lens.verify_hud()
    dial_y = game.field_y()
    dial = image.crop((136, dial_y, 160, dial_y + 24))
    assert len(dial.getcolors()) >= 4, (name, "dial obscured")
    sprites, scanline = lens.oam()
    assert len(sprites) <= 40 and scanline <= 10, (name, len(sprites), scanline)
    return dict(file=path.name, sha256=sha256(path.read_bytes()).hexdigest(), focus=focus,
                rows=text, thumb=thumbs, hud=hud, dial_y=dial_y, objects=len(sprites),
                scanline_objects=scanline, panel_sha256=sha256(image.crop((x0, y0, x1, y1)).tobytes()).hexdigest())


def run(rom, capture_dir):
    game = FIELD["InputRun"](capture_dir, rom, ram=SAVE.read_bytes())
    try:
        game.key("a", "RESUME")
        game.choose("Resume the House", "MINE")
        game.take_command()
        lenses = {}
        for scale in (1, 3):
            game.goto(12, 4)
            if scale == 3:
                # The open palette freezes the field clock through the lens switch.
                open_site(game)
                FIELD["switch"](game, 3)
                assert game.pad("b") == FIELD["FIELD"]
            assert game.lens.view()["scale"] == scale
            reveal = open_site(game)
            tick = game.state(FIELD["intro"].CLOCK)
            site = panel(game, f"site-{scale}x")
            game.pad("down")
            site_next = panel(game, f"site-next-{scale}x")
            assert site["focus"] != site_next["focus"]
            assert game.state(FIELD["intro"].CLOCK) == tick
            assert game.pad("b") == FIELD["FIELD"]

            game.goto(7, 8)
            drill_reveal = open_site(game)
            start = panel(game, f"drill-{scale}x", scroll=True)
            assert start["rows"][0].startswith("DRILL"), start
            for _ in range(4):
                assert game.pad("down") == FIELD["CONTEXT"]
            later = panel(game, f"drill-scrolled-{scale}x", scroll=True)
            assert later["thumb"] != start["thumb"] and later["rows"] != start["rows"]
            for _ in range(4):
                assert game.pad("up") == FIELD["CONTEXT"]
            restored = panel(game, f"drill-restored-{scale}x", scroll=True)
            assert restored["panel_sha256"] == start["panel_sha256"], (start, restored)

            game.focus("HEAVY DRILL")
            denied = panel(game, f"drill-upgrade-{scale}x", scroll=True)
            assert "STUDY EXTRACTION" in denied["rows"], denied
            assert any("A PATENT  FIT +$14" in row for row in denied["rows"]), denied
            orders = game.state(FIELD["intro"].ORDERS)
            before = game.field_identity()
            game.key("a", "TECHNIQUE")
            assert "Pit fit $14   Fit + rank $38" in game.lines(), game.dump()
            game.resume()
            assert game.field_identity() == before
            assert game.state(FIELD["intro"].ORDERS) == orders
            returned = panel(game, f"drill-patent-return-{scale}x", scroll=True)
            assert returned["panel_sha256"] == denied["panel_sha256"]
            assert game.pad("b") == FIELD["FIELD"]
            lenses[str(scale)] = dict(site=site, site_next=site_next, reveal_frames=reveal,
                                      drill_reveal_frames=drill_reveal, drill=start, drill_scrolled=later,
                                      drill_restored=restored, drill_upgrade=denied)
        for scene in ("site", "site_next", "drill", "drill_scrolled", "drill_restored", "drill_upgrade"):
            assert lenses["1"][scene]["panel_sha256"] == lenses["3"][scene]["panel_sha256"], scene
        return dict(passed=True, rom_sha256=sha256(rom.read_bytes()).hexdigest(), lenses=lenses)
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path, help="JSON report path")
    args = parser.parse_args()
    try:
        report = run(args.rom.resolve(), args.out.with_suffix(""))
    except AssertionError as error:
        report = dict(passed=False, rom_sha256=sha256(args.rom.read_bytes()).hexdigest(), issue=str(error))
        args.out.write_text(json.dumps(report, indent=2) + "\n")
        raise
    args.out.write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
