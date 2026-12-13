"""Compare the station engraving in switchable ROM to eight observed LCD cels."""
from hashlib import sha256
import re
from struct import pack, unpack


def locate(rom, folio):
    """Find each generated table inside the actual cartridge bank."""
    start = 52 * 16384
    bank = rom[start:start + 16384]
    tables = {}
    for name in ("palette", "tiles", "ids", "attrs", "patches"):
        block = folio.split(name + "_mail[]={", 1)[1].split("};", 1)[0]
        raw = [int(n) for n in re.findall(r"\d+", block)]
        data = pack("<32H", *raw) if name == "palette" else bytes(raw)
        assert bank.count(data) == 1, name
        tables[name] = [start + bank.index(data), len(data)]
    return tables


def verify_plate(rom, offsets, frames):
    """Use only the original cartridge, absolute byte ranges and LCD digests."""
    def read(key):
        at, size = offsets[key]
        assert 52 * 16384 <= at < at + size <= 53 * 16384
        return rom[at:at + size]

    palette = unpack("<32H", read("palette"))
    ids, attrs, tiles, patches = map(read, ("ids", "attrs", "tiles", "patches"))
    assert len(ids) == len(attrs) == 20 * 5 and max(attrs) <= 7
    assert len(tiles) % 16 == len(patches) % 5 == 0
    assert len(tiles) <= 128 * 16 and len(patches) <= 24 * 5
    assert len(set(frames)) == len(frames) == 8
    for mask, expected in enumerate(frames):
        grid = bytearray(ids)
        touched = set()
        for i in range(0, len(patches), 5):
            group, x, y, base, alt = patches[i:i + 5]
            at = y * 20 + x
            assert x < 20 and y < 5 and at not in touched and grid[at] == base
            assert group in (1, 2, 4)
            touched.add(at)
            if mask & group:
                grid[at] = alt
        lcd = bytearray()
        for y in range(40):
            for x in range(160):
                cell = (y // 8) * 20 + x // 8
                at = 16 * grid[cell] + 2 * (y % 8)
                lo, hi = tiles[at:at + 2]
                bit = 7 - x % 8
                pen = ((lo >> bit) & 1) | (((hi >> bit) & 1) << 1)
                color = palette[attrs[cell] * 4 + pen]
                lcd.extend(((color >> n) & 31) << 3 for n in (0, 5, 10))
        assert sha256(lcd).hexdigest() == expected, mask
    return dict(bank=52, patterns=len(tiles) // 16, patches=len(patches) // 5,
                frames=len(frames), pixels=len(frames) * 160 * 40)
