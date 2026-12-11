#!/usr/bin/env python3
"""Engrave the title study and the selection plaques into native CGB tiles."""
import argparse
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

MINE = Path(__file__).resolve().parents[2]
ART = MINE / "assets" / "title"
# Each entry is one four-colour CGB palette, in 5-bit components.
PALETTES = [
    [(7, 7, 12), (14, 11, 16), (23, 15, 15), (29, 19, 14)],
    [(4, 4, 8), (11, 10, 15), (16, 12, 15), (26, 17, 15)],
    [(3, 3, 6), (9, 9, 13), (18, 14, 13), (30, 23, 15)],
    [(4, 4, 7), (6, 6, 10), (8, 8, 12), (10, 10, 14)],
    [(4, 4, 7), (8, 8, 12), (18, 12, 9), (30, 23, 15)],
    [(3, 3, 6), (6, 6, 10), (14, 10, 8), (25, 18, 11)],
    [(3, 3, 6), (9, 8, 10), (19, 14, 9), (31, 26, 17)],
    [(3, 3, 6), (10, 9, 12), (17, 13, 13), (30, 24, 16)],
]
DISPLAY = [[tuple((c << 3) | (c >> 2) for c in colour) for colour in row]
           for row in PALETTES]
# Center lines of the pit-prop letters. Integer vertices retain the open U,
# wide central counterforms and narrow I after reducing the art to the LCD.
STROKES = {
    "U": [[(0,0),(0,19),(2,21),(9,21),(11,19),(11,0)]],
    "N": [[(0,21),(0,0),(11,21),(11,0)]],
    "D": [[(0,21),(0,0),(7,0),(11,4),(11,17),(7,21),(0,21)]],
    "E": [[(10,0),(0,0),(0,21),(10,21)],[(0,10),(8,10)]],
    "R": [[(0,21),(0,0),(8,0),(11,3),(11,8),(8,11),(0,11)],[(4,11),(11,21)]],
    "T": [[(0,0),(11,0)],[(6,0),(6,21)]],
    "A": [[(0,21),(4,0),(7,0),(11,21)],[(2,13),(9,13)]],
    "K": [[(0,0),(0,21)],[(10,0),(1,11),(11,21)]],
    "I": [[(0,0),(6,0)],[(3,0),(3,21)],[(0,21),(6,21)]],
    "G": [[(11,4),(8,0),(3,0),(0,3),(0,18),(3,21),(11,21),(11,12),(7,12)]],
}
FOCUS_X, OPTION_ROWS = 5, (12, 15)


def artwork():
    study = Image.open(ART / "undertaking-study.png").convert("RGB")
    w, h = study.size
    # Preserve the original colliery and the engraving in the lower rock bed.
    sky = study.crop((0, 0, w, round(h * 0.308))).resize((160, 44), Image.Resampling.LANCZOS)
    sky = sky.filter(ImageFilter.UnsharpMask(1, 115, 1))
    rock = study.crop((0, round(h * 0.555), round(w * 0.30), round(h * 0.614))).resize((48, 8), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (160, 144))
    canvas.paste(sky)
    for y in range(40, 144, 8):
        for x in range(-16, 160, 48):
            canvas.paste(rock, (x + (8 if y % 16 else 0), y))
    draw = ImageDraw.Draw(canvas)
    # Lamps hang in the bore of three letters; their chains also serve as
    # verticals against the sloped bracing of adjacent letters.
    for x in (9, 37, 133):
        draw.line((x,57,x,60),fill=(129,86,70))
        draw.rectangle((x-1,61,x+1,63),fill=(103,75,62))
        draw.point((x,62),fill=(250,203,137))
    x = 4
    for letter in "UNDERTAKING":
        for path in STROKES[letter]:
            line = [(x + a, 56 + b) for a, b in path]
            draw.line([(a+1,b+1) for a,b in line], fill=(20,18,27), width=4)
        for path in STROKES[letter]:
            line = [(x + a, 56 + b) for a, b in path]
            draw.line(line, fill=(153,100,71), width=3)
            draw.line(line, fill=(248,199,134))
            for (a,b),(c,d) in zip(line, line[1:]):
                length = max(abs(a-c), abs(b-d))
                for p in range(3,length,5):
                    j,k = a+round((c-a)*p/length), b+round((d-b)*p/length)
                    draw.point((j,k), fill=(127,83,67))
                    draw.point((j+1,k), fill=(255,210,148))
        x += 10 if letter == "I" else 14
    font = {name: rows for name, *rows in
            (line.split() for line in (MINE / "assets/glyphs.txt").read_text().splitlines())}
    for row, label in zip(OPTION_ROWS, ("NEW GAME", "READ CODEX")):
        y = row * 8
        draw.rounded_rectangle((34, y-4, 126, y+11), radius=3,
                               fill=DISPLAY[6][0], outline=DISPLAY[6][2])
        draw.line((39,y-3,121,y-3),fill=DISPLAY[6][1])
        for j in (38,122):
            draw.point((j,y+3),fill=DISPLAY[6][3])
        cursor = 53
        for char in label:
            if char == " ":
                cursor += 5
                continue
            for v, bits in enumerate(font[char]):
                for u, bit in enumerate(bits):
                    if bit == "1":
                        draw.point((cursor+u, y+v), fill=DISPLAY[6][3])
            cursor += len(font[char][0])+1
    return canvas


def pack_rows(indices):
    out = bytearray()
    for y in range(8):
        row = indices[8*y:8*y+8]
        for bit in (0,1):
            out.append(sum(((index >> bit) & 1) << (7-x) for x,index in enumerate(row)))
    return bytes(out)


def compile_art():
    canvas = artwork()
    tiles, tilemap, attrs, table = [], [], [], {}
    preview = Image.new("RGB", canvas.size)
    for y in range(0,144,8):
        for x in range(0,160,8):
            pixels = list(canvas.crop((x,y,x+8,y+8)).getdata())
            if y < 40:
                allowed = (0,1,2,7)
            elif 88 <= y <= 128 and 32 <= x <= 120:
                allowed = (6,)
            elif 48 <= y < 80:
                allowed = (4,5)
            else:
                allowed = (2,3,5)
            best = None
            for p in allowed:
                palette = DISPLAY[p]
                errors = [[sum((a-b)**2 for a,b in zip(rgb,colour)) for colour in palette] for rgb in pixels]
                ids = [row.index(min(row)) for row in errors]
                score = sum(min(row) for row in errors)
                if best is None or score < best[0]:
                    best = score,p,ids
            _,pal,ids = best
            tile = pack_rows(ids)
            if tile not in table:
                table[tile] = len(tiles)
                tiles.append(tile)
            tilemap.append(table[tile])
            attrs.append(pal)
            preview.paste(to_image(ids,pal),(x,y))
    index = OPTION_ROWS[0]*20+FOCUS_X
    assert attrs[index] == attrs[OPTION_ROWS[1]*20+FOCUS_X] == 6
    assert tilemap[index] == tilemap[OPTION_ROWS[1]*20+FOCUS_X]
    focus = [0]*64
    for y,width in enumerate((1,2,3,4,3,2,1)):
        for x in range(width):
            focus[y*8+x+2] = 3 if x == width-1 else 2
    preview.paste(to_image(focus,6),(FOCUS_X*8,OPTION_ROWS[0]*8))
    tiles.append(pack_rows(focus))
    if len(tiles) > 255:
        raise ValueError(f"{len(tiles)} patterns exceed the title page")
    return tiles, tilemap, attrs, preview


def to_image(indices,pal):
    tile = Image.new("RGB",(8,8))
    tile.putdata([DISPLAY[pal][index] for index in indices])
    return tile


def array(name, values, kind="uint8_t"):
    rows = [", ".join(str(v) for v in values[i:i+16]) for i in range(0,len(values),16)]
    return f"const {kind} {name}[] = {{\n    " + ",\n    ".join(rows) + "\n};\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    tiles,tilemap,attrs,preview = compile_art()
    header = f"""/* Generated by mine/tools/art/undertaking_title.py. */
#ifndef MINE_TITLE_ART_H
#define MINE_TITLE_ART_H
#include <stdint.h>
#define TITLE_TILE_COUNT {len(tiles)}u
#define TITLE_FOCUS_TILE {len(tiles)-1}u
#define TITLE_FOCUS_X {FOCUS_X}u
#define TITLE_NEW_GAME_Y {OPTION_ROWS[0]}u
#define TITLE_READ_CODEX_Y {OPTION_ROWS[1]}u
extern const uint8_t title_tile_data[], title_tile_map[], title_tile_attributes[];
extern const uint16_t title_bg_palette[];
#endif
"""
    source = '#include "title_art.h"\n\n' + "\n".join([
        array("title_tile_data", b"".join(tiles)), array("title_tile_map",tilemap),
        array("title_tile_attributes",attrs), array("title_bg_palette",
            [r+(g<<5)+(b<<10) for row in PALETTES for r,g,b in row],"uint16_t")])
    png = io.BytesIO()
    preview.save(png,format="PNG")
    for path,data in ((MINE / "src/title_art.h",header.encode()),(MINE / "src/title_art.c",source.encode()),
                      (ART / "native-title.png",png.getvalue())):
        if check:
            if path.read_bytes() != data:
                raise SystemExit(f"Stale output: {path}")
        else:
            path.write_bytes(data)
    print(f"UNDERTAKING: {len(tiles)} patterns, eight RGB555 palettes, 160 x 144")


if __name__ == "__main__":
    main()
