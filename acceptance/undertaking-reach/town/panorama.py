"""ONO-110. Verify seamless street and atlas pans on every emulated frame.

One ordinary controller route crosses the whole region, buys frontage
by the Council, lights it, and takes the bridge. Read-only OAM samples
exclude moving objects from the comparison of the two background plates.
"""
import json
import sys
from argparse import ArgumentParser
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from playtest import ATLAS, BUILD, E, ROM, Run, digest, intro

B4, B5, C4, C5, C6, F7 = 16, 17, 29, 30, 31, 71
MINT = (144, 248, 200)


class Survey(Run):
    frames = None

    def advance(self, count):
        if self.frames is None:
            return super().advance(count)
        for _ in range(count):
            # PyBoy exposes the OAM for the upcoming scan at a frame
            # boundary. Save its footprint before the LCD is painted.
            oam = self.m[0xfe00:0xfea0]
            super().advance(1)
            picture = self.p.screen.image.crop((0, 0, 160, 112)).convert("RGB")
            self.frames.append((picture, oam))
            self.oam()

    def move(self, key, counts):
        """A pan may spend frames preparing the plate. None may show a seam."""
        self.frames = []
        self.advance(1)
        self.key(key, self.page)
        samples, self.frames = self.frames, None
        mask = Image.new("1", (160, 112))
        pen = ImageDraw.Draw(mask)
        if self.page == "WORLD":
            # Only the three locator digits change on a stationary atlas.
            pen.rectangle((8, 0, 31, 7), fill=1)
        for _, oam in samples:
            for y, x in zip(oam[0::4], oam[1::4]):
                if 8 < y < 128 and 0 < x < 168:
                    pen.rectangle((x-8, y-16, x-1, y-9), fill=1)
        exposed = mask.histogram()[0]
        assert exposed > 160*112*2//3
        counts["min_pixels"] = min(counts["min_pixels"], exposed)
        seen = []
        for picture, _ in samples:
            background = picture.copy()
            background.paste((0, 0, 0), (0, 0, 160, 112), mask)
            data = background.tobytes()
            if not seen or seen[-1] != data:
                seen.append(data)
        if len(seen) > 2:
            for i, (picture, _) in enumerate(samples):
                picture.save(self.out / f"split-{self.page}-{i}.png")
            raise AssertionError(("Partial redraw", self.page, self.buttons[-1], len(seen)))
        counts["moves"] += 1
        counts["frames"] += len(samples)
        counts["pans"] += len(seen) == 2

    def sweep(self, route):
        counts = dict(moves=0, frames=0, pans=0, min_pixels=160*112)
        turn = self.r("turn")
        for key in route:
            self.move(key, counts)
        assert self.r("turn") == turn
        return counts


def take(t, cell):
    t.point(cell, True)
    t.key("a", "BLOCK")
    t.act("BLOCK", cell)
    t.back("TOWN")
    assert t.r("blocks", cell//8) & (1 << (cell%8))


def qualify(folder, rom=ROM, trace=False):
    before = digest(rom)
    t = Survey(folder, rom=rom, trace=trace)
    t.launch(2, seed=0x51a7)
    t.nav("WORKS")
    if t.state(intro.CASH) > 24:
        t.act("WITHDRAW")
    t.shifts(5, earn=150)
    t.desk()
    t.nav("WORLD")
    corner = ATLAS.index((0, 0))
    t.point(corner)
    region = t.sweep(["right"]*16 + ["down"]*12 + ["left"]*16 + ["up"]*12)
    assert t.r("focus") == corner and region["pans"] >= 40, region
    city = t.r("posts", E["CITY"])
    t.point(city)
    t.key("a", "RIDE")
    t.act("TRAVEL", city)
    t.check("TOWN")
    assert t.u("city") == F7 and not t.u("overlay")
    t.capture("exchange")
    t.overlay()
    t.capture("plan")
    t.overlay()

    t.obtain(E["CINDER"])
    t.district(0)
    t.commission(5)
    t.here()
    assert t.address(0) == C4 and t.address(5) == B5
    take(t, C5)
    take(t, B4)
    t.key("a", "BLOCK")
    t.act("IMPROVE", B4)
    t.back("TOWN")
    t.point(B5, True)
    t.capture("council")
    t.overlay()
    # The star over B5 must exactly match the map's own privilege key.
    # Move the sights off the star before checking all 64 colour samples.
    t.point(F7, True)
    image = t.p.screen.image
    star = image.crop((40, 16, 48, 24))
    assert len(star.getcolors()) == 4
    assert star.tobytes() == image.crop((120, 80, 128, 88)).tobytes()
    t.capture("privilege")
    t.overlay()

    t.district(2)
    t.commission(7)
    t.here()
    take(t, C6)
    t.capture("bridge")
    # C4, C5 and the new bridge C6 share one outer outline. The two
    # weirs must carry it over the water. No line between House lots.
    pixels = t.p.screen.image.convert("RGB")
    for point in [(20, 56), (91, 56), (80, 44), (80, 67)]:
        assert pixels.getpixel(point) == MINT, point
    for point in [(44, 56), (68, 56)]:
        assert pixels.getpixel(point) != MINT, point
    t.overlay()
    t.capture("bridge-plan")
    t.overlay()
    t.point(0, True)
    route = []
    for row in range(11):
        if row:
            route.append("down")
        route.extend(["left" if row & 1 else "right"] * 12)
    town = t.sweep(route)
    assert t.u("city") == 142 and town["pans"] == 11*6 + 6, town
    replay, _ = t.stop()
    assert before == digest(rom)
    return dict(rom_sha256=before, seed="51A7", region=region, town=town, replay=replay)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable Python assertions to run the LCD checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=BUILD/"playtest/panorama")
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--trace", action="store_true")
    args = parser.parse_args()
    result = qualify(args.out, args.rom, args.trace)
    (args.out/"panorama.json").write_text(json.dumps(result, indent=2)+"\n")
    print("PASS panoramas", result["rom_sha256"], result["region"], result["town"])
