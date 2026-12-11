"""Read authored 3× object stamps and palettes from a ROM and its matching source."""

import re
from struct import unpack

from native import require


def enum_names(header, name, prefix):
    source = header.read_text().split(f"enum {name} {{", 1)[1].split("};", 1)[0]
    return re.findall(rf"\b{prefix}[A-Z0-9_]+\b", source)


class Atlas:
    def __init__(self, replay, source):
        self.names = enum_names(source / "zoom_assets.h", "ZoomArtObjRole", "ZOOM_OBJ_")[:-1]
        self.art = enum_names(source / "art_assets.h", "MineObjTile", "ART_S_")
        bank = replay.rom_span
        self.stamps = [unpack("<HBB", record) for record in records(bank("_zoom_obj_stamps", len(self.names) * 4), 4)]
        count = max(first + count for first, count, _ in self.stamps)
        self.pieces = [unpack("<HBB", record) for record in records(bank("_zoom_obj_pieces", count * 4), 4)]
        # The generated pattern arrays are private symbols. Resolve their bytes and
        # verify that each complete array occurs verbatim in the qualified ROM.
        rom_bytes = replay.rom.read_bytes()
        self.patterns = []
        for suffix in ("a", "b", "c"):
            generated = (source / f"zoom_patterns_{suffix}.c").read_text()
            data = generated.split("patterns[] = {", 1)[1].split("};", 1)[0]
            data = bytes(int(hex_byte, 16) for hex_byte in re.findall(r"0x([\da-f]{2})\b", data))
            require(rom_bytes.count(data) == 1, f"linked {suffix} patterns differ from the source")
            self.patterns.extend(records(data, 16))
        self.colors = [tuple(((color >> shift) & 31) * 8 for shift in (0, 5, 10))
                       for color in unpack("<32H", bank("_mine_obj_palettes", 64))]

    def stamp(self, role, anchor=(0, 0), flip=0):
        first, count, _ = self.stamps[role]
        for packed, sx, sy in self.pieces[first:first + count]:
            x = anchor[0] + (16 - sx if flip & 0x20 else sx)
            y = anchor[1] + (16 - sy if flip & 0x40 else sy)
            flags = ((packed >> 9) & 0x60) ^ flip  # packed bits 14 and 15 map to OBJ bits 5 and 6
            flags |= ((packed >> 11) & 7) | 8
            yield x, y, flags, self.patterns[packed & 0x07FF]

    def ink(self, entries):
        result = {}
        for x, y, flags, pattern in reversed(list(entries)):
            for dy in range(8):
                sy = 7 - dy if flags & 0x40 else dy
                low, high = pattern[sy * 2:sy * 2 + 2]
                for dx in range(8):
                    bit = dx if flags & 0x20 else 7 - dx
                    color = ((low >> bit) & 1) + 2 * ((high >> bit) & 1)
                    if color:
                        result[x + dx, y + dy] = self.colors[4 * (flags & 7) + color]
        return result


def records(data, size):
    return [data[offset:offset + size] for offset in range(0, len(data), size)]
