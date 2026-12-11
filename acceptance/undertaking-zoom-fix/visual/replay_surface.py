#!/usr/bin/env python3
"""Measure shallow 3× pan latency and scanout in an exact Undertaking cartridge."""

import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw

sys.dont_write_bytecode = True
from replay_native import digest, follow_camera, kept_field, refresh, reticle_corners, reticle_lean_matches, staged_cart

PAD = {"right": (1, 1, 0), "left": (2, -1, 0), "up": (4, 0, -1), "down": (8, 0, 1)}
FIELD = (0, 0, 160, 128)
ROUTES = (
    ("west", (4, 0), ("down",) * 9 + ("up",) * 9),
    ("shaft", (10, 0), ("down",) * 9 + ("up",) * 9),
    ("east", (17, 0), ("down",) * 9 + ("up",) * 9),
    ("skyline", (0, 0), ("right",) * 19 + ("left",) * 19),
    ("surface", (0, 4), ("right",) * 19 + ("left",) * 19),
)


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def corner_witness(pattern, site, camera, image):
    corners = reticle_corners(pattern, site, camera)
    witnesses = []
    for ink in corners.values():
        visible = {(x, y): color for (x, y), color in ink.items() if 0 <= x < 160 and 0 <= y < 128}
        witnesses.append({
            "ink": len(ink), "onscreen": len(visible),
            "matches": sum(image.getpixel(point) == color for point, color in visible.items()),
        })
    return witnesses


def destination_stability(rows, images, destination, wanted):
    field = images[destination].crop(FIELD)
    comparisons = []
    for offset in range(destination + 1, min(destination + 4, len(rows))):
        if rows[offset]["camera"] != list(wanted):
            continue
        red, green, blue = ImageChops.difference(field, images[offset].crop(FIELD)).split()
        maximum_change = ImageChops.lighter(ImageChops.lighter(red, green), blue).histogram()
        comparisons.append({"f": offset, "rgb_changed": sum(maximum_change[1:]),
                            "rgb_changed_over_one_cgb_shade": sum(maximum_change[9:])})
    return comparisons


def run_tap(replay, name, button):
    pad, dx, dy = PAD[button]
    origin = replay.site()
    target = origin[0] + dx, origin[1] + dy
    camera = replay.view().camera
    wanted = follow_camera(camera, target)
    trial = replay.press(name, button, frames=29)
    rows, images = trial["frames"], replay.sample_frames.pop(name)
    del replay.results[name]
    check(rows[0]["reticle_site"] == list(origin) and rows[0]["camera"] == list(camera),
          f"{name} lacked its expected visible starting frame at {origin} and {camera}")
    check(replay.site() == target, f"{name} did not reach target {target}")

    corners = reticle_corners(replay.reticle_pattern, origin, camera)
    sampled = useful = destination = useful_kind = None
    last_old = 0
    lost_field, split_raster = [], []
    for row, image in zip(rows[1:], images[1:]):
        frame = row["f"]
        if sampled is None and row["pad"] & pad:
            sampled = frame
        if len(row["raster"]) != 1:
            split_raster.append({"f": frame, "positions": row["raster"]})
        if not kept_field(row, image):
            lost_field.append({"f": frame, "field_colors": row["field_colors"], "wy": row["wy"]})
            continue
        if destination is None and row["camera"] == list(wanted) and row["reticle_site"] == list(target):
            destination = frame
            if useful is None:
                useful, useful_kind = frame, "destination"
        if row["camera"] == list(camera):
            if row["reticle_site"] == list(origin):
                last_old = frame
            elif useful is None and reticle_lean_matches(image, images[last_old], corners, dx * 4, dy * 4):
                useful, useful_kind = frame, "directional reticle"

    target_corners = (corner_witness(replay.reticle_pattern, target, wanted, images[destination])
                      if destination is not None else None)
    if target_corners is None:
        # Diagnose a partially clipped marker independently of the complete-reticle matcher.
        last_target = next((index for index in range(len(rows) - 1, 0, -1) if rows[index]["camera"] == list(wanted)), None)
        if last_target is not None:
            target_corners = corner_witness(replay.reticle_pattern, target, wanted, images[last_target])
    result = {
        "name": name, "direction": button, "sites": [origin, target], "cameras": [camera, wanted],
        "first_sampled": sampled, "first_useful": useful, "first_useful_kind": useful_kind,
        "first_complete_destination": destination, "field_or_gauges_lost": lost_field,
        "split_scanline_scroll": split_raster, "destination_corners": target_corners,
        "starting_lcd_frame": trial["starting_absolute_frame"], "tap_events": trial["inputs"],
    }
    if destination is not None and camera != wanted:
        result["destination_pixel_comparisons"] = destination_stability(rows, images, destination, wanted)
    witness_offsets = sorted({0, useful or 0, destination or len(images) - 1,
                              *(row["f"] for row in lost_field + split_raster)})
    witness = [(offset, images[offset]) for offset in witness_offsets]
    return result, witness, len(rows) - 1


def save_sheet(path, witnesses):
    width = 160 * max(len(frames) for _, frames in witnesses)
    sheet = Image.new("RGB", (width, 184 * len(witnesses)), "#181b21")
    draw = ImageDraw.Draw(sheet)
    for index, (case, frames) in enumerate(witnesses):
        y = index * 184
        draw.text((4, y + 2), case["name"], fill="white")
        draw.text((4, y + 14), f"{case['cameras'][0]} to {case['cameras'][1]}", fill="white")
        for column, (offset, lcd) in enumerate(frames):
            x = column * 160
            sheet.paste(lcd, (x, y + 27))
            draw.text((x + 4, y + 172), f"LCD frame +{offset}", fill="white")
    sheet.save(path)
    return {"file": path.name, "sha256": digest(path.read_bytes())}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-noi-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--relief-boundary", type=int, action="append",
                        help="Camera Y in pixels where the tested ROM changes relief, repeat for multiple thresholds")
    options = parser.parse_args()
    options.out.mkdir(parents=True, exist_ok=False)
    results, witnesses, traces = [], [], {}
    sampled_lcd = 0
    boundaries = options.relief_boundary if options.relief_boundary is not None else [16, 32]
    with TemporaryDirectory(prefix="ono-surface-rom-") as temporary:
        rom, identity = staged_cart(options.rom, (options.expected_sha256, options.expected_noi_sha256),
                                    "candidate", Path(temporary))
        for name, start, directions in ROUTES:
            replay = refresh.Playback(rom, options.out)
            try:
                replay.enter_field()
                replay.switch_zoom(3)
                replay.field_position(*start)
                for index, button in enumerate(directions, 1):
                    result, witness, frame_count = run_tap(replay, f"{name}-{index:02}-{button}", button)
                    sampled_lcd += frame_count
                    camera, wanted = result["cameras"]
                    relief = any(min(camera[1], wanted[1]) < boundary <= max(camera[1], wanted[1])
                                 for boundary in boundaries)
                    result["relief_camera_transition"] = relief
                    results.append(result)
                    if relief or result["field_or_gauges_lost"] or result["split_scanline_scroll"]:
                        witnesses.append((result, witness))
                check(not replay.breakpoints, f"{name} installed an emulator hook")
                traces[name] = replay.steps
            finally:
                replay.boy.stop(save=False)
    evidence = [save_sheet(options.out / f"surface-witness-{offset // 8 + 1}.png", witnesses[offset:offset + 8])
                for offset in range(0, len(witnesses), 8)]
    pans = [case for case in results if case["cameras"][0] != case["cameras"][1]]
    summary = {
        "taps": len(results), "camera_pans": len(pans), "sampled_lcd_frames": sampled_lcd,
        "first_useful": Counter(case["first_useful"] for case in results),
        "complete_relief_pans": Counter(case["first_complete_destination"] for case in pans
                                        if case["relief_camera_transition"]),
        "complete_other_pans": Counter(case["first_complete_destination"] for case in pans
                                        if not case["relief_camera_transition"]),
        "field_or_gauges_lost_frames": sum(len(case["field_or_gauges_lost"]) for case in results),
        "split_scanline_scroll_frames": sum(len(case["split_scanline_scroll"]) for case in results),
        "complete_visible_reticle_corners": sum(corner["ink"] == corner["onscreen"] == corner["matches"]
                                                for case in results for corner in case["destination_corners"] or ()),
    }
    receipt = {"artifacts": identity, "pyboy": version("pyboy"), "pillow": version("Pillow"),
               "memory_writes": 0, "breakpoints": 0, "relief_boundaries_px": boundaries,
               "summary": summary, "routes": traces, "taps": results, "evidence": evidence}
    path = options.out / "surface-sweep.json"
    path.write_text(json.dumps(receipt, separators=(",", ":")) + "\n")
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
