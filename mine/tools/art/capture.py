#!/usr/bin/env python3
"""Capture staged scenes using the production renderer and the host CGB test adapter."""
import argparse
import io
import os
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

MINE = Path(__file__).resolve().parents[2]
SCENES = ("surface", "active-gallery", "threatened-depth", "crowded-scanline", "site-palette")
SOURCES = (
    "art_assets", "fsm", "hal", "hud", "placement", "render", "sim", "sim_combat",
    "sim_freight", "sim_research", "ui", "world",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="directory for 160×144 PNGs and comparison sheet")
    args = parser.parse_args()
    args.output.mkdir(exist_ok=True, parents=True)

    with TemporaryDirectory(prefix="ono-art-") as temporary:
        binary = Path(temporary) / "capture"
        host = MINE / "tests/host"
        subprocess.run([
            os.environ.get("CC", "cc"), "-std=c99", "-Wall", "-Wextra", "-Werror",
            "-I", str(MINE / "src"), "-I", str(host), str(host / "fake_gbdk.c"),
            str(MINE / "tests/art/capture.c"),
            *[str(MINE / "src" / f"{name}.c") for name in SOURCES], "-o", str(binary),
        ], check=True)
        captures = []
        for scene in SCENES:
            ppm = subprocess.check_output([str(binary), scene])
            with Image.open(io.BytesIO(ppm)) as source:
                capture = source.convert("RGB")
            assert capture.size == (160, 144)
            capture.save(args.output / f"{scene}.png")
            captures.append(capture)

    review = [(scene, capture) for scene, capture in zip(SCENES, captures)
              if scene != "crowded-scanline"]
    sheet = Image.new("RGB", (2 * 336 + 16, 2 * 336), "#101521")
    font = ImageFont.load_default(size=14)
    draw = ImageDraw.Draw(sheet)
    for index, (scene, capture) in enumerate(review):
        x, y = 16 + (index % 2) * 336, (index // 2) * 336
        draw.text((x, y + 12), scene.replace("-", " ").upper(), font=font, fill="#f1daab")
        sheet.paste(capture.resize((320, 288), Image.Resampling.NEAREST), (x, y + 36))
    sheet.save(args.output / "native-art-review.png")


if __name__ == "__main__":
    main()
