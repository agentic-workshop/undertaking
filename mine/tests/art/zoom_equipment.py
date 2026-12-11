#!/usr/bin/env python3
"""Check drill layers, facing, poses and track contact on the cartridge LCD."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw

MINE = Path(__file__).resolve().parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(MINE / "tools/replay"), str(MINE / "tools/art")]
from native import CONTEXT, RAIL_MASK, digest, require
from stress import DRILL, HEAVY_DRILL, RAIL, choose_seed
from zoom_export import art_variants, over, read_source
from zoom_pad import ZoomReplay
from zoom_stress import PanelPixelWitness

SITE = {"west": (7, 8), "east": (12, 8)}
ROOT = MINE.parent
FLASHED = ROOT / "acceptance/undertaking-zoom/cartridge/ono-sendai-mine.gbc"
FLASHED_HASH = "18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1"
FLASHED_SYMBOLS = "79159f25d8f34a9d557e6cf589cb4b3ae92063d82d36177c550bd63084a42e8a"
GROUND = {0: ("bare", "gallery_floor_lit"),
          8: ("ordinary", "rail_lit"),
          16: ("fast", "rail_fast_lit")}
FAST_CART = 8
IDLE, RUNNING = 0, 1


def images(witness, anchor):
    x, y = anchor
    background, visible = Image.new("RGB", (24, 24)), Image.new("RGB", (24, 24))
    display = witness.before
    for row in range(24):
        for col in range(24):
            position = x + col, y + row
            background.putpixel((col, row), witness.resolve(display, *position, omit=display.sprites)[0])
            visible.putpixel((col, row), witness.resolve(display, *position)[0])
    return background, visible


def plate(rows, shades, background=None):
    result = background.copy() if background else Image.new("RGB", (24, 24))
    for y, row in enumerate(rows):
        for x, shade in enumerate(row):
            if shade != ".":
                result.putpixel((x, y), shades[int(shade)])
    return result


def expected(art, witness, track, role, side):
    floor = art["gallery_floor_lit"].pixels
    terrain = art[GROUND[track][1]]
    palette = terrain.palette * 4
    ground = plate(over(floor, terrain.pixels), witness.bg_colors[palette:palette + 4])
    appearances = {}
    for mode, part in (("full", art[role]), ("compact", art[art[role].compact])):
        rows = part.pixels if side == "west" else tuple(row[::-1] for row in part.pixels)
        palette = part.palette * 4
        appearances[mode] = plate(rows, witness.obj_colors[palette:palette + 4], ground)
    return ground, appearances


def capture(replay, art, family, track, side, idle=False):
    wanted = {"idle"} if idle else {"run-0", "run-1"}
    captured, compact = {}, {}
    view = replay.view()
    require(view.scale == 3 and view.site[1] == 9, "drill capture starts over the gallery")
    site = SITE[side]
    x, y = site[0] * 24 - view.camera_x, site[1] * 24 - view.camera_y
    require(0 <= x <= 136 and 0 <= y <= 104, "the centered gallery must expose the whole drill cell")
    cells = replay.topology()["cells"]
    require(all(cells[y][x] & RAIL_MASK == track for x, y in SITE.values()), "track differs from paid orders")
    last_tick = {}
    for _ in range(750):
        previous, state = replay.view(), replay.previous
        pose = None
        if replay.ready() and previous.tick == state.mine["tick"] and not previous.panel_phase:
            machine = state.machine(*site)
            require(machine and machine["kind"] == (HEAVY_DRILL if family == "heavy" else DRILL),
                    "machine table differs from paid orders")
            if machine["phase"] == IDLE:
                pose = "idle"
            elif machine["phase"] == RUNNING:
                pose = f"run-{previous.tick & 1}"
        inspect = pose in wanted and pose not in captured and last_tick.get(pose) != previous.tick
        if inspect:
            # End-of-frame OAM and VRAM supply the *next* LCD scanout in PyBoy.
            witness = PanelPixelWitness(replay, None, previous)
        replay.frame_advance(render=inspect)
        if not inspect or replay.view().camera != previous.camera:
            continue
        lcd = replay.boy.screen.image.convert("RGB")
        shown = lcd.crop((x, y, x + 24, y + 24))
        background, reconstructed = images(witness, (x, y))
        if shown.tobytes() != reconstructed.tobytes():
            continue
        drill = "plant_heavy_drill" if family == "heavy" else "plant_drill"
        role = drill + ("_exhausted_obj" if pose == "idle" else f"_running_{previous.tick & 1}_obj")
        ground, stamps = expected(art, witness, track, role, side)
        require(background.tobytes() == ground.tobytes(),
                f"{family} {side}: drill BG contains pixels outside the authored {GROUND[track][0]} bed")
        for mode, stamp in stamps.items():
            if shown.tobytes() != stamp.tobytes():
                continue
            last_tick[pose] = previous.tick
            result = compact if mode == "compact" else captured
            if pose in result:
                continue
            name = f"{family}-{GROUND[track][0]}-{side}-{pose}-{mode}"
            path = replay.out / f"{name}.png"
            lcd.save(path)
            result[pose] = {"file": path.name, "sha256": digest(path), "frame": replay.frame,
                            "oam_frame": replay.frame - 1, "tick": previous.tick, "machine": machine,
                            "site": site, "camera": previous.camera, "cell_px": (x, y), "mode": mode,
                            "pose": pose, "track": GROUND[track][0], "rom_bg_pixels_matched": 576,
                            "lcd_pixels_matched": 576, "crop_sha256": sha256(shown.tobytes()).hexdigest()}
        if len(captured) == len(wanted):
            replay.settle()
            return [*captured.values(), *compact.values()]
    raise AssertionError(f"{family} {GROUND[track][0]} {side} missed {wanted}; full poses {list(captured)};"
                         f" compact poses {list(compact)}")


def panel_cover(replay, out):
    replay.move(7, 8)
    replay.switch_zoom(3)
    view = replay.verify_view()
    x, y = 7 * 24 - view.camera_x, 8 * 24 - view.camera_y
    require(8 <= x and x + 24 <= 152 and 40 <= y and y + 24 <= 104,
            "the site panel must fully cover the test drill")
    replay.open_panel("a", CONTEXT, "cover the drill with its site panel")
    replay.render_settled()
    closed = PanelPixelWitness.read_display(replay)
    require(replay.view().panel_phase == 4 and not any(
        s.x < x + 24 and s.x + 8 > x and s.y < y + 24 and s.y + 8 > y for s in closed.sprites
    ), "an object stamp survived fully inside the open panel")
    path = out / "panel-occlusion.png"
    replay.boy.screen.image.save(path)
    replay.tap("b", "dismiss the site panel")
    return {"file": path.name, "sha256": digest(path), "cell_px": (x, y), "open_panel_hides_oam": True}


def overview_starter(rom, out):
    """Compare settled LCD crops for both running poses of the same 1× drill."""
    replay = ZoomReplay(rom, out)
    try:
        replay.enter_field()
        replay.move(10, 7)
        seen = {}
        for _ in range(120):
            view = replay.view()
            valid = (replay.ready() and view.tick == replay.previous.mine["tick"] and
                     replay.previous.machine(*SITE["west"])["phase"] == RUNNING)
            replay.frame_advance(render=valid)
            if not valid or replay.view().tick != view.tick:
                continue
            phase = view.tick & 1
            if phase in seen:
                continue
            x, y = 7 * 8, 8 * 8 - view.camera_y
            lcd = replay.boy.screen.image.convert("RGB")
            path = out / f"running-{phase}.png"
            lcd.save(path)
            seen[phase] = {"file": path.name, "frame": replay.frame, "tick": view.tick, "sha256": digest(path),
                           "crop_sha256": sha256(lcd.crop((x, y, x + 8, y + 8)).tobytes()).hexdigest()}
            if len(seen) == 2:
                return seen
        raise AssertionError("did not observe both running poses on the 1× LCD")
    finally:
        replay.boy.stop(save=False)


def route(rom, art, out, family):
    replay = ZoomReplay(rom, out)
    try:
        replay.enter_field()
        choose_seed(replay)
        replay.open_gallery(8, 12, 12)
        replay.order(11, 8, RAIL, 4)
        if family == "heavy":
            replay.purchase(1, bit=1, price=24)
            replay.order(7, 8, HEAVY_DRILL, 14)
            replay.order(12, 8, HEAVY_DRILL, 24)
        else:
            replay.order(12, 8, DRILL, 12)

        samples = []
        for track in GROUND:
            if track == 8:
                for x, y in SITE.values():
                    replay.order(x, y, RAIL, 4)
            elif track == 16:
                replay.purchase(0, bit=4, price=18)
                for x, y in SITE.values():
                    replay.order(x, y, FAST_CART, 10)
            for side, focus in (("west", 8), ("east", 14)):
                replay.move(focus, 9)
                replay.switch_zoom(3)
                samples.extend(capture(replay, art, family, track, side))
                replay.switch_zoom(1)

        occlusion = panel_cover(replay, out)
        replay.switch_zoom(1)
        replay.advance(lambda state: all(state.machine(*site)["phase"] == IDLE for site in SITE.values()),
                       22000, "the west and east seams exhaust naturally")
        replay.settle()
        for side, focus in (("west", 8), ("east", 14)):
            replay.move(focus, 9)
            replay.switch_zoom(3)
            samples.extend(capture(replay, art, family, 16, side, idle=True))
            replay.switch_zoom(1)
        return {"captures": samples, "occlusion": occlusion, "orders": replay.orders, "input": replay.steps}
    finally:
        replay.boy.stop(save=False)


def sheet(out, results):
    figure = Image.new("RGB", (496, 744), "#1a2029")
    draw = ImageDraw.Draw(figure)
    draw.text((12, 10), "UNDERTAKING | 3× drill silhouettes", fill="#fff0ca")
    for column, label in enumerate(("West, pose 0", "West, pose 1", "East, pose 0", "East, pose 1")):
        draw.text((12 + column * 124, 36), label, fill="#c8d5de")
    row = 0
    for family, result in results.items():
        for name, _ in GROUND.values():
            y = 56 + row * 114
            draw.text((12, y), f"{family.title()} drill · {name} ground", fill="#fff0ca")
            shots = (shot for shot in result["captures"]
                     if shot["track"] == name and shot["mode"] == "full" and shot["pose"] != "idle")
            for shot in shots:
                column = (0 if shot["site"] == SITE["west"] else 2) + int(shot["pose"][-1])
                with Image.open(out / family / shot["file"]) as lcd:
                    px, py = shot["cell_px"]
                    crop = lcd.crop((px, py, px + 24, py + 24)).resize((96, 96), Image.Resampling.NEAREST)
                    figure.paste(crop, (12 + column * 124, y + 15))
            row += 1
    figure.save(out / "drill-matrix.png")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-noi-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--compare-overview", action="store_true", help="compare 1× with the flashed ROM")
    args = parser.parse_args()
    symbols = args.rom.with_suffix(".noi")
    identity = args.expected_sha256, args.expected_noi_sha256
    require((digest(args.rom), digest(symbols)) == identity, "ROM and symbol fingerprints differ")
    args.out.mkdir()
    source = MINE / "assets/zoom"
    _, art = read_source(source)
    art_variants(art, json.loads((source / "inventory.json").read_text()))
    results = {}
    for family in ("regular", "heavy"):
        results[family] = route(args.rom, art, args.out / family, family)
    sheet(args.out, results)
    overview = None
    if args.compare_overview:
        require((digest(FLASHED), digest(FLASHED.with_suffix(".noi"))) == (FLASHED_HASH, FLASHED_SYMBOLS),
                "the reference must be the exact flashed ROM and symbols")
        reference = overview_starter(FLASHED, args.out / "overview-flashed")
        candidate = overview_starter(args.rom, args.out / "overview-candidate")
        require(all(reference[phase]["crop_sha256"] == candidate[phase]["crop_sha256"] for phase in (0, 1)),
                "the native 1× starter drill differs from the flashed ROM")
        require(reference[0]["crop_sha256"] != reference[1]["crop_sha256"], "1× comparison missed animation")
        overview = {"flashed_sha256": FLASHED_HASH, "flashed_noi_sha256": FLASHED_SYMBOLS,
                    "pixels_matched_per_pose": 64, "flashed": reference, "candidate": candidate}
    require((digest(args.rom), digest(symbols)) == identity, "ROM or symbols changed during playback")
    receipt = {"rom_sha256": identity[0], "noi_sha256": identity[1], "pyboy": version("pyboy"),
               "atlas_manifest_sha256": digest(source / "manifest.json"),
               "method": "Cold public pad routes; paid orders and natural depletion. Authored geometry, prior "
                         "VBlank/VRAM reconstruction and all 576 LCD pixels agree for each retained drill.",
               "families": results, "overview_equivalence": overview}
    (args.out / "equipment-lcd.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
