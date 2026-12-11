#!/usr/bin/env python3
"""Check a candidate Undertaking cartridge for two native 3× visual regressions."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import ImageChops

sys.dont_write_bytecode = True
from native import PAD_BITS, SHAFT_X, digest, require
from zoom_atlas import Atlas
from zoom_pad import DETAIL_CELL, FIELD_HEIGHT, FIELD_WIDTH, follow_camera
from zoom_stress import ZoomStress, cursor_pixel_witness

ROOT = Path(__file__).resolve().parents[3]
WEST_START, WEST_END = (4, 6), (4, 7)
SHAFT_SITE = (10, 8)
FIELD = (0, 0, FIELD_WIDTH, FIELD_HEIGHT)
HUD = (0, FIELD_HEIGHT, FIELD_WIDTH, 144)


def overlap(before, after, original, camera, start_y):
    dx, dy = (end - start for start, end in zip(original, camera))
    x0, y0 = max(0, -dx), max(start_y, -dy)
    x1, y1 = min(FIELD_WIDTH, FIELD_WIDTH - dx), min(FIELD_HEIGHT, FIELD_HEIGHT - dy)
    old = before.crop((x0 + dx, y0 + dy, x1 + dx, y1 + dy))
    new = after.crop((x0, y0, x1, y1))
    pixels = new.width * new.height
    colors = ImageChops.difference(old, new).getcolors(pixels)
    return round(next((count for count, rgb in colors if rgb == (0, 0, 0)), 0) / pixels, 4)


def save_capture(replay, image, filename):
    path = replay.out / filename
    image.save(path)
    return {"file": filename, "sha256": digest(path)}


def west_pan(replay, pan_budget):
    replay.enter_field()
    replay.switch_zoom(3)
    replay.move_detail("x", WEST_START[0])
    replay.move_detail("y", WEST_START[1])
    replay.render_settled()
    before = replay.verify_view()
    marker = cursor_pixel_witness(replay)
    target_camera = follow_camera(before.camera, WEST_END)
    require(before.site == WEST_START and marker(before.camera, WEST_START) and target_camera != before.camera,
            "west pan requires a visible reticle at (4,6) and a following camera")
    source_scroll = (before.scx, before.scy, 0, FIELD_HEIGHT)
    target_scroll = (*(axis % 256 for axis in target_camera), 0, FIELD_HEIGHT)
    rasters = {source_scroll: before.camera, target_scroll: target_camera}
    initial = replay.boy.screen.image.convert("RGB")
    previous = initial
    captures = {"initial": save_capture(replay, initial, "west-pan-initial.png")}
    rows, uniform = [], []
    sampled = response = destination = None
    press_frame = replay.frame
    replay.button("down", "west surface Down tap")
    for offset in range(1, 33):
        replay.frame_advance(render=True)
        view = replay.view()
        sampled_pad = replay.sampled_pad()
        if sampled is None and sampled_pad is not None and sampled_pad & PAD_BITS["down"]:
            sampled = offset
            replay.button("", "release sampled west surface Down tap")

        image = replay.boy.screen.image.convert("RGB")
        registers = replay.registers()
        colors = image.crop(FIELD).getcolors(FIELD_WIDTH * FIELD_HEIGHT)
        raster = sorted({tuple(line) for line in replay.boy.screen.tilemap_position_list})
        camera = rasters.get(raster[0]) if len(raster) == 1 else None
        gauge_colors = image.crop(HUD).getcolors(FIELD_WIDTH * (144 - FIELD_HEIGHT))
        kept = (registers["lcdc"] & 0xA0 == 0xA0 and registers["wy"] == FIELD_HEIGHT and
                registers["wx"] == 7 and len(gauge_colors) > 1 and len(colors) > 1)
        request = list(replay.read("_mine_zoom_request", 4))
        serial = replay.read("_mine_view_serial", 1)[0]
        complete = (kept and camera == target_camera and view.scale == 3 and view.camera == target_camera and
                    view.site == WEST_END and not view.fallback_reason and
                    request[:3] == [3, *(axis // 8 for axis in target_camera)] and serial and
                    serial == request[3] and marker(target_camera, WEST_END))
        leaning = (kept and camera == before.camera and previous is not None and
                   bool(marker.lean(before.camera, WEST_START, 0, 4, previous)))
        previous = image if kept and camera == before.camera and marker(before.camera, WEST_START) else None
        if len(colors) == 1:
            uniform.append({"offset": offset, "rgb": colors[0][1]})
            if "uniform" not in captures:
                captures["uniform"] = save_capture(replay, image, "west-pan-uniform.png")
        if response is None and (complete or leaning):
            response = offset
            captures["response"] = save_capture(replay, image, "west-pan-response.png")
        if destination is None and complete:
            destination = offset
            captures["destination"] = save_capture(replay, image, "west-pan-destination.png")
        rows.append({"f": offset, "pad": sampled_pad, "raster": raster, "camera": camera,
                     "field_colors": len(colors), "hud_colors": len(gauge_colors), "registers": registers,
                     "kept_field_and_gauges": bool(kept), "latched_serial": serial, "request": request,
                     "directional_reticle": leaning, "complete_destination": bool(complete),
                     "field_overlap": overlap(initial, image, before.camera, camera, 0) if camera else None,
                     "subsurface_overlap": overlap(initial, image, before.camera, camera, 48) if camera else None})
    replay.button("", "release west surface Down tap")
    issues = []
    if not all(row["kept_field_and_gauges"] for row in rows):
        issues.append("The mine field or fixed gauges disappeared during the west-surface tap.")
    if not all(row["field_overlap"] is not None and row["field_overlap"] >= 0.80 and
               row["subsurface_overlap"] >= 0.90 for row in rows[:destination]):
        issues.append("The west-surface tap lost overlapping terrain or showed split scroll.")
    if sampled is None or response is None or response > 6:
        issues.append("The west-surface tap did not show a directional or destination reticle within six LCD frames.")
    if destination is None or destination > pan_budget:
        issues.append(f"The west-surface tap did not show the coherent destination within {pan_budget} LCD frames.")
    return {"issues": issues, "press_frame": press_frame, "initial_camera": before.camera,
            "target_camera": target_camera, "sampled_lcd_frame": sampled, "first_useful_lcd_frame": response,
            "destination_lcd_frame": destination, "uniform_frames": uniform, "frames": rows, "captures": captures}


def obj_patterns(replay):
    # PyBoy can upload fresh OAM in VBlank after drawing the LCD. Capture OAM
    # and its VRAM patterns now, then render the LCD they will supply.
    memory = replay.boy.memory
    patterns = []
    for _, x, y, tile, flags in replay.oam()[0]:
        start = 0x8000 + 16 * tile
        pattern = bytes(memory[(flags >> 3) & 1, start:start + 16])
        patterns.append((x, y, flags & 0x67, pattern))
    return patterns


def pixel_matches(image, ink):
    return [(pos, color) for pos, color in ink.items() if image.getpixel(pos) == color]


def classify_cage(image, atlas, role, anchor, objects):
    compact_role = atlas.stamps[role][2]

    def stamp(art):
        # VRAM bytes identify the pattern independently of its tile or bank.
        return [(x, y, flags & 0x67, pattern) for x, y, flags, pattern in atlas.stamp(art, anchor)]

    full = stamp(role)
    require(compact_role != 255, "starter cage has no authored compact form")
    compact = stamp(compact_role)
    full_entries = [entry for entry in objects if entry in full]
    compact_entries = [entry for entry in objects if entry in compact]
    own = Counter(entry for entry in objects if entry in full or entry in compact)
    full_ink, compact_ink = atlas.ink(full), atlas.ink(compact)
    compact_only = {pos: color for pos, color in atlas.ink(compact_entries).items()
                    if full_ink.get(pos) != color}
    fringe_only = {pos: color for pos, color in atlas.ink(full_entries).items()
                   if compact_ink.get(pos) != color}
    compact_witnesses = pixel_matches(image, compact_only)
    fringe_witnesses = pixel_matches(image, fringe_only)
    full_matches = len(pixel_matches(image, full_ink))
    compact_matches = len(pixel_matches(image, compact_ink))
    if compact_witnesses and fringe_witnesses:
        representation = "hybrid"
    elif own == Counter(full) and full_matches == len(full_ink):
        representation = "full"
    elif own == Counter(compact) and compact_matches == len(compact_ink):
        representation = "compact"
    else:
        representation = "unverified"
    return {"representation": representation,
            "authored_oam_pieces": {"compact": len(compact), "full": len(full)},
            "matching_oam_pieces": {"compact": len(compact_entries), "full": len(full_entries)},
            "authored_lcd_pixels": {"compact": len(compact_ink), "full": len(full_ink)},
            "matching_lcd_pixels": {"compact": compact_matches, "full": full_matches},
            "compact_only_lcd_pixels": len(compact_witnesses), "full_only_lcd_pixels": len(fringe_witnesses),
            "compact_only_witness": next(iter(compact_witnesses), None),
            "full_only_witness": next(iter(fringe_witnesses), None)}


def starter_cage(replay, atlas):
    role = atlas.names.index("ZOOM_OBJ_CAGE_EMPTY")
    replay.enter_field()
    replay.switch_zoom(3)
    for _ in range(45):
        replay.frame_advance()
    if not replay.ready():
        replay.settle()
    replay.move_detail("y", SHAFT_SITE[1])
    replay.render_settled()
    samples, captures = [], {}
    for _ in range(56):
        before, lift = replay.view(), replay.previous.lift
        # Compare in a stationary 3× scene and use the logical cage position.
        # No renderer internals or expansion hooks are needed.
        inspect = (before.scale == 3 and before.site == SHAFT_SITE and not before.panel_phase
                   and before.tick == replay.previous.mine["tick"] and lift["hp"] and not lift["load"])
        x, y = SHAFT_X * DETAIL_CELL - before.camera_x, lift["y"] * DETAIL_CELL - before.camera_y
        inspect = inspect and 0 <= x <= 160 - DETAIL_CELL and 0 <= y <= 128 - DETAIL_CELL
        oam_frame = replay.frame
        objects = obj_patterns(replay) if inspect else []
        replay.frame_advance(render=True)
        after = replay.view()
        raster = list(map(tuple, replay.boy.screen.tilemap_position_list[:128]))
        if not (inspect and before.camera == after.camera and before.tick == after.tick
                and raster == [(before.scx, before.scy, 0, 128)] * 128):
            continue
        image = replay.boy.screen.image.convert("RGB")
        result = classify_cage(image, atlas, role, (x, y), objects)
        representation = result["representation"]
        if representation not in captures:
            filename = f"starter-cage-{representation}.png"
            captures[representation] = save_capture(replay, image, filename)
        samples.append({"lcd_frame": replay.frame, "oam_snapshot_after_frame": oam_frame,
                        "tick": before.tick, "camera": before.camera, "anchor": (x, y), **result})

    by_tick = defaultdict(set)
    for row in samples:
        by_tick[row["tick"]].add(row["representation"])
    issues = []
    if any(row["representation"] == "hybrid" for row in samples):
        issues.append("Starter cage rendered compact-only and full-only art on the same LCD frame.")
    switched = [tick for tick, kinds in by_tick.items() if {"full", "compact"} <= kinds]
    if switched:
        issues.append("Starter cage switched between full and compact art during the same held simulation tick.")
    if any(row["representation"] == "unverified" for row in samples):
        issues.append("Starter cage could not be verified as a complete authored representation on every sampled LCD frame.")
    consecutive_ticks = {before["tick"] for before, after in zip(samples, samples[1:])
                         if after["lcd_frame"] == before["lcd_frame"] + 1 and after["tick"] == before["tick"]}
    if len(consecutive_ticks) < 2:
        issues.append("Starter cage requires consecutive LCD observations across at least two simulation ticks.")
    return {"issues": issues, "role": atlas.names[role], "samples": samples,
            "same_tick_switches": switched, "captures": captures}


def run_check(make_replay, check):
    replay = None
    try:
        replay = make_replay()
        result = check(replay)
        require(not replay.breakpoints, "visual replay unexpectedly installed an emulator hook")
    except (AssertionError, IndexError, KeyError, OSError, ValueError) as error:
        result = {"issues": [f"Could not verify the fixture: {error}"]}
    finally:
        if replay is not None:
            replay.boy.stop(save=False)
    if replay is not None:
        result["pad_trace"] = replay.steps
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--noi", type=Path, help="defaults to the matching .noi next to the ROM")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-noi-sha256", required=True)
    parser.add_argument("--source-root", type=Path, default=ROOT,
                        help="checkout containing the candidate's mine/src atlas")
    parser.add_argument("--pan-budget", type=int, default=8, help="maximum ordinary pan time in LCD frames")
    parser.add_argument("--out", required=True, type=Path, help="new evidence directory")
    args = parser.parse_args()

    identities, blobs = {}, {}
    for name, supplied, expected in (("rom", args.rom, args.expected_sha256),
                                     ("noi", args.noi or args.rom.with_suffix(".noi"), args.expected_noi_sha256)):
        path = supplied.resolve()
        try:
            data = path.read_bytes()
        except OSError as error:
            parser.error(str(error))
        actual = sha256(data).hexdigest()
        if actual != expected.lower():
            parser.error(f"{name.upper()} SHA-256 mismatch for {path}. Expected {expected}, got {actual}.")
        identities[name] = {"path": str(path), "sha256": actual}
        blobs[name] = data

    source = args.source_root.resolve()
    try:
        args.out.mkdir(parents=True)
    except OSError as error:
        parser.error(str(error))
    with TemporaryDirectory(prefix="undertaking-candidate-") as temporary:
        # Both tested files are copied from the bytes just hashed. The cold
        # boots have fresh SRAM even if the supplied ROM has an adjacent save.
        rom = Path(temporary) / "candidate.gbc"
        rom.write_bytes(blobs["rom"])
        rom.with_suffix(".noi").write_bytes(blobs["noi"])
        def replay():
            return ZoomStress(rom, args.out)

        checks = {
            "west_surface_pan": run_check(replay, lambda play: west_pan(play, args.pan_budget)),
            "starter_cage": run_check(replay, lambda play: starter_cage(play, Atlas(play, source / "mine/src"))),
        }
    failed = any(check["issues"] for check in checks.values())
    receipt = {"result": "fail" if failed else "pass", "artifacts": identities,
               "source_root": str(source), "pyboy": version("pyboy"), "checks": checks}
    path = args.out / "candidate-visual-qa.json"
    path.write_text(json.dumps(receipt, indent=2) + "\n")
    for name, check in checks.items():
        print(f"{name}: {'FAIL' if check['issues'] else 'PASS'}")
        for issue in check["issues"]:
            print(f"  {issue}")
    print(f"Evidence: {path}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
