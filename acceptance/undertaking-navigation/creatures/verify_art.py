"""Rebuild the bestiary header and decode its actual CGB portrait data."""
import hashlib
import json
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
MENU = ROOT / "mine/campaign/menu"
KINDS = ("Fungus", "Vine", "Ooze", "Bell mite", "Flintback", "Giant fungus", "Giant ooze")
SIZE = 48
TILE = 8


def table(source, name, width, limit):
    rows = re.search(rf"\b{name}\[7\]\[{width}\] = \{{(.*?)\n\}};", source, re.S)[1]
    result = [
        [int(value, 0) for value in re.findall(r"0x[\da-f]+|\d+", row)]
        for row in re.findall(r"\{([^{}]+)\}", rows)
    ]
    assert len(result) == len(KINDS)
    assert all(len(row) == width for row in result), (name, width)
    assert all(0 <= value < limit for row in result for value in row), name
    return result


def rgb(word):
    channels = [word >> shift & 31 for shift in (0, 5, 10)]
    return tuple((channel << 3) | (channel >> 2) for channel in channels)


def decode(tiles, attrs, palettes):
    image = Image.new("RGB", (SIZE, SIZE))
    for index, attr in enumerate(attrs):
        left = index % 6 * TILE
        top = index // 6 * TILE
        for y in range(TILE):
            low, high = tiles[index * 16 + y * 2:index * 16 + y * 2 + 2]
            for x in range(TILE):
                shift = 7 - x
                pen = ((low >> shift) & 1) + 2 * ((high >> shift) & 1)
                image.putpixel((left + x, top + y), rgb(palettes[attr * 4 + pen]))
    return image


def check(write=True):
    with TemporaryDirectory() as temporary:
        header = Path(temporary) / "bestiary.inc"
        again = Path(temporary) / "bestiary-rebuilt.inc"
        for output in (header, again):
            subprocess.run(["node", MENU / "bestiary.mjs", output], check=True)
        generated = header.read_bytes()
        assert generated == again.read_bytes()
    source = generated.decode("ascii")

    def both(key, width, limit):
        return sum((table(source, f"{prefix}_{key}", width, limit)
                    for prefix in ("creature", "chasm")), [])
    tiles = both("tiles", 576, 256)
    attrs = both("attrs", 36, 4)
    palettes = both("palettes", 16, 32768)
    concepts = HERE.parent / "otherworld/concepts"
    for name in ("Reliquary", "Chasm"):
        plate = json.loads((MENU / f"bestiary/{name.lower()}.json").read_text())
        assert plate["sha256"] == hashlib.sha256((concepts / f"{name}.png").read_bytes()).hexdigest()
    entries = json.loads((MENU / "entries/creatures.json").read_text())
    assert list(entries) == [f"HI_CREATURE_{index}" for index in range(len(KINDS))]
    sim = (ROOT / "mine/src/sim.h").read_text()
    species = re.findall(r"\bSIM_THREAT_([A-Z_]+),", sim)
    assert species[:8] == ["NONE", *(name.upper().replace(" ", "_") for name in KINDS)]

    gap = 4
    stride = SIZE + gap
    preview = Image.new("RGB", (4 * stride + gap, 4 * stride + gap), rgb(palettes[0][0]))
    portraits = []
    for position, (tile_data, attr_data, palette_data) in enumerate(zip(tiles, attrs, palettes)):
        form, index = divmod(position, len(KINDS))
        image = decode(tile_data, attr_data, palette_data)
        pixel_bytes = image.tobytes()
        color_count = len({pixel_bytes[i:i + 3] for i in range(0, len(pixel_bytes), 3)})
        assert color_count >= 8, KINDS[index]
        assert len(set(palette_data[::4])) == 1, KINDS[index]
        x = gap + stride * (index % 4)
        y = gap + stride * (index // 4 + form * 2)
        preview.paste(image, (x, y))

        entry = entries[f"HI_CREATURE_{index}"]
        body = entry["body"]
        assert entry["title"] == KINDS[index]
        assert entry["terms"][0] == entry["title"].lower()
        assert 270 <= len(body) <= 460
        assert len(body.split("\n\n")) == 2
        assert all(char == "\n" or " " <= char <= "~" for char in body)
        assert all(char not in body for char in ";:")
        portraits.append({
            "kind": index + 1, "form": ("Reliquary", "Chasm")[form],
            "name": entry["title"],
            "ink_colors": color_count,
            "tile_palettes": sorted(set(attr_data)),
            "decoded_sha256": hashlib.sha256(pixel_bytes).hexdigest(),
            "body_length": len(body),
        })
    assert len({record["decoded_sha256"] for record in portraits}) == 2 * len(KINDS)
    if not write:
        return portraits

    preview.resize((preview.width * 4, preview.height * 4), Image.Resampling.NEAREST).save(HERE / "portraits.png")
    (HERE / "art-check.json").write_text(json.dumps({
        "generated_header_sha256": hashlib.sha256(generated).hexdigest(),
        "encoding": "GBC background 2bpp row-major tiles with BGR555 palettes",
        "plate_size": [SIZE, SIZE],
        "tiles_per_plate": len(attrs[0]),
        "portraits": portraits,
    }, indent=2) + "\n")


if __name__ == "__main__":
    check()
