"""Pixel expectations for the revised native Codex and journal Manual."""

from hashlib import sha256
import json
import subprocess

import numpy as np
from PIL import Image, ImageChops

CLOCK = (136, 0, 160, 24)
PORTRAITS = {"BANK": "director", "CLUB": "broker", "RIDER": "rider", "MASTER": "master"}


def reference_data(mine):
    """Read canonical art patterns independent of the emulator or linked ROM."""
    script = """
      import { restored } from './campaign/art/restored/restored.mjs';
      import { shiftFace, numerals } from './campaign/hours/dial.mjs';
      const subjects = JSON.parse(process.argv[1]);
      const portraits = Object.fromEntries(
        Object.entries(subjects).map(([tag, source]) => [tag, restored(source)])
      );
      console.log(JSON.stringify({portraits, faces: [0, 1, 2, 3].map(shiftFace), numerals}));
    """
    args = ["node", "--input-type=module", "-e", script, json.dumps(PORTRAITS)]
    return json.loads(subprocess.check_output(args, cwd=mine))


def art_frames(source, masks):
    from validation import rgb, scan, unpack

    base = np.array(source["map"])
    attrs = np.array(source["attributes"])
    base += (attrs & 8) << 5
    colors = rgb(source["palette"])
    patterns = unpack(source["tiles"])
    assert source["rows"] == 10 and len(base) == 200
    assert len(patterns) <= 216 and len(source["patches"]) <= 24
    result = {}
    for mask in masks:
        ids = base.copy()
        for group, x, y, before, after in source["patches"]:
            if mask & group:
                assert ids[y * 20 + x] == before, (mask, x, y)
                ids[y * 20 + x] = after
        tiles = [colors[attr & 7, scan(patterns[tile], attr)] for tile, attr in zip(ids, attrs)]
        image = np.asarray(tiles).reshape(10, 20, 8, 8, 3).transpose(0, 2, 1, 3, 4)
        result.setdefault(image.tobytes(), mask)
    return result


class ClockEdition:
    def __init__(self, mine, atlas_type):
        from pages_test import BRASS

        self.atlas = atlas_type()
        data = reference_data(mine)
        self.faces, self.numerals = data["faces"], data["numerals"]
        self.brass = BRASS
        for tag, source in data["portraits"].items():
            # Group 2 is environmental lighting on these restored portraits.
            masks = range(8) if tag == "MASTER" else range(4)
            self.atlas.stills[tag] = art_frames(source, masks)
        self.dial = None
        self.reader_frames = {"title": 0, "journal": 0}
        self.manual_frames = []

    def check_clock(self, run, image):
        from playtest import TABLE

        for row in range(3):
            address = 0x9C00 + row * 32 + 17
            assert run.m[0, address:address + 3] == list(range(78 + row * 3, 81 + row * 3)), run.dump()
            assert run.m[1, address:address + 3] == [0x88] * 3, run.dump()
        base = run.s["_realm"] + TABLE["Realm"]["hours"][0]
        shift = run.r("turn")
        quarter = run.read("Hours", base, "quarter")
        assert 0 <= quarter < 4, (shift, quarter, run.dump())
        face = np.array(self.faces[quarter], dtype=np.uint8)
        digits = str(shift)
        for i, digit in enumerate(digits):
            x = 12 - 2 * len(digits) + 4 * i
            for y, row in enumerate(self.numerals[int(digit)], 17):
                for col in range(3):
                    if row & (4 >> col):
                        face[y, x + col] = 3
        colors = np.array([tuple(color) for color in self.brass], dtype=np.uint8)
        expected = colors[face].tobytes()
        assert image.crop(CLOCK).tobytes() == expected, (run.page, shift, quarter, run.dump())
        return {"shift": shift, "quarter": quarter, "sha256": sha256(expected).hexdigest()}

    def observe_reader(self, run, from_title):
        kind = "title" if from_title else "journal"
        self.reader_frames[kind] += 1
        if from_title:
            self.dial = None
            for row in range(3):
                address = 0x9C00 + row * 32 + 17
                assert bytes(run.m[0, address:address + 3]) != bytes(range(78 + row * 3, 81 + row * 3))
        else:
            self.dial = self.check_clock(run, run.p.screen.image.convert("RGB"))

    def check(self, image, art, plate, icons, focus, aside, memory):
        if not self.dial or not art or art == "NONE":
            return self.atlas.check(image, art, plate, icons, focus, aside, memory)
        # The dial was checked at this same frame. Check every remaining
        # art pixel against one complete legal cel, then retain the original
        # specimen and hardware-OAM check on the unmodified screenshot.
        width, rows = 160, self.atlas.sources[art]["rows"] * 8
        image = image.convert("RGB")
        remaining = image.crop((0, 0, CLOCK[0], CLOCK[3])).tobytes()
        remainder = image.crop((0, CLOCK[3], width, rows)).tobytes()
        masks = []
        for pixels, mask in self.atlas.stills[art].items():
            cel = Image.frombytes("RGB", (width, rows), pixels)
            if (cel.crop((0, 0, CLOCK[0], CLOCK[3])).tobytes() == remaining
                    and cel.crop((0, CLOCK[3], width, rows)).tobytes() == remainder):
                masks.append(mask)
        assert masks, (art, "art outside the clock", self.dial)
        result = self.atlas.check(image, "NONE", plate, icons, focus, aside, memory)
        return dict(result, art=art, mask=masks[0], dial=self.dial)

    def manual(self, run, image, leaf, baseline_dir):
        from crawl import ARROW, cut
        from pages_test import WIDTH

        raw = sha256(image.tobytes()).hexdigest()
        if run.out == baseline_dir:
            return raw

        dial = self.check_clock(run, image)
        footer = "A Read  B Back  U/D Read"
        assert run.lines()[17] == footer, run.dump()
        assert run.u("cursor") == 0 and run.u("choices") == 10, run.dump()
        with Image.open(baseline_dir / f"manual-{leaf + 1}.png") as reference:
            expected = reference.convert("RGB")
        baseline = sha256(expected.tobytes()).hexdigest()
        background, etch, gold, paper = [tuple(color) for color in self.brass]

        # The clock narrows the centered heading to 134 px. The other
        # journal lettering and the complete scroll rail must still match.
        expected.paste(background, (0, 8, 160, 16))
        heading = "CODEX INDEX"
        width = sum(WIDTH[ord(c) - 32] for c in heading) - 1
        edge = 133
        x = (edge + 1 - width) // 2
        for i in range(2, x - 5):
            tone = gold if 4 < i < 10 else etch
            expected.putpixel((i, 11), tone)
            expected.putpixel((edge - i, 11), tone)
        for tip in (x - 4, edge - x + 4):
            for dx, dy in ((0, 2), (-1, 3), (1, 3), (0, 4)):
                expected.putpixel((tip + dx, 8 + dy), gold)
        expected.paste(Image.frombytes("RGB", (width, 8), cut(heading, width, 2)), (x, 8))

        # Ten selectable rows use the new diamond and the same OAM arrow.
        arrow = Image.frombytes("RGB", (8, 8), ARROW)
        for i in range(10):
            row = run.u("row", i)
            assert row == 4 + i, run.dump()
            y = row * 8
            expected.paste(background, (3, y, 11, y + 8))
            if i == 0:
                for a in range(8):
                    for b in range(8):
                        color = arrow.getpixel((a, b))
                        if color != background:
                            expected.putpixel((3 + a, y + b), color)
                expected.putpixel((10, y + 3), gold)
                expected.putpixel((10, y + 4), gold)
            else:
                for px, py, tone in ((5, 3, etch), (6, 2, gold), (7, 3, paper),
                                     (6, 4, gold), (8, 3, etch)):
                    expected.putpixel((px, y + py), tone)

        # The journal rail now begins below the clock. Its handle still
        # occupies one proportional sixteenth of the known index.
        first, bottom, leaves = 24, 136, 16
        head = first + (bottom - first) * leaf // leaves
        foot = first + (bottom - first) * (leaf + 1) // leaves
        assert tuple(run.u(field) for field in ("first_row", "scroll", "marker", "leaves")) == (
            first, head, foot, leaves), run.dump()
        for y in range(first, bottom):
            if head <= y < foot:
                middle, sides = paper, gold if head < y < foot - 1 else background
            else:
                middle, sides = etch, etch if y in (first, bottom - 1) else background
            for x, tone in ((156, sides), (157, middle), (158, sides)):
                expected.putpixel((x, y), tone)

        expected.paste(background, (0, 136, 160, 144))
        width = sum(WIDTH[ord(c) - 32] for c in footer) - 1
        expected.paste(Image.frombytes("RGB", (width, 8), cut(footer, width, 2)), ((160 - width) // 2, 136))
        expected.paste(image.crop(CLOCK), CLOCK)
        difference = ImageChops.difference(image, expected)
        assert difference.getbbox() is None, (leaf, difference.getbbox(), run.dump())
        self.manual_frames.append({"leaf": leaf, "sha256": raw, "footer": footer, "clock": dial})
        return baseline

    def witness(self):
        return {"reader_frames": self.reader_frames, "restored_plates": list(PORTRAITS),
                "manual_frames": self.manual_frames}
