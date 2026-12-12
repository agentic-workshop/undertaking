#!/usr/bin/env python3
"""ONO-104. Compare the running foundry to the packed CGB tiles and sprite poses.

Run with the campaign Python, a built cartridge and an optional evidence
directory. The private art regeneration uses Node. The pad drives both
the workshop gallery and the paid receipts. All emulator probes are reads.
"""
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[3]
MINE = ROOT / "mine"
sys.path.insert(0, str(MINE / "campaign"))
from playtest import BUILD, E, ROM, SYMBOLS, Run, digest, intro

GOODS = ("Cinder", "Salt", "Ichor", "Glass", "Tonic", "Coil", "Seal")
CENTERS = ((16, 12), (16, 36), (16, 60), (56, 24), (56, 56), (96, 24), (144, 40))
# One unobstructed sight glass per pipe. Independent of the generated
# geometry, these are checked against the recipe declared by the game.
FEEDS = {(0, 3): (34, 15), (1, 3): (34, 32), (1, 4): (35, 44), (2, 4): (35, 60),
         (3, 5): (74, 28), (0, 5): (60, 4), (5, 6): (115, 24), (4, 6): (97, 56)}


def chunks(data, n):
    assert len(data) % n == 0
    return [data[i:i+n] for i in range(0, len(data), n)]


def shades(data):
    """Unpack one row of each bitplane, most significant pixel first."""
    bits = np.unpackbits(np.frombuffer(data, dtype=np.uint8)).reshape((-1, 8, 2, 8))
    return bits[:, :, 0] + 2 * bits[:, :, 1]


def colors(values):
    words = np.array(values, dtype=np.uint16).reshape((-1, 4, 1))
    return ((words >> [0, 5, 10] & 31) * 8).astype(np.uint8)


class Atlas:
    def __init__(self):
        self.data, self.maps, self.tiles, self.patches, self.bg = {}, [], [], [], {}
        self.bank = SYMBOLS["b_works_load"]
        assert self.bank == SYMBOLS["b_works_mark"]
        self.used = SYMBOLS[f"l__CODE_{self.bank}"]
        assert 0 < self.used <= 16384
        bank = ROM.read_bytes()[self.bank * 16384: self.bank * 16384 + self.used]
        with TemporaryDirectory() as out:
            subprocess.run(["node", "campaign/art/works.mjs", out, "--proof"], cwd=MINE, check=True)
            generated = Path(out) / "works.c"
            self.source = digest(generated)
            assert self.source == digest(BUILD / "works.c"), "Regenerate the linked works.c"
            code = generated.read_text()
            for kind, key, body in re.findall(r"static const (uint8_t|uint16_t|HousePatch) (\w+)\[\] = \{(.*?)\};", code, re.S):
                values = list(map(int, re.findall(r"\d+", body)))
                wide = kind == "uint16_t"
                binary = b"".join(i.to_bytes(2 if wide else 1, "little") for i in values)
                assert binary in bank, (key, self.bank)
                self.data[key] = values if wide else binary
            self.paper, self.glaze = colors(self.data["colors"]), colors(self.data["stains"])
            assert self.paper.shape == (8, 4, 3) and self.glaze.shape == (5, 4, 3)
            self.obj = shades(self.data["items"])
            assert len(self.obj) + 16 <= 128
            for view in range(5):
                self.register(view)
            self.compare_proofs(Path(out))
        self.check_paths()
        self.check_products()
        self.budget = self.check_poses()

    def register(self, view):
        data = self.data
        tiles = (data["doors"] if view else b"") + data[f"parts{view}"]
        count = len(tiles) // 16
        ids, attr = data[f"ids{view}"], data[f"inks{view}"]
        patches = chunks(data.get(f"cels{view}", b""), 5)
        assert 128 < count < 256 and len(ids) == len(attr) == 200
        assert max(ids) < count and max(attr) < 8
        assert len(patches) <= 24 and len({(x, y) for _, x, y, _, _ in patches}) == len(patches)
        assert bool(view) == bool(patches)
        for group, x, y, base, alt in patches:
            assert group in (1, 2) and x < 20 and y < 10
            assert ids[y*20+x] == base != alt and alt < count
        self.tiles.append(tiles)
        self.patches.append(patches)
        ramp = np.frombuffer(attr, np.uint8)
        self.maps.append(set())
        for phase in range(4 if view else 1):
            slots = bytearray(ids)
            for group, x, y, _, alt in patches:
                if phase & group:
                    slots[y*20+x] = alt
            self.maps[-1].add(bytes(slots))
            pixels = shades(tiles)[list(slots)]
            rgb = self.paper[ramp[:, None, None], pixels]
            self.bg[view, phase] = rgb.reshape(10, 20, 8, 8, 3).transpose(0, 2, 1, 3, 4).reshape(80, 160, 3)
        assert len(self.maps[-1]) == (4 if view else 1)

    def objects(self, view, focus, flags, pose):
        data = self.data
        receipt = view and focus == 2
        if not view:
            locks = chunks(data["locks"], 4)
            start, size = data["starts"][focus], data["sizes"][focus]
            raw = b"".join(lock for i, lock in enumerate(locks) if flags >> i & 1)
            raw += data["routes"][4*start:4*(start+size)]
        else:
            raw = b""
            if focus < 2:
                raw = chunks(data["sights"], 16)[focus]
            elif receipt:
                if pose < 10:
                    raw = chunks(data["shower"], 24)[pose]
                product = bytearray(chunks(data["batches"], 36)[view-1])
                product[::4] = bytes(y + 44 - 4 * pose for y in product[::4])
                raw += product
            for side in range(2):
                if flags >> side & 1:
                    raw += chunks(data["fittings"], 20)[(view-1)*2 + side]
        phase = (pose >> 2) & 1 if receipt else pose
        entries = bytearray(raw)
        if phase:
            for i in range(3, len(entries), 4):
                if entries[i] & 7 == 3:
                    entries[i] += 1
        return bytes(entries)

    def picture(self, view, mask, objects):
        image = self.bg[view, mask].copy()
        for y, x, tile, attr in reversed(chunks(objects, 4)):
            assert 16 <= y <= 88 and 8 <= x <= 160 and 16 <= tile < 16 + len(self.obj)
            assert attr & ~0x67 == 0 and 3 <= attr & 7 <= 7
            ink = self.obj[tile-16]
            if attr & 32:
                ink = ink[:, ::-1]
            if attr & 64:
                ink = ink[::-1]
            cell = image[y-16:y-8, x-8:x]
            cell[ink > 0] = self.glaze[(attr & 7) - 3, ink[ink > 0]]
        return image

    def compare_proofs(self, folder):
        def check(name, cases, width):
            with Image.open(folder / (name + ".ppm")) as sheet:
                assert sheet.size == (160 * width, 80 * len(cases) // width)
                for i, (view, focus, flags, pose) in enumerate(cases):
                    x, y = i % width * 160, i // width * 80
                    proof = sheet.crop((x, y, x+160, y+80))
                    obj = self.objects(view, focus, flags, pose)
                    assert self.picture(view, 0, obj).tobytes() == proof.tobytes(), (name, i)

        check("flow", [(0, i, 96, 0) for i in range(7)] + [(0, 6, 0, 1)], 2)
        check("fitted", [(v, side, 1+side*2, 0) for v in range(1, 5) for side in range(2)], 2)
        check("receipt", [(v, 2, 3, t) for v in range(1, 5) for t in (1, 4, 7, 10)], 4)

    def check_products(self):
        # The four moving products should carry the exact diagrams stamped
        # in their sight glasses. Check opaque shades within each bezel.
        cells = shades(self.tiles[0])[list(self.data["ids0"])]
        diagram = cells.reshape(10, 20, 8, 8).transpose(0, 2, 1, 3).reshape(80, 160)
        dy, dx = np.indices((16, 16)) - 8
        for view, (x, y) in enumerate(CENTERS[3:], 1):
            obj = self.objects(view, 2, 0, 10)
            assert len(obj) == 9 * 4
            badge = np.zeros((24, 24), np.uint8)
            for v, u, tile, attr in chunks(obj, 4):
                assert attr < 8
                u, v = u - 76, v - 20
                badge[v:v+8, u:u+8] = self.obj[tile-16]
            icon = diagram[y-8:y+8, x-8:x+8]
            visible = (icon > 0) & (dx**2 + dy**2 <= 64)
            assert visible.sum() > 20
            assert np.array_equal(icon[visible], badge[3:19, 3:19][visible])

    def check_poses(self):
        # Include all four fitting states, all receipt steps, and a stress
        # case with every padlock visible. Reserve five slots for the menu.
        chart = [(0, i, locks, phase) for i in range(7)
                 for locks in (0, 64, 96, 127) for phase in range(2)]
        wards = [(v, f, bits, n) for v in range(1, 5) for f in range(4)
                 for bits in range(4) for n in range(11 if f == 2 else 2)]
        used = peak = 0
        for case in chart + wards:
            obj = self.objects(*case)
            self.picture(case[0], 0, obj)
            counts = np.zeros(80, np.uint8)
            for y in obj[::4]:
                counts[y-16:y-8] += 1
            peak = max(peak, int(counts.max()))
            used = max(used, len(obj)//4)
            assert peak <= 10 and used <= 35, case
        return dict(cases=len(chart + wards), objects=used, peak_per_line=peak)

    def check_paths(self):
        recipes = (MINE / "campaign/trade.c").read_text().split("recipe[WARDS][2]")[1].split("};")[0]
        inputs = re.findall(r"\{(\w+),\s*(\w+)\}", recipes)
        assert {(E[name], i) for i, pair in enumerate(inputs, 3) for name in pair} == set(FEEDS)
        for focus, (x, y) in enumerate(CENTERS):
            active = {edge for edge in FEEDS if edge[int(focus >= 3)] == focus}
            for pose in range(2):
                obj = self.objects(0, focus, 0, pose)
                assert [(b-8, a-16) for a, b, _, _ in chunks(obj[:16], 4)] == [
                    (x-14, y-10), (x+6, y-10), (x-14, y+2), (x+6, y+2)]
                image = self.picture(0, 0, obj)
                bright = {key for key, (u, v) in FEEDS.items() if image[v, u, 1] > image[v, u, 0]}
                assert bright == active, (focus, active, bright)


def rgb_hash(image):
    return sha256(image).hexdigest()


class Gallery(Run):
    def inspect(self, tag, view, focus, flags):
        self.check("RECIPES" if not view else "SOCKET" if focus < 2 else "MILL")
        assert self.u("ref") == (view-1 if view else focus)
        assert self.u("start") == 10 and self.u("art") == E["I_SOCKET" if view else "I_PIPES"]
        if view:
            assert self.u("cursor") == focus if focus < 2 else bool(self.u("mark")) == (focus == 2)
        a = self.atlas
        count = self.m[self.v+intro.PATCHES]
        assert count == len(a.patches[view])
        assert not count or bytes(self.m[self.v+320:self.v+320+5*count]) == b"".join(a.patches[view])
        # The positive half of signed tile space starts at $9000.
        bg = bytes(self.m[0, 0x9000:0x9800] + self.m[0, 0x8800:0x9000])
        assert bg.startswith(a.tiles[view])
        items = a.data["items"]
        assert bytes(self.m[0, 0x8100:0x8100+len(items)]) == items
        assert self.window(1) == a.data[f"inks{view}"]
        # The CPU can be halfway through writing the next group at VBlank.
        # Check the allowed IDs per cell here, then the complete LCD below.
        assert all(tile in choices for tile, choices in zip(self.window(0), zip(*a.maps[view])))

        receipt = bool(view and focus == 2)
        states = {}
        for n in range(11 if receipt else 2):
            states.setdefault(a.objects(view, focus, flags, n), n)
        expected = {}
        for obj, pose in states.items():
            for mask in range(4 if view else 1):
                image = a.picture(view, mask, obj)
                expected[rgb_hash(image.tobytes())] = mask, pose
        seen, motion, trace = set(), set(), []
        start = self.p.frame_count
        peak = total = 0
        for index in range(56 if receipt else 37):
            if index:
                self.advance(1)
            assert self.m[0xff40] & 0x86 == 0x82 and self.m[0xff4a] == 0
            slots = chunks(bytes(self.m[0xfe00:0xfea0]), 4)
            assert not any(8 < o[0] < 96 for o in slots[:5])
            assert not any(96 <= o[0] < 160 for o in slots[5:])
            entries = [o for o in slots if 8 < o[0] < 160]
            # A hidden X still consumes a hardware slot on its scanline.
            total = max(total, len(entries))
            peak = max(peak, max(sum(o[0]-16 <= j < o[0]-8 for o in entries) for j in range(144)))
            assert total <= 40 and peak <= 10
            drawn = b"".join(o for o in entries if o[0] < 96)
            assert drawn in states, (tag, self.p.frame_count, "OAM", drawn)
            # OAM and the window may already be preparing the next scanout.
            # Every displayed pixel must still form a complete animation cel.
            picture = self.p.screen.image.convert("RGB").crop((0, 0, 160, 80))
            key = rgb_hash(picture.tobytes())
            assert key in expected, (tag, self.p.frame_count, "LCD", key)
            mask, pose = expected[key]
            seen.add(mask)
            if pose not in motion:
                if receipt and pose in (1, 5, 10):
                    self.capture(f"{tag}-{pose:02d}")
                elif not receipt and not motion:
                    self.capture(tag)
                motion.add(pose)
            if not trace or trace[-1][1:] != [mask, pose]:
                trace.append([index, mask, pose])
        assert seen == set(range(4 if view else 1)), (tag, seen)
        if receipt:
            assert all(b[2] >= a[2] for a, b in zip(trace, trace[1:]))
            assert motion.issuperset(range(1, 11)) and trace[-1][-1] == 10, (tag, trace)
        else:
            assert len(motion) == len(states), (tag, motion)
        self.views[tag] = dict(start=start, end=self.p.frame_count, view=view, focus=focus, flags=flags,
                               patches=count, objects=total, peak_per_line=peak, changes=trace)

    def window(self, bank):
        raw = bytes(self.m[bank, 0x9c00:0x9d40])
        return b"".join(row[:20] for row in chunks(raw, 32))

    def run(self, atlas):
        self.atlas, self.views = atlas, {}
        self.launch()
        self.nav("WORKS")
        self.act("WITHDRAW")
        self.shifts(earn=80)
        self.travel(E["CITY"])
        self.district(6)
        for rank, locks in enumerate((96, 64, 0)):
            if rank:
                self.act("STUDY")
            assert self.r("research") == rank
            self.nav("RECIPES")
            if rank == 0:
                path = [(None, 3), ("left", 0), ("down", 1), ("down", 2),
                        ("right", 4), ("right", 6), ("left", 5)]
            else:
                path = [("right", 5), ("right", 6)]
            for button, good in path:
                if button:
                    self.key(button, "RECIPES")
                assert self.lines()[10] == GOODS[good]
                self.inspect(f"rank-{rank}-{GOODS[good].lower()}", 0, good, locks)
            self.back("LAB")
            assert not any(8 < y < 160 for y in self.m[0xfe14:0xfea0:4])
        self.shifts(earn=155)
        self.district(4)
        for good, count in enumerate((3, 4, 2)):
            self.nav("GOOD", good)
            for _ in range(max(0, count-self.r("inventory", good))):
                self.act("BUY_GOOD", good)
            self.back("MARKET")
        for ward in range(4):
            self.district(ward)
            self.nav("MILL", ward)
            view = ward + 1
            self.inspect(f"front-{view}", view, 3, 0)
            self.nav("SOCKET", ward)
            self.inspect(f"left-{view}", view, 0, 0)
            self.key("down", "SOCKET")
            self.inspect(f"right-{view}", view, 1, 0)
            self.back("MILL")
            self.act("MAKE", ward)
            self.inspect(f"receipt-{view}", view, 2, 0)
            if ward < 2:
                self.act("MAKE", ward)
        self.district(0)
        self.shifts(earn=68)
        self.commission(E["DISTRICT"])
        self.nav("MILL", 0)
        self.nav("SOCKET", 0)
        for side in range(2):
            self.act("FIT", side)
            self.inspect(f"installed-{side+1}", 1, side, (1 << (side+1))-1)


def qualify(folder: Path):
    before = digest(ROM), digest(ROM.with_suffix(".noi"))
    atlas = Atlas()
    t = Gallery(folder)
    try:
        t.run(atlas)
    finally:
        result, _ = t.stop()
    assert before == (digest(ROM), digest(ROM.with_suffix(".noi")))
    result.update(passed=True, pyboy=version("pyboy"), seed="51A7", loan=2,
                  rom_sha256=before[0], symbols_sha256=before[1], probe_sha256=digest(Path(__file__)),
                  art_sha256=digest(MINE / "campaign/art/works.mjs"), generated_sha256=atlas.source,
                  method="Node proof and packed ROM comparison followed by a cold pad-only LCD replay.",
                  bank=atlas.bank, bank_bytes=atlas.used, bg_patterns=[len(v)//16 for v in atlas.tiles],
                  object_patterns=len(atlas.obj), pose_budget=atlas.budget,
                  trace_fields=["offset", "mask", "pose"],
                  views=t.views, verified_frames=sum(v["end"] - v["start"] + 1 for v in t.views.values()))
    return result


if __name__ == "__main__":
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else BUILD / "foundry-art"
    report = qualify(output)
    (output / "graphics.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", len(report["views"]), "views,", report["verified_frames"], "LCD frames")
