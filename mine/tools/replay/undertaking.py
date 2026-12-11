#!/usr/bin/env python3
"""Qualify the opening and both Codex entry points on the exact cartridge."""

import argparse
from dataclasses import asdict
import json
from pathlib import Path
from struct import unpack

from PIL import Image, ImageChops

from animation import verify_bg_pixels
from field_guide import BOOK_ROWS, BOOK_WIDTH, read_book, verify_book_pixels
from native import (ACTIVE, CODEX, DISPATCH, FIELD, MINE, PAUSED, SHAFT_X, SURFACE_Y, TITLE, TITLE_CODEX,
                    Replay, digest, open_rows, require)
from stress import SINK, choose_seed
from verify_input import verify


NEW_GAME, READ_CODEX = 0, 1
TITLE_MARK_X, TITLE_MARK_ROWS = 5, (12, 15)
BOOK_PAGES = 9
DEFAULT_SEED, REPLACEMENT_SEED = 0x51A7, 0xBEEF
FIELD_KEYS = ("x", "y", "scroll", "viewport", "interaction", "session")
FRESH_LEDGER = ("tick", "extracted", "sold", "revenue", "spent", "salvage", "debt", "tech",
                "fuel_paid", "wages_paid", "truck_load", "truck_away", "crane_load")


def field_position(state):
    return tuple(state.ui[key] for key in FIELD_KEYS)


def tap_mode(replay, button, mode, label):
    state = replay.tap(button, label, measure=True)
    require(state.ui["mode"] == mode, f"{label}: wrong mode {state.ui['mode']}")
    return state


def preserved(replay, before, world, label):
    replay.no_order_effect(before, world, label)
    require(field_position(replay.previous) == field_position(before)
            and replay.previous.ui["selection"] == before.ui["selection"],
            f"{label} changed the field cursor, camera, menu selection or session")


def fullscreen(replay):
    require(replay.panel_phase() == 0 and replay.boy.memory[0xFF4A] == 0
            and replay.boy.memory[0xFF4B] == 7,
            "title or Codex did not fill the LCD with the window")


def title_screen(replay, selection, name, title):
    ui = replay.previous.ui
    require(ui["mode"] == TITLE and ui["title_selection"] == selection,
            f"wrong title focus: {ui}")
    capture = replay.screen(name, title)
    fullscreen(replay)
    count = BOOK_WIDTH * BOOK_ROWS
    authored_tiles = replay.rom_span("_title_tile_map", count)
    authored_attrs = replay.rom_span("_title_tile_attributes", count)
    image = replay.boy.screen.image.convert("RGB")
    colors = unpack("<32H", replay.rom_span("_title_bg_palette", 64))
    palette = [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10)) for color in colors]
    for row in range(BOOK_ROWS):
        start, end = row * BOOK_WIDTH, (row + 1) * BOOK_WIDTH
        tiles, attrs = (replay.hud_span(row, 0, BOOK_WIDTH, bank) for bank in (0, 1))
        diffs = [column for column, tile in enumerate(tiles) if tile != authored_tiles[start + column]]
        require(diffs == ([TITLE_MARK_X] if row == TITLE_MARK_ROWS[selection] else [])
                and bytes(attrs) == authored_attrs[start:end], "title Window differs from its authored map")
        verify_bg_pixels(replay, image, tiles, attrs, 0, row, palette)
    return capture


def title_focus_pixels(replay, new_game, read_codex):
    with Image.open(replay.out / new_game["file"]) as before, Image.open(replay.out / read_codex["file"]) as after:
        difference = ImageChops.difference(before.convert("RGB"), after.convert("RGB"))
    x = TITLE_MARK_X * 8
    focus_rectangles = tuple((x, row * 8, x + 8, (row + 1) * 8) for row in TITLE_MARK_ROWS)
    for rectangle in focus_rectangles:
        require(difference.crop(rectangle).getbbox(), "a title choice lacks a visible selector")
        difference.paste((0, 0, 0), rectangle)
    require(difference.getbbox() is None, "the static title artwork changed outside its choice markers")
    return focus_rectangles


def fresh_shift(replay, state, seed, session):
    require(state.ui["mode"] == ACTIVE
            and field_position(state) == (SHAFT_X, SURFACE_Y, 0, 0, FIELD, session),
            "starting a shift did not reset the cursor, camera and interaction")
    require(state.mine["seed"] == seed and state.mine["cash"] == 44 and state.mine["machine_count"] == 3
            and all(state.mine[key] == 0 for key in FRESH_LEDGER)
            and state.lift["load"] == 0 and not any(cart["load"] for cart in state.carts) and not state.hostiles(),
            f"shift {session} did not initialize the {seed:04X} mine at tick zero")
    world = replay.topology()
    require(world["shaft_bottom"] == 8 and open_rows(world) == [8],
            "the fresh mine lacks its starter shaft and gallery")
    # Compare fresh shifts launched through different buttons or restart histories.
    snapshot = asdict(state)
    snapshot["ui"].pop("session")
    return {"snapshot": snapshot, "topology_sha256": replay.topology_identity()}


def power_on(replay):
    state = replay.settle()
    world = replay.topology()
    require(state.ui["mode"] == TITLE and state.ui["title_selection"] == NEW_GAME
            and state.ui["session"] == 0 and state.ui["interaction"] == FIELD
            and world["shaft_bottom"] == 0 and not open_rows(world)
            and not any(state.mine.values()) and not state.machines,
            "cold boot did not show New Game on an uninitialized mine")
    replay.wait_frames(64)
    preserved(replay, state, world, "idle title")
    require(replay.previous == state, "the cold title changed its default without controller input")
    replay.check("cold title remains outside the simulation", topology=True)
    return state, world


def book_page(replay, mode, page, name=None, title=None):
    require(replay.previous.ui["mode"] == mode and replay.read("_codex_page", 1)[0] == page - 1,
            f"reader did not preserve the origin and show page {page}")
    fullscreen(replay)
    rows = read_book(replay)
    require(rows[2][2:13] == "FIELD CODEX" and rows[2][15:18] == f"{page}/{BOOK_PAGES}"
            and rows[5][4:].strip() and rows[10][4:].strip(), f"wrong Codex page {page}: {rows}")
    resume = "START Resume" if mode == CODEX else ""
    require(rows[15].strip() == resume and rows[16].strip() == "< > Page  B Back",
            f"page {page} gave the wrong navigation for this origin: {rows[15:17]}")
    if name:
        capture = replay.screen(name, title)
        verify_book_pixels(replay)
        replay.check(title, topology=True, page=page, window_text=rows, capture=capture["file"])
    return rows


def read_from_title(replay):
    replay.case = "title and title Codex"
    cold, world = power_on(replay)
    new_game = title_screen(replay, NEW_GAME, "01-title-new-game", "Cold title: New Game")
    for button in ("b", "select", "left", "right"):
        state = tap_mode(replay, button, TITLE, f"{button.upper()} does not start work from the title")
        require(state.ui["title_selection"] == NEW_GAME, "an unrelated pad button moved title focus")
        preserved(replay, cold, world, "inactive title buttons")

    tap_mode(replay, "up", TITLE, "Up wraps from New Game to Read Codex")
    read_codex = title_screen(replay, READ_CODEX, "02-title-read-codex", "Title: Read Codex")
    changed_regions = title_focus_pixels(replay, new_game, read_codex)
    tap_mode(replay, "down", TITLE, "Down wraps from Read Codex to New Game")
    require(replay.previous.ui["title_selection"] == NEW_GAME, "Down failed to wrap title focus")
    tap_mode(replay, "down", TITLE, "Down chooses Read Codex")
    tap_mode(replay, "a", TITLE_CODEX, "A opens Read Codex from the title")
    tap_mode(replay, "left", TITLE_CODEX, "Left stops at the first page")
    pages = []
    for page in range(1, BOOK_PAGES + 1):
        if page > 1:
            tap_mode(replay, "right", TITLE_CODEX, f"Right opens Codex page {page}")
        rows = book_page(replay, TITLE_CODEX, page, f"03-codex-{page:02}", f"Title Codex: page {page}")
        preserved(replay, cold, world, f"title Codex page {page}")
        pages.append(rows)
    require(len({tuple(rows[5:15]) for rows in pages}) == BOOK_PAGES, "Codex pages repeat their content")
    tap_mode(replay, "right", TITLE_CODEX, "Right stops at the last page")
    for button in ("a", "select", "up", "down"):
        tap_mode(replay, button, TITLE_CODEX, f"{button.upper()} leaves the title Codex open")
        require(book_page(replay, TITLE_CODEX, BOOK_PAGES) == pages[-1], "non-page input changed the current text")
        preserved(replay, cold, world, "inactive buttons inside the title Codex")
    tap_mode(replay, "left", TITLE_CODEX, "Left pages backwards from the last page")
    require(book_page(replay, TITLE_CODEX, BOOK_PAGES - 1) == pages[-2], "Left did not restore the preceding page")
    tap_mode(replay, "b", TITLE, "B returns from the Codex to Read Codex on the title")
    returned = title_screen(replay, READ_CODEX, "04-title-back", "B returns to Read Codex")
    require(returned["sha256"] == read_codex["sha256"], "B did not restore the title framebuffer and focus")
    tap_mode(replay, "start", TITLE_CODEX, "Start opens Read Codex from the title")
    require(book_page(replay, TITLE_CODEX, 1) == pages[0], "reopening from the title did not reset to page one")
    tap_mode(replay, "right", TITLE_CODEX, "read another page before Start returns")
    tap_mode(replay, "start", TITLE, "Start returns from the title Codex")
    returned = title_screen(replay, READ_CODEX, "05-title-start", "Start returns to Read Codex")
    require(returned["sha256"] == read_codex["sha256"], "Start did not restore the title framebuffer and focus")
    replay.wait_frames(64)
    preserved(replay, cold, world, "reading and reopening the Codex from the title")
    replay.check("B and Start restore the title without starting a shift", topology=True)
    return pages, changed_regions


def open_pause_book(replay):
    tap_mode(replay, "start", PAUSED, "open the Start pause menu")
    require(replay.menu_text()[1:4] == ["RESUME", "NEW SHIFT", "INFO / CODEX"],
            f"pause choices changed: {replay.menu_text()}")
    replay.choose("INFO / CODEX")
    return tap_mode(replay, "a", CODEX, "read the Codex from pause")


def read_from_pause(replay, pages):
    replay.case = "pause Codex over live freight"
    replay.follow("y", 8)
    replay.build(SINK, price=8)
    replay.follow("y", 20)
    replay.follow("x", SHAFT_X + 1)
    replay.advance(lambda state: state.mine["truck_load"] == 6 and not state.mine["truck_away"], 3000,
                   "six ore held in the starter truck")
    replay.open_panel("select", DISPATCH, "hold the loaded truck in the Mine Office")
    replay.choose("RESEARCH")
    before = replay.previous
    office_rows, office_focus = replay.menu_text(), replay.focused_menu_rows()
    world = replay.topology()
    require(before.mine["truck_load"] == 6 and before.mine["spent"] == 8 and before.mine["sold"] == 0
            and before.ui["scroll"] > 0 and office_focus == [2],
            "the pause reader needs a paid extension and held starter consignment")
    open_pause_book(replay)
    paused_page = book_page(replay, CODEX, 1, "07-pause-codex", "Pause Codex over held cargo")
    require(paused_page[:15] == pages[0][:15], "the two entry points show different book contents")
    for button in ("right", "right", "down", "select", "a"):
        tap_mode(replay, button, CODEX, f"{button.upper()} while the Codex covers the Mine Office")
        preserved(replay, before, world, "controller input with the pause Codex open")
    require(book_page(replay, CODEX, 3)[:15] == pages[2][:15], "paused reader did not reach the third page")
    replay.wait_frames(64)
    preserved(replay, before, world, "waiting inside the pause Codex")
    tap_mode(replay, "b", PAUSED, "B restores the pause menu")
    require(replay.focused_menu_rows() == [3] and replay.read_menu(3) == "INFO / CODEX",
            "B did not restore the pause menu's Info / Codex focus")
    replay.screen("08-pause-restored", "B restores Info / Codex focus")
    preserved(replay, before, world, "B from the pause Codex")
    tap_mode(replay, "a", CODEX, "A reopens the Codex from the preserved pause choice")
    require(book_page(replay, CODEX, 1) == paused_page, "reopening from pause did not reset to page one")
    tap_mode(replay, "start", ACTIVE, "Start resumes the Mine Office with Research focused")
    require(replay.menu_text() == office_rows and replay.focused_menu_rows() == office_focus,
            "Start did not restore the prior interaction, text and focus")
    preserved(replay, before, world, "Start from the pause Codex")
    replay.screen("09-mine-office-restored", "Start restores the Mine Office and cargo")
    replay.check("reader preserved the paid mine and loaded truck", topology=True)
    replay.tap("b", "close the Mine Office and continue freight", measure=True)
    require(replay.previous.ui["interaction"] == FIELD, "B failed to return to the field")
    sold = replay.advance(lambda state: state.mine["sold"] > 0, 500, "held starter consignment sells")
    require(sold.mine["sold"] == 6 and sold.mine["revenue"] == 30 and sold.mine["tick"] > before.mine["tick"],
            "the held consignment did not resume and sell for its exact value")
    replay.check("held freight resumes after leaving the Codex", topology=True)
    return {"held_tick": before.mine["tick"], "truck_load": before.mine["truck_load"],
            "sale_tick": sold.mine["tick"], "ore_sold": sold.mine["sold"], "revenue": sold.mine["revenue"]}


def undertaking(replay):
    pages, changed_regions = read_from_title(replay)
    tap_mode(replay, "up", TITLE, "return title focus to New Game")
    require(replay.previous.ui["title_selection"] == NEW_GAME, "New Game did not regain title focus")
    started = tap_mode(replay, "a", ACTIVE, "A chooses New Game")
    first = fresh_shift(replay, started, DEFAULT_SEED, 1)
    replay.check("A starts a clean default-seed shift", topology=True)
    replay.screen("06-default-new-game", "A chooses New Game, seed 51A7")
    freight = read_from_pause(replay, pages)

    replay.case = "seeded replacement after live work"
    choose_seed(replay, REPLACEMENT_SEED)
    replacement = fresh_shift(replay, replay.previous, REPLACEMENT_SEED, 2)
    require(replacement["topology_sha256"] != first["topology_sha256"],
            "the replacement seed generated the default mine")
    replay.check("confirmed new shift clears production, spending and topology", topology=True)
    replay.screen("10-replacement-shift", "Confirmed New Shift, seed BEEF")
    replay.wait_frames(40)
    require(replay.previous.mine["tick"] > 0, "repeat-seed check needs live time between shifts")
    choose_seed(replay, REPLACEMENT_SEED)
    require(fresh_shift(replay, replay.previous, REPLACEMENT_SEED, 3) == replacement,
            "re-entering the same seed did not reproduce the initial shift")
    replay.check("same replacement seed reproduces the initial mine", topology=True)
    return {"title_selector_lcd_regions": changed_regions, "codex_pages": pages, "default_new_game": first,
            "held_freight": freight, "seeded_replacement": replacement}


def start_cold(replay):
    replay.case = "cold Start on New Game"
    power_on(replay)
    state = tap_mode(replay, "start", ACTIVE, "Start chooses New Game")
    initial = fresh_shift(replay, state, DEFAULT_SEED, 1)
    replay.check("Start starts a clean default-seed shift", topology=True)
    replay.screen("start-new-game", "Start chooses New Game")
    return initial


def record(rom, out, run):
    replay = Replay(rom, rom.with_suffix(".noi"), out)
    failure = None
    try:
        require("_ui_title_init" in replay.labels, "candidate lacks the cartridge title")
        proof = run(replay)
        require(proof and replay.checkpoints and replay.captures and replay.steps,
                "missing state, controller or LCD evidence")
        require(not replay.unmapped, f"unmapped mode or runtime edges: {replay.unmapped[:6]}")
    except Exception as error:
        failure = str(error)
        raise
    finally:
        try:
            replay.save(failure)
        finally:
            replay.boy.stop(save=False)
    recording = out / "native-replay.json"
    report = out / "independent-input-verification.json"
    result = verify(rom, recording)
    report.write_text(json.dumps(result, indent=2) + "\n")
    print(f"PASS {out.name}: {len(replay.checkpoints)} settled checkpoints, {len(replay.captures)} LCD captures")
    return proof, digest(recording), digest(report)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--out", type=Path, default=MINE / "build/playtest/features/undertaking")
    args = parser.parse_args()
    rom_identity = digest(args.rom)
    require(rom_identity == args.expected_sha256, "undertaking ROM SHA-256 differs from the candidate")
    noi = args.rom.with_suffix(".noi")
    noi_identity = digest(noi)
    observed, input_sha, verification_sha = record(args.rom, args.out, undertaking)
    cold, cold_input, cold_verification = record(args.rom, args.out / "cold-start", start_cold)
    require(cold == observed["default_new_game"], "A and Start generated different default mines")
    require(rom_identity == digest(args.rom) and noi_identity == digest(noi), "candidate changed during replay")
    result = {"result": "pass", "feature": "undertaking", "rom_sha256": rom_identity, "noi_sha256": noi_identity,
              "input_record_sha256": input_sha, "verification_sha256": verification_sha, "observed": observed,
              "cold_start": {"matches_default_new_game": True, "input_record_sha256": cold_input,
                             "verification_sha256": cold_verification}}
    (args.out / "feature-results.json").write_text(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
