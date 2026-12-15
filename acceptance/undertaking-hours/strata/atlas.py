"""Check the Hours exporter and render the packed cartridge patterns."""

import argparse
import json
from pathlib import Path
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[3]
FAMILIES = [
    ("Hard rock", 104, 1),
    ("Cavern", 105, 1),
    ("Coal", 106, 1),
    ("Water", 107, 3),
    ("Cleavable copper", 110, 3),
    ("Foxfire", 113, 3),
]


def decode(data, flags=0):
    ink = []
    for i in range(64):
        pixel = i ^ (7 if flags & 0x4000 else 0) ^ (56 if flags & 0x8000 else 0)
        mask = 128 >> (pixel % 8)
        lo, hi = data[pixel // 8 * 2:pixel // 8 * 2 + 2]
        ink.append(bool(lo & mask) + 2 * bool(hi & mask))
    return ink


def pixels(flat, size, palette):
    part = Image.new("RGB", (size, size))
    part.putdata([palette[pen] for pen in flat])
    return part


def load_atlas(out):
    src = json.loads(subprocess.check_output(
        ["node", "--input-type=module", "--eval",
         """
         import {hoursCells} from './mine/campaign/hours/strata.mjs';
         import {background} from './mine/campaign/mine/press.mjs';
         console.log(JSON.stringify({hoursCells, background}));
         """],
        cwd=ROOT,
        text=True,
    ))
    report = json.loads((out / "atlas.json").read_text())
    inklets = []
    for page in "ab":
        text = (out / "obj" / f"zoom_patterns_{page}.c").read_text()
        body = text.split("patterns[]={")[1].split("};")[0]
        inklets.extend([int(v) for v in row.split(",") if v] for row in body.strip().splitlines())
    assert len(inklets) == report["backgroundPatterns"] <= 2016
    assert all(len(tile) == 16 for tile in inklets)

    overview = (out / "stone_art.h").read_text()
    views = [[int(v, 16) for v in re.findall(r"0x[0-9a-f]{2}", row)]
             for row in overview.splitlines() if "/* HOURS_" in row]
    layout = (out / "obj" / "zoom_assets.c").read_text()
    roles = layout.split("zoom_bg_roles[]")[1].split("{")[1].split("};")[0].split(",")
    detail = layout.split("zoom_bg_cells[][9]")[1].split("};")[0]
    packed = [[int(v, 16) for v in re.findall(r"0x[0-9a-f]{4}", row)]
              for row in detail.splitlines() if "0x" in row]

    # Use the exact RGB555 palette quantization from press.mjs.
    def quantized(color):
        five = [int(color[i:i + 2], 16) >> 3 for i in (0, 2, 4)]
        return tuple(v << 3 | v >> 2 for v in five)

    plates = {}
    for i, (authored, exported) in enumerate(zip(src["hoursCells"], report["stone"], strict=True)):
        tile, role = exported["id"], exported["role"]
        assert authored["id"] == tile == 104 + i
        assert authored["name"] == exported["name"]
        assert int(roles[tile].strip().rstrip("u")) == role
        assert packed[role] == exported["patterns"]
        palette = [quantized(c) for c in src["background"][authored["palette"]]]
        small = decode(views[i])
        assert small == authored["overview"]
        inspect = Image.new("RGB", (24, 24))
        for j, word in enumerate(packed[role]):
            flat = decode(inklets[word & 2047], word)
            assert flat == authored["pixels"][j]["pixels"]
            assert ((word >> 11) & 7) == 0  # The cell inherits its geological palette.
            inspect.paste(pixels(flat, 8, palette), (j % 3 * 8, j // 3 * 8))
        plates[tile] = (pixels(small, 8, palette), inspect)

    for name, tile, count in FAMILIES:
        base = report["stone"][tile - 104]["patterns"]
        for frame in range(1, count):
            pattern = report["stone"][tile + frame - 104]["patterns"]
            assert sum(a != b for a, b in zip(base, pattern, strict=True)) == 1, name

    used = {p & 2047 for cell in report["stone"] for p in cell["patterns"]}
    print(f'{len(plates)} stone roles use {len(used)} unique patterns. '
          f'Full Hours atlas: {len(inklets)}/2016 BG patterns.')
    return plates


def enlarged(im, factor):
    return im.resize((im.width * factor, im.height * factor), Image.Resampling.NEAREST)


def contact_sheet(plates):
    canvas = Image.new("RGB", (618, 486), "#171322")
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.load_default(size=22)
    roman = ImageFont.load_default(size=14)
    small = ImageFont.load_default(size=12)
    draw.text((22, 15), "House of Hours geology", fill="#ffdc9e", font=title)
    draw.text((167, 55), "Native 1x / 3x", fill="#d19d79", font=small)
    draw.text((284, 55), "Idle", fill="#d19d79", font=small)
    draw.text((387, 55), "First movement", fill="#d19d79", font=small)
    draw.text((491, 55), "Second movement", fill="#d19d79", font=small)
    for i, (name, tile, count) in enumerate(FAMILIES):
        y = 73 + 66 * i
        draw.line((22, y, 595, y), fill="#41324a")
        draw.text((22, y + 24), name, fill="#ffdc9e", font=roman)
        canvas.paste(plates[tile][0], (169, y + 27))
        canvas.paste(plates[tile][1], (190, y + 19))
        for j in range(count):
            overview, detail = plates[tile + j]
            canvas.paste(enlarged(overview, 3), (284 + 104 * j, y + 20))
            canvas.paste(enlarged(detail, 2), (313 + 104 * j, y + 8))
    return canvas


def cycle(plates):
    phases = [(0, 0, 1, 1, 2, 2, 1, 1), (0, 1, 2, 0, 0, 0, 0, 0),
              (0, 0, 0, 0, 0, 1, 2, 0)]
    frames = []
    for i in range(8):
        canvas = Image.new("RGB", (408, 116), "#171322")
        draw = ImageDraw.Draw(canvas)
        roman = ImageFont.load_default(size=14)
        for j, (name, tile, _) in enumerate(FAMILIES[3:]):
            x = 12 + 132 * j
            draw.text((x, 12), name, fill="#ffdc9e", font=roman)
            overview, detail = plates[tile + phases[j][i]]
            canvas.paste(enlarged(overview, 4), (x, 57))
            canvas.paste(enlarged(detail, 3), (x + 37, 37))
        frames.append(canvas)
    return frames


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("build", type=Path, help="Hours export directory containing atlas.json")
    parser.add_argument("output", type=Path, help="Directory for the rendered samples")
    parser.add_argument("--detail-frames", type=Path, nargs=2,
                        help="Idle and active detail renderer capture files")
    args = parser.parse_args()
    plates = load_atlas(args.build)
    args.output.mkdir(parents=True, exist_ok=True)
    contact_sheet(plates).save(args.output / "lenses.png")
    frames = cycle(plates)
    frames[0].save(args.output / "shimmer.gif", save_all=True, append_images=frames[1:],
                   duration=250, loop=0)
    if args.detail_frames:
        frame_sheet = Image.new("RGB", (670, 290), "#171322")
        labels = ImageDraw.Draw(frame_sheet)
        for i, (path, label) in enumerate(zip(args.detail_frames, ["Idle", "Foxfire pulse"], strict=True)):
            x = 10 + 330 * i
            labels.text((x, 8), label, fill="#ffdc9e", font=ImageFont.load_default(size=13))
            with Image.open(path) as frame:
                frame_sheet.paste(enlarged(frame, 2), (x, 28))
        frame_sheet.save(args.output / "detail-field.png")


if __name__ == "__main__":
    main()
