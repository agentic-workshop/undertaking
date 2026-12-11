#!/usr/bin/env python3
"""Replay the reported 3x defects with current, scanout-aligned pixel witnesses."""

import argparse
from collections import Counter, defaultdict
from hashlib import sha256
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
AUDIT = ROOT / "acceptance/undertaking-zoom-qa"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "mine/tools/replay"))

from native import SHAFT_X, require
from zoom_pad import follow_camera, reticle_lean_matches
from zoom_stress import paid_setup, scene_anchors

WEST_START = (4, 6)
WEST_END = (4, 7)
HUD = (0, 128, 160, 144)


def import_probe(name, relative):
    spec = spec_from_file_location(name, AUDIT / relative)
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


refresh = import_probe("flash_refresh", "refresh/probe.py")
sprites = import_probe("flash_atlas", "sprites/replay-sprites.py")
FAMILIES = {
    "empty cart": ("CART_EMPTY", "CART_FAST_EMPTY"),
    "loaded cart": ("CART_G", "CART_FAST_G"),
    "empty lift": ("CAGE_EMPTY", "CAGE_ARMOURED_EMPTY", "CAGE_DISABLED", "CAGE_ARMOURED_DISABLED"),
    "loaded lift": ("CAGE_G", "CAGE_ARMOURED_G", "CAGE_DISABLED_G", "CAGE_ARMOURED_DISABLED_G"),
    "worker": ("WORKER_",),
    "fungus": ("FUNGUS_",),
    "vine": ("VINE_",),
    "ooze": ("OOZE_",),
}


def digest(data):
    return sha256(data).hexdigest()


def kept_field(row, image):
    return (bool(row["lcdc"] & 0x80) and row["wy"] == 128 and row["field_colors"] > 1
            and len(image.crop(HUD).getcolors(160 * 16)) > 1)


def overlap_fraction(before, after, camera, initial, top=0):
    dx, dy = (end - start for start, end in zip(initial, camera))
    left, right = max(0, -dx), min(160, 160 - dx)
    top, bottom = max(top, -dy), min(128, 128 - dy)
    old = before.crop((left + dx, top + dy, right + dx, bottom + dy))
    new = after.crop((left, top, right, bottom))
    pixels = old.width * old.height
    differences = ImageChops.difference(old, new).getcolors(pixels)
    matching = next((count for count, color in differences if color == (0, 0, 0)), 0)
    return round(matching / pixels, 4)


def reticle_corners(pattern, site, camera):
    left, top = (cell * 24 - scroll for cell, scroll in zip(site, camera))
    result = defaultdict(dict)
    for (x, y), color in pattern.items():
        result[left + x - x % 8, top + y - y % 8][left + x, top + y] = color
    return result


def field_summary(replay, name, direction=None, target=None):
    trial = replay.results[name]
    rows = trial["frames"]
    images = replay.sample_frames[name]
    initial = rows[0]
    before = tuple(initial["camera"])
    corners = reticle_corners(replay.reticle_pattern, initial["reticle_site"], before) if direction else {}
    last_old = 0
    useful, full_dest, broken, steps = [], [], [], []
    prior_site = initial["reticle_site"]
    for row, image in zip(rows[1:], images[1:]):
        retained = kept_field(row, image)
        row["kept_field_and_gauges"] = retained
        if target and row["camera"] is not None:
            row["field_overlap"] = overlap_fraction(images[0], image, row["camera"], before)
            row["subsurface_overlap"] = overlap_fraction(images[0], image, row["camera"], before, 48)
        if not retained:
            broken.append(row["f"])
        site = row["reticle_site"]
        if site is not None and site != prior_site and retained:
            steps.append({"f": row["f"], "site": site, "tick": row["tick"],
                          "camera": row["camera"]})
            prior_site = site
        if target and site == list(target) and row["camera"] == list(follow_camera(before, target)) and retained:
            full_dest.append(row["f"])
            useful.append((row["f"], "destination"))
        elif (direction and retained and row["camera"] == list(before) and site != initial["reticle_site"]
              and row["field_overlap"] >= 0.80 and row["subsurface_overlap"] >= 0.90
              and reticle_lean_matches(image, images[last_old], corners, *direction)):
            row["reticle_only_compared_with_frame"] = last_old
            useful.append((row["f"], "directional reticle"))
        if site == initial["reticle_site"] and row["camera"] == list(before) and retained:
            last_old = row["f"]
    return {
        "press_sampled": next((row["f"] for row in rows[1:] if row["pad"] & 8), None) if target else None,
        "first_useful_lcd_frame": useful[0][0] if useful else None,
        "first_useful_kind": useful[0][1] if useful else None,
        "destination_lcd_frame": full_dest[0] if full_dest else None,
        "uniform_field_frames": [row["f"] for row in rows[1:] if row["field_colors"] == 1],
        "field_or_gauges_lost_frames": broken,
        "complete_reticle_steps": steps,
        "step_intervals": [after["f"] - before_step["f"] for before_step, after in zip(steps, steps[1:])],
        **trial,
    }


def pan_route(replay, label):
    replay.enter_field()
    replay.focus_zoom(3)
    replay.press("cold entry", "a", frames=42, verify_menu=True,
                 expected=lambda row: row["observed_scale"] == 3 and bool(row["reticle_site"]))
    replay.field_position(*WEST_START)
    replay.press("west pan", "down", expected=lambda row: row["reticle_site"] == list(WEST_END))
    west = field_summary(replay, "west pan", (0, 4), WEST_END)
    replay.field_position(1, 4)
    replay.trial("diagonal and reverse", [(("right", "down"), 72), (("left", "up"), 72), ((), 16)])
    diagonal = field_summary(replay, "diagonal and reverse")
    cold = replay.results["cold entry"]
    cold_entry = next(row["f"] for row in cold["frames"] if row["observed_scale"] == 3 and row["reticle_site"])
    captures = {}
    for name, offsets in (
        ("cold entry", [0, cold_entry - 1, cold_entry]),
        ("west pan", [*range(9), 22, west["first_useful_lcd_frame"], west["destination_lcd_frame"]]),
        ("diagonal and reverse", [0, 32, 68, 72, 80, 140, 160]),
    ):
        for offset in sorted({offset for offset in offsets if offset is not None}):
            image = replay.sample_frames[name][offset]
            filename = f"{label}-{name.replace(' ', '-')}-{offset:02d}.png"
            image.save(replay.out / filename)
            captures[filename] = digest((replay.out / filename).read_bytes())
    phases = [
        [step["site"] for step in diagonal["complete_reticle_steps"] if condition(step["f"])]
        for condition in (lambda frame: frame <= 72, lambda frame: frame > 72)
    ]
    reticle = [[*position, list(color)] for position, color in sorted(replay.reticle_pattern.items())]
    west_end = west["destination_lcd_frame"] or len(west["frames"]) - 1
    west_motion = west["frames"][1:west_end + 1]
    checks = {
        "west_keeps_field_and_gauges": not west["field_or_gauges_lost_frames"],
        "west_preserves_overlapping_terrain": all(row.get("field_overlap", 0) >= 0.80
                                                  and row.get("subsurface_overlap", 0) >= 0.90
                                                  for row in west_motion),
        "west_has_useful_visible_response_by_6": 0 < (west["first_useful_lcd_frame"] or 999) <= 6,
        "west_shows_complete_destination_by_8": 0 < (west["destination_lcd_frame"] or 999) <= 8,
        "west_gauges_remain_fixed": all(row["wy"] == 128 for row in west["frames"]),
        "diagonal_keeps_field_and_gauges": not diagonal["field_or_gauges_lost_frames"],
        "diagonal_reaches_the_west_surface_fixture": any(step["site"] == list(WEST_END)
                                                          for step in diagonal["complete_reticle_steps"]),
        "diagonal_traverses_and_reverses": len(phases[0]) >= 3 and len(phases[1]) >= 3
        and all(phases[0][-1][axis] > phases[0][0][axis] and phases[1][-1][axis] < phases[1][0][axis]
                for axis in range(2)),
        "cold_entry_shows_complete_3x_view_by_28": cold_entry <= 28,
    }
    trace = replay.steps
    return {"checks": checks, "reticle_signature": reticle, "west_pan": west, "diagonal_and_reverse": diagonal,
            "cold_entry": {"first_complete_view": cold_entry, "uniform_field_frames": [row["f"] for row in cold["frames"]
                                                                                      if row["field_colors"] == 1],
                           **cold}, "captures": captures, "pad_trace": trace}


def candidates(atlas):
    table = {}
    for family, prefixes in FAMILIES.items():
        roles = []
        for index, name in enumerate(atlas.names):
            role = name.removeprefix("ZOOM_OBJ_")
            compact = atlas.stamps[index][2]
            if compact != 255 and role.startswith(prefixes) and (family != "empty lift" or "_G" not in role):
                for flip in (0, 0x20):
                    entries = (list(atlas.stamp(index, flip=flip)), list(atlas.stamp(compact, flip=flip)))
                    roles.append((role, flip, *entries))
        table[family] = roles
    return table


def inspect_entries(replay):
    memory = replay.boy.memory
    for slot, x, y, tile, flags in replay.oam()[0]:
        address = 0x8000 + tile * 16
        yield slot, (x, y, flags & 0x67, bytes(memory[(flags >> 3) & 1, address:address + 16]))


def expected_subjects(state, view):
    subjects = []
    subjects.extend(("worker", (m["x"], m["y"])) for m in state.machines if m["kind"] == 5)
    subjects.extend(("loaded cart" if c["load"] else "empty cart", (c["x"], c["y"]))
                    for c in state.carts if c["y"] < 64)
    if state.lift["hp"]:
        subjects.append(("loaded lift" if state.lift["load"] else "empty lift", (SHAFT_X, state.lift["y"])))
    for enemy in state.enemies:
        if enemy["kind"] and enemy["hp"]:
            subjects.append((("fungus", "vine", "ooze")[enemy["kind"] - 1], (enemy["x"], enemy["y"])))
    return [(family, site, (site[0] * 24 - view.camera_x, site[1] * 24 - view.camera_y))
            for family, site in subjects]


def classify(atlas, roles, anchor, hardware, all_ink, image):
    def place(pieces):
        x, y = anchor
        return [(x + dx, y + dy, flags & 0x67, pattern) for dx, dy, flags, pattern in pieces]

    possibilities = [(role, flip, place(full), place(small)) for role, flip, full, small in roles]
    allowed = {entry for _, _, full, small in possibilities for entry in full + small}
    own = [(slot, entry) for slot, entry in hardware if entry in allowed]
    entries = [entry for _, entry in own]
    actual = Counter(entries)
    if not own:
        return {"form": "absent"}
    options = [(form, role, flip) for role, flip, full, compact in possibilities
               for form, expected in (("full", full), ("compact", compact)) if actual == Counter(expected)]
    if options:
        form, role, flip = options[0]
    else:
        def overlap(choice):
            return sum((actual & Counter(choice[2] + choice[3])).values())

        role, flip, full, compact = max(possibilities, key=overlap)
        compact_only = set(compact) - set(full)
        full_only = set(full) - set(compact)
        form = "hybrid" if compact_only.intersection(actual) and full_only.intersection(actual) else "partial"
    ink = atlas.ink(entries)
    matches = sum(image.getpixel(pos) == color for pos, color in ink.items())
    exposed = {pos: color for pos, color in ink.items() if all_ink[pos] == color}
    exposed_matches = sum(image.getpixel(pos) == color for pos, color in exposed.items())
    x0, y0, x1, y1 = sprites.bounds(ink)
    return {"form": form, "role": role, "horizontal_flip": bool(flip), "pieces": len(entries),
            "ink_size": [x1 - x0, y1 - y0], "ink_pixels": len(ink), "visible_matches": matches,
            "unobscured_pixels": len(exposed), "unobscured_matches": exposed_matches}


class SpriteWitnesses:
    def __init__(self, replay, source):
        self.replay = replay
        self.atlas = sprites.Atlas(replay, source / "mine/src")
        self.candidates = candidates(self.atlas)
        self.samples = []
        self.witnesses = defaultdict(list)
        self.exclusions = Counter()

    def sample(self, scene, frames):
        replay = self.replay
        for _ in range(frames):
            before = replay.view()
            state = replay.previous
            aligned = before.tick == state.mine["tick"] and before.scale == 3 and before.panel_phase == 0
            hardware = list(inspect_entries(replay)) if aligned else []
            replay.frame_advance(render=True)
            after = replay.view()
            if not (aligned and after.camera == before.camera and after.tick == before.tick
                    and all(tuple(raster) == (before.scx, before.scy, 0, 128)
                            for raster in replay.boy.screen.tilemap_position_list[:128])):
                self.exclusions["lcd_not_aligned_to_same_view_and_tick"] += 1
                continue
            image = replay.boy.screen.image.convert("RGB")
            all_ink = self.atlas.ink(entry for _, entry in hardware)
            subjects = expected_subjects(state, before)
            occupancy = Counter(site for _, site, _ in subjects)
            roster = []
            for family, site, (x, y) in subjects:
                if not (0 <= x <= 136 and 0 <= y <= 104):
                    self.exclusions["cell_clipped_or_offscreen"] += 1
                    continue
                if occupancy[site] != 1:
                    self.exclusions["shared_logical_cell"] += 1
                    continue
                entity = classify(self.atlas, self.candidates[family], (x, y), hardware, all_ink, image)
                row = {"entity": family, "site": site, "anchor": [x, y], **entity}
                roster.append(row)
                if (entity["form"] != "absent" and entity["ink_pixels"] > 0
                        and entity["visible_matches"] == entity["ink_pixels"]):
                    self.witnesses[family].append((
                        {"scene": scene, "tick": before.tick, "lcd_frame": replay.frame, **row}, image))
            if roster:
                self.samples.append({"scene": scene, "tick": before.tick, "lcd_frame": replay.frame,
                                     "oam_after_frame": replay.frame - 1, "camera": before.camera,
                                     "entities": roster})


def sprite_routes(make_replay, source):
    all_samples, pad, witnesses = [], {}, defaultdict(list)
    excluded = Counter()
    for scene, site in (("gallery", (10, 8)), ("yard", (14, 4)), ("paid mine", None)):
        replay = make_replay()
        try:
            replay.enter_field()
            if site:
                replay.move(*site)
                replay.switch_zoom(3)
                replay.until_tick(62 if scene == "gallery" else 92)
                probe = SpriteWitnesses(replay, source)
                probe.sample(scene, 575 if scene == "gallery" else 250)
            else:
                replay.until_tick(54)
                paid_setup(replay)
                replay.maintain_paid_workload()
                replay.switch_zoom(3)
                replay.render_settled()
                probe = SpriteWitnesses(replay, source)
                probe.sample("paid deep", 90)
                if not replay.ready():
                    replay.render_settled()
                outside = [anchor for anchor in scene_anchors(replay.previous, replay.view())
                           if anchor["kind"] == "threat" and not anchor["overlaps_field"]]
                require(outside, "paid route has no upper threats")
                x, y = min(outside, key=lambda anchor: anchor["site"][1])["site"]
                replay.move_detail("x", x)
                replay.move_detail("y", max(0, y - 1))
                replay.render_settled()
                probe.sample("paid upper", 100)
            for family, cases in probe.witnesses.items():
                witnesses[family].extend(cases)
            all_samples.extend(probe.samples)
            excluded.update(probe.exclusions)
            pad[scene] = replay.steps
            require(not replay.breakpoints, "sprite witness unexpectedly installed an emulator hook")
        finally:
            replay.boy.stop(save=False)
    counts = defaultdict(Counter)
    forms_by_tick = defaultdict(set)
    pixel_mismatches = 0
    for row in all_samples:
        for entity in row["entities"]:
            family, site, form = entity["entity"], entity["site"], entity["form"]
            counts[family][form] += 1
            if form != "absent":
                forms_by_tick[row["scene"], row["tick"], family, site].add(form)
                pixel_mismatches += entity["unobscured_pixels"] - entity["unobscured_matches"]
    unstable = [{"scene": scene, "tick": tick, "entity": family, "site": site, "forms": sorted(forms)}
                for (scene, tick, family, site), forms in forms_by_tick.items() if len(forms) > 1]
    complete_ticks = {family: sorted({row["tick"] for row, _ in witnesses[family]
                                      if row["form"] in ("full", "compact")}) for family in FAMILIES}
    checks = {
        "all_target_families_have_complete_unobscured_lcd_witnesses_across_ticks": all(
            len(ticks) >= 2 for ticks in complete_ticks.values()),
        "every_unobscured_obj_pixel_matches_prior_oam_and_vram": pixel_mismatches == 0,
        "no_mixed_or_partial_obj_form": not any(count["hybrid"] or count["partial"] for count in counts.values()),
        "no_form_switch_in_one_tick_at_fixed_anchor": not unstable,
    }
    receipt = {"checks": checks, "counts": counts, "exclusions": excluded, "same_tick_switches": unstable,
               "complete_witness_ticks": complete_ticks, "unobscured_pixel_mismatches": pixel_mismatches,
               "samples": all_samples, "pad_traces": pad}
    return receipt, witnesses


def compare_pan(out, baseline, candidate):
    width, height = 160, 144
    west = candidate["west_pan"]
    response, destination = west["first_useful_lcd_frame"], west["destination_lcd_frame"]
    frames = sorted({0, 6, 8, 22, *(frame for frame in (response, destination) if frame is not None)})
    sheet = Image.new("RGB", (len(frames) * (width + 12) + 24, 2 * (height + 40) + 18), "#191d26")
    draw = ImageDraw.Draw(sheet)
    for i, (label, result) in enumerate((("Player 01 baseline", baseline), ("Corrected candidate", candidate))):
        y = i * (height + 40)
        draw.text((12, y + 6), label, fill="white")
        for j, frame in enumerate(frames):
            screen = out / f"{'baseline' if i == 0 else 'candidate'}-west-pan-{frame:02d}.png"
            if not screen.exists():
                continue
            left = 12 + j * (width + 12)
            sheet.paste(Image.open(screen), (left, y + 23))
            state = result["west_pan"]["frames"][frame]
            draw.text((left, y + 170), f"+{frame} LCD   tick {state['tick']}", fill="white")
    sheet.save(out / "west-pan-comparison.png")


def choose_comparison(base, new):
    base_hybrid = [(row, image) for row, image in base if row["form"] == "hybrid"]
    shown_base = base_hybrid or base
    shown_new = [(row, image) for row, image in new if row["form"] in ("full", "compact")]
    compact = {(row["scene"], row["tick"], row["site"]): (row, image)
               for row, image in base if row["form"] == "compact"}

    def score(pair):
        (before, _), (after, _) = pair
        return (before["scene"] != after["scene"], before["site"] != after["site"], before["tick"] != after["tick"],
                (before["scene"], before["tick"], before["site"]) not in compact,
                after["form"] != "full", abs(before["tick"] - after["tick"]))

    if not shown_base or not shown_new:
        return None
    matched, fixed = min(((before, after) for before in shown_base for after in shown_new), key=score)
    row, _ = matched
    return compact.get((row["scene"], row["tick"], row["site"])), matched, fixed


def compare_sprites(out, baseline, candidate):
    cell, scale = 24, 4
    row_height = cell * scale + 18
    sheet = Image.new("RGB", (948, 44 + row_height * len(FAMILIES)), "#191d26")
    draw = ImageDraw.Draw(sheet)
    draw.text((106, 10), "Player 01 baseline, compact", fill="white")
    draw.text((382, 10), "Player 01 baseline, expanded", fill="white")
    draw.text((658, 10), "Corrected candidate", fill="white")
    comparisons = []
    for i, family in enumerate(FAMILIES):
        y = 34 + i * row_height
        draw.text((8, y + 2), family, fill="white")
        cases = choose_comparison(baseline[family], candidate[family])
        if cases is None:
            continue
        record = {"entity": family}
        for j, (case, label) in enumerate(zip(cases, ("baseline-compact", "baseline", "candidate"))):
            if case is None:
                continue
            row, image = case
            x = 106 + j * 276
            left, top = row["anchor"]
            crop = image.crop((left, top, left + cell, top + cell))
            filename = f"{label}-{family.replace(' ', '-')}.png"
            image.save(out / filename)
            sheet.paste(crop.resize((cell * scale, cell * scale), Image.Resampling.NEAREST), (x, y))
            draw.text((x + 104, y + 8), f"{row['form']}   {row['ink_size'][0]} px wide", fill="white")
            draw.text((x + 104, y + 26), f"Tick {row['tick']}   LCD {row['lcd_frame']}", fill="white")
            draw.text((x + 104, y + 44), f"Cell {row['site']}", fill="white")
            sheet.paste(crop, (x + 104, y + 64))
            record[label] = {"file": filename, "sha256": digest((out / filename).read_bytes()), **row}
        comparisons.append(record)
    sheet.save(out / "sprite-comparison.png")
    return comparisons


def staged_cart(path, expected, short, directory):
    info = {}
    rom = directory / f"{short}.gbc"
    for name, supplied, destination, expected_hash in (
        ("rom", path, rom, expected[0]),
        ("symbols", path.with_suffix(".noi"), rom.with_suffix(".noi"), expected[1]),
    ):
        data = supplied.read_bytes()
        require(digest(data) == expected_hash, f"{short} {name} identity does not match the supplied digest")
        destination.write_bytes(data)
        info[name] = {"file": str(supplied.resolve()), "sha256": expected_hash}
    return rom, info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="candidate .gbc with adjacent exact-build .noi")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-noi-sha256", required=True)
    parser.add_argument("--source-root", type=Path, default=ROOT, help="candidate build source")
    parser.add_argument("--out", type=Path, required=True)
    options = parser.parse_args()
    options.out.mkdir(parents=True, exist_ok=False)
    with TemporaryDirectory(prefix="ono-visual-") as temporary:
        tmp = Path(temporary)
        baseline, old_identity = staged_cart(sprites.CARTRIDGE, (sprites.ROM_SHA, sprites.NOI_SHA), "baseline", tmp)
        corrected, new_identity = staged_cart(options.rom, (options.expected_sha256, options.expected_noi_sha256),
                                              "candidate", tmp)
        source = tmp / "source"
        require(digest(sprites.SOURCE_ARCHIVE.read_bytes()) == sprites.SOURCE_SHA, "baseline atlas source changed")
        with tarfile.open(sprites.SOURCE_ARCHIVE, "r:gz") as archive:
            archive.extractall(source, filter="data")
        results, witnesses = {}, {}
        for label, rom, identity, build_source in (
            ("baseline", baseline, old_identity, source),
            ("candidate", corrected, new_identity, options.source_root),
        ):
            def replay_factory():
                return refresh.Playback(rom, options.out)

            replay = replay_factory()
            try:
                pan = pan_route(replay, label)
                require(not replay.breakpoints, "motion witness unexpectedly installed an emulator hook")
            finally:
                replay.boy.stop(save=False)
            print(label, "pan", pan["checks"], flush=True)
            spr, witnesses[label] = sprite_routes(replay_factory, build_source)
            print(label, "sprites", spr["checks"], dict(spr["counts"]), flush=True)
            results[label] = {"artifacts": identity, "motion": pan, "sprites": spr}

        compare_pan(options.out, *(results[label]["motion"] for label in ("baseline", "candidate")))
        comparisons = compare_sprites(options.out, witnesses["baseline"], witnesses["candidate"])
        old = results["baseline"]
        new = results["candidate"]
        reproduced = (old["motion"]["west_pan"]["uniform_field_frames"] == list(range(4, 22))
                      and all(old["sprites"]["counts"][family]["hybrid"] for family in FAMILIES))
        passed = reproduced and all(new["motion"]["checks"].values()) and all(new["sprites"]["checks"].values())
        receipt = {"result": "pass" if passed else "fail", "baseline_defects_reproduced": reproduced,
                   "pyboy": version("pyboy"), "pillow": version("Pillow"), "memory_writes": 0,
                   "comparisons": comparisons, **results}
        (options.out / "native-visual.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
