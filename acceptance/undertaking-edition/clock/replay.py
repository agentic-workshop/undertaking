#!/usr/bin/env python3
"""Verify live mine dial crops against the field clock on the linked CGB ROM."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from struct import iter_unpack
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
CLOCK = HERE.parents[1] / "undertaking-shift-clock"
sys.path.insert(0, str(CLOCK / "dial/sequence"))
from verify import ClockRun, FIELD_RGB, prove, reference, render_strip
from driver import E, TABLE, intro

BOUNDARIES = (1, 15, 16, 31, 32, 47, 48, 63, 64)
pack_face = run_path(str(CLOCK / "dial/drum/verify.py"))["pack_face"]
seed_nine_bells = run_path(str(HERE.parents[1] / "undertaking-navigation/clock/cold_bootstrap.py"))["seed_nine_bells"]


class DialRun(ClockRun):
    def cold_opening(self):
        seed_nine_bells(self)

    def take_command(self):
        self.pick("OP_ENTER", 0, target="field")

    def field_y(self):
        positions = self.p.screen.tilemap_position_list
        y, = (anchor for anchor in (4, 72, 104) if all(
            row[2:] == [136, anchor] for row in positions[anchor:anchor+24]))
        return y

    def settled_mine(self):
        if self.m[self.ui+4] == 2:  # Pause uses its own panel independent of interaction.
            return (self.lens.ready() and self.lens.panel_phase() == 4
                    and self.lens.pad_matches("") and not self.m[self.s["_mine_panel_rows_pending"]])
        return super().settled_mine()


def face(game, name, turn, quarter):
    y = game.field_y()
    lcd = game.p.screen.image
    crop = lcd.convert("RGB").crop((136, y, 160, y+24))
    crop.save(game.out / f"{name}.png")
    patterns = bytearray()
    for row in range(3):
        for column in range(3):
            cell = 0x9c00+row*32+column
            tile, attr = game.m[0, cell], game.m[1, cell]
            assert (tile, attr) == (119+row*3+column, 15)
            address = 0x9000+tile*16
            patterns.extend(game.m[1, address:address+16])
    shades = reference(turn, quarter)
    assert patterns == pack_face(shades), (name, turn, quarter)
    expected = [FIELD_RGB[shade] for row in shades for shade in row]
    overlap = 0
    for shown, wanted in zip(iter_unpack("BBB", crop.tobytes()), expected):
        if shown != wanted:
            # Moving objects can cross the dial. Check all remaining LCD
            # pixels as well as the complete underlying Window patterns.
            assert shown not in FIELD_RGB, (name, shown, wanted)
            overlap += 1
    assert overlap < 24*24//10, (name, overlap)
    positions = game.p.screen.tilemap_position_list
    assert all(row[2:] == [0, 128] for row in positions[128:])
    objects, scanline = game.lens.oam()
    assert len(objects) <= 40 and scanline <= 10, (len(objects), scanline)
    return dict(frame=game.p.frame_count, field_timer=game.r("field_timer"),
                turn=turn, face_quarters=quarter, signed_quarter=game.credit("quarter"),
                lcd_origin=[136, y], objects=len(objects), scanline_objects=scanline,
                pattern_sha256=sha256(patterns).hexdigest(),
                crop_sha256=sha256(crop.tobytes()).hexdigest(),
                sprite_overlap_pixels=overlap)


def wait_tick(game, field):
    game.wait(lambda: game.r("field_timer") == field and game.settled_mine(), 1800)
    game.advance(1)
    assert game.r("field_timer") == field


def switch(game, scale):
    field = game.r("field_timer")
    start = game.p.frame_count
    game.p.button("a", delay=4)
    game.p.button("b", delay=4)
    game.wait(lambda: game.settled_mine() and game.lens.view()["scale"] == scale, 180)
    game.advance(1)
    assert game.r("field_timer") == field
    return game.p.frame_count - start


def sweep(game, scale, verify):
    wait_tick(game, 0)
    turn, quarter = game.clock()
    start = last = game.p.frame_count
    intervals, samples, economics = [], {}, []
    previous = 0
    for tick in range(1, 65):
        current = tick % 64
        game.wait(lambda: game.r("field_timer") != previous, 30)
        frame = game.p.frame_count
        intervals.append(frame-last)
        last = frame
        assert game.r("field_timer") == current
        expected_turn = turn + (tick == 64)
        game.wait(game.settled_mine, 12)
        game.advance(1)
        assert game.r("field_timer") == current and game.clock() == (expected_turn, quarter)
        assert game.lens.view()["scale"] == scale
        if tick in BOUNDARIES:
            if verify:
                samples[str(tick)] = face(game, f"lens-{scale}-tick-{tick:02}",
                                          expected_turn, tick//16)
            economics.append([tick, game.r("cash"), game.state(intro.CASH),
                              game.state(intro.SOLD)])
        previous = current
    return dict(turn=turn, signed_quarter=quarter, active_lcd_frames=last-start,
                intervals=intervals[1:], samples=samples, economics=economics)


def pause(game, scale, verify):
    wait_tick(game, 32)
    turn, quarter = game.clock()
    view = game.lens.view()
    site_palette = "_menu_region" in game.s
    interaction = game.pad("a" if site_palette else "start")
    if site_palette:
        from native import CONTEXT
        assert interaction == CONTEXT
    assert game.lens.view()["panel"] == 4 and game.r("field_timer") == 32
    assert all(game.lens.view()[key] == view[key] for key in ("reticle", "x", "y", "scale", "tick"))
    before = face(game, f"lens-{scale}-pause", turn, 2) if verify else None
    game.advance(90)
    assert game.clock() == (turn, quarter) and game.r("field_timer") == 32
    if verify:
        held = face(game, f"lens-{scale}-pause-held", turn, 2)
        assert before["pattern_sha256"] == held["pattern_sha256"]
    game.pad("b")
    assert not game.lens.view()["panel"] and game.clock() == (turn, quarter)
    return before


def journal_detour(game, scale, verify):
    wait_tick(game, 32)
    clock = game.clock()
    view = game.lens.view()
    economics = game.state(intro.CASH), game.state(intro.SOLD), game.state(intro.ORDERS)
    game.key("start", "GUIDE")
    if verify:
        game.p.screen.image.save(game.out / f"lens-{scale}-journal.png")
    game.advance(90)
    assert game.clock() == clock and game.r("field_timer") == 32
    assert (game.state(intro.CASH), game.state(intro.SOLD), game.state(intro.ORDERS)) == economics
    game.press("b")
    game.advance(8)
    game.wait(game.settled_mine, 180)
    game.advance(1)  # Observe the complete scanout following the field latch.
    after = game.lens.view()
    assert not after["panel"] and game.clock() == clock and game.r("field_timer") == 32
    assert all(after[key] == view[key] for key in ("reticle", "x", "y", "scale", "tick"))
    return face(game, f"lens-{scale}-journal-return", clock[0], 2) if verify else None


def wrap_fixture(game):
    # Set the count in the company books before working the field. The
    # actual tick 64, including ledger settlement, still runs through pad play.
    game.key("b", "MINE")
    turn_offset, _ = TABLE["Realm"]["turn"]
    address = game.s["_realm"] + turn_offset
    results = {}
    for scale in (1, 3):
        results[str(scale)] = {}
        for before in (9, 99, 65535):
            game.m[2, address:address + 2] = list(before.to_bytes(2, "little"))
            game.take_command()
            if game.lens.view()["scale"] != scale:
                wait_tick(game, (game.r("field_timer")+1) % 64)
                switch(game, scale)
            wait_tick(game, 63)
            turn, quarter = game.clock()
            assert turn == before
            name = f"lens-{scale}-number-{before}"
            old = face(game, f"{name}-before", before, 3)
            wait_tick(game, 0)
            after = (before+1) & 0xffff
            assert game.clock() == (after, quarter)
            bell = face(game, f"{name}-bell", after, 4)
            wait_tick(game, 1)
            cleared = face(game, f"{name}-next", after, 0)
            results[str(scale)][str(before)] = dict(before=old, bell=bell, next=cleared)
            game.key("b", "MINE")
    return results


def replay(rom, out, verify):
    game = DialRun(out, rom)
    try:
        game.cold_opening()
        game.nav("WORKS", E["HOME_PIT"])
        initial_clock = game.clock()
        game.pick(E["OP_REVIEW"]+E["ACT_WITHDRAW"], E["HOME_PIT"], target="CONFIRM")
        assert (game.u("code"),game.u("arg")) == (E["ACT_WITHDRAW"],E["HOME_PIT"])
        assert game.u("mark") == 0 and game.clock() == initial_clock
        game.pick("OP_ACCEPT", 0, target="WORKS")
        turn, quarter = game.clock()
        assert quarter == 1
        if verify:
            prove(game.p.screen.image, turn, quarter)
        game.key("b", "MINE")
        game.take_command()
        overview = sweep(game, 1, verify)
        first_switch = switch(game, 3)
        if verify:
            face(game, "bell-switch-to-detail", game.r("turn"), 4)
        detail = sweep(game, 3, verify)
        second_switch = switch(game, 1)
        if verify:
            face(game, "bell-switch-to-overview", game.r("turn"), 4)
        pauses = {"1": pause(game, 1, verify)}
        journals = {}
        if "_menu_region" in game.s:
            journals["1"] = journal_detour(game, 1, verify)
        wait_tick(game, 48)
        switch(game, 3)
        if verify:
            face(game, "quarter-three-switch", game.r("turn"), 3)
        pauses["3"] = pause(game, 3, verify)
        if "_menu_region" in game.s:
            journals["3"] = journal_detour(game, 3, verify)
        game.key("b", "MINE")
        before_return = game.clock()
        return_field = game.r("field_timer")
        assert before_return[1] == quarter
        if verify:
            prove(game.p.screen.image, *before_return)
        game.take_command()
        game.advance(2)
        assert game.clock() == before_return
        current = game.r("field_timer")
        assert return_field <= current < 64
        on_return = face(game, "return-to-live", before_return[0], current//16) if verify else None
        return dict(rom_sha256=sha256(rom.read_bytes()).hexdigest(),
                    overview=overview, detail=detail, pauses=pauses, journals=journals,
                    bell_switch_frames=[first_switch, second_switch],
                    signed_order_quarter_on_return=before_return[1],
                    live_field_timer_on_exit=return_field, on_return=on_return,
                    counter_fixtures=wrap_fixture(game) if verify else {})
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--baseline", type=Path, help="Optional preceding Hours ROM for cadence and account comparison")
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    result = replay(args.rom.resolve(), args.out, True)
    if args.baseline:
        baseline = replay(args.baseline.resolve(), args.out / "baseline", False)
        result["baseline"] = baseline
        for lens in ("overview", "detail"):
            after, before = result[lens], baseline[lens]
            assert after["economics"] == before["economics"], lens
            assert after["active_lcd_frames"] <= before["active_lcd_frames"], lens
    for lens in ("overview", "detail"):
        assert max(result[lens]["intervals"]) <= 24, lens
    render_strip(args.out, "quarters", [
        [Image.open(args.out / f"lens-{scale}-tick-{tick:02}.png")
         for tick in (1, 16, 32, 48, 64)]
        for scale in (1, 3)
    ])
    (args.out / "report.json").write_text(json.dumps(dict(verdict="pass", **result), indent=2) + "\n")


if __name__ == "__main__":
    main()
