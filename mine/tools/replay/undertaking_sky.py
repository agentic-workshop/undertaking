#!/usr/bin/env python3
"""Verify the Undertaking sky and wildlife with the exact ROM and native pad input."""

import argparse
from collections import Counter, defaultdict
import gzip
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack

from PIL import Image, ImageSequence

from animation import lcd_palette, verify_bg_pixels
from enrichment import FeatureReplay
from enrichment_art import atlas, framebuffer, object_pixels, palette, present, shades
from native import (ACTIVE, BUILD, CONFIRM_BUILD, CONFIRM_SITE, CONTEXT, FIELD,
                    GALLERY_HEADROOM, MINE, SHAFT_CELL, Replay, cursor_visible, digest, require)
from stress import TURRET
from verify_input import verify


LCD_HZ = 4_194_304 / (456 * 154)
LIGHT_TICKS = 64
SKY_ROWS = (0, 4, 8, 12, 16, 20)
SKY_COLUMNS = (2, 12, 20, 28, 132, 140, 148, 156)
STILL_ROCK = (0, 40, 40, 128)
SKY_RECT = (0, 0, 160, 32)
PHASES = {0: "day", 32: "day-to-twilight", 64: "twilight", 96: "twilight-to-night",
          128: "night", 160: "night-to-dawn", 192: "dawn", 224: "dawn-to-day",
          256: "day-return"}
DISC_TILES = {112, 113}
FAINT_BAT = {114, 115}
TURRET_SITE = (8, 8)


def sky_colors(image):
    return tuple(Counter(image.getpixel((x, y)) for x in SKY_COLUMNS).most_common(1)[0][0]
                 for y in SKY_ROWS)


def scene(replay, image, tiles):
    oam, scanline = replay.oam()
    require(len(oam) <= 40 and scanline <= 10, "atmosphere exceeded CGB sprite limits")
    families = {
        "disc": DISC_TILES, "rook": {tiles["ROOK0"], tiles["ROOK1"]},
        "bat": {tiles["BAT0"], tiles["BAT1"]} | FAINT_BAT,
    }
    scenery = set.union(*families.values(), {tiles[f"PLUME{i}"] for i in range(3)})
    gameplay = [obj for obj in oam if obj[3] not in scenery]
    ambient = [obj for obj in oam if obj[3] in scenery]
    if gameplay and ambient:
        require(gameplay[-1][0] < ambient[0][0], "scenery precedes a gameplay sprite in OAM")
    sample = {"frame": replay.frame, "tick": replay.previous.mine["tick"],
              "sky": sky_colors(image), "sprite_count": len(oam), "scanline_peak": scanline}
    for name, family in families.items():
        sprites = [obj for obj in oam if obj[3] in family]
        require(len(sprites) <= 1, f"more than one {name} appeared in OAM")
        sample[name] = sprites[0] if sprites else None
    return sample


def validate_bat(replay, bat, terrain):
    _, x, y, tile, flags = bat
    y += replay.previous.ui["scroll"] * 8
    address = 0x8000 + tile * 16
    pattern = replay.boy.memory[(flags >> 3) & 1, address:address + 16]
    ink = [(x + dx, y + dy) for dx, dy, shade in shades(pattern, flags) if shade]
    require(ink and all(terrain[py // 8][px // 8] in (GALLERY_HEADROOM, SHAFT_CELL)
                        for px, py in ink), f"bat wing entered solid terrain at {x},{y}")


def visible_ink(replay, image, obj):
    """Count native sprite pixels matching the current hardware OAM sample."""
    _, x, y, tile, flags = obj
    if tile in FAINT_BAT:
        tiles = replay.rom_span("_settlement_sky_obj_tiles", 64)
        offset = 16 * (tile - min(DISC_TILES))
        pixels = {(x + dx, y + dy): shade for dx, dy, shade in shades(tiles[offset:offset + 16], flags)
                  if shade and 0 <= y + dy < 128}
        colors = [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10))
                  for color in unpack("<4H", replay.rom_span("_settlement_sky_obj_palette", 8))]
    else:
        pixels = object_pixels(replay, obj)
        colors = palette(replay, "obj", flags & 7)
    count = sum(image.getpixel(position) == colors[shade] for position, shade in pixels.items())
    return count if count * 2 >= len(pixels) and count >= 4 else 0


def verify_fixed_hud(replay, image):
    require(replay.boy.memory[0xFF4A] == 128 and replay.boy.memory[0xFF4B] == 7,
            "outdoor lighting or scenery moved the HUD")
    colors = lcd_palette(replay)
    for row, spans in enumerate(replay.hud_text_spans):
        for x, count in spans:
            verify_bg_pixels(replay, image, replay.hud_span(row, x, count),
                             replay.hud_span(row, x, count, bank=1), x, 16 + row, colors)
    return replay.verify_hud()


def passes(rows, family):
    flights = []
    previous = None
    for row in rows:
        current = row[family]
        if current and (not previous or (family == "disc" and previous[3] != current[3])):
            flights.append([])
        if current:
            flights[-1].append(row)
        previous = current
    return flights


def motion_metrics(rows, family):
    flights = passes(rows, family)
    require(flights, f"the native cycle never showed a {family}")
    for departing, arriving in zip(flights, flights[1:]):
        gap = arriving[0]["frame"] - departing[-1]["frame"] - 1
        if family == "disc" and departing[-1][family][3] != arriving[0][family][3]:
            continue
        require(gap >= 120, f"{family} blinked out for {gap} LCD frames at {departing[-1]['frame'] + 1}")
    samples = [row[family] for flight in flights for row in flight]
    jumps = [max(abs(now[family][axis] - prior[family][axis]) for axis in (1, 2))
             for flight in flights for prior, now in zip(flight, flight[1:])]
    viewport = [min(sample[1] for sample in samples), min(sample[2] for sample in samples),
                max(sample[1] for sample in samples), max(sample[2] for sample in samples)]
    limit = 4 if family == "disc" else 2
    require(jumps and max(jumps) <= limit, f"{family} jumped {max(jumps, default=0)} pixels in one LCD frame")
    return {"visible_frames": len(samples), "absent_frames": len(rows) - len(samples),
            "extent": viewport, "passes": len(flights), "tiles": sorted({sample[3] for sample in samples}),
            "largest_axis_step_pixels": max(jumps),
            "each_run_lcd_frames": [len(flight) for flight in flights]}


def write_gif(path, frames):
    images = [image for _, image in frames]
    frame_ends = [round(i * 100 / LCD_HZ) * 10 for i in range(len(images) + 1)]
    durations = [end - start for start, end in zip(frame_ends, frame_ends[1:])]
    images[0].save(path, save_all=True, append_images=images[1:], duration=durations, loop=0)
    # GIF allows successive identical samples to share one encoded image.
    # Confirm the decoded pixels and timeline reproduce every native sample.
    with Image.open(path) as gif:
        decoded = [(frame.convert("RGB").tobytes(), frame.info["duration"])
                   for frame in ImageSequence.Iterator(gif)]
    elapsed, index = decoded[0][1], 0
    for offset, image in zip(frame_ends, images):
        while offset >= elapsed:
            index += 1
            elapsed += decoded[index][1]
        require(decoded[index][0] == image.tobytes(), "GIF changed an original native sample")
    require(elapsed == frame_ends[-1], "GIF duration no longer matches the native sampling interval")
    return {"file": path.name, "sha256": digest(path), "width": 160, "height": 144,
            "source_lcd_hz": LCD_HZ, "source_frames": len(images),
            "encoded_frames": len(decoded), "duration_ms": elapsed,
            "first_frame": frames[0][0], "last_frame": frames[-1][0],
            "source_rgb_sha256": [sha256(image.tobytes()).hexdigest() for image in images]}


def full_cycle(replay, tiles):
    replay.case = "daylight cycle"
    present(replay)
    start = replay.frame
    terrain = replay.topology()["cells"]
    rock = framebuffer(replay).crop(STILL_ROCK).tobytes()
    rows, anchors, motion_frames = [], {}, []
    first_bat = None
    last_bat = None
    rook_capture = None
    tick_at = start
    for _ in range(4500):
        image = framebuffer(replay)
        row = scene(replay, image, tiles)
        tick = row["tick"]
        if rows and rows[-1]["tick"] != tick:
            tick_at = replay.frame
        require(image.crop(STILL_ROCK).tobytes() == rock, f"sky recoloured static rock at frame {replay.frame}")
        if row["bat"]:
            validate_bat(replay, row["bat"], terrain)
        if replay.ready() and tick in PHASES and tick not in anchors and row["frame"] - tick_at >= 2:
            label = PHASES[tick]
            shot = replay.capture_now(label, label.replace("-", " ").capitalize(),
                                      sky=row["sky"], hud_text=verify_fixed_hud(replay, image))
            replay.check(f"native sky at {label}", topology=True, sky=row["sky"])
            anchors[tick] = {"capture": shot["file"], "frame": row["frame"], "sky": row["sky"]}
        # The framebuffer has finished before VBlank loads the next shadow OAM.
        # Compare the LCD with the hardware OAM sampled one frame earlier.
        lcd_rook = rows[-1]["rook"] if rows else None
        lcd_bat = rows[-1]["bat"] if rows else None
        if lcd_rook and 50 <= lcd_rook[1] <= 72 and not rook_capture and replay.ready():
            pixels = visible_ink(replay, image, lcd_rook)
            if pixels:
                rook_capture = replay.capture_now("rook-glides", "A rook glides above the working mine",
                                                  rook=lcd_rook, visible_rook_pixels=pixels)
        if 76 <= tick <= 96 and (first_bat is None or replay.frame <= last_bat + 8):
            motion_frames.append((replay.frame, image))
            if row["bat"]:
                if first_bat is None:
                    first_bat = replay.frame
                    motion_frames = motion_frames[-9:]
                last_bat = replay.frame
                if lcd_bat and lcd_bat[1] <= 60 and "twilight-bat" not in anchors and replay.ready():
                    pixels = visible_ink(replay, image, lcd_bat)
                    if pixels:
                        anchors["twilight-bat"] = replay.capture_now(
                            "twilight-bat", "A bat crosses the starter gallery at twilight",
                            bat=lcd_bat, visible_bat_pixels=pixels,
                            sky=row["sky"], hud_text=verify_fixed_hud(replay, image))
                if lcd_bat and lcd_bat[3] in FAINT_BAT and "bat-fades" not in anchors and replay.ready():
                    pixels = visible_ink(replay, image, lcd_bat)
                    if pixels:
                        anchors["bat-fades"] = replay.capture_now(
                            "bat-fades", "A faint silhouette emerges from the shaft",
                            bat=lcd_bat, visible_bat_pixels=pixels)
        rows.append(row)
        if tick >= 4 * LIGHT_TICKS + 1:
            break
        replay.frame_advance(render=True)
    else:
        raise AssertionError("the full repeating sky cycle did not settle")

    trace = replay.out / "sky-lcd-trace.json.gz"
    trace.write_bytes(gzip.compress(json.dumps(rows, separators=(",", ":")).encode(), mtime=0))
    require(PHASES.keys() <= anchors.keys() and rook_capture and {"twilight-bat", "bat-fades"} <= anchors.keys(),
            "the cycle missed an anchor, rook, or the twilight bat")
    require(all(len(set(anchors[tick]["sky"])) >= 3 for tick in (0, 64, 128, 192, 256)),
            "the visible sky did not show a graduated ramp at every phase")
    require(anchors[0]["sky"] == anchors[256]["sky"], "the sky did not return to its cold daylight ramp")
    ramps = {row["sky"] for row in rows}
    require(len(ramps) > 16, "the cycle contained too few visible intermediate lighting states")
    changes = [(max(abs(a - b) for left, right in zip(previous["sky"], row["sky"])
                    for a, b in zip(left, right)), row["frame"])
               for previous, row in zip(rows, rows[1:])]
    largest_change, frame = max(changes)
    require(largest_change <= 16, f"sky brightness jumped {largest_change} RGB levels at LCD frame {frame}")
    motion = {kind: motion_metrics(rows, kind) for kind in ("disc", "rook", "bat")}
    require(motion["disc"]["extent"][2] - motion["disc"]["extent"][0] > 100
            and motion["disc"]["tiles"] == sorted(DISC_TILES),
            "the sun and moon did not travel across the native sky")
    require(motion["rook"]["passes"] == 8 and motion["rook"]["absent_frames"] > 200,
            "the rook stayed overhead instead of making intermittent passes")
    bat_flight = next(flight for flight in passes(rows, "bat") if flight[0]["frame"] == first_bat)
    require(bat_flight[0]["bat"][3] in FAINT_BAT and bat_flight[-1]["bat"][3] in FAINT_BAT
            and any(row["bat"][3] not in FAINT_BAT for row in bat_flight)
            and motion["bat"]["passes"] == 8 and motion["bat"]["absent_frames"] > 200,
            "the bat did not fade out of and back into the shaft on an intermittent visit")
    clip = write_gif(replay.out / "twilight-bat.gif", motion_frames)
    return {"daylight_anchors": anchors, "sky_sample_rows": SKY_ROWS, "sky_sample_columns": SKY_COLUMNS,
            "native_frames": len(rows), "first_frame": start, "last_frame": replay.frame,
            "distinct_color_ramps": len(ramps), "max_adjacent_rgb_change": largest_change,
            "static_underground_rgb_sha256": sha256(rock).hexdigest(), "motion": motion,
            "consecutive_trace": {"file": trace.name, "sha256": digest(trace)}, "bat_clip": clip}


def paused_confirmation(replay, tiles):
    replay.case = "pause the wildlife and lighting"
    replay.move(*TURRET_SITE)
    replay.until_tick(281)
    for _ in range(180):
        replay.frame_advance(render=True)
        before_frame = framebuffer(replay)
        before = scene(replay, before_frame, tiles)
        if replay.ready() and before["bat"] and 64 <= before["bat"][1] <= 72:
            break
    else:
        raise AssertionError("could not pause a passing bat in the starter gallery")
    replay.open_panel("a", CONTEXT, "pause the passing bat with Site Orders")
    if not any(line.startswith("TURRET ") for line in replay.menu_text()):
        replay.activate("BUILD", BUILD)
    replay.choose("TURRET")
    state = replay.tap("a", "review an uncommitted turret order")
    require(state.ui["interaction"] in (CONFIRM_BUILD, CONFIRM_SITE), "turret quote did not open")
    frozen_state = replay.previous
    frozen_topology = replay.topology()
    present(replay)
    frozen_sky = framebuffer(replay).crop(SKY_RECT).tobytes()
    sky_sample = scene(replay, framebuffer(replay), tiles)
    shot = replay.capture_now("bat-paused", "Opening a quotation pauses the sky and wildlife")
    panel_start = replay.frame
    for _ in range(60):
        replay.frame_advance(render=True)
        require(framebuffer(replay).crop(SKY_RECT).tobytes() == frozen_sky,
                "a paused quotation advanced the visible sky or bird")
    replay.no_order_effect(frozen_state, frozen_topology, "leaving an uncommitted quote open")
    require(replay.previous.mine["tick"] == before["tick"] and sky_sample["sky"] == before["sky"],
            "opening a quotation changed the sky phase or simulation tick")
    replay.check("a paid quotation held the same surface and ledger for 60 LCD frames", topology=True)
    replay.tap("b", "cancel the quotation")
    replay.close_menus()
    present(replay)
    afterward = scene(replay, framebuffer(replay), tiles)
    require(afterward["bat"] and abs(afterward["bat"][1] - before["bat"][1]) <= 6,
            "returning to the field skipped the paused bat passage")
    replay.no_order_effect(frozen_state, frozen_topology, "cancelling the uncommitted quotation")
    restored = replay.capture_now("bat-resumes", "The same bat resumes its gallery crossing")
    replay.return_surface()
    return {"held_lcd_frames": 60, "first_held_frame": panel_start, "before": before,
            "after": afterward, "capture": shot["file"], "resumed_capture": restored["file"]}


def combat_overlap(replay, tiles):
    replay.case = "coexist with loaded freight and turret fire"
    replay.until_tick(450)
    replay.order(*TURRET_SITE, TURRET, 16)
    replay.return_surface()
    shots = {"flight": {tiles["SHOT0"], tiles["SHOT1"]},
             "impact": {tiles["SPARK0"], tiles["SPARK1"]}}
    freight = {tiles[name] for name in ("CART_LOAD_LOW", "CART_LOAD_HIGH", "LIFT_CARGO")}
    bright_bat = {tiles["BAT0"], tiles["BAT1"]}
    observed = {}
    oam = replay.oam()[0]
    while replay.previous.mine["tick"] <= 475:
        replay.frame_advance(render=True)
        lcd_oam, oam = oam, replay.oam()[0]
        if not replay.ready():
            continue
        state = replay.previous
        turret = state.machine(*TURRET_SITE)
        require(turret is not None, "the paid turret disappeared from its starter-gallery site")
        label = {2: "flight", 3: "impact"}.get(turret["phase"])
        if not label or label in observed:
            continue
        image = framebuffer(replay)
        sample = scene(replay, image, tiles)
        effect = next((obj for obj in lcd_oam if obj[3] in shots[label]), None)
        cargo = next((obj for obj in lcd_oam if obj[3] in freight), None)
        bat = next((obj for obj in lcd_oam if obj[3] in bright_bat), None)
        if not sample["bat"] or not bat or not effect or not cargo:
            continue
        bat_ink = visible_ink(replay, image, bat)
        if not bat_ink:
            continue
        require(turret["powered"] and state.hostiles(), "turret effect lacks a powered target")
        require(cursor_visible(image, state.ui["x"], state.ui["y"], state.ui["scroll"]),
                "bat or foreground artwork obscured the player's cursor")
        shot = replay.capture_now(f"bat-turret-{label}",
                                  f"A bat crosses above loaded freight and turret {label}",
                                  bat=bat, visible_bat_pixels=bat_ink, loaded_freight=cargo, effect=effect)
        replay.check(f"wildlife coexists with loaded freight and turret {label}", topology=True)
        observed[label] = {"frame": shot["frame"], "tick": shot["tick"], "capture": shot["file"],
                           "bat": bat, "visible_bat_pixels": bat_ink, "loaded_freight": cargo, "effect": effect,
                           "enemy_health": [enemy["hp"] for enemy in state.enemies]}
        if len(observed) == len(shots):
            break
    require(observed.keys() == shots.keys(), "did not capture a bat alongside live fire, impact and loaded freight")
    require(sum(observed["impact"]["enemy_health"]) == sum(observed["flight"]["enemy_health"]) - 2,
            "the witnessed turret impact did not apply two damage")
    return observed


def verify_cycle(rom, recording, cycle):
    """Reproduce the consecutive trace and timed GIF pixels from fixed pad inputs."""
    record = json.loads(recording.read_text())
    path = recording.parent / cycle["consecutive_trace"]["file"]
    rows = json.loads(gzip.decompress(path.read_bytes()))
    actions = defaultdict(list)
    for action in record["input_trace"]:
        actions[action["frame"]].append(action)
    clip = cycle["bat_clip"]
    clip_hashes = clip["source_rgb_sha256"]
    tiles = atlas("obj")
    replay = Replay(rom, rom.with_suffix(".noi"), recording.parent)
    checked = 0
    try:
        for frame in range(cycle["last_frame"] + 1):
            for action in actions[frame]:
                replay.button(next(iter(action["held"]), ""), action["action"])
            offset = frame - cycle["first_frame"]
            if offset >= 0:
                image = framebuffer(replay)
                observed = scene(replay, image, tiles)
                expected = rows[offset]
                expected["sky"] = tuple(map(tuple, expected["sky"]))
                require(observed == expected, f"sky or OAM diverged on second cold boot at frame {frame}")
                clip_offset = frame - clip["first_frame"]
                if 0 <= clip_offset < len(clip_hashes):
                    require(sha256(image.tobytes()).hexdigest() == clip_hashes[clip_offset],
                            f"GIF source pixels diverged on second cold boot at frame {frame}")
                    checked += 1
            if frame < cycle["last_frame"]:
                replay.frame_advance(render=offset >= -2)
    finally:
        replay.boy.stop(save=False)
    require(checked == len(clip_hashes), "the independent replay did not verify the whole GIF")
    return {"first_frame": cycle["first_frame"], "last_frame": cycle["last_frame"],
            "verified_lcd_frames": len(rows), "verified_gif_frames": checked, "trace_sha256": digest(path)}


def run(rom, out):
    replay = FeatureReplay(rom, out)
    result = {"feature": "undertaking-sky", "rom_sha256": digest(rom), "noi_sha256": digest(replay.noi)}
    failure = None
    try:
        require("_settlement_sky" in replay.labels and "_wildlife_update" in replay.labels,
                "the candidate does not carry the travelling sky and wildlife renderer")
        tiles = atlas("obj")
        state = replay.enter_field()
        require(state.ui["mode"] == ACTIVE and state.ui["interaction"] == FIELD
                and state.ui["scroll"] == 0 and state.mine["tick"] == 0 and state.mine["seed"] == 0x51A7,
                "the cold pad start did not enter the default starter camp")
        result["observed"] = {
            "cycle": full_cycle(replay, tiles),
            "paused_confirmation": paused_confirmation(replay, tiles),
            "combat_and_freight": combat_overlap(replay, tiles),
        }
        require(not replay.unmapped, f"unmapped runtime edges: {replay.unmapped}")
    except Exception as error:
        failure = f"{type(error).__name__}: {error}"
        raise
    finally:
        replay.save(failure)
        replay.boy.stop(save=False)
        if failure:
            result.update(result="fail", first_failure=failure)
            (out / "feature-results.json").write_text(json.dumps(result, indent=2) + "\n")

    recording = out / "native-replay.json"
    verification = out / "independent-input-verification.json"
    verified = verify(rom, recording)
    verified["consecutive_cycle"] = verify_cycle(rom, recording, result["observed"]["cycle"])
    verification.write_text(json.dumps(verified, indent=2) + "\n")
    result.update(result="pass", input_record_sha256=digest(recording),
                  verification_sha256=digest(verification),
                  motion={key: result["observed"]["cycle"]["bat_clip"][key] for key in ("file", "sha256")})
    (out / "feature-results.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=MINE / "build/ono-sendai-mine.gbc")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    require(digest(args.rom) == args.expected_sha256, "ROM SHA-256 differs from sky replay candidate")
    result = run(args.rom, args.out)
    print(f"{result['result'].upper()} {result['feature']} {result['rom_sha256']}")


if __name__ == "__main__":
    main()
