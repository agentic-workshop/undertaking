#!/usr/bin/env python3
"""Exercise the linked native till and expense mark at the payroll boundaries."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "clock"))
from replay import DialRun, switch


HUD = ((16, 8, 24), (80, 32, 56), (192, 112, 64), (248, 216, 136))
RED = (176, 48, 80)
AMBER = (248, 144, 96)
RAIL_X = 152
CASES = (
    ("empty", 0, 7, 17, RED),
    ("short", 23, 7, 17, RED),
    ("even", 24, 7, 17, AMBER),
    ("five-over", 29, 7, 17, AMBER),
    ("six-over", 30, 7, 17, HUD[3]),
    ("overflow", 65535, 7, 17, HUD[3]),
    ("large-payroll", 200, 10, 192, RED),
)


def picture(game, label, cash, due, color, scale):
    memory = game.m
    image = game.p.screen.image.convert("RGB")
    assert game.lens.read_hud()[0][0] == str(cash)
    till = image.crop((16, 129, 40, 135))
    assert color in {rgb for _, rgb in till.getcolors()}, (label, color, till.getcolors())
    assert memory[game.sim + 18] + memory[game.s["_hours_field_pay"]] == due
    assert game.lens.hud_span(0, 1, 1) == [114]
    assert image.getpixel((12, 130)) == HUD[3], "Debt alert disappears beside the rail"
    scanout = game.p.screen.tilemap_position_list
    starts = [y for y in (48, 96) if scanout[y][2:] == [RAIL_X, y]]
    record = dict(cash=cash, expense=due, color=color, meter_lcd_start=starts,
                  frame=game.p.frame_count, field_timer=game.r("field_timer"),
                  reticle=game.lens.view()["reticle"])
    if scale == 3:
        y, = starts
        assert all(row[2:] == [RAIL_X, y] for row in scanout[y:y + 32]), starts
        assert all(row[2:] == [0, 128] for row in scanout[128:])
        bar = [image.getpixel((156, y + i)) for i in range(32)]
        mark, = [i for i, rgb in enumerate(bar) if rgb == HUD[3]]
        fill = [i for i, rgb in enumerate(bar) if rgb == HUD[2]]
        # Allow for the one rail row covered by the expense crossbar.
        assert not fill or all(bar[i] in HUD[2:] for i in range(fill[0], 31)), (label, bar)
        assert mark < 31 and image.getpixel((153, y + mark)) == HUD[3]
        record.update(fill_visible=len(fill), expense_lcd_row=mark)
    else:
        assert not starts
    count, peak = game.lens.oam()
    record.update(objects=len(count), peak_objects_per_line=peak)
    assert len(count) <= 40 and peak <= 10
    path = game.out / f"{label}.png"
    image.save(path)
    record["png_sha256"] = sha256(path.read_bytes()).hexdigest()
    return record


def readings(game, label, scale):
    before = BytesIO()
    game.p.save_state(before)
    results = {}

    def draw_fixture(name, cash, debt, payroll, color):
        game.m[game.sim:game.sim + 2] = list(cash.to_bytes(2, "little"))
        game.m[game.sim + 18] = debt
        game.m[game.s["_hours_field_pay"]] = payroll
        tick = game.lens.view()["tick"]
        start = game.p.frame_count
        game.wait(lambda: game.settled_mine() and game.lens.view()["tick"] != tick, 80)
        game.advance(1)
        shot = picture(game, f"{label}-{name}", cash, debt + payroll, color, scale)
        shot["frames_to_hud"] = game.p.frame_count - start
        return shot

    for name, cash, debt, payroll, color in CASES:
        game.p.load_state(BytesIO(before.getvalue()))
        results[name] = draw_fixture(name, cash, debt, payroll, color)
        if name == "six-over":
            # Change the bill on the next tick without changing the till.
            results["same-till-higher-bill"] = draw_fixture("same-till-higher-bill", 30, 7, 24, RED)
    game.p.load_state(BytesIO(before.getvalue()))
    if scale == 3:
        assert results["empty"]["fill_visible"] == 0
        assert results["six-over"]["fill_visible"] > results["short"]["fill_visible"]
        assert results["overflow"]["fill_visible"] == 29
        assert len({results[name]["expense_lcd_row"] for name, *_ in CASES[:-1]}) == 1
    return results


def replay(rom, out, save=None):
    game = DialRun(out, rom, ram=save.read_bytes() if save else None)
    try:
        if save:
            game.key("a", "RESUME")
            game.choose("Resume the House", "MINE")
        else:
            game.cold_opening()
        game.take_command()
        overview = readings(game, "overview", 1)
        to_detail = switch(game, 3)
        detail = readings(game, "detail", 3)
        initial = game.lens.view()["x"]
        for _ in range(7):
            game.pad("right")
        assert game.lens.view()["x"] != initial
        panned = readings(game, "detail-pan", 3)
        for _ in range(3):
            game.pad("up")
        low = readings(game, "detail-low", 3)
        assert low["short"]["meter_lcd_start"] == [96]
        to_overview = switch(game, 1)
        assert max(to_detail, to_overview) <= 28
        initial = game.lens.view()["y"]
        for _ in range(17):
            game.pad("down")
        assert game.lens.view()["y"] != initial
        overview_pan = readings(game, "overview-return", 1)
        return dict(rom_sha256=sha256(rom.read_bytes()).hexdigest(),
                    save_sha256=sha256(save.read_bytes()).hexdigest() if save else None,
                    switch_frames=[to_detail, to_overview], overview=overview,
                    detail=detail, detail_pan=panned, detail_low=low,
                    overview_return=overview_pan)
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--save", type=Path, help="Start from a Nine Bells battery checkpoint")
    args = parser.parse_args()
    result = replay(args.rom.resolve(), args.out, args.save)
    (args.out / "observations.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
