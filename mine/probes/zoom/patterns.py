#!/usr/bin/env python3
"""Emit deterministic fixture art. Each role has a complete 3×3 metatile."""
import sys
from pathlib import Path


def background(role, x, y):
    texture = (x * 11 ^ y * 7 ^ x * y ^ role * 31) & 23
    if role in (0, 1, 18, 19):  # gallery air, sky, twilight, moonlight
        return int(texture == 5)
    if role in (7, 8, 9, 10, 11):  # rails through plant
        if y in (17, 20) or (y in (18, 19) and x % 5 == 1):
            return 3
        if role >= 8 and 3 < x < 21 and 3 < y < 17:
            return 2 if x in (4, 20) or y in (4, 16) else 1
        return int(texture == 5)
    if role in (12, 13):  # shaft cable and guides
        return 2 if x in (2, 11, 12, 21) or y in (4, 5) else int(texture < 2)
    if role in (14, 15, 16):  # settlement roof, furnace and derrick
        return ((x + y) % 3 + 1) if y > abs(12 - x) + 3 else 0
    if role == 17:  # depletion adds a clear cut edge
        return 0 if x > 11 or y < 4 else 1 + (texture % 3)
    if role in (20, 21, 22, 23):  # revised light, ore and depth variants
        return (1 + (texture % 3)) if x + (y // 4) % 3 > 4 else 0
    if role >= 4 and texture % 5 == 0:
        return 3
    return 1 + int(texture < 6 or (y + x // 7) % 5 == 0)


def encode(fn):
    data = []
    for y in range(8):
        row = [fn(x, y) for x in range(8)]
        for bit in range(2):
            data.append(sum(((pixel >> bit) & 1) << (7 - x) for x, pixel in enumerate(row)))
    return data


def write_table(name, tiles):
    rows = ["    " + ", ".join(f"0x{value:02x}" for value in tile) + "," for tile in tiles]
    return f"static const uint8_t {name}[] = {{\n" + "\n".join(rows) + "\n};\n"


patterns = [encode(lambda x, y: background(role, x + tx * 8, y + ty * 8))
            for role in range(24) for ty in range(3) for tx in range(3)]
# Every visible cue is a native OBJ pattern with transparency, a single pivot
# and a declared palette. Compact threats keep distinctive shapes.
glyphs = [
    ("33333000", "30000000", "30000000", "30000000", "30000000", "00000000", "00000000", "00000000"),
    ("00000000", "00000000", "03333330", "03222330", "03333330", "00300300", "00000000", "00000000"),
    ("00000000", "00033000", "00333300", "03333330", "00033000", "00033000", "00000000", "00000000"),
    ("00030000", "00303000", "00300300", "00003300", "00033000", "00330000", "00030000", "00000000"),
    ("00000000", "00033000", "00333300", "03333330", "03030330", "00000000", "00000000", "00000000"),
    ("00000000", "00000300", "03003000", "00333000", "33333330", "00333000", "03003000", "00000300"),
    ("00000000", "00000000", "00030000", "00000000", "00300300", "00000000", "00000000", "00000000"),
    ("00000000", "00333000", "03222300", "03222300", "03222300", "00333000", "00000000", "00000000"),
]
objects = [encode(lambda x, y: int(glyph[y][x])) for glyph in glyphs]
Path(sys.argv[1]).write_text(write_table("detail_patterns", patterns) + write_table("object_patterns", objects))
with Path(sys.argv[1]).open('a') as target:
    for name, values in (("tile_cell", (i // 3 for i in range(192))),
                         ("tile_phase", (i % 3 for i in range(192)))):
        target.write(f"static const uint8_t {name}[] = {{{', '.join(map(str, values))}}};\n")
