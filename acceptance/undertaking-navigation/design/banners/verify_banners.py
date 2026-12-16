"""Rebuild the three menu art banks and decode both sizes from the 2bpp data."""
import hashlib
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SOURCE = ROOT / "mine/campaign/menu/banners.mjs"
SCENES = ("house", "mine", "council", "city", "trade", "study")
COLS, ROWS = 20, 10
WIDTH, HEIGHT = COLS * 8, ROWS * 8
CROP_START, CROP_ROWS = 2, 5
HOUSE_BRASS = [4130, 10509, 10909, 23455]


def array(source, name):
    block = re.search(rf"\b{name}\[\] = \{{(.*?)\n\}};", source, re.S)[1]
    return [int(value) for value in re.findall(r"[0-9]+", block)]


def rgb(word):
    channels = [word >> shift & 31 for shift in (0, 5, 10)]
    return tuple((channel << 3) | (channel >> 2) for channel in channels)


def get_image(tiles, attrs, palette):
    image = Image.new("RGB", (WIDTH, HEIGHT))
    colors = [rgb(word) for word in palette]
    for i, attr in enumerate(attrs):
        left, top = i % COLS * 8, i // COLS * 8
        for y in range(8):
            lo, hi = tiles[i * 16 + y * 2:i * 16 + y * 2 + 2]
            for x in range(8):
                shift = 7 - x
                pen = ((lo >> shift) & 1) + 2 * ((hi >> shift) & 1)
                image.putpixel((left + x, top + y), colors[attr * 4 + pen])
    return image


def check_loader(directory):
    units = []
    for i in range(3):
        wrapper = directory / f"banner_{i}.c"
        wrapper.write_text(f'#include "banners_{i}.inc"\n')
        units.append(wrapper)
    executable = directory / "banner-verify"
    subprocess.run([
        "cc", "-std=c11", "-Wall", "-Wextra", "-Werror",
        "-I", ROOT / "mine/src", "-I", ROOT / "mine/house",
        HERE / "verify_loader.c", *units, "-o", executable,
    ], check=True)
    subprocess.run([executable], check=True)


def verify():
    with TemporaryDirectory() as scratch:
        folders = [Path(scratch) / sub for sub in ("first", "second")]
        for folder in folders:
            subprocess.run(["node", SOURCE, folder], check=True)
        sources = []
        for i in range(3):
            first, second = [folder / f"banners_{i}.inc" for folder in folders]
            assert first.read_bytes() == second.read_bytes()
            sources.append(first.read_text("ascii"))
        check_loader(folders[0])

    gap = 6
    stride = WIDTH + gap
    half = Image.new("RGB", (2 * stride + gap, 3 * (HEIGHT + gap) + gap), rgb(HOUSE_BRASS[0]))
    quarter = Image.new("RGB", (2 * stride + gap, 3 * (CROP_ROWS * 8 + gap) + gap), rgb(HOUSE_BRASS[0]))
    animated = half.copy()
    report = []
    for index, name in enumerate(SCENES):
        source = sources[index // 2]
        tiles = array(source, "tiles_" + name)
        attrs = array(source, "pals_" + name)
        palette = array(source, "colors_" + name)
        motion = array(source, "motion_" + name)
        patch_data = array(source, "patches_" + name)
        colors = set(attrs)
        assert len(tiles) == COLS * ROWS * 16 and all(0 <= value < 256 for value in tiles)
        assert len(attrs) == COLS * ROWS and colors <= set(range(1, 8))
        assert len(palette) == 32 and palette[:4] == HOUSE_BRASS and all(0 <= color < 32768 for color in palette)
        count = len(patch_data) // 5
        assert 0 < count < 20 and len(patch_data) == count * 5
        assert len(motion) == count * 16
        animated_tiles = tiles[:]
        quarter_patches = 0
        for i in range(count):
            group, x, y, base, alt = patch_data[i * 5:i * 5 + 5]
            assert group in (1, 2, 4) and 0 <= x < COLS and 0 <= y < ROWS
            assert base == y * COLS + x and alt == COLS * ROWS + i
            assert motion[i * 16:i * 16 + 16] != tiles[base * 16:base * 16 + 16]
            animated_tiles[base * 16:base * 16 + 16] = motion[i * 16:i * 16 + 16]
            if CROP_START <= y < CROP_START + CROP_ROWS and (x < 17 or y - CROP_START >= 3):
                quarter_patches += 1
        assert quarter_patches > 0
        image = get_image(tiles, attrs, palette)
        alt_image = get_image(animated_tiles, attrs, palette)
        assert image.tobytes() != alt_image.tobytes()
        x, y = gap + (index % 2) * stride, index // 2
        half.paste(image, (x, gap + y * (HEIGHT + gap)))
        animated.paste(alt_image, (x, gap + y * (HEIGHT + gap)))
        crop = image.crop((0, CROP_START * 8, WIDTH, (CROP_START + CROP_ROWS) * 8))
        quarter.paste(crop, (x, gap + y * (CROP_ROWS * 8 + gap)))
        report.append({
            "id": index,
            "name": name,
            "bank": index // 2,
            "tile_palette_ids": sorted(colors),
            "half_patch_count": count,
            "quarter_visible_patch_count": quarter_patches,
            "half_sha256": hashlib.sha256(image.tobytes()).hexdigest(),
            "quarter_sha256": hashlib.sha256(crop.tobytes()).hexdigest(),
            "rom_table_bytes": len(tiles) + len(attrs) + len(palette) * 2 + len(motion) + len(patch_data),
        })

    assert len({scene["half_sha256"] for scene in report}) == len(SCENES)
    bank_data = [
        sum(scene["rom_table_bytes"] for scene in report if scene["bank"] == i)
        for i in range(3)
    ]
    assert all(size < 11000 for size in bank_data)
    for page, name in [(half, "half"), (quarter, "quarter"), (animated, "animated")]:
        page.resize((page.width * 2, page.height * 2), Image.Resampling.NEAREST).save(HERE / f"{name}.png")
    (HERE / "art-check.json").write_text(json.dumps({
        "half_size": [WIDTH, HEIGHT],
        "quarter_size": [WIDTH, CROP_ROWS * 8],
        "quarter_first_source_row": CROP_START,
        "rom_table_bytes_by_bank": bank_data,
        "host_loader": "passed both window sizes and animation remapping on all six scenes",
        "plates": report,
    }, indent=2) + "\n")


if __name__ == "__main__":
    verify()
