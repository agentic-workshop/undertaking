#!/usr/bin/env python3
"""ONO-086 and ONO-087. Verify settled native reader images and observable OAM.

Atlas() builds canonical art tables once in a temporary directory. Reuse the
instance for a complete replay. Pass the page's named keys as in codex.json
and the active emulator's read-only memory view. No pad input or memory
changes happen here. Run directly for the field-atlas and budget checks.
"""
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

ACCEPT = Path(__file__).resolve().parents[1]
MINE = ACCEPT.parents[1] / "mine"
INK = (16, 8, 32)


def table(text, name):
    """Read one generated numeric array without dimensions, comments or suffixes."""
    body = text.split(" " + name + "[", 1)[1].split("=", 1)[1].split("};", 1)[0]
    return [int(n, 0) for n in re.findall(r"0x[0-9a-f]+|[0-9]+", re.sub(r"/\*.*?\*/", "", body), re.S | re.I)]


def tile_bytes(pixels):
    shades = np.array(pixels, dtype=np.uint8).reshape(8, 1, 8)
    return np.packbits((shades >> np.array([0, 1])[:, None]) & 1, axis=2).tobytes()


def unpack(patterns):
    data = np.asarray(patterns, dtype=np.uint8)
    bits = np.unpackbits(data).reshape(-1, 8, 2, 8)
    return bits[:, :, 0] + bits[:, :, 1] * 2


def rgb(palette):
    words = np.array(palette, dtype=np.uint16).reshape((-1, 4, 1))
    return ((words >> [0, 5, 10] & 31) * 8).astype(np.uint8)


def scan(pixels, attr):
    if attr & 32:
        pixels = pixels[:, ::-1]
    if attr & 64:
        pixels = pixels[::-1]
    return pixels


def detail(tiles, word):
    return scan(tiles[word & 2047], word >> 9)


# Coordinates, order and material ramps on the Ward Engine's actual diagram.
SOCKETS = {
    "CINDER": (16, 12, 6), "SALT": (16, 36, 5), "ICHOR": (16, 60, 3),
    "GLASS": (56, 24, 5), "TONIC": (56, 56, 4), "COIL": (96, 24, 0), "SEAL": (144, 40, 3),
}
INPUTS = {"GLASS": ["CINDER", "SALT"], "TONIC": ["SALT", "ICHOR"],
          "COIL": ["GLASS", "CINDER"], "SEAL": ["COIL", "TONIC"]}


def read_goods(folder, pages, badges, previews):
    """Compare the 16px specimens to the workshop's independently packed BG."""
    text = (folder / "works.c").read_text()
    tiles = unpack(table(text, "parts0"))
    ids = np.array(table(text, "ids0")).reshape(10, 20)
    chart = tiles[ids].transpose(0, 2, 1, 3).reshape(80, 160)
    colors = np.array(table(text, "colors")).reshape(8, 4)
    y, x = np.mgrid[-8:8, -8:8]
    shapes = {}
    for key, (cx, cy, ramp) in SOCKETS.items():
        # Use the same circular aperture as a paid batch receipt.
        jewel = chart[cy+y, cx+x] * (x*x+y*y <= 64)
        cuts = jewel.reshape(2, 8, 2, 8).transpose(0, 2, 1, 3).reshape(4, 64)
        shapes[key] = cuts, colors[ramp]
        assert len(np.unique(jewel)) == 4, key
    assert len({tile_bytes(badges[key]["pixels"]) for key in SOCKETS}) == len(SOCKETS)

    def sample(key, cells, cx, cy):
        cuts, ink = shapes[key]
        assert len(cells) == 4
        for i, c in enumerate(cells):
            assert c["source"] == f"WARE_{key}.{i}"
            assert (c["x"], c["y"]) == (cx-8+8*(i%2), cy-8+8*(i//2))
            assert np.array_equal(c["pixels"], cuts[i]) and np.array_equal(c["palette"], ink), key

    for key in SOCKETS:
        sample(key, previews[key], 123, 86)
        entry = pages[key]
        order = INPUTS.get(key, []) + [key]
        assert entry["labels"] == [name.title() for name in order] and entry["compact"]
        centers = (27, 80, 133) if key in INPUTS else (80,)
        for cells in entry["cels"]:
            assert len(cells) == (17 if key in INPUTS else 5)
            for i, (name, mid) in enumerate(zip(order, centers)):
                sample(name, cells[5*i:5*i+4], mid, 72)
                mini = cells[5*i+4]
                assert mini["source"] == f"WARE_{name}.4" and mini["y"] == 88
                assert mini["pixels"] == badges[name]["pixels"]
                assert np.array_equal(mini["palette"], shapes[name][1])
            if key in INPUTS:
                for i, sign in enumerate(cells[-2:]):
                    assert sign["source"] == f"WARE_SIGN.{i}"
                    assert (sign["x"], sign["y"]) == (50+53*i, 68)
                    assert np.array_equal(sign["palette"], colors[0])
                    # Compare the strokes of the plus and right arrow.
                    bits = np.packbits(np.array(sign["pixels"]) > 0).tobytes()
                    assert bits.hex() == ("101010fe10101000", "000804fe04080000")[i]
    return list(SOCKETS)


def read_field(folder, pages):
    """The game packs a second atlas with its own flips, IDs and floor tiles."""
    field = folder / "obj"
    compact = (field / "art_assets.c").read_text()
    overview = {name: bytes(int(v, 16) for v in re.findall(r"0x[\da-f]{2}", body, re.I))
                for body, name in re.findall(r"((?:0x[\da-f]{2},\s*){16})/\* (\w+) \*/", compact, re.I)}
    bg = np.array(table(compact, "mine_bg_palettes")).reshape(-1, 4)
    fg = np.array(table(compact, "mine_obj_palettes")).reshape(-1, 4)
    atlas = json.loads((folder / "atlas.json").read_text())
    bodies = {item["name"]: item for item in atlas["actors"]}
    cells = (field / "zoom_assets.c").read_text()
    terrain = np.array(table(cells, "zoom_bg_cells")).reshape(-1, 9)
    parts = np.array(table(cells, "zoom_obj_pieces")).reshape(-1, 3)
    poses = np.array(table(cells, "zoom_obj_stamps")).reshape(-1, 3)
    names = re.findall(r"^    ZOOM_OBJ_(\w+),", (MINE / "src/zoom_assets.h").read_text(), re.M)
    patterns = [table((field / f"zoom_patterns_{key}.c").read_text(), "patterns") for key in "abc"]
    stone, moving = unpack(patterns[0] + patterns[1]), unpack(patterns[2])
    passage = (MINE / "campaign/crossing.inc").read_text()
    train = unpack(table(passage, "passage_train"))
    inks = np.array(table(passage, "passage_palettes")).reshape(-1, 4)
    carriage = table(passage, "passage_train_inks")
    # Field palettes for compact icons follow render.c, hud.c and hud_ink.c.
    compact_colors = {
        "CART": [fg[0]], "CART_LOAD_HIGH": [fg[5]], "TRUCK": [fg[0]],
        "LIFT_L": [fg[0]], "LIFT_CARGO": [fg[0]], "CRANE_LOAD": [fg[0]],
        "RAIL_LIT": [bg[3]], "RAIL_SWITCH": [bg[3]], "GALLERY_LAMP": [bg[3]],
        "BOILER_L": [bg[5]], "HUD_WARNING": [bg[5]],
    }
    for n in range(2):
        compact_colors.update({f"DRILL_R{n}": [fg[4], fg[5]], f"ENEMY_R{n}": [fg[3]],
                               f"VINE{n}": [fg[2]], f"OOZE{n}": [fg[5]]})
    for name in ["CASH", "ORE", "CREW", "THREAT", "POWER", "CLOCK", "ARROW", "WORK"]:
        compact_colors["FRAMED_ICON_" + name] = [bg[7]]
    checked = set()
    for key, entry in pages.items():
        if key in SOCKETS:
            continue
        for objects in entry["cels"]:
            for cell in objects:
                name, _, suffix = cell["source"].partition(".")
                ink = cell["palette"]
                if not suffix:
                    assert tile_bytes(cell["pixels"]) == overview[name], name
                    assert any(np.array_equal(ink, c) for c in compact_colors[name]), name
                else:
                    i = int(suffix)
                    if name == "passage_train":
                        icon, color = train[i], inks[carriage[i]-3]
                    elif name in bodies:
                        body = bodies[name]
                        word = int(terrain[body["role"], i])
                        mask = np.array([list(row) for row in body["mask"]]) == "1"
                        x, y = (i % 3)*8, (i // 3)*8
                        icon = detail(stone, word) * mask[y:y+8, x:x+8]
                        color = bg[word >> 11 & 7]
                    elif name in atlas["cells"]:
                        word = int(terrain[atlas["cells"].index(name), i])
                        icon = detail(stone, word)
                        color = bg[(word >> 11 & 7) or (5 if "BOILER" in name else 3)]
                    else:
                        start, count, _ = poses[names.index(name)]
                        word, = [int(t) for t, x, y in parts[start:start+count] if i == x//8 + 3*(y//8)]
                        icon, color = detail(moving, word), fg[word >> 11 & 7]
                    assert np.array_equal(icon.flatten(), cell["pixels"]), cell["source"]
                    assert np.array_equal(color, ink), cell["source"]
                checked.add(name)
    assert set(compact_colors) <= checked
    return sorted(checked)


def stills(source, name, path):
    """Decode the House's actual base tile IDs and each permitted patch."""
    top, rows = source["top"] // 8, source["rows"]
    ids = np.array(source["map"]) + ((np.array(source["attributes"]) & 8) << 5)
    attrs, tiles = source["attributes"], unpack(source["tiles"])
    palette = rgb(source["palette"])
    assert palette.shape == (8, 4, 3) and tuple(palette[0, 0]) == INK
    assert len(tiles) <= {5: 128, 10: 256, 14: 343}[len(ids)//20]
    masks = range(1) if name in ("DISTRICT", "ATLAS") else range(8)
    result = {}
    for mask in masks:
        if rows == 10 and mask & 2:
            continue  # A silent portrait cannot speak.
        slots = ids.copy()
        for group, x, y, base, alt in source["patches"]:
            if mask & group:
                assert slots[20*y+x] == base
                slots[20*y+x] = alt
        image = np.empty((rows*8, 160, 3), np.uint8)
        for n in range(rows*20):
            i = n + top*20
            x, y = n%20*8, n//20*8
            image[y:y+8, x:x+8] = palette[attrs[i]&7, scan(tiles[slots[i]], attrs[i])]
        if not mask:
            assert image.tobytes() == (path / (name + ".rgb")).read_bytes(), name
        result.setdefault(image.tobytes(), mask)
    return result


def sample(cell):
    colors = rgb(cell["palette"])[0]
    colors[0] = INK
    return colors[np.array(cell["pixels"]).reshape(8, 8)].tobytes()


class Atlas:
    def __init__(self):
        self.stills = {}
        with TemporaryDirectory() as dest:
            path = Path(dest)
            for generator in (ACCEPT / "engraving/reference.mjs", "campaign/codex/engraving/export.mjs",
                              "campaign/codex/specimens/export.mjs", "campaign/mine/export.mjs",
                              "campaign/art/works.mjs"):
                subprocess.run(["node", str(generator), dest, "--proof"], cwd=MINE, check=True,
                               stdout=subprocess.DEVNULL)
            book = json.loads((path / "public.json").read_text())
            self.sources = {}
            for key, source in book.items():
                self.stills[key] = stills(source, key, path)
                self.sources[key] = {k: source[k] for k in ("origin", "topic", "top", "rows", "palette")}
                self.sources[key]["width"] = 160
                source_tiles = len(source["tiles"])//16
                self.sources[key]["patterns"] = source_tiles
            for cut in json.loads((path / "engravings.json").read_text()):
                key = cut["name"].upper()
                assert self.sources[key]["palette"] == cut["palette"]
                self.sources[key]["patterns"] = cut["patterns"]
                with Image.open(path / (key.lower() + ".ppm")) as crop:
                    assert crop.tobytes() in self.stills[key]
            data = json.loads((path / "specimens.json").read_text())
            self.pages, self.badges, self.previews = data["pages"], data["badges"], data["previews"]
            self.max = data["max"]
            self.field = read_field(path, self.pages)
            self.goods = read_goods(path, self.pages, self.badges, self.previews)
        self.names = list(self.pages)
        self.icons = list(self.badges)

    def check(self, image, art, plate="NONE", icons=(), focus=0, aside=False, memory=None):
        """Validate a settled frame. An in-flight VBlank may already stage the next cel."""
        assert image.size == (160, 144)
        frame = image.convert("RGB")
        plate = plate or "NONE"
        art = art or "NONE"
        result = dict(art=art, plate=plate, mask=0)
        if art != "NONE":
            rows = self.sources[art]["rows"]
            crop = frame.crop((0, 0, 160, 8*rows)).tobytes()
            assert crop in self.stills[art], ("BG", art, "not a complete silent frame")
            result["mask"] = self.stills[art][crop]
        if icons:
            assert len(icons) <= 8 and plate == "NONE"
            cells = [dict(self.badges[key], x=13, y=64+8*i) for i, key in enumerate(icons) if key != "NONE"]
            if aside:
                cells.extend(self.previews[icons[focus]])
            cels = [cells]
        else:
            cels = self.pages[plate]["cels"]

        def exact(obj):
            x, y = obj["x"], obj["y"]
            return frame.crop((x, y, x+8, y+8)).tobytes() == sample(obj)

        matched = [i for i, cells in enumerate(cels) if all(map(exact, cells))]
        assert matched, ("OBJ", art, plate, icons, focus, [o["source"] for o in cels[0] if not exact(o)])
        result["phase"] = matched[0]
        if memory is not None:
            assert memory[0xff40] & 0x86 == 0x82
            raw = bytes(memory[0xfe00:0xfea0])
            objects = [(i//4, *raw[i:i+4]) for i in range(0, 160, 4) if 8 < raw[i] < 160]
            # Off-screen X still occupies a hardware slot on all eight scanlines.
            peak = max(sum(y-16 <= row < y-8 for _, y, *_ in objects) for row in range(144))
            assert len(objects) <= 40 and peak <= 10
            stamps = [o for o in objects if o[0] >= 5]
            assert len(objects)-len(stamps) <= 1
            records = []
            for slot, y, x, tile, attr in stamps:
                assert 56 <= tile < 128 and attr in (0, 3, 4, 5, 6, 7), (slot, tile, attr)
                address = 0x8000+16*tile
                records.append((x-8, y-16, bytes(memory[0, address:address+16])))
            assert any(records == [(o["x"], o["y"], tile_bytes(o["pixels"])) for o in cells]
                       for cells in cels), ("OAM", art, plate, icons, focus)
            result.update(objects=len(objects), peak=peak, obj_tiles=len({o[3] for o in stamps}),
                          obj_palettes=len({o[4] for o in objects}))
        return result


if __name__ == "__main__":
    atlas = Atlas()
    plates = {}
    for key, entry in atlas.pages.items():
        sources = [sorted({o["source"].split(".")[0] for o in cells}) for cells in entry["cels"]]
        plates[key] = dict(labels=entry["labels"], sources=sources, measured=entry["measured"])
    report = dict(field_sources=atlas.field, goods=atlas.goods, plates=plates, budget=atlas.max, illustrations=atlas.sources)
    if len(sys.argv) > 1:
        Path(sys.argv[1]).write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", len(atlas.field), "field sources,", len(atlas.goods), "goods,", len(atlas.sources), "engraved plates,", atlas.max)
