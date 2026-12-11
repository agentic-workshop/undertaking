#!/usr/bin/env python3
"""Capture per-LCD-frame refresh behavior of the flashed Undertaking cartridge."""

import argparse
from collections import Counter
import gzip
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
REPLAY = ROOT / "mine/tools/replay"
sys.dont_write_bytecode = True
sys.path.insert(0, str(REPLAY))

from animation import verify_panel_pixels
from native import ACTIVE, CONTEXT, DISPATCH, FIELD, PAD_BITS, WORD_FIELDS, cursor_visible, digest, require, rom_location
from stress import paid_setup
from zoom_stress import ZoomStress, workload

ROM = ROOT / "acceptance/undertaking-zoom/cartridge/ono-sendai-mine.gbc"
IDENTITY = ("18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1",
            "79159f25d8f34a9d557e6cf589cb4b3ae92063d82d36177c550bd63084a42e8a")
FIELD_BOX = (0, 0, 160, 128)
HUD_BOX = (0, 128, 160, 144)
PANEL_BOX = (8, 40, 152, 104)
TICK_OFFSET = 2 * WORD_FIELDS.index("tick")
TRANSITION_RGB = (56, 32, 24)


def pixels_hash(image, box):
    return sha256(image.crop(box).tobytes()).hexdigest()[:16]


class Playback(ZoomStress):
    def __init__(self, rom, out):
        super().__init__(rom, out)
        self.results = {}
        self.sample_frames = {}
        self.reticle_pattern = None

    def field_position(self, x, y):
        if not self.ready():
            self.render_settled()
        for index, target, negative, positive in ((0, x, "left", "right"), (1, y, "up", "down")):
            while self.site()[index] != target:
                button = negative if self.site()[index] > target else positive
                self.tap(button, f"position at {x},{y}")

    def focus_zoom(self, scale):
        if not self.ready():
            self.render_settled()
        self.open_panel("select", DISPATCH, "open Mine Office for recorded switch")
        self.tap("up", "focus Return to Surface")
        self.tap("down", "focus zoom")
        require(self.read_menu(self.focused_menu_rows()[0]) == f"ZOOM TO {scale}X", "zoom option missing")

    def visible_site(self, image, scale, camera):
        if scale == 3:
            if self.reticle_pattern is None:
                self.learn_reticle(camera)
            if self.reticle_pattern is not None:
                # Verify pixels against the same-ROM corner patterns. The latest
                # OAM may already describe the next LCD frame, so do not use it
                # to locate the currently displayed marker.
                first_x, first_y = [(axis + 23) // 24 for axis in camera]
                last_x, last_y = [(axis + extent - 24) // 24
                                  for axis, extent in zip(camera, (160, 128))]
                for y in range(first_y, last_y + 1):
                    for x in range(first_x, last_x + 1):
                        left, top = x * 24 - camera[0], y * 24 - camera[1]
                        if all(image.getpixel((left + dx, top + dy)) == color
                               for (dx, dy), color in self.reticle_pattern.items()):
                            return [x, y]
        else:
            row = camera[1] // 8
            for y in range(row, row + 16):
                for x in range(20):
                    if cursor_visible(image, x, y, row):
                        return [x, y]
        return None

    def learn_reticle(self, camera):
        site = self.site()
        corners = self.detail_reticle_ink(camera, site)
        if len(corners) == 4 and self.detail_reticle(camera, site) == 4:
            left, top = site[0] * 24 - camera[0], site[1] * 24 - camera[1]
            self.reticle_pattern = {(x - left, y - top): color
                                    for ink in corners.values() for (x, y), color in ink.items()}

    def object_ink(self, objects):
        ink = set()
        palette = self.rom_span("_mine_obj_palettes", 64)
        for _, x, y, tile, flags in objects:
            address = 0x8000 + 16 * tile
            pattern = self.boy.memory[(flags >> 3) & 1, address:address + 16]
            for dy in range(max(0, -y), min(8, 128 - y)):
                source_y = 7 - dy if flags & 0x40 else dy
                low, high = pattern[source_y * 2:source_y * 2 + 2]
                for dx in range(max(0, -x), min(8, 160 - x)):
                    shift = dx if flags & 0x20 else 7 - dx
                    shade = ((low >> shift) & 1) + 2 * ((high >> shift) & 1)
                    if shade:
                        index = 2 * ((flags & 7) * 4 + shade)
                        color = int.from_bytes(palette[index:index + 2], "little")
                        ink.add((x + dx, y + dy, tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10))))
        return ink

    def collect(self, offset, camera_candidates, verify_menu):
        image = self.boy.screen.image.convert("RGB")
        mem = self.boy.memory
        lcdc, wy = (mem[index] for index in (0xFF40, 0xFF4A))
        alternate = bool(lcdc & 8)
        x, y, _, selection, mode, interaction = self.read("_ui", 6)
        scale, tx, ty, serial = self.read("_mine_zoom_request", 4)
        view = self.view()
        latched = mem[self.labels["_mine_view_serial"]]
        phase = self.panel_phase()
        logical_tick = int.from_bytes(bytes(self.read("_mine_sim", TICK_OFFSET + 2)[-2:]), "little")
        raster = sorted({tuple(values) for values in self.boy.screen.tilemap_position_list})
        rgb = image.crop(FIELD_BOX).getcolors(160 * 128)
        dominant, color = max(rgb)
        raw_site = [x, y]
        camera_candidates[(scale, tx * 8 % 256, ty * 8 % 256)] = [tx * 8, ty * 8]
        camera_candidates[(view.scale, view.scx, view.scy)] = list(view.camera)
        visible_scale = view.scale
        if latched == serial and wy == 128 and not alternate:
            visible_scale = scale
        raster_camera = raster[0][:2] if len(raster) == 1 else None
        camera = camera_candidates.get((visible_scale, *raster_camera)) if raster_camera else None
        dark = dominant == 160 * 128 and color == TRANSITION_RGB
        pixel_site = None
        if mode == ACTIVE and interaction == FIELD and camera is not None and phase == 0 and not dark:
            if wy == 128 and visible_scale in (1, 3):
                pixel_site = self.visible_site(image, visible_scale, camera)
        menu = None
        if verify_menu and phase == 4 and not alternate and wy == 128:
            try:
                menu = verify_panel_pixels(self, image)["rows"]
            except AssertionError:
                pass
        objects = [[slot, left, top, tile, flags] for slot, left, top, tile, flags in self.oam()[0]
                   if left < 160 and left + 8 > 0 and top < 128 and top + 8 > 0]
        return ({
            "f": offset, "pad": mem[self.labels["_mine_pad_sample"]],
            "raw_site": raw_site, "selection": selection, "interaction": interaction, "mode": mode,
            "request": [scale, tx * 8, ty * 8, serial], "latched_serial": latched,
            "observed_scale": view.scale, "observed_tick": view.tick, "tick": logical_tick,
            "camera": camera, "lcdc": lcdc, "wy": wy, "raster": raster, "ready": bool(self.ready()),
            "alternate_bg": alternate, "dark_lcd_field": dark, "fallback": view.fallback_reason, "panel_phase": phase,
            "field": pixels_hash(image, FIELD_BOX), "hud": pixels_hash(image, HUD_BOX),
            "panel": pixels_hash(image, PANEL_BOX), "field_colors": len(rgb),
            "dominant_field_pixels": dominant, "dominant_field_rgb": color,
            "reticle_site": pixel_site, "field_oam": len(objects),
            "oam_hash": sha256(bytes(value + 8 if index in (1, 2) else value
                                    for obj in objects for index, value in enumerate(obj))).hexdigest()[:16],
            **({"verified_menu": menu} if menu is not None else {}),
        }, image, objects)

    def trial(self, name, schedule, *, verify_menu=False, stop_at_sample=None, expected=None):
        require(not self.held, f"{name} requires all buttons released at baseline")
        self.render_settled()
        camera_candidates = {}
        row, image, objects = self.collect(0, camera_candidates, verify_menu)
        rows, images = [row], [image]
        previous_objects = objects
        pending_added_ink = set()
        start = self.frame
        start_timeline = len(self.steps)
        for buttons, frames in schedule:
            self.button(tuple(buttons), name)
            mask = sum(PAD_BITS[button] for button in buttons)
            for _ in range(frames):
                self.frame_advance(render=True)
                row, image, objects = self.collect(self.frame - start, camera_candidates, verify_menu)
                if pending_added_ink and row["camera"] == rows[-1]["camera"] and not row["dark_lcd_field"]:
                    row["new_sprite_pixels"] = sum(image.getpixel((x, y)) == color and
                                                   images[-1].getpixel((x, y)) != color
                                                   for x, y, color in pending_added_ink)
                prior_objects = {tuple(obj) for obj in previous_objects}
                added = [obj for obj in objects if obj[0] > 3 and tuple(obj) not in prior_objects]
                pending_added_ink = self.object_ink(added) if added and len(objects) > len(prior_objects) else set()
                previous_objects = objects
                rows.append(row)
                images.append(image)
                if stop_at_sample and mask and row["pad"] & mask == mask:
                    self.button("", f"{name}: release after first sampled press")
                    mask = 0
        require(not self.held, f"{name} needs an explicit release segment")
        timeline = [
            {"after_lcd_frames": step["frame"] - start, "held": step["held"]}
            for step in self.steps[start_timeline:]
        ]
        if expected:
            require(expected(rows[-1]), f"{name} did not reach expected state: {rows[-1]}")
        self.results[name] = {"starting_absolute_frame": start, "schedule": schedule, "inputs": timeline,
                              "frames": rows}
        self.sample_frames[name] = images
        return self.results[name]

    def press(self, name, button, *, frames=42, verify_menu=False, expected=None):
        buttons = (button,) if isinstance(button, str) else button
        return self.trial(name, [(buttons, frames), ((), 2)], verify_menu=verify_menu,
                          stop_at_sample=True, expected=expected)

    def visual_samples(self, name, offsets):
        rows = self.results[name]["frames"]
        images = self.sample_frames[name]
        offsets = sorted(set(index for index in offsets if index is not None and index < len(images)))
        columns = min(4, len(offsets))
        height = 162
        sheet = Image.new("RGB", (columns * 160, (len(offsets) + columns - 1) // columns * height), "#171821")
        draw = ImageDraw.Draw(sheet)
        for index, frame in enumerate(offsets):
            x, y = index % columns * 160, index // columns * height
            sheet.paste(images[frame], (x, y))
            state = rows[frame]
            draw.text((x + 4, y + 145), f"F{frame:02d}  {state['tick']}t  {state['field_oam']} obj", fill="#ffffff")
        sheet.save(self.out / f"{name}.png")


def single_at_scale(replay, name, desired):
    replay.focus_zoom(desired)
    replay.press(name, "a", verify_menu=True, expected=lambda row: row["observed_scale"] == desired and row["reticle_site"])


def menu_pair(replay, label):
    replay.press(f"{label}-context-open", "a", verify_menu=True,
                 expected=lambda row: row["interaction"] == CONTEXT and row["panel_phase"] == 4)
    replay.press(f"{label}-context-close", "b", expected=lambda row: bool(row["reticle_site"]))


def repeat_west_pan_with_diagnostic(replay, checkpoint):
    """Check the exact ROM's linked branch return in a separate replay."""
    name = "detail-west-surface-down"
    live, live_images = replay.results[name], replay.sample_frames[name]
    replay.restore(checkpoint)
    map_entry = replay.labels["_zoom_map_update"]
    callee = replay.labels["_zoom_surface_relief_overflow"]
    bank, pc = rom_location(callee)
    # SDCC far call, caller stack adjustment, OR A, JR Z, then return transition.
    call_and_branch = bytes((0x1E, bank, 0x21, pc & 255, pc >> 8)) + bytes.fromhex(
        "cd 7c 3a e8 06 b7 28 05 3e 02")
    procedure = replay.rom_span("_zoom_map_update", 700)
    require(procedure.count(call_and_branch) == 1, "linked skyline overflow call changed")
    branch = map_entry + procedure.index(call_and_branch) + 10
    hook_events = []

    def observe_return(_):
        hook_events.append({"absolute_frame": replay.frame + 1,
                            "skyline_relief_overflow_return": replay.boy.register_file.A,
                            "raw_request": list(replay.read("_mine_zoom_request", 4))})

    replay.hook(branch, observe_return)
    try:
        repeat = replay.press(name, "down", expected=lambda row: row["reticle_site"] == [4, 7])
    finally:
        replay.deregister_breakpoints()
    require([row["field"] for row in live["frames"]] == [row["field"] for row in repeat["frames"]],
            "the diagnostic repeat differed from the uninstrumented LCD")
    require(any(event["skyline_relief_overflow_return"] == 1 for event in hook_events),
            "the skyline capacity preflight did not trigger at the west surface")
    replay.results[name], replay.sample_frames[name] = live, live_images
    replay.results["west-surface-diagnostic"] = {
        "note": "Single linked-instruction hook on a repeat. The primary run uses no hooks.",
        "linked_branch": hex(branch), "field_hashes_match_primary": True, "events": hook_events,
    }


def light_routes(replay):
    replay.enter_field()
    replay.trial("overview-idle", [((), 140)])
    replay.trial("overview-right-held", [(("right",), 72), ((), 10)])
    replay.field_position(10, 4)
    single_at_scale(replay, "surface-zoom-in", 3)
    replay.trial("detail-surface-idle", [((), 156)])
    replay.press("detail-adjacent-cell", "right",
                 expected=lambda row: row["reticle_site"] == [11, 4])
    replay.field_position(10, 4)
    replay.trial("detail-right-held", [(("right",), 72), ((), 10)])
    replay.field_position(2, 4)
    diagonal_checkpoint = replay.checkpoint()
    replay.trial("detail-diagonal-held", [(("right", "down"), 88), ((), 14)])
    replay.restore(diagonal_checkpoint)
    replay.field_position(4, 6)
    west_pan_checkpoint = replay.checkpoint()
    replay.press("detail-west-surface-down", "down", expected=lambda row: row["reticle_site"] == [4, 7])
    repeat_west_pan_with_diagnostic(replay, west_pan_checkpoint)
    replay.field_position(10, 4)
    replay.trial("detail-down-held", [(("down",), 100), ((), 12)])
    replay.field_position(10, 4)
    replay.trial("detail-fast-reversals",
                 [(("right",), 4), (("left",), 4), (("right",), 4), (("left",), 4),
                  (("right",), 4), (("left",), 4), (("right",), 4), (("left",), 4), ((), 15)])
    replay.field_position(10, 4)
    replay.trial("detail-one-frame-alternation",
                 [(("right",) if index % 2 == 0 else ("left",), 1) for index in range(16)] + [((), 15)])
    menu_pair(replay, "surface-detail")
    replay.field_position(10, 33)
    replay.open_panel("select", DISPATCH, "open Mine Office to return from depth")
    replay.choose("SURFACE")
    replay.press("detail-return-to-surface", "a", expected=lambda row: row["reticle_site"] == [10, 4])
    single_at_scale(replay, "surface-zoom-out", 1)
    replay.field_position(10, 54)
    single_at_scale(replay, "deep-zoom-in", 3)
    replay.trial("detail-deep-idle", [((), 140)])
    single_at_scale(replay, "deep-zoom-out", 1)


def loaded_routes(replay):
    replay.enter_field()
    replay.until_tick(54)
    paid_setup(replay)
    replay.maintain_paid_workload()
    fixture = workload(replay.previous, replay.view())
    require(fixture["coframed"], "paid workload failed to establish load")
    replay.results["paid-fixture"] = {"absolute_frame": replay.frame, "site": replay.site(),
                                     "tick": replay.view().tick, **fixture}
    replay.trial("overview-paid-idle", [((), 150)])
    replay.maintain_paid_workload()
    single_at_scale(replay, "paid-zoom-in", 3)
    if not replay.render_coframed(3):
        raise AssertionError("paid setup did not reach coframed detail")
    replay.results["paid-detail-fixture"] = {"absolute_frame": replay.frame, "site": replay.site(),
                                            "tick": replay.view().tick, **workload(replay.previous, replay.view())}
    checkpoint = replay.checkpoint()
    replay.trial("detail-paid-idle", [((), 160)])
    replay.restore(checkpoint)
    replay.trial("detail-paid-right-held", [(("right",), 74), ((), 16)])
    replay.restore(checkpoint)
    replay.trial("detail-paid-diagonal-held", [(("right", "down"), 78), ((), 16)])
    replay.restore(checkpoint)
    menu_pair(replay, "paid-detail")
    replay.restore(checkpoint)
    replay.trial("paid-detail-cancel-reveal", [(("a",), 3), (("b",), 7), ((), 22)],
                 expected=lambda row: bool(row["reticle_site"]))
    replay.restore(checkpoint)
    replay.press("paid-detail-office-open", "select", verify_menu=True,
                 expected=lambda row: row["interaction"] == DISPATCH and row["panel_phase"] == 4)
    replay.press("paid-detail-office-close", "b", expected=lambda row: bool(row["reticle_site"]))
    single_at_scale(replay, "paid-zoom-out", 1)


def runs(values):
    equal_runs = []
    for index, value in enumerate(values):
        if equal_runs and equal_runs[-1][2] == value:
            equal_runs[-1][1] = index
        else:
            equal_runs.append([index, index, value])
    return equal_runs


def between(frames):
    return [after - before for before, after in zip(frames, frames[1:])]


def histogram(samples):
    return dict(sorted(Counter(samples).items()))


def summarize(name, case):
    rows = case["frames"]
    base = rows[0]
    site_moves, visual_moves = [], []
    previous_pixels_site = base["reticle_site"] or base["raw_site"]
    for prior, row in zip(rows, rows[1:]):
        if row["raw_site"] != prior["raw_site"]:
            site_moves.append(row["f"])
        if row["reticle_site"] and row["reticle_site"] != previous_pixels_site:
            visual_moves.append(row["f"])
            previous_pixels_site = row["reticle_site"]
    displayed_tick_at = [row["f"] for prior, row in zip(rows, rows[1:]) if row["observed_tick"] != prior["observed_tick"]]
    simulated_tick_at = [row["f"] for prior, row in zip(rows, rows[1:]) if row["tick"] != prior["tick"]]
    first_visible_destination = next((row["f"] for row in rows[site_moves[-1]:]
                                      if row["reticle_site"] == rows[-1]["raw_site"]), None) if site_moves else None
    target_scale = rows[-1]["observed_scale"]
    switching = "zoom-in" in name or "zoom-out" in name
    recentering = name == "detail-return-to-surface"
    target = next((row for row in rows[1:] if row["observed_scale"] == target_scale
                   and row["reticle_site"] == rows[-1]["raw_site"]
                   and row["latched_serial"] == row["request"][-1]
                   and row["camera"] == row["request"][1:3]), None) if switching or recentering else None
    first_camera = next((row["f"] for row in rows[1:] if row["camera"] != base["camera"] and
                         not row["alternate_bg"] and bool(row["reticle_site"])), None)
    alt_map_runs = [[first, last] for first, last, shown in runs([row["alternate_bg"] for row in rows]) if shown]
    dark_runs = [[first, last] for first, last, shown in runs([row["dark_lcd_field"] for row in rows]) if shown]
    unchanged = max(last - first + 1 for first, last, _ in runs([row["field"] for row in rows]))
    marker_absent = [[first, last] for first, last, shown in runs([bool(row["reticle_site"]) for row in rows])
                     if not shown]
    stable_menu = next((row["f"] for row in rows[1:] if row.get("verified_menu") and row["interaction"] in
                        (CONTEXT, DISPATCH)), None) if name.endswith("open") else None
    early_panel = next((row["f"] for prior, row in zip(rows, rows[1:])
                        if row["panel_phase"] and not prior["panel_phase"]), None) if not base["panel_phase"] else None
    menu_phases = [[first, last, phase] for first, last, phase in runs([row["panel_phase"] for row in rows])]
    quality = ([{"frame": row["f"], "matched_new_sprite_pixels": row["new_sprite_pixels"],
                 "field_oam": prior["field_oam"]}
                for prior, row in zip(rows, rows[1:])
                if row["f"] > target["f"] and row["tick"] == target["tick"] and
                row.get("new_sprite_pixels")] if target and target_scale == 3 else [])
    return {
        "absolute_start_frame": case["starting_absolute_frame"],
        "start_site": base["raw_site"], "end_site": rows[-1]["raw_site"],
        "first_sampled_pad": next((row["f"] for row in rows[1:] if row["pad"]), None),
        "first_field_pixel_change": next((row["f"] for row in rows[1:] if row["field"] != base["field"]), None),
        "logical_move_frames": site_moves, "logical_repeat_intervals": between(site_moves),
        "visible_move_frames": visual_moves, "visible_move_intervals": between(visual_moves),
        "first_camera_with_visible_reticle": first_camera,
        "first_target_projection": target["f"] if target else None,
        "same_tick_lcd_sprite_refinements_after_detail": quality,
        "first_visible_destination": target["f"] if target else first_visible_destination,
        "verified_menu_lcd_frame": stable_menu,
        "first_panel_phase_register_frame": early_panel,
        "first_restored_reticle": next((row["f"] for row in rows[1:] if row["reticle_site"]), None)
        if name.endswith("close") else None,
        "panel_phase_runs": menu_phases,
        "alternate_bg_register_frames_inclusive": alt_map_runs,
        "uniform_dark_lcd_field_frames_inclusive": dark_runs,
        "missing_pixel_verified_reticle_frames_inclusive": marker_absent,
        "max_same_field_pixels_run_all_frames": unchanged,
        "field_dominance_min_max_percent": [round(fn(row["dominant_field_pixels"] for row in rows) / 204.8, 1)
                                            for fn in (min, max)],
        "simulated_tick_intervals": histogram(between(simulated_tick_at)),
        "observed_tick_intervals": histogram(between(displayed_tick_at)),
        "fallback_reason_values": sorted({row["fallback"] for row in rows}),
        "lcd_off_frames": [row["f"] for row in rows if not row["lcdc"] & 128],
        "hud_y_values": sorted({row["wy"] for row in rows}),
    }


def write_trace(path, data):
    payload = (json.dumps(data, separators=(",", ":")) + "\n").encode()
    path.write_bytes(gzip.compress(payload, mtime=0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mode", choices=("light", "loaded", "both"), default="both")
    args = parser.parse_args()
    rom = args.rom.resolve()
    require((digest(rom), digest(rom.with_suffix(".noi"))) == IDENTITY, "ROM or symbols differ from the flashed build")
    args.out.mkdir(parents=True, exist_ok=True)
    for lane, route in (("light", light_routes), ("loaded", loaded_routes)):
        if args.mode not in (lane, "both"):
            continue
        replay = Playback(rom, args.out)
        try:
            route(replay)
            cases = {name: value for name, value in replay.results.items() if "frames" in value}
            report = {name: summarize(name, case) for name, case in cases.items()}
            write_trace(args.out / f"{lane}-frames.json.gz",
                        {"rom_sha256": IDENTITY[0], "noi_sha256": IDENTITY[1], "pyboy": version("pyboy"),
                         "probe_source_sha256": {path.name: digest(path) for path in (
                             Path(__file__), REPLAY / "native.py", REPLAY / "zoom_pad.py",
                             REPLAY / "zoom_stress.py", REPLAY / "stress.py", REPLAY / "animation.py")},
                         "cases": replay.results, "final_branch_pad_timeline": replay.steps})
            (args.out / f"{lane}-summary.json").write_text(json.dumps(report, indent=2) + "\n")
            selected = ("surface-zoom-in", "surface-zoom-out", "deep-zoom-in", "detail-diagonal-held",
                        "detail-west-surface-down", "detail-return-to-surface", "detail-fast-reversals", "paid-detail-context-open",
                        "paid-detail-context-close", "paid-zoom-in", "paid-zoom-out", "detail-paid-diagonal-held")
            for name in selected:
                if name not in report:
                    continue
                item = report[name]
                dark = item["uniform_dark_lcd_field_frames_inclusive"]
                target = item["first_target_projection"] or item["first_visible_destination"]
                menu = item["verified_menu_lcd_frame"] or item["first_restored_reticle"]
                offsets = [0, 1, item["first_field_pixel_change"], target, menu]
                if dark:
                    offsets += [dark[0][0], dark[0][1], dark[-1][1] + 1]
                if target:
                    offsets += [target + 1, target + 5]
                offsets += [row["frame"] for row in item["same_tick_lcd_sprite_refinements_after_detail"]]
                if "held" in name or "reversals" in name:
                    offsets += [5, 10, 15, *item["visible_move_frames"][:6]]
                offsets += [item["panel_phase_runs"][i][0] for i in range(min(6, len(item["panel_phase_runs"])))]
                replay.visual_samples(name, offsets)
            print(f"{lane} recorded {len(cases)} cases")
        finally:
            replay.boy.stop(save=False)
    require((digest(rom), digest(rom.with_suffix(".noi"))) == IDENTITY, "ROM or symbols changed during replay")


if __name__ == "__main__":
    main()
