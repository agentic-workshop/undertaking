#!/usr/bin/env python3
"""Build an editable, labelled contact sheet from the approved mine studies.

Coordinates are source-image pixels in Pillow's (left, top, right, bottom)
convention, with right and bottom exclusive. Run from any directory with:
    python3 mine/tools/art/reference_crops.py
Requires Pillow. Crop choices are reference evidence, not runtime assets.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
SOURCES = ROOT / 'references' / 'mine-screen-studies'
OUTPUT = ROOT / 'mine' / 'assets' / 'reference-motifs.png'
# (identifier, source filename without extension, crop rectangle)
CROPS = [
    ('crane-truss-load', 'night-shift', (270, 505, 525, 625)),
    ('turret-reticle', 'night-shift', (350, 982, 478, 1060)),
    ('worker-cart', 'night-shift', (408, 160, 536, 207)),
    ('lift-cage', 'night-shift', (233, 426, 284, 495)),
    ('shaft-headframe', 'shaft-ledger', (550, 65, 648, 204)),
    ('ore-strata-crystals', 'shaft-ledger', (1055, 396, 1260, 665)),
    ('crane-trestle', 'shaft-ledger', (710, 270, 937, 387)),
    ('engine-worker-cart', 'abyssal-engine', (380, 205, 550, 260)),
    ('pressure-boiler', 'abyssal-engine', (190, 130, 363, 269)),
    ('quarantine-threats', 'quarantine-line', (601, 924, 900, 1045)),
    ('quarantine-lamplight', 'quarantine-line', (101, 130, 299, 219)),
    ('mint-mycelium', 'night-shift', (959, 912, 1306, 1061)),
]


def main():
    columns, cell_w, cell_h, margin = 4, 320, 220, 12
    rows = (len(CROPS) + columns - 1) // columns
    sheet = Image.new('RGB', (columns * cell_w + margin * 2, rows * cell_h + margin * 2), '#101919')
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    for index, (label, source, box) in enumerate(CROPS):
        x = margin + (index % columns) * cell_w
        y = margin + (index // columns) * cell_h
        with Image.open(SOURCES / f'{source}.png') as original:
            if box[0] < 0 or box[1] < 0 or box[2] > original.width or box[3] > original.height:
                raise ValueError(f'{label}: crop {box} exceeds {original.size}')
            crop = original.convert('RGB').crop(box)
        crop.thumbnail((cell_w - 16, 158), Image.Resampling.NEAREST)
        sheet.paste(crop, (x + (cell_w - crop.width) // 2, y + 8 + (158 - crop.height) // 2))
        draw.text((x + 6, y + 173), label, font=font, fill='#f1d99c')
        draw.text((x + 6, y + 189), f'{source}  {box}', font=font, fill='#b8b5a2')
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(OUTPUT)
    print(f'Wrote {OUTPUT.relative_to(ROOT)} ({len(CROPS)} crops)')


if __name__ == '__main__':
    main()
