#!/usr/bin/env python3
"""Qualify the Mine Sheet and Service book handoffs to an installed drill."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
from struct import unpack
import sys

OPENING = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(OPENING))

from recovery_links import LinkRun, RIG, begin, require_text, select_line, selection
from replay import ROM, deep_test, digest, intro
from native import (
    BYTE_FIELDS, CONFIRM_REPAIR, CONTEXT, DISPATCH, FIELD, MACHINE_FIELDS,
    RAIL_MASK, SHAFT_X, SURFACE_Y, WORD_FIELDS, WORLD_WIDTH, ore_stock,
)
from zoom_pad import ICE_PALETTE, ZoomReplay
from zoom_stress import tile_shade

LIFT = (SHAFT_X, SURFACE_Y)
PRIOR = (13, 10)
DEEP_RIG = (7, 20)
DEEP_PRIOR = (13, 0)
OVERVIEW_CURSOR_TILE = 24
MINE_BOOK = "Take command"
REPAIR_LINK = "Take command to repair"


class Lens(deep_test.Lens):
    detail_reticle_ink = ZoomReplay.detail_reticle_ink
    detail_reticle = ZoomReplay.detail_reticle

    def __init__(self, game):
        super().__init__(game)
        palette = self.rom_span("_mine_obj_palettes", 8 * (ICE_PALETTE + 1))[-8:]
        self.reticle_palette = [
            tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10))
            for color in unpack("<4H", palette)
        ]


    def overview_reticle(self, left, top):
        slots = [item for item in self.oam()[0] if item[0] == 0]
        assert len(slots) == 1, slots
        _, x, y, tile, flags = slots[0]
        assert (x, y, tile, flags & 7) == (left, top, OVERVIEW_CURSOR_TILE, ICE_PALETTE)
        address = 0x8000 + 16 * tile
        pattern = self.boy.memory[(flags >> 3) & 1, address:address + 16]
        image = self.boy.screen.image.convert("RGB")
        count = 0
        for dy in range(8):
            for dx in range(8):
                shade = tile_shade(pattern, flags, dx, dy)
                if shade:
                    assert image.getpixel((x + dx, y + dy)) == self.reticle_palette[shade]
                    count += 1
        assert count >= 4, count
        return count

class FocusRun(LinkRun):
    def __init__(self, output, rom):
        super().__init__(output, rom)
        self.lens = Lens(self)
        self.orders = []
        self.checkpoints = {}

    def key(self, button, expected=None, allow_error=False):
        if expected != "field":
            return super().key(button, expected, allow_error)
        self.buttons.append((self.p.frame_count, button))
        self.p.button(button, delay=4)
        self.wait(lambda: self.house(intro.PAGE) == intro.FIELD and self.r("looking"), 240)
        self.handoff = dict(frame=self.p.frame_count, accounts=self.accounts(),
                            tick=self.lens.snapshot().mine["tick"])
        self.wait(self.settled_mine, 180)

    def scale(self, expected):
        assert self.lens.view()["scale"] == 4 - expected
        for key in ("a", "b"):
            self.buttons.append((self.p.frame_count, key))
            self.p.button(key, delay=4)
        self.advance(5)
        self.wait(self.settled_mine, 180)
        assert self.lens.view()["scale"] == expected

    def preserved(self):
        return tuple(self.m[self.ui:self.ui + 2]), tuple(self.lens.read("_mine_zoom_request", 3))

    def accounts(self):
        mine = self.lens.snapshot().mine
        return dict(
            shift=self.r("turn"), house_cash=self.r("cash"), pit_cash=mine["cash"],
            spent=mine["spent"], sold=mine["sold"], extracted=mine["extracted"],
            wages_paid=mine["wages_paid"], fuel_paid=mine["fuel_paid"],
        )

    def machine(self, site):
        state = self.lens.snapshot()
        drill = state.machine(*site)
        assert drill and drill["kind"] == 1, (site, state.machines)
        stock = ore_stock(self.lens.topology(), *site)
        return dict(hp=drill["hp"], max_hp=drill["max_hp"], connected=drill["connected"], stock=stock)

    def snap(self, name, machine, **details):
        state = self.lens.snapshot()
        self.capture(name)
        self.checkpoints[name] = dict(
            **self.captures[name], depth=self.depth(), accounts=self.accounts(),
            lift_hp=state.lift["hp"], drill=self.machine(machine), view=self.lens.view(),
            interaction=state.ui["interaction"], **details,
        )

    def field(self, name, scale, site, camera, machine):
        self.wait(self.settled_mine, 180)
        state = self.lens.snapshot()
        view = self.lens.view()
        assert state.ui["interaction"] == FIELD and not view["panel"]
        assert (state.ui["x"], state.ui["y"]) == tuple(view["reticle"]) == site, view
        assert view["scale"] == scale and (view["x"], view["y"]) == camera, view
        assert view["tick"] == state.mine["tick"] and not view["fallback_reason"], view
        request = self.lens.read("_mine_zoom_request", 4)
        assert list(request[:3]) == [scale, camera[0] // 8, camera[1] // 8], request
        assert request[3] and request[3] == self.lens.read("_mine_view_serial", 1)[0], request
        scx, scy = (coordinate % 256 for coordinate in camera)
        assert (view["scx"], view["scy"], view["hud"]) == (scx, scy, 128)
        assert list(self.m[0xFF42:0xFF44]) == [scy, scx]
        assert self.p.screen.tilemap_position_list[0][:2] == [scx, scy]
        assert self.m[0xFF4A] == 128 and self.m[0xFF4B] == 7
        left, top = (coordinate * scale * 8 - origin for coordinate, origin in zip(site, camera))
        assert 0 <= left <= 160 - scale * 8 and 0 <= top <= 128 - scale * 8

        if scale == 3:
            marks = self.lens.detail_reticle_ink(camera, site)
            assert len(marks) == self.lens.detail_reticle(camera, site) == 4
            pixels = sum(map(len, marks.values()))
        else:
            pixels = self.lens.overview_reticle(left, top)
        self.snap(name, machine, marker_box=[left, top, scale * 8, scale * 8], matching_reticle_pixels=pixels)

    def crew_book(self):
        assert self.pad("select") == DISPATCH
        self.focus("CREW REGISTER")
        self.key("a", "CREWS")

    def book_from_focus(self, site):
        before = self.preserved()
        self.crew_book()
        assert self.preserved() == before and before[0] == site
        self.key("select", "DESK")
        select_line(self, "Here", "MINE")
        assert self.preserved() == before
        return before

    def enter_command(self, label):
        start = len(self.buttons)
        select_line(self, label, "field")
        self.wait(self.settled_mine, 180)
        inputs = [key for _, key in self.buttons[start:]]
        assert inputs[-1] == "a" and all(key in ("up", "down") for key in inputs[:-1])

    def unchanged(self, baseline, site, drill, lift_hp, field_resumed=False):
        actual = self.accounts()
        if field_resumed:
            # Field payroll may post after a free handoff as the LCD settles.
            wages = actual["wages_paid"] - baseline["wages_paid"]
            shifts = actual["shift"] - baseline["shift"]
            assert wages in (0, 4) and shifts in (0, 1), (baseline, actual)
            baseline = dict(baseline, shift=baseline["shift"] + shifts,
                            pit_cash=baseline["pit_cash"] - wages, wages_paid=baseline["wages_paid"] + wages)
        assert actual == baseline, (baseline, actual)
        assert self.machine(site) == drill, (drill, self.machine(site))
        current_lift_hp = self.lens.snapshot().lift["hp"]
        assert (0 < current_lift_hp <= lift_hp if field_resumed else current_lift_hp == lift_hp), (
            lift_hp, current_lift_hp
        )


def native_repair(game, pad):
    begin(game, pad)
    for page in ("CREWS", "MINE"):
        game.key("b", page)
    game.enter_command(MINE_BOOK)
    game.goto(*PRIOR)
    game.scale(3)
    game.field("native-3x-prior", 3, PRIOR, (240, 184), RIG)

    # B out of a field register returns to the retained camera and reticle.
    old_focus = game.preserved()
    game.crew_book()
    baseline = game.accounts()
    field_tick = game.lens.snapshot().mine["tick"]
    drill = game.machine(RIG)
    lift_hp = game.lens.snapshot().lift["hp"]
    assert drill == dict(hp=0, max_hp=12, connected=1, stock=29) and lift_hp > 0
    game.key("b", "field")
    assert game.preserved() == old_focus and game.lens.snapshot().ui["interaction"] == DISPATCH
    assert game.pad("select") == FIELD
    game.field("native-3x-b-return", 3, PRIOR, (240, 184), RIG)
    game.unchanged(baseline, RIG, drill, lift_hp)

    game.book_from_focus(PRIOR)
    select_line(game, "Mine sheet", "SHEET")
    require_text(game, "Condition Rig wrecked", "Ore below 29  at 7,8", REPAIR_LINK)
    article = select_line(game, "[i] Condition", "MANUAL")
    require_text(game, "Take command.")
    game.key("b", "SHEET")
    assert selection(game) == article and game.preserved() == old_focus
    assert game.lens.snapshot().mine["tick"] >= field_tick
    game.snap("native-mine-sheet", RIG, text=game.lines())

    game.enter_command(REPAIR_LINK)
    assert game.handoff["accounts"] == baseline
    game.field("native-3x-shortcut", 3, RIG, (96, 136), RIG)
    game.checkpoints["native-3x-shortcut"]["handoff"] = game.handoff
    game.unchanged(baseline, RIG, drill, lift_hp)

    assert game.pad("a") == CONTEXT
    assert game.lens.menu_text()[0].split() == ["DRILL", "X", "7", "DEPTH", "8"]
    game.focus("REPAIR")
    assert game.pad("a") == CONFIRM_REPAIR
    quote = [line for line in game.lens.menu_text() if line]
    assert quote[0] == "PLACE ORDER?" and quote[1].split() == ["REPAIR", "$8"], quote
    game.snap("native-3x-repair-quote", RIG, text=quote)
    game.unchanged(baseline, RIG, drill, lift_hp)
    assert game.pad("b") == CONTEXT and game.pad("b") == FIELD
    game.field("native-3x-after-cancel", 3, RIG, (96, 136), RIG)
    game.unchanged(baseline, RIG, drill, lift_hp)

    game.goto(*PRIOR)
    game.book_from_focus(PRIOR)
    game.enter_command(MINE_BOOK)
    game.field("native-3x-normal-entry", 3, LIFT, (168, 0), RIG)
    game.unchanged(baseline, RIG, drill, lift_hp, field_resumed=True)


def cut_fixture(game):
    """Interrupt a player-built rail in WRAM and update its cached route bit."""
    assert game.depth() == 24
    drill = game.machine(DEEP_RIG)
    assert drill == dict(hp=12, max_hp=12, connected=1, stock=53)
    x, y = DEEP_RIG
    rail = game.s["_world_terrain_cells"] + y * WORLD_WIDTH + (x + 1)
    index = next(i for i, machine in enumerate(game.lens.snapshot().machines)
                 if (machine["x"], machine["y"]) == DEEP_RIG)
    machine = game.sim + 2 * len(WORD_FIELDS) + len(BYTE_FIELDS) + index * len(MACHINE_FIELDS)
    connected = machine + MACHINE_FIELDS.index("connected")
    assert game.m[rail] & RAIL_MASK and game.m[connected] == 1
    before = (game.m[rail], game.m[connected])
    game.m[rail] &= ~RAIL_MASK
    game.m[connected] = 0
    assert game.machine(DEEP_RIG) == dict(drill, connected=0)
    return dict(
        frame=game.p.frame_count, erased_rail=[x + 1, y], machine=DEEP_RIG,
        runtime_changes=[
            dict(record="gallery floor byte", before=before[0], after=game.m[rail]),
            dict(record="cached machine connectivity", before=before[1], after=game.m[connected]),
        ],
    )


def deep_reconnect(game, report):
    game.scale(1)
    game.sink(24)
    game.drift(20, 9, 7, [9], 8, [(7, "DRILL")])
    game.field("deep-built-by-pad", 1, DEEP_RIG, (0, 40), DEEP_RIG)
    report["deep_fixture"] = cut_fixture(game)
    drill = game.machine(DEEP_RIG)
    assert drill == dict(hp=12, max_hp=12, connected=0, stock=53)

    for scale, page, link, camera in (
        (1, "UPKEEP", "Reconnect the rig", (0, 40)),
        (3, "SHEET", "Restore the route", (96, 424)),
    ):
        game.goto(*DEEP_PRIOR)
        if scale == 3:
            game.scale(3)
        game.field(f"deep-{scale}x-prior", scale, DEEP_PRIOR, (0, 0) if scale == 1 else (240, 0), DEEP_RIG)
        game.book_from_focus(DEEP_PRIOR)
        visible_book = "Service & patrols" if page == "UPKEEP" else "Mine sheet"
        select_line(game, visible_book, page)
        require_text(game, "Condition Route cut", link)
        if page == "SHEET":
            require_text(game, "Ore below 53  at 7,20")
        game.snap(f"deep-{scale}x-book", DEEP_RIG, text=game.lines())
        baseline = game.accounts()
        lift_hp = game.lens.snapshot().lift["hp"]

        game.enter_command(link)
        assert game.handoff["accounts"] == baseline, (game.handoff, baseline)
        assert game.lens.view()["scale"] == scale
        game.field(f"deep-{scale}x-shortcut", scale, DEEP_RIG, camera, DEEP_RIG)
        game.checkpoints[f"deep-{scale}x-shortcut"]["handoff"] = game.handoff
        game.unchanged(baseline, DEEP_RIG, drill, lift_hp, field_resumed=True)
        before_panel = game.accounts()
        lift_hp = game.lens.snapshot().lift["hp"]
        assert game.pad("a") == CONTEXT
        panel = [line for line in game.lens.menu_text() if line]
        assert panel[0].split() == ["DRILL", "X", "7", "DEPTH", "20"], panel
        assert not any("REPAIR" in line for line in panel), panel
        assert game.pad("b") == FIELD
        game.unchanged(before_panel, DEEP_RIG, drill, lift_hp)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--pad", type=Path, default=OPENING / "pad.json")
    args = parser.parse_args()
    rom = args.rom.resolve()
    deep_test.ROM = rom
    game = FocusRun(args.output, rom)
    report = dict(
        edition="The House of Hours", rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")),
        pad_sha256=digest(args.pad), emulator=f'PyBoy {version("pyboy")}',
        hold_frames=4, buttons=game.buttons, build_orders=game.orders, checkpoints=game.checkpoints,
        native_verdict="fail", deep_verdict="fail",
    )
    try:
        native_repair(game, args.pad)
        report["native_verdict"] = "pass"
        deep_reconnect(game, report)
        report["deep_verdict"] = "pass"
    except AssertionError as error:
        report["failure"] = dict(frame=game.p.frame_count, detail=str(error), view=game.lens.view())
        game.p.screen.image.save(args.output / "failure.png")
        raise
    finally:
        (args.output / "focus.json").write_text(json.dumps(report, indent=2) + "\n")
        game.p.stop(save=False)
    print("Passed native 3x repair handoff and deep 1x/3x cut-route handoffs.")


if __name__ == "__main__":
    assert __debug__, "Run with Python assertions enabled"
    main()
