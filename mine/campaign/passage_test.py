#!/usr/bin/env python3
"""Qualify the coach, railway and journal engravings on the running cartridge."""
import hashlib
import json
import re
import sys
from importlib.metadata import version
from pathlib import Path

from PIL import Image

if __package__:
    from .playtest import BUILD, E, ROM, ROOT, Run, digest, distance as hex_distance, intro
else:
    from playtest import BUILD, E, ROM, ROOT, Run, digest, distance as hex_distance, intro


def pixels(image):
    assert image.size == (160, 144)
    return hashlib.sha256(image.convert("RGB").tobytes()).hexdigest()


def reference(plate, caption):
    """Independent LCD comparator. Only the emulator writes the PNGs."""
    def numbers(path, name):
        body = path.read_text().split(name + " = {", 1)[1].split("};", 1)[0]
        return list(map(int, re.findall(r"\d+", body)))

    art = ROOT / "crossing.inc"
    inks = numbers(art, f"passage_{plate}_inks[30]")
    tiles = numbers(art, f"passage_{plate}[480]")
    colors = numbers(art, "passage_palettes[20]")
    assert len(tiles) == 480 and len(inks) == 30 and all(3 <= p <= 7 for p in inks)
    lcd = Image.new("RGB", (160, 144), (16, 8, 32))
    oam = bytearray()
    for i, palette in enumerate(inks):
        x, y = 40 + i % 10 * 8, 52 + i // 10 * 8
        oam.extend((y + 16, x + 8, 16 + i, palette))
        for dy in range(8):
            start = i * 16 + dy * 2
            lo, hi = tiles[start:start + 2]
            for dx in range(8):
                mask = 128 >> dx
                ink = int(bool(lo & mask)) + 2 * bool(hi & mask)
                if ink:
                    rgb = colors[(palette - 3) * 4 + ink]
                    lcd.putpixel((x + dx, y + dy), tuple((rgb >> bit & 31) * 8 for bit in (0, 5, 10)))

    # Use only unshifted glyphs. The ROM composes its caption from rotated
    # glyphs, which cross tile boundaries at arbitrary pixel offsets.
    font = BUILD / "face.h"
    widths = numbers(font, "advance[]")
    rows = numbers(font, "face[][8][8]")
    glyphs = [ord(c) - 32 for c in caption]
    width = sum(widths[i] for i in glyphs) - 1
    assert 0 < width <= 80
    left = (80 - width) // 2
    if left >= 7:
        for x in (42, 117):
            lcd.putpixel((x, 88), (248, 184, 104))
    x = 40 + left
    for i in glyphs:
        for y, bits in enumerate(rows[i * 64:i * 64 + 8], 84):
            for dx in range(8):
                if bits & (128 >> dx):
                    lcd.putpixel((x + dx, y), (248, 248, 208))
        x += widths[i]
    for i in range(10):
        oam.extend((100, 48 + i * 8, 46 + i, 0))
    return pixels(lcd), bytes(oam)


class Passage(Run):
    watching = None

    def advance(self, frames):
        for _ in range(frames):
            super().advance(1)
            if self.watching is None:
                continue
            # X-clipped objects still count toward the hardware line limit.
            obj = bytes(self.m[0xfe00:0xfea0])
            assert self.m[0xff40] & 0x86 == 0x82   # LCD and 8x8 objects
            lines = [0] * 144
            for y in obj[::4]:
                for row in range(max(0, y - 16), min(144, y - 8)):
                    lines[row] += 1
            count = sum(8 < y < 160 for y in obj[::4])
            peak = max(lines)
            assert count <= 40 and peak <= 10, (self.p.frame_count, count, peak)
            shown = pixels(self.p.screen.image)
            self.watching.append((shown, obj, count, peak))
            if shown == self.expected and self.label not in self.captures:
                self.capture(self.label)

    def card(self, label, caption, confirm, target, plate="book"):
        source = self.page
        assert (source == "RIDE") == (plate in ("coach", "train"))
        self.expected, oam = reference(plate, caption)
        self.label = label
        self.capture(label + "-before")
        before = pixels(self.p.screen.image)
        start = self.p.frame_count + 1
        self.watching = frames = []
        confirm()
        self.watching = None
        self.check(target)
        self.capture(label + "-after")
        after = pixels(self.p.screen.image)
        assert len({before, self.expected, after}) == 3 and not self.u("in_transit")

        # VBlank has already latched next frame's OAM when PyBoy returns
        # this frame's LCD. Demand a single clean cut at either end, with
        # every engraved pixel, letter and margin intact for the entire wait.
        images, objects, counts, peaks = zip(*frames)
        assert self.expected in images, (label, self.expected, sorted(set(images)))
        first, length = images.index(self.expected), images.count(self.expected)
        last = first + length - 1
        assert 0 < first < last < len(images) - 1
        assert all(v == before for v in images[:first]), label
        assert all(v == self.expected for v in images[first:last + 1]), label
        assert all(v == after for v in images[last + 1:]), label
        for i, obj in enumerate(objects):
            if first <= i + 1 <= last:
                assert obj == oam and counts[i] == 40 and peaks[i] == 10, (label, start + i)
            elif target == "TOWN" and i + 1 > last:
                # Four sights and up to one animated detail on each of the
                # 7 × 5 visible blocks. Even the first frame at the platform
                # must have the complete new OAM, with no travelling sprites left behind.
                assert obj == objects[-1] and 4 <= counts[i] <= 39, (label, start + i)
            else:
                assert counts[i] <= 14, (label, start + i)
        return dict(label=label, caption=caption, plate=plate, source=source, target=target,
                    first=start + first, last=start + last, lcd_frames=length,
                    objects=max(counts), objects_per_line=max(peaks), rgb_sha256=self.expected)

    def ledger(self):
        state = {key: self.r(key) for key in ("seed", "turn", "cash", "receipts", "expenses",
                                             "active", "where", "home", "debt", "rng")}
        state.update(owned=[i for i in range(E["TITLES"]) if self.lease(i, "owned")],
                     pit_cash=self.state(intro.CASH), tick=self.state(intro.CLOCK),
                     sold=self.state(intro.SOLD), due=self.house(intro.DUE))
        return state

    def ride(self, label, place, name, target, cancel_first=False, express=False):
        before = self.ledger()
        goal = self.r("posts", place)
        self.desk()
        self.nav("WORLD")
        self.point(goal)
        self.key("a", "RIDE")
        if cancel_first:
            self.watching = frames = []
            self.expected = None
            self.key("b", "WORLD")
            self.watching = None
            assert all(n <= 14 for _, _, n, _ in frames) and self.ledger() == before
            self.key("a", "RIDE")
        # Axial distance on this deed, without the freight yard discount.
        distance = hex_distance(before["home"], goal)
        shifts = 1 if express else (distance + 1) // 2
        service = "Train" if express else "Road"
        hint = "A through train." if express else "Every holding keeps working."
        arrival = before["turn"] + shifts
        lines = self.lines()
        assert lines[5] == name and E["DEPOT_YARD"] not in before["owned"]
        assert lines[8:11] == [f"Distance   {distance} hex" + ("es" if distance > 1 else "") + f"   {service}",
                               f"Trip   {shifts} shift" + ("s" if shifts > 1 else "") + f"    Arrive {arrival}",
                               hint], (distance, shifts, arrival, lines)
        result = self.card(label, name, lambda: self.act("TRAVEL", goal), target,
                           "train" if express else "coach")
        after = self.ledger()
        assert after["where"] == place and after["home"] == goal and after["turn"] == arrival
        if target == "MINE":
            assert after["active"] == place and place in after["owned"]
        assert after["expenses"] == before["expenses"] and after["owned"] == before["owned"]
        assert after["cash"] - before["cash"] == after["receipts"] - before["receipts"]
        result.update(before=before, after=after, shifts=shifts, distance=distance, cancel_first=cancel_first)
        return result


def qualify(folder: Path):
    hashes = digest(ROM), digest(ROM.with_suffix(".noi"))
    t = Passage(folder / "outbound")
    try:
        t.launch()
        t.nav("WORKS")
        t.act("WITHDRAW")
        t.shifts(earn=58)
        cards = [t.ride("lease", E["RED_PIT"], "Red Abbey", "LAND", cancel_first=True)]
        t.commission(E["RED_PIT"])
        cards.append(t.ride("city", E["CITY"], "Saint Orra", "TOWN"))
        cards.append(t.ride("second", E["RED_PIT"], "Red Abbey", "MINE"))
        cards.append(t.ride("far", E["DEEP_PIT"], "Orphan Hill", "LAND"))
        road = t.ride("home", E["HOME_PIT"], "Nine Bells", "MINE")
        cards.append(road)
        saved = t.ledger()
        assert {c["shifts"] for c in cards} == {1, 2}
        assert saved["owned"] == [0, 1] and saved["expenses"] == 53
        t.key("start", "GUIDE")
        cards.append(t.card("signing", "Signing", lambda: t.pick("OP_SAVE"), "FILE"))
        assert t.lines()[5] == "SIGNED AND SEALED" and t.ledger() == saved
        t.back("GUIDE")
        t.back("MINE")
        assert t.ledger() == saved

        # Lay track between the last two stops, then make the return trip
        # by train. It must halve the travel time and leave the save intact.
        t.desk()
        t.nav("WORLD")
        t.key("a", "RIDE")
        t.pick("OP_PLAN", E["HOME_PIT"], "WORLD")
        t.point(t.station(E["DEEP_PIT"]))
        t.key("a", "LINK")
        pair = t.u("ref")
        assert t.lines()[9] == "Train   none to 1 shift"
        assert not t.r("rail", pair >> 3) & (1 << (pair & 7))
        t.act("CONNECT", pair)
        assert t.r("rail", pair >> 3) & (1 << (pair & 7))
        assert t.r("turn") == saved["turn"] + 1
        trip = t.ride("express", E["DEEP_PIT"], "Orphan Hill", "LAND", express=True)
        assert trip["distance"] == road["distance"] and trip["shifts"] * 2 == road["shifts"]
        cards.append(trip)
    finally:
        outbound, ram = t.stop()

    assert len(ram) == 8192
    r = Passage(folder / "return", ram=ram)
    try:
        r.key("a", "RESUME")
        cards.append(r.card("reopening", "Reopening", lambda: r.pick("OP_LOAD"), "MINE"))
        assert r.r("ready") and r.ledger() == saved, (saved, r.ledger())
        assert not r.r("rail", pair >> 3) & (1 << (pair & 7))
        assert r.captures["reopening-after"]["sha256"] == t.captures["home-after"]["sha256"]
    finally:
        restored, _ = r.stop()
    assert hashes == (digest(ROM), digest(ROM.with_suffix(".noi")))
    return dict(rom_sha256=hashes[0], symbols_sha256=hashes[1], probe_sha256=digest(Path(__file__)),
                pyboy=version("pyboy"), passed=True, seed="51A7", loan=2,
                method="Two cold boots using pad input and the cartridge's 8192-byte battery save. "
                       "Every transition frame compared against the full 160 by 144 LCD and OAM.",
                cards=cards, saved=saved, battery_sha256=hashlib.sha256(ram).hexdigest(),
                outbound=outbound, restored=restored)


if __name__ == "__main__":
    assert __debug__, "The controller replay requires Python assertions"
    output = Path(sys.argv[1]) if len(sys.argv) > 1 else BUILD / "passages"
    evidence = qualify(output)
    (output / "passages.json").write_text(json.dumps(evidence, indent=2) + "\n")
    print("PASS", len(evidence["cards"]), "cards,", sum(c["lcd_frames"] for c in evidence["cards"]),
          "LCD frames,", output)
