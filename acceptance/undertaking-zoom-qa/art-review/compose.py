#!/usr/bin/env python3
"""Compare exact native LCD crops with the editable 24×24 indexed art."""

from hashlib import sha256
from pathlib import Path
import json
import sys
from textwrap import wrap

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BUILD = ROOT / "acceptance/undertaking-zoom"
LIVE = HERE / "native"
ARCHIVE = BUILD / "qualification/native/visual"
REPLAY = HERE.parent / "sprites"
ASSETS = ROOT / "mine/assets/zoom"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "mine/tools/art"))
from zoom_export import art_variants, read_source

PAPER = "#efe9df"
TEXT = "#252c32"
MUTED = "#525e64"
RULE = "#ccc1b2"
AIR = "#101828"
SIZE = 24
SCALE = 4


def indexed(path):
    return json.loads(path.read_text())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def source_image(role, palettes, flip=False):
    image = Image.new("RGBA", (SIZE, SIZE))
    palette = palettes["OBJ" if role.layer == "obj" else "BG"]
    for y, pixels in enumerate(role.pixels):
        for x, index in enumerate(pixels):
            if index == ".":
                continue
            tile_palette = role.planes[x // 8 + (y // 8) * 3]
            image.putpixel((x, y), (*palette[tile_palette * 4 + int(index)], 255))
    return ImageOps.mirror(image) if flip else image


def staged_image(full, compact, origin):
    """Mirror the compact/fringe geometry, without modeling publication."""
    result = Image.new("RGBA", (SIZE, SIZE))
    cx, cy = origin
    omitted = 0
    for y in range(0, SIZE, 8):
        for x in range(0, SIZE, 8):
            block = full.crop((x, y, x + 8, y + 8))
            if x < cx + 8 and x + 8 > cx and y < cy + 8 and y + 8 > cy:
                omitted += block.getchannel("A").histogram()[255]
            else:
                result.alpha_composite(block, (x, y))
    result.alpha_composite(compact)
    return result, omitted


def crop(path, left, top):
    assert 0 <= left and 0 <= top and left + SIZE <= 160 and top + SIZE <= 128
    with Image.open(path) as shot:
        assert shot.size == (160, 144)
        return shot.convert("RGB").crop((left, top, left + SIZE, top + SIZE))


def sheet(title, subtitle, headings, row_count):
    width, height = 902, 142 + 137 * row_count
    image = Image.new("RGB", (width, height), PAPER)
    draw = ImageDraw.Draw(image)
    draw.text((24, 18), title, fill=TEXT, font=ImageFont.load_default(size=27))
    draw.text((24, 57), subtitle, fill=MUTED, font=ImageFont.load_default(size=14))
    draw.line((24, 86, width - 24, 86), fill=RULE, width=1)
    for x, text in zip((24, 146, 268, 390), headings):
        draw.text((x, 97), text, fill=MUTED, font=ImageFont.load_default(size=13))
    return image, draw


def panel(sheet, x, y, image, label):
    plate = Image.new("RGB", image.size, AIR)
    plate.paste(image, (0, 0), image.getchannel("A") if image.mode == "RGBA" else None)
    sheet.paste(plate.resize((image.width * SCALE, image.height * SCALE),
                             Image.Resampling.NEAREST), (x, y))
    ImageDraw.Draw(sheet).text((x, y + 99), label, fill=MUTED, font=ImageFont.load_default(size=11))


def annotation(draw, y, title, note):
    draw.text((517, y + 2), title, fill=TEXT, font=ImageFont.load_default(size=18))
    draw.multiline_text((517, y + 30), "\n".join(wrap(note, width=54)), fill=MUTED,
                        font=ImageFont.load_default(size=14), spacing=4)
    draw.line((24, y + 122, 878, y + 122), fill=RULE)


def read_sources():
    archive = indexed(BUILD / "source.json")
    manifest = indexed(ASSETS / "manifest.json")
    for name, fingerprint in manifest["source_sha256"].items():
        path = ASSETS / name
        assert digest(path) == fingerprint == archive["files_sha256"][str(path.relative_to(ROOT))]
    assert digest(ASSETS / "manifest.json") == archive["files_sha256"]["mine/assets/zoom/manifest.json"]
    _, art = read_source(ASSETS)
    art_variants(art, indexed(ASSETS / "inventory.json"))
    palettes = {plane: [tuple(((word >> shift) & 31) * 8 for shift in (0, 5, 10))
                        for values in entries.values() for word in values]
                for plane, entries in manifest["rgb555"].items()}
    return art, palettes


def verified_frames():
    starter = indexed(HERE / "starter-capture.json")
    archived = indexed(ARCHIVE / "threat-views.json")
    replay = indexed(REPLAY / "sprite-qa.json")
    identity = indexed(BUILD / "source.json")
    for record in (starter, archived, replay):
        assert record["rom_sha256"] == identity["rom_sha256"]
        assert record["noi_sha256"] == identity["noi_sha256"]
    frames = {}
    for directory, records in ((LIVE, [frame for lane in starter["lanes"] for frame in lane["frames"]]),
                               (ARCHIVE, archived["native_frames"]),
                               (REPLAY, replay["native_captures"])):
        for item in records:
            path = directory / item["file"]
            if not path.exists() and directory == REPLAY:
                continue
            assert digest(path) == item["sha256"]
            frames[path] = item.get("frame", item.get("lcd_frame"))
    return frames


def freight_sheet(art, palettes, frames):
    rows = (
        ("Loaded rail cart", "starter-loaded-cart", (24, 56), "cart_g1", False,
         "The bed breaks into two flared sides. The dark rectangle replaces the centre of the ore pile and wagon rim."),
        ("Ascending loaded cage", "starter-ascending-cage", (72, 32), "cage_g1", False,
         "Guide rails and the suspension remain readable. The upper compact crate leaves a second frame inside the car."),
        ("Crane worker during transfer", "yard-transfer-expanded-worker", (0, 56), "worker_1", True,
         "The full helmet and compact helmet read as two stacked heads. The legs still touch the yard line."),
        ("Crane cargo at the truck", "yard-transfer-expanded-worker", (96, 56), "crane_g1", False,
         "The post and hook set the context. The compact inserts a second bright knot inside the hanging load."),
        ("Loaded truck", "yard-transfer-expanded-worker", (120, 56), "truck_g1", False,
         "The cab and axle still read; the interrupted centre makes the box look like overlapping machinery."),
        ("Running drill, even tick", "starter-loaded-cart", (0, 56), "plant_drill_running_0_obj", False,
         "The cutter projects right. The fixed brass plate doubles highlights under the animated drill."),
        ("Running drill, odd tick", "starter-drill-next-pose", (0, 56), "plant_drill_running_1_obj", False,
         "The cutter changes at the same footing. Both phases use the same compact stamp over the middle."),
    )
    output, draw = sheet("Freight, crew and drill at 3x",
                         "Exact cartridge LCD pixels and 24 x 24 source plates, enlarged 4x with nearest-neighbour sampling.",
                         ("Native LCD crop", "Authored full", "Authored compact", "Compact + fringe"), len(rows))
    stats = []
    for index, (title, shot, anchor, role, flip, note) in enumerate(rows):
        path = LIVE / f"{shot}.png"
        actual = crop(path, *anchor)
        full = source_image(art[role], palettes, flip)
        compact = source_image(art[art[role].compact], palettes, flip)
        cx, cy = art[art[role].compact].origin
        modeled, omitted = staged_image(full, compact, (16 - cx if flip else cx, cy))
        ink = list(modeled.getdata())
        visible = list(actual.getdata())
        count = sum(pixel[3] == 255 for pixel in ink)
        matches = sum(pixel[3] == 255 and pixel[:3] == lcd for pixel, lcd in zip(ink, visible))
        assert matches == count
        stats.append({"case": title, "capture": str(path.relative_to(HERE)), "frame": frames[path],
                      "xy": anchor, "role": role, "flip_x": flip, "full_ink_omitted": omitted,
                      "model_ink_matching_lcd": matches, "model_ink_total": count})
        y = 123 + index * 137
        for x, cell, label in zip((24, 146, 268, 390), (actual, full, compact, modeled),
                                  (f"LCD {frames[path]}", "24 x 24 plate", "8 x 8 stamp",
                                   f"{matches}/{count} LCD ink")):
            panel(output, x, y, cell, label)
        annotation(draw, y, title, note)
    output.save(HERE / "freight-and-crew.png")
    return stats


def threat_sheet(art, palettes, frames):
    upper = ARCHIVE / "upper-threats-and-cart.png"
    deep = ARCHIVE / "deep-defence-and-freight.png"
    upper_full = REPLAY / "upper-hybrid.png"
    deep_full = REPLAY / "deep-simultaneous.png"
    rows = (
        ("Fungus", upper, (96, 56), upper_full, (96, 48), "fungus_1",
         "The compact coral cap survives. The wide spotted cap and low foot in the full plate carry the species cue."),
        ("Vine", upper, (96, 80), upper_full, (96, 96), "vine_1",
         "The compact diagonal crosses the shaft cable. The expanded pose restores several branches, with a break in the centre."),
        ("Ooze beside the loaded cage", deep, (96, 104), deep_full, (96, 104), "ooze_0",
         "The compact reads as an ice crystal beneath the icy loaded cage. The fringe makes a wider slime body while leaving a jagged centre."),
        ("Turret at the left gallery edge", deep, (72, 104), deep_full, (72, 104), "plant_turret",
         "The copper cue suggests a right-facing gun. The full barrel and articulated body are absent in these crops."),
    )
    output, draw = sheet("Threats and defence at 3x",
                         "Exact cartridge pixels at left. The editable poses are at right. All cells are enlarged 4x.",
                         ("Archive LCD crop", "Replay LCD crop", "Authored full", "Authored compact"), len(rows))
    for index, (title, archive, axy, replay, rxy, role, note) in enumerate(rows):
        actual = crop(archive, *axy)
        second = crop(replay, *rxy)
        full = source_image(art[role], palettes)
        compact = source_image(art[art[role].compact], palettes)
        y = 123 + index * 137
        for x, cell, label in zip((24, 146, 268, 390), (actual, second, full, compact),
                                  (f"LCD {frames[archive]}", f"LCD {frames[replay]}", role, "8 x 8 stamp")):
            panel(output, x, y, cell, label)
        annotation(draw, y, title, note)
    output.save(HERE / "threats-and-defence.png")


def heavy_sheet(art, palettes, frames):
    deep = ARCHIVE / "deep-defence-and-freight.png"
    receipt = indexed(HERE / "starter-capture.json")["crowded_heavy_drill"]
    assert receipt["native_pixels_match_archive"] and receipt["archive_frame"] == frames[deep]
    output, draw = sheet("Heavy drill with regular-drill underlay",
                         "The right edge of the exact crowded field and the editable machine plates at 4x.",
                         ("Archive LCD crop", "Regular drill", "Heavy drill", "Heavy compact"), 2)
    stats = []
    for index, sample in enumerate(receipt["sites"]):
        site = (sample["machine"]["x"], sample["machine"]["y"])
        screen_y = site[1] * SIZE - 1240
        with Image.open(deep) as frame:
            actual = frame.crop((144, screen_y, 160, screen_y + SIZE)).convert("RGB")
        track = {0: ("", "Unrailed plate"), 8: ("_track_basic", "Basic-track plate")}
        suffix, label = track[sample["track_bits"]]
        roles = ("plant_drill" + suffix, "plant_heavy_drill" + suffix)
        regular, heavy = [source_image(art[role], palettes) for role in roles]
        compact = source_image(art["plant_heavy_drill_compact"], palettes, True)
        tests = {}
        for role, plate in zip(roles, (regular, heavy)):
            # Exclude the intersecting OBJ rectangle, unpainted plate pixels and floor.
            ink = [(plate.getpixel((x, y))[:3], actual.getpixel((x, y)))
                   for y in range(19) for x in range(16)
                   if plate.getpixel((x, y))[3] and not (x >= 8 and 11 <= y)]
            tests[role] = {"matching": sum(source == lcd for source, lcd in ink), "tested": len(ink)}
        assert tests[roles[0]]["matching"] == tests[roles[0]]["tested"]
        assert tests[roles[1]]["matching"] < tests[roles[1]]["tested"]
        stats.append({"site": site, "frame": frames[deep], "screen_xy": [144, screen_y],
                      "machine_plate_ink": tests})
        y = 123 + index * 137
        for x, cell, caption in zip((24, 146, 268, 390), (actual, regular, heavy, compact),
                                  (f"LCD {frames[deep]}", label, label, "Facing left")):
            panel(output, x, y, cell, caption)
        annotation(draw, y, f"Paid heavy drill at {site}",
                   "The right edge cuts through this cell. The brass body matches the regular drill. The steel-blue compact faces left over it.")
    output.save(HERE / "heavy-drill.png")
    return stats


def main():
    art, palettes = read_sources()
    frames = verified_frames()
    freight = freight_sheet(art, palettes, frames)
    threat_sheet(art, palettes, frames)
    heavy = heavy_sheet(art, palettes, frames)
    (HERE / "composition-check.json").write_text(json.dumps(
        {"sprite_composition": freight, "heavy_drill_underlay": heavy}, indent=2) + "\n")


if __name__ == "__main__":
    main()
