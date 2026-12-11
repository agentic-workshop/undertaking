#!/usr/bin/env python3
"""Verify a floating panel's animation in consecutive native LCD frames."""

import argparse
import json
from pathlib import Path
from struct import unpack

from PIL import Image, ImageChops, ImageDraw

from native import (CONTEXT, DISPATCH, FIELD, INFO, MINE, PANEL_PHASE_BOUNDS,
                    PANEL_REVEAL_BUDGET, PANEL_TEXT_ROWS, PANEL_TEXT_TILES,
                    PANEL_TEXT_X, PANEL_TEXT_Y, PANEL_FOCUS_TILE, TAP_BUDGET, Replay,
                    cursor_visible, digest, require)


def framebuffer(replay):
    image = replay.boy.screen.image.convert("RGB")
    require(image.size == (160, 144), "expected the entire native LCD framebuffer")
    return image


def capture(replay, name, image, baseline):
    path = replay.out / f"{name}.png"
    image.save(path)
    sample = {
        "frame": replay.frame, "file": path.name, "sha256": digest(path),
        "phase": replay.panel_phase(),
        "changed_bounds": ImageChops.difference(image, baseline).getbbox(),
    }
    replay.captures.append(sample)
    return sample


def lcd_step(replay):
    replay.frame_advance(render=True)
    require(replay.boy.memory[0xFF4A] == 128 and replay.boy.memory[0xFF4B] == 7,
            "panel moved the fixed HUD")
    return framebuffer(replay)


def baseline_frame(replay):
    lcd_step(replay)
    image = lcd_step(replay)
    while not replay.ready():
        image = lcd_step(replay)
    require(replay.previous.ui["mode"] == 1 and replay.previous.ui["interaction"] == FIELD
            and replay.panel_phase() == 0, "animation must start in the field")
    return image


def opening(replay, button, interaction):
    baseline = baseline_frame(replay)
    prior = replay.previous
    topology = replay.topology()
    samples = [capture(replay, f"{button}-00", baseline, baseline)]
    start = replay.frame
    replay.button(button, f"open with {button.upper()}")
    for offset in range(1, PANEL_REVEAL_BUDGET + 4):
        image = lcd_step(replay)
        sample = capture(replay, f"{button}-{offset:02}", image, baseline)
        samples.append(sample)
        if replay.ready() and replay.previous.ui["interaction"] == interaction:
            if replay.held:
                replay.button("", "release opening button")
            if offset > 1 and sample["phase"] == 4 and sample["sha256"] == samples[-2]["sha256"]:
                break
    else:
        raise AssertionError(f"{button.upper()} never produced a stable full panel")
    require(replay.previous.ui["scroll"] == prior.ui["scroll"], "panel changed camera offset")
    replay.no_order_effect(prior, topology, f"opening with {button.upper()}")
    visible = [sample for sample in samples if sample["changed_bounds"] is not None]
    observed_bounds = list(dict.fromkeys(sample["changed_bounds"] for sample in visible))
    require(observed_bounds == list(PANEL_PHASE_BOUNDS[1:]),
            f"{button.upper()} LCD opening bounds differ: {observed_bounds}")
    first_visible = visible[0]["frame"] - start
    require(all(sample["changed_bounds"] == PANEL_PHASE_BOUNDS[sample["phase"]]
                for sample in samples[first_visible:]),
            f"{button.upper()} included a partial or torn panel frame")
    require(all(len({sample["sha256"] for sample in visible if sample["phase"] == phase}) == 1
                for phase in range(1, len(PANEL_PHASE_BOUNDS))),
            f"{button.upper()} altered an LCD frame within a visible phase")
    require(first_visible <= TAP_BUDGET, "opening missed the first-visible budget")
    first_full = next(sample["frame"] for sample in visible if sample["phase"] == 4)
    require(first_full - start <= PANEL_REVEAL_BUDGET, "opening missed the full-panel budget")
    require(cursor_visible(image, prior.ui["x"], prior.ui["y"], prior.ui["scroll"]),
            "opening hid the surface reticle outside the panel")
    replay.check(f"{button.upper()} panel fully open", topology=True)
    return {"first_visible_lcd_frames": first_visible,
            "first_complete_lcd_frames": first_full - start, "samples": samples,
            "title": replay.read_menu(0), "glyphs": verify_panel_pixels(replay, image)}


def lcd_palette(replay):
    palettes = unpack("<32H", replay.rom_span("_mine_bg_palettes", 64))
    return [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10)) for color in palettes]


def verify_bg_pixels(replay, image, tiles, attrs, x, y, colors):
    for column, (tile, attr) in enumerate(zip(tiles, attrs)):
        pattern = replay.compact_tile(tile, (attr >> 3) & 1)
        for dy in range(8):
            row = 7 - dy if attr & 0x40 else dy
            lo, hi = pattern[row * 2:row * 2 + 2]
            for dx in range(8):
                shift = dx if attr & 0x20 else 7 - dx
                shade = ((lo >> shift) & 1) + 2 * ((hi >> shift) & 1)
                pixel = ((x + column) * 8 + dx, y * 8 + dy)
                require(image.getpixel(pixel) == colors[(attr & 7) * 4 + shade],
                        f"LCD pixel {pixel} differs from its live CGB tile and palette")


def verify_panel_pixels(replay, image):
    # Reconstruct the visible text plane from VRAM and compare it to the LCD.
    # Every pixel is checked, including backgrounds over normally visible sprites.
    colors = lcd_palette(replay)
    seen = set()
    for row in range(PANEL_TEXT_ROWS):
        y = PANEL_TEXT_Y + row
        tiles = replay.panel_map(PANEL_TEXT_X, y, PANEL_TEXT_TILES)
        attrs = replay.panel_map(PANEL_TEXT_X, y, PANEL_TEXT_TILES, bank=1)
        verify_bg_pixels(replay, image, tiles, attrs, PANEL_TEXT_X, y, colors)
        seen.update(tiles)
    hud_pixels = 0
    for row, spans in enumerate(replay.hud_text_spans):
        for x, count in spans:
            tiles = replay.hud_span(row, x, count)
            attrs = replay.hud_span(row, x, count, bank=1)
            verify_bg_pixels(replay, image, tiles, attrs, x, 16 + row, colors)
            hud_pixels += 64 * count
    menu_text, hud_text = replay.menu_text(), replay.verify_hud()
    shared = [sorted((set("".join(menu_text)) & set("".join(row))) - {" "}) for row in hud_text]
    if not replay.framed_hud:
        require(all(shared), "expected matching compact glyphs in the menu and each HUD row")
    focused = replay.focused_menu_rows()
    require(len(focused) == 1, "opening did not show a unique focus marker")
    focus_y = PANEL_TEXT_Y + focused[0]
    attrs = replay.panel_map(PANEL_TEXT_X - 1, focus_y, bank=1)
    verify_bg_pixels(replay, image, [PANEL_FOCUS_TILE], attrs, PANEL_TEXT_X - 1, focus_y, colors)
    x0, y0, x1, y1 = PANEL_PHASE_BOUNDS[-1]
    edges = ((x0 + 8, y0, x1 - 8, y0 + 8), (x0 + 8, y1 - 8, x1 - 8, y1),
             (x0, y0 + 8, x0 + 8, y1 - 8), (x1 - 8, y0 + 8, x1, y1 - 8))
    edge_colours = [len(image.crop(edge).getcolors(256) or []) for edge in edges]
    require(min(edge_colours) >= 3, "a panel edge is missing its frame texture")
    return {"checked_text_plane_pixels": PANEL_TEXT_ROWS * PANEL_TEXT_TILES * 64,
            "checked_hud_text_pixels": hud_pixels, "same_font_glyphs_by_hud_row": shared,
            "text_plane_tile_patterns": len(seen), "edge_colour_counts": edge_colours,
            "rows": menu_text, "hud_text": hud_text, "focused_row": focused[0],
            "character_advance_pixels": 4}


def cancel_during_reveal(replay):
    replay.until_tick(replay.previous.mine["tick"] + 1)
    baseline = baseline_frame(replay)
    prior = replay.previous
    topology = replay.topology()
    samples = [capture(replay, "quick-cancel-00", baseline, baseline)]
    start = replay.frame
    replay.button("a", "open context before rapid cancellation")
    for _ in range(TAP_BUDGET):
        image = lcd_step(replay)
        samples.append(capture(replay, f"quick-cancel-{replay.frame - start:02}", image, baseline))
        if replay.panel_phase() == 1:
            break
    else:
        raise AssertionError("rapid cancellation never reached the contextual menu")
    replay.button("", "release A")
    image = lcd_step(replay)
    samples.append(capture(replay, f"quick-cancel-{replay.frame - start:02}", image, baseline))
    require(0 < replay.panel_phase() < 4 and replay.read("_ui", 9)[5] == CONTEXT,
            "rapid cancellation missed the opening animation")
    phase_at_cancel = replay.panel_phase()
    cancel_frame = replay.frame
    replay.button("b", "cancel before reveal finishes")
    for _ in range(TAP_BUDGET):
        image = lcd_step(replay)
        sample = capture(replay, f"quick-cancel-{replay.frame - start:02}", image, baseline)
        samples.append(sample)
        require(replay.panel_phase() < 4, "panel finished revealing after the cancellation input")
        if replay.ready() and replay.previous.ui["interaction"] == FIELD:
            if replay.held:
                replay.button("", "release B")
            if sample["changed_bounds"] is None:
                break
    else:
        raise AssertionError("rapid cancellation did not restore the field within the pad budget")
    replay.no_order_effect(prior, topology, "rapid cancellation")
    replay.check("B restored the field before the reveal could finish", topology=True)
    return {"phase_at_cancel": phase_at_cancel, "field_restored_lcd_frames": replay.frame - cancel_frame,
            "samples": samples}


def contact_sheet(out, openings):
    columns = len(PANEL_PHASE_BOUNDS)
    width, height = 334, 322
    page = Image.new("RGB", (columns * width, len(openings) * height), "#202426")
    labels = ImageDraw.Draw(page)
    for row, (button, opening) in enumerate(openings.items()):
        for phase in range(columns):
            sample = next(item for item in opening["samples"]
                          if item["changed_bounds"] == PANEL_PHASE_BOUNDS[phase])
            x, y = phase * width + 7, row * height + 7
            with Image.open(out / sample["file"]) as frame:
                page.paste(frame.resize((320, 288), Image.Resampling.NEAREST), (x, y))
            elapsed = sample["frame"] - opening["samples"][0]["frame"]
            caption = f"{button.upper()}   +{elapsed} LCD frames   " + ("Field" if not phase else f"Reveal {phase}")
            labels.text((x, y + 294), caption, fill="#f5ebdc")
    page.save(out / "opening-contact-sheet.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--out", type=Path, default=MINE / "build/playtest/animation")
    args = parser.parse_args()
    require(digest(args.rom) == args.expected_sha256, "ROM SHA-256 differs from animation candidate")
    replay = Replay(args.rom, args.rom.with_suffix(".noi"), args.out)
    failure = None
    try:
        require(replay.floating_panel, "animation replay requires the floating panel cartridge")
        replay.enter_field()
        openings = {"a": opening(replay, "a", CONTEXT)}
        require(openings["a"]["title"].startswith("LIFT"), "A did not open site-specific actions")
        priced = replay.read_menu(1, trim=False)
        lift_price = "$22" if replay.packed_world else "$26"
        require(len(priced) == 30 and priced.startswith("ARMOUR LIFT ") and priced[27:] == lift_price,
                "the first contextual price is not aligned to the rightmost character")
        before = replay.previous
        world = replay.topology()
        replay.activate("INFO", INFO)
        require(replay.panel_phase() == 4 and replay.read_menu(3).startswith("HP "),
                "information submenu did not redraw its visible text in the open panel")
        replay.tap("b", "back to site actions", measure=True)
        require(replay.previous.ui["interaction"] == CONTEXT and replay.panel_phase() == 4,
                "B did not return directly to the open parent menu")
        replay.no_order_effect(before, world, "information submenu and back")
        replay.tap("b", "back to field", measure=True)
        require(replay.previous.ui["interaction"] == FIELD, "B did not dismiss site actions")
        openings["select"] = opening(replay, "select", DISPATCH)
        require(openings["select"]["title"].startswith("MINE OFFICE"), "Select did not open the Mine Office")
        replay.tap("select", "close Mine Office with Select", measure=True)
        quick = cancel_during_reveal(replay)
        replay.follow("y", 8)
        replay.open_panel("a", CONTEXT, "open context over the centred shaft tip")
        covered = replay.screen("occluded-site", "Selected shaft tip while its reticle is covered")
        coordinates = replay.read_menu(0)
        require(covered["selected_cell_inside_panel"] and not covered["reticle_pixels_visible"]
                and "SHAFT TIP" in coordinates and "X 10 DEPTH 8" in coordinates,
                "the panel did not identify the selected cell when it covered the reticle")
        replay.tap("b", "restore reticle", measure=True)
        restored = replay.screen("restored-reticle", "B restores the shaft-tip reticle")
        require(restored["reticle_pixels_visible"], "the reticle did not return after closing")
        contact_sheet(args.out, openings)
        report = {"result": "pass", "rom_sha256": digest(replay.rom), "noi_sha256": digest(replay.noi),
                  "openings": openings, "rapid_b_cancel": quick,
                  "covered_site": {"label": coordinates, "capture": covered["file"],
                                   "restored_reticle_capture": restored["file"]},
                  "contact_sheet_sha256": digest(args.out / "opening-contact-sheet.png")}
        (args.out / "animation-results.json").write_text(json.dumps(report, indent=2) + "\n")
    except AssertionError as error:
        failure = str(error)
        raise
    finally:
        replay.save(failure, contact_sheet=False)
        replay.boy.stop(save=False)


if __name__ == "__main__":
    main()
