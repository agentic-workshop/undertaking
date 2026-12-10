#!/usr/bin/env python3
"""Validate and pack the mine's indexed 8x8 source art for the CGB."""
import argparse
import io
import json
import re
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

MINE = Path(__file__).resolve().parents[2]
ASSETS = MINE / "assets"
PANEL_TEXT_FIRST = 16
PANEL_FONT_FIRST = 32
PANEL_FONT_COUNT = 95
PANEL_FONT_ROWS = 6
HUD_ICON_ORDER = ("ICON_CASH", "ICON_ORE", "ICON_CREW", "ICON_THREAT",
                  "ICON_POWER", "ICON_CLOCK", "ICON_ARROW", "ICON_WORK")
TILE_SIZE = 8
ATLAS_COLUMNS = 16
# HAL uses signed BG addressing and loads OBJ tiles from the other end of VRAM.
BG_SIGNED_POSITIVE_LIMIT = 128
OBJ_TILE_LIMIT = 256
PALETTE_LIMIT = 8


@dataclass(frozen=True)
class Tile:
    name: str
    palette: str
    rows: tuple[str, ...]


def lines(name):
    source = ASSETS / name
    for number, raw in enumerate(source.read_text().splitlines(), 1):
        line = raw.split("#", 1)[0].strip()
        if line:
            yield number, line


def load_palettes():
    palettes = {"BG": {}, "OBJ": {}}
    for number, line in lines("palettes.txt"):
        layer, name, *tokens = line.split()
        colors = tuple(tuple(map(int, token.split(","))) for token in tokens)
        if len(colors) != 4 or any(
            len(color) != 3 or any(c < 0 or c > 31 for c in color) for color in colors
        ):
            raise ValueError(f"palettes.txt:{number}: expected four RGB555 triples")
        if name in palettes[layer]:
            raise ValueError(f"palettes.txt:{number}: duplicate palette {name}")
        palettes[layer][name] = colors
    for layer, items in palettes.items():
        if not 1 <= len(items) <= PALETTE_LIMIT:
            raise ValueError(f"{layer}: {len(items)} palettes exceeds the hardware budget")
    for layer, items in palettes.items():
        shared = [colors[0] for name, colors in items.items() if (layer, name) != ("BG", "PANEL")]
        if len(set(shared)) != 1:
            raise ValueError(f"{layer}: palette backgrounds differ")
    return palettes


def load_tiles(name):
    tiles = {}
    pattern = re.compile(r"\[([A-Z0-9_]+) ([A-Z_]+)\]")
    entries = list(lines(name))
    while entries:
        number, heading = entries.pop(0)
        match = pattern.fullmatch(heading)
        if not match:
            raise ValueError(f"{name}:{number}: expected [NAME PALETTE]")
        tile_name, palette = match.groups()
        if tile_name in tiles:
            raise ValueError(f"{name}:{number}: duplicate tile {tile_name}")
        if entries and entries[0][1].startswith("MIRROR "):
            _, mirror = entries.pop(0)
            base = tiles[mirror.split()[1]]
            rows = tuple(row[::-1] for row in base.rows)
        else:
            rows = tuple(line for _, line in entries[:TILE_SIZE])
            del entries[:TILE_SIZE]
            if len(rows) != TILE_SIZE or any(not re.fullmatch(r"[0-3]{8}", row) for row in rows):
                raise ValueError(f"{name}:{number}: expected eight rows of eight CGB indices")
        tiles[tile_name] = Tile(tile_name, palette, rows)
    return list(tiles.values())


def load_panel_font():
    glyphs = {}
    shapes = {}
    decoder = json.JSONDecoder()
    for number, raw in enumerate((ASSETS / "panel-font.txt").read_text().splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        char, end = decoder.raw_decode(line)
        rows = tuple(line[end:].split())
        if char != chr(PANEL_FONT_FIRST + len(glyphs)):
            raise ValueError(f"panel-font.txt:{number}: expected the next printable ASCII character")
        if len(rows) != PANEL_FONT_ROWS or any(not re.fullmatch(r"[.X]{3}", row) for row in rows):
            raise ValueError(f"panel-font.txt:{number}: expected six rows of three pixels")
        if rows in shapes:
            raise ValueError(f"panel-font.txt:{number}: {char!r} matches {shapes[rows]!r}")
        shapes[rows] = char
        glyphs[char] = rows
    if len(glyphs) != PANEL_FONT_COUNT:
        raise ValueError("panel-font.txt: expected the complete printable ASCII range")
    if any(pixel != "." for row in glyphs[" "] for pixel in row):
        raise ValueError("panel-font.txt: the space character must be blank")
    return glyphs


def pack_2bpp(tile):
    result = []
    for row in tile.rows:
        colors = [int(pixel) for pixel in row]
        for plane in (0, 1):
            value = 0
            for color in colors:
                value = (value << 1) | ((color >> plane) & 1)
            result.append(value)
    return result


def unpack_2bpp(data):
    rows = []
    for low, high in zip(data[0::2], data[1::2]):
        pixels = [str(((low >> bit) & 1) | (((high >> bit) & 1) << 1)) for bit in range(7, -1, -1)]
        rows.append("".join(pixels))
    return tuple(rows)


def check_abi(bg, obj, panel, palettes):
    header = (MINE / "src/art_assets.h").read_text()

    def members(enum, prefix):
        body = re.search(rf"enum {enum} {{([^}}]+)}}", header).group(1)
        return re.findall(rf"\b{prefix}(\w+)\b", body)

    if members("MineBgTile", "ART_")[:-1] != [tile.name for tile in bg]:
        raise ValueError("background tile order disagrees with art_assets.h")
    if members("MineObjTile", "ART_S_") != [tile.name for tile in obj]:
        raise ValueError("object tile order disagrees with art_assets.h")
    if members("MinePanelTile", "ART_PANEL_")[:-1] != [tile.name for tile in panel]:
        raise ValueError("panel tile order disagrees with art_assets.h")
    if members("MineBgPalette", "ART_P_") != list(palettes["BG"]):
        raise ValueError("background palette order disagrees with art_assets.h")
    if members("MineObjPalette", "ART_O_") != list(palettes["OBJ"]):
        raise ValueError("object palette order disagrees with art_assets.h")
    if f"ART_PANEL_TEXT_FIRST = {PANEL_TEXT_FIRST}" not in header:
        raise ValueError("first dynamic panel tile disagrees with art_assets.h")
    if f"ART_HUD_ICON_COUNT = {len(HUD_ICON_ORDER)}" not in header:
        raise ValueError("framed HUD icon count disagrees with art_assets.h")
    for constant, value in (
        ("FIRST", PANEL_FONT_FIRST), ("COUNT", PANEL_FONT_COUNT), ("ROWS", PANEL_FONT_ROWS),
    ):
        if f"ART_PANEL_FONT_{constant} = {value}" not in header:
            raise ValueError(f"panel font {constant.lower()} disagrees with art_assets.h")


def validate(tiles, palettes, objects=False):
    limit = OBJ_TILE_LIMIT if objects else BG_SIGNED_POSITIVE_LIMIT
    if len(tiles) > limit:
        raise ValueError(f"tile count {len(tiles)} exceeds the current VRAM budget of {limit}")
    for tile in tiles:
        if tile.palette not in palettes:
            raise ValueError(f"{tile.name}: undefined palette {tile.palette}")
        if objects and not any("0" in row for row in tile.rows):
            raise ValueError(f"{tile.name}: object lacks transparent pixels")
        if unpack_2bpp(pack_2bpp(tile)) != tile.rows:
            raise ValueError(f"{tile.name}: 2bpp round-trip mismatch")


def frame_hud_icons(tiles):
    hud = {tile.name: tile for tile in tiles}
    edge = hud["HUD_EDGE"].rows
    fill = hud["HUD_FILL"].rows
    start = hud["HUD_START"].rows
    if any(fill[row] != edge[row][0] * TILE_SIZE or fill[row] != start[row][-1] * TILE_SIZE
           for row in (0, -1)):
        raise ValueError("HUD edges and fill use inconsistent frame rails")
    icons = []
    for name in HUD_ICON_ORDER:
        icon = hud[name]
        if icon.rows[0] != "00000000" or icon.rows[-1] != "00000000":
            raise ValueError(f"{name}: leave top and bottom clear for the frame")
        if any(row[:2] != "00" for row in icon.rows):
            raise ValueError(f"{name}: leave the first two columns clear for the frame")
        rows = [start[0], *(frame[:2] + art[2:]
                 for frame, art in zip(start[1:-1], icon.rows[1:-1])), start[-1]]
        icons.append(Tile(f"FRAMED_{name}", icon.palette, tuple(rows)))
    return icons


def c_tiles(symbol, tiles, count):
    rows = []
    for tile in tiles:
        data = ", ".join(f"0x{byte:02x}" for byte in pack_2bpp(tile))
        rows.append(f"    {data}, /* {tile.name} */")
    body = "\n".join(rows)
    return f"const uint8_t {symbol}[{count} * 16] = {{\n{body}\n}};"


def c_panel_font(glyphs):
    rows = []
    for char, glyph in glyphs.items():
        packed = [int(row.replace(".", "0").replace("X", "1"), 2) << 1 for row in glyph]
        values = ", ".join(f"0x{value:x}" for value in packed)
        rows.append(f"    {{{values}}}, /* {char!r} */")
    body = "\n".join(rows)
    return (
        f"const uint8_t mine_panel_font[ART_PANEL_FONT_COUNT][ART_PANEL_FONT_ROWS] = {{\n{body}\n}};"
    )


def c_palettes(layer, palettes):
    rows = []
    for name, colors in palettes.items():
        data = ", ".join(f"0x{r | (g << 5) | (b << 10):04x}" for r, g, b in colors)
        rows.append(f"    {data}, /* {name} */")
    body = "\n".join(rows)
    return f"const uint16_t mine_{layer.lower()}_palettes[ART_{layer}_PALETTE_COUNT * 4] = {{\n{body}\n}};"


def c_defaults(layer, tiles, palettes):
    keys = list(palettes)
    entries = [str(keys.index(tile.palette)) for tile in tiles]
    body = "\n".join("    " + ", ".join(entries[i:i + 16]) + "," for i in range(0, len(entries), 16))
    return f"const uint8_t mine_{layer.lower()}_default_palettes[ART_{layer}_COUNT] = {{\n{body}\n}};"


def tile_image(tile, palette, clear=False):
    rgb = [tuple((channel * 255 + 15) // 31 for channel in color) for color in palette]
    rgba = [(*color, 0 if clear and index == 0 else 255) for index, color in enumerate(rgb)]
    result = Image.new("RGBA", (TILE_SIZE, TILE_SIZE))
    result.putdata([rgba[int(pixel)] for row in tile.rows for pixel in row])
    return result


def atlas(tiles, palettes, clear=False):
    rows = (len(tiles) + ATLAS_COLUMNS - 1) // ATLAS_COLUMNS
    sheet = Image.new("RGBA", (ATLAS_COLUMNS * TILE_SIZE, rows * TILE_SIZE))
    for index, tile in enumerate(tiles):
        x, y = index % ATLAS_COLUMNS * TILE_SIZE, index // ATLAS_COLUMNS * TILE_SIZE
        sheet.paste(tile_image(tile, palettes[tile.palette], clear=clear), (x, y))
    return sheet


def contact_sheet(bg, obj, panel, panel_font, palettes):
    groups = [
        ("BACKGROUND AND HUD", bg, palettes["BG"], False, 0),
        ("OBJECT SPRITES", obj, palettes["OBJ"], True, 0),
        ("BRASS PANEL FRAME · VRAM BANK 1", panel, palettes["BG"], False, 0),
    ]
    columns, cell_width, cell_height = 8, 112, 61
    height = 206 + sum(24 + (len(tiles) + columns - 1) // columns * cell_height for _, tiles, _, _, _ in groups)
    sheet = Image.new("RGBA", (columns * cell_width + 32, height + 16), "#101521")
    draw = ImageDraw.Draw(sheet)
    title = ImageFont.load_default(size=18)
    label = ImageFont.load_default(size=10)
    draw.text((16, 14), "ONO SENDAI / NATIVE CARTRIDGE ATLAS", font=title, fill="#f1daab")
    draw.text((16, 36), "8 × 8 source pixels · 4× display · RGB555 palette preview", font=label, fill="#b3a78e")
    top = 62
    for heading, tiles, colors, clear, offset in groups:
        draw.text((16, top), heading, font=label, fill="#f1daab")
        top += 20
        for index, tile in enumerate(tiles):
            x = 16 + index % columns * cell_width
            y = top + index // columns * cell_height
            draw.rectangle((x, y, x + cell_width - 6, y + cell_height - 6), fill="#181f2c")
            pixels = tile_image(tile, colors[tile.palette], clear=clear).resize((32, 32), Image.Resampling.NEAREST)
            sheet.alpha_composite(pixels, (x + 5, y + 4))
            draw.text((x + 43, y + 12), f"{index + offset:02X}  {tile.palette}", font=label, fill="#d4c4a4")
            draw.text((x + 5, y + 39), tile.name, font=label, fill="#c1c3c4")
        top += (len(tiles) + columns - 1) // columns * cell_height + 4
    draw.text((16, top), "PANEL TYPE · 4-PIXEL ADVANCE · PRINTABLE ASCII", font=label, fill="#f1daab")
    panel_colors = palettes["BG"]["PANEL"]
    ground, ink = [tuple((v * 255 + 15) // 31 for v in panel_colors[index]) for index in (0, 3)]
    characters = "".join(panel_font)
    for index, start in enumerate(range(0, len(characters), 24)):
        sample = characters[start:start + 24]
        image = Image.new("RGB", (96, 8), ground)
        for column, char in enumerate(sample):
            for y, row in enumerate(panel_font[char], 1):
                for x, pixel in enumerate(row):
                    if pixel == "X":
                        image.putpixel((4 * column + x, y), ink)
        sheet.paste(image.resize((384, 32), Image.Resampling.NEAREST),
                    (16 + index % 2 * 400, top + 25 + index // 2 * 40))
    return sheet.convert("RGB")


def png_bytes(image):
    output = io.BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="verify sources and compare generated outputs")
    args = parser.parse_args()

    palettes = load_palettes()
    hud = load_tiles("hud.txt")
    bg = (load_tiles("terrain.txt") + hud + load_tiles("enrichment-terrain.txt")
          + load_tiles("minerals.txt") + load_tiles("enrichment-rails.txt"))
    hud_icons = frame_hud_icons(hud)
    obj = load_tiles("sprites.txt") + load_tiles("enrichment-sprites.txt") + load_tiles("defence.txt")
    panel = load_tiles("panel.txt")
    panel_font = load_panel_font()
    check_abi(bg, obj, panel, palettes)
    validate(bg, palettes["BG"])
    validate(obj, palettes["OBJ"], objects=True)
    validate(panel, palettes["BG"])
    validate(hud_icons, palettes["BG"])
    bedding = [tile for tile in bg if tile.name.startswith("BEDDING_")]
    for left, right in zip(bedding, bedding[1:] + bedding[:1]):
        if any(a[-1] != b[0] for a, b in zip(left.rows, right.rows)):
            raise ValueError(f"{left.name} does not join {right.name}")
    if len(panel) > PANEL_TEXT_FIRST:
        raise ValueError("panel frame tiles would overlap the runtime text slots")
    c_parts = ["/* Generated by tools/art/export.py from the indexed asset sources. */\n#include \"art_assets.h\""]
    for layer, tiles in (("BG", bg), ("OBJ", obj)):
        c_parts.extend((c_tiles(f"mine_{layer.lower()}_tiles", tiles, f"ART_{layer}_COUNT"),
                        c_palettes(layer, palettes[layer])))
    c_parts.append(c_defaults("BG", bg, palettes["BG"]))
    c_parts.extend((c_tiles("mine_panel_tiles", panel, "ART_PANEL_FRAME_COUNT"), c_panel_font(panel_font)))
    c_parts.append(c_tiles("mine_hud_icons", hud_icons, "ART_HUD_ICON_COUNT"))
    outputs = {
        MINE / "src/art_assets.c": ("\n\n".join(c_parts) + "\n").encode(),
        ASSETS / "bg-atlas.png": png_bytes(atlas(bg, palettes["BG"])),
        ASSETS / "obj-atlas.png": png_bytes(atlas(obj, palettes["OBJ"], clear=True)),
        ASSETS / "art-contact-sheet.png": png_bytes(contact_sheet(bg, obj, panel, panel_font, palettes)),
    }
    for path, content in outputs.items():
        if args.check:
            if not path.is_file() or path.read_bytes() != content:
                raise SystemExit(f"Stale exported asset: {path.relative_to(MINE)}")
        else:
            path.write_bytes(content)
    print(f"BG {len(bg)} × 8×8 tiles / {len(palettes['BG'])} palettes, "
          f"OBJ {len(obj)} × 8×8 tiles / {len(palettes['OBJ'])} palettes, "
          f"{16 * (len(bg) + len(obj))} tile bytes; "
          f"bank 1 panel {len(panel)} frame tiles, {len(panel_font)} compact glyphs")


if __name__ == "__main__":
    main()
