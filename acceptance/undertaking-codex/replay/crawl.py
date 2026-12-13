"""ONO-095. A real-pad reader and exhaustive routes through the linked Field Codex."""
import argparse
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from importlib.metadata import version
import io
import json
import re
from pathlib import Path
import sys

from PIL import Image
from pyboy import PyBoy

PACKET = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PACKET.parents[1] / "mine/campaign"))
from playtest import BUILD, E, JOURNAL_VERSION, ROM, Run, digest, intro
from pages_test import WIDTH, FONT, BRASS

MANIFEST = BUILD / "codex.json"


def realm_record(t):
    # Include the entire first KiB when Reading lives above the House.
    # Earlier ROMs borrowed its final 64 bytes for the navigation trail.
    return t.m[2, t.s["_realm"]:min(t.s["_album"], t.s["_reading"])]


def write(path, data):
    path.write_text(json.dumps(data, indent=2) + "\n")


def light(rgb):
    def channel(c):
        v = c / 255
        return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
    return sum(w * channel(v) for w, v in zip((.2126, .7152, .0722), rgb))


def contrast(ink):
    return round((light(ink) + .05) / (light(BRASS[0]) + .05), 2)


@lru_cache(maxsize=4096)
def cut(text, width, ink):
    """Predict a tightly bounded text run from the unrotated House type."""
    assert 0 < len(text) <= 39 and 0 < width <= 150
    out = bytearray(BRASS[0] * width * 8)
    x = 0
    for ch in text:
        i = ord(ch) - 32
        assert 0 <= i < len(WIDTH) and WIDTH[i], (ch, text)
        for y, bits in enumerate(FONT[64*i:64*i+8]):
            for dx in range(8):
                if bits & (128 >> dx):
                    assert x + dx < width, (ch, text)
                    start = 3 * (y * width + x + dx)
                    out[start:start+3] = BRASS[ink]
        x += WIDTH[i]
    assert x - 1 == width, (text, width, x-1)
    return bytes(out)


def boxes(runs):
    for r in runs:
        x, y, w = r["x"], r["row"]*8, r["width"]
        assert 0 <= x < x+w <= 160 and 0 <= y <= 136 and w <= r["max"], r
        yield (x, y, x+w, y+8), cut(r["text"], w, r["ink"]), r


def house_arrow():
    """Decode the genuine two-plane pointer. A stale title glyph can also be bright."""
    src = (PACKET.parents[1] / "mine/house/screen.c").read_text()
    def table(name):
        body = src.split(name + "[] = {", 1)[1].split("};", 1)[0]
        return [int(s, 0) for s in re.findall(r"0x[0-9a-f]+|[0-9]+", body)]
    palette = [bytes((rgb >> shift & 31)*8 for shift in (0, 5, 10)) for rgb in table("enamel")]
    tile = table("marks")[16:32]
    assert len(tile) == 16 and palette[1] == BRASS[0]
    palette[0] = BRASS[0]  # Transparent pixels leave the page background in place.
    return b"".join(palette[((lo >> bit) & 1) + 2*((hi >> bit) & 1)]
                    for lo, hi in zip(tile[::2], tile[1::2]) for bit in range(7, -1, -1))


ARROW = house_arrow()


def assert_lettering(image, runs, focus):
    for box, expected, entry in boxes(runs):
        assert image.crop(box).tobytes() == expected, ("lettering", entry)
    rows = [r["row"] for r in runs if r["role"] in ("link", "item")]
    for i, row in enumerate(rows):
        window = image.crop((3, row*8, 11, row*8+8))
        lit = sum(n for n, rgb in window.getcolors() if light(rgb) > .65)
        assert bool(lit) == (focus == i), ("focus", row, i, focus, window.getcolors())
        if i == focus:
            assert window.tobytes() == ARROW, ("wrong pointer", row, window.getcolors())


class Reader:
    """Predict the next ID, leaf and cursor before sending an ordinary button.

    The selected WRAM bank, album and reading trail are observers only.
    No hooks, direct game calls, host text overlays or memory writes.
    """

    def __init__(self, run, manifest=MANIFEST, known=False, atlas=None):
        self.t, self.known, self.atlas = run, known, atlas
        self.trail, self.album = run.s["_reading"], run.s["_album"]
        data = manifest if isinstance(manifest, dict) else json.loads(Path(manifest).read_text())
        self.records = data["records"]
        self.ids = {r["key"]: r["id"] for r in self.records}
        assert [r["id"] for r in self.records] == list(range(len(self.ids)))
        assert self.ids["contents"] == 0 and self.ids["ranges"] == 1
        self.at = (0, 0, 0)
        self.history, self.moves, self.holds = [], [], []
        self.opened, self.edges, self.traced = set(), set(), {}
        self.checked, self.frames = 0, 0

    @property
    def record(self):
        return self.records[self.at[0]]

    @property
    def leaf(self):
        return self.record["pages"][self.at[1]]

    @property
    def runs(self):
        return (self.known and self.leaf.get("known")) or self.leaf["runs"]

    @property
    def targets(self):
        return self.leaf["targets"]

    @property
    def key(self):
        return self.record["key"]

    def ready(self):
        m = self.t.m
        return m[0xff70] & 7 == 2 and m[self.album] == E["PG_CODEX"] and m[self.album+6] == 1

    def observed(self):
        if self.ready():
            return tuple(self.t.m[self.trail:self.trail+4])
        return None

    def snapshot(self):
        t = self.t
        return dict(tick=t.state(intro.CLOCK), orders=t.state(intro.ORDERS), sold=t.state(intro.SOLD),
                    till=t.state(intro.CASH), **({} if self.title else {
                        k: t.r(k) for k in ("seed", "cash", "turn", "rng", "where", "active",
                                             "focus", "field_timer", "crisis", "clock", "debt")}))

    def verify(self, art=False):
        t = self.t
        assert self.observed() == (*self.at, len(self.history)), (self.at, self.observed())
        assert t.u("ref") == self.at[0] and t.u("cursor") == self.at[2]
        assert t.u("choices") == len(self.targets) and not t.u("invalid"), (self.at, self.targets)
        assert self.targets == [t.u("param", i) for i in range(len(self.targets))]
        image = t.p.screen.image.convert("RGB")
        assert image.size == (160, 144)
        assert_lettering(image, self.runs, self.at[2])
        self.checked += len(self.runs)
        self.opened.add(self.at[:2])
        if self.atlas and art:
            page = self.leaf
            return self.atlas.check(image, page["art"], page["plate"], page["icons"], self.at[2],
                                    page["aside"], memory=t.m)
        return None

    def expect(self, button):
        """Model bookmarks by a list of triples, independent of the ROM ring."""
        ident, page, cursor = self.at
        count, choices = len(self.record["pages"]), len(self.targets)
        if button == "b":
            self.at = self.history.pop()
        elif button == "select" or (button == "a" and choices):
            new = 0 if button == "select" else self.targets[cursor]
            dest = (new, 0, 0)
            if button == "a":
                self.edges.add(self.at)
            if dest != self.at:
                self.history.append(self.at)
                if len(self.history) > 16:
                    del self.history[1]
                self.at = dest
        elif button in ("left", "right") and count > 1:
            self.at = (ident, (page + (1 if button == "right" else -1)) % count, 0)
        elif button in ("down", "up") and choices:
            self.at = (ident, page, (cursor + (1 if button == "down" else -1)) % choices)

    def tick(self):
        t = self.t
        t.advance(1)
        t.oam()
        self.frames += 1
        rgb = t.p.screen.image.convert("RGB")
        assert any(a < b for a, b in rgb.getextrema()), ("flat LCD", t.p.frame_count, t.buttons[-4:])
        return rgb

    def send(self, button, hold=4):
        t = self.t
        for key in button.split("+"):
            t.buttons.append((t.p.frame_count, key))
            t.p.button(key, delay=hold)
            if hold != 4:
                self.holds.append([t.p.frame_count, key, hold])

    def press(self, button, hold=4, opening=False):
        t = self.t
        at = None if opening else self.at
        if not opening:
            self.expect(button)
        expected = (*self.at, len(self.history))
        frame = t.p.frame_count
        old = t.p.screen.image.convert("RGB").tobytes()
        hashes = []
        self.send(button, hold)
        feedback = settled = None
        for elapsed in range(1, 481):
            image = self.tick()
            raw = image.tobytes()
            hashes.append(hash(raw))
            if feedback is None and raw != old:
                feedback = elapsed
            if self.observed() == expected:
                if settled is None:
                    settled = elapsed
                if elapsed >= max(settled+3, hold+3) and not t.m[self.trail+5]:
                    break
            else:
                settled = None
        else:
            raise AssertionError(("reader timeout", frame, button, at, expected, self.observed(),
                                  t.m[0xff70], t.m[self.album:self.album+9], t.m[t.ui:t.ui+10]))
        try:
            self.verify()
        except AssertionError:
            image.save(t.out / "failure.png")
            raise
        self.moves.append(dict(frame=frame, button=button, origin=at, dest=self.at,
                               depth=len(self.history), changed=feedback, ready=settled,
                               displayed=hashes.index(hashes[-1])+1, elapsed=elapsed))
        return self.key

    def open(self):
        t = self.t
        self.title = t.m[t.ui+4] == 6 and t.house(intro.PAGE) == intro.FIELD
        if self.title:
            if not t.m[t.ui+9]:
                t.tap("down", duration=8)
            assert t.m[t.ui+9] == 1
        else:
            t.check("GUIDE")
            pos = t.seek("OP_CODEX")
            assert pos is not None
            for _ in range(t.u("choices")):
                if t.u("cursor") == pos:
                    break
                t.key("down", "GUIDE")
            self.guide = (t.u("leaf"), t.u("cursor"))
            assert self.guide[1] == pos
        if not self.title:
            self.realm = bytes(realm_record(t))
        self.before = self.snapshot()
        self.caller = t.p.screen.image.convert("RGB").tobytes()
        self.at = (0, 0, 0)
        self.history = []
        return self.press("a", opening=True)

    def exit(self, button="start"):
        t, n = self.t, self.t.p.frame_count
        assert button == "start" or (button == "b" and not self.history)
        self.send(button)
        for count in range(1, 481):
            image = self.tick()
            if self.title:
                done = t.m[t.ui+4] == 6 and image.tobytes() == self.caller
            else:
                done = t.settled() and t.page == "GUIDE" and self.guide == (t.u("leaf"), t.u("cursor"))
            if done:
                break
        else:
            raise AssertionError(("caller timeout", n, self.at, t.page, t.m[t.ui:t.ui+10]))
        for _ in range(5):
            self.tick()
        if self.title:
            assert t.m[t.ui+9] == 1 and t.p.screen.image.convert("RGB").tobytes() == self.caller
        else:
            t.check("GUIDE")
            assert self.guide == (t.u("leaf"), t.u("cursor"))
            assert self.realm == bytes(realm_record(t))
        assert self.before == self.snapshot(), (self.before, self.snapshot())
        self.moves.append(dict(frame=n, button=button, origin=self.at, dest=None,
                               depth=0, ready=count, elapsed=t.p.frame_count-n))
        return count

    def turn(self, leaf):
        count = len(self.record["pages"])
        assert 0 <= leaf < count
        delta = (leaf-self.at[1]) % count
        for _ in range(min(delta, count-delta)):
            self.press("right" if delta <= count//2 else "left")
        assert self.at[1] == leaf

    def focus(self, index):
        count = len(self.targets)
        assert 0 <= index < count
        delta = (index-self.at[2]) % count
        for _ in range(min(delta, count-delta)):
            self.press("down" if delta <= count//2 else "up")
        assert self.at[2] == index

    def choose(self, key):
        ident = self.ids[key]
        for j, p in enumerate(self.record["pages"]):
            if ident in p["targets"]:
                self.turn(j)
                self.focus(p["targets"].index(ident))
                assert self.press("a") == key
                return
        raise AssertionError((self.key, "no link to", key))

    def seek(self, key, leaf=0):
        if self.key != "contents":
            self.press("select")
        record = self.records[self.ids[key]]
        kind = record["kind"]
        if kind == "article":
            self.choose(record["home"])
        elif kind == "index":
            self.choose("ranges")
        if key != "contents":
            self.choose(key)
        self.turn(leaf)
        return self.at

    def capture(self, name=None):
        """A native settled screen, including exact visible labels and OAM proof."""
        name = name or f"{self.key}-{self.at[1]+1}"
        t = self.t
        t.capture(name)
        data = dict(key=self.key, id=self.at[0], leaf=self.at[1], focus=self.at[2],
                    depth=len(self.history), template=self.leaf["template"],
                    known=bool(self.known and self.leaf.get("known")), art=self.verify(art=True))
        self.traced[name] = data
        return data

    def coverage(self):
        pages = [(r, i, p) for r in self.records for i, p in enumerate(r["pages"])]
        all_leaves = {(r["id"], i) for r, i, _ in pages}
        all_edges = {(r["id"], i, j) for r, i, p in pages for j in range(len(p["targets"]))}
        assert self.opened == all_leaves, sorted(all_leaves-self.opened)
        assert self.edges == all_edges, sorted(all_edges-self.edges)
        assert {(s["id"], s["leaf"]) for s in self.traced.values()} == all_leaves
        leaves, links, templates = Counter(), Counter(), Counter()
        longest = {}
        for r, i, p in pages:
            leaves[r["kind"]] += 1
            templates[p["template"]] += 1
            links[r["kind"]] += len(p["targets"])
            for part in p["runs"]:
                role = part["role"]
                if role == "item":
                    for word in part["text"].split():
                        width = sum(WIDTH[ord(ch)-32] for ch in word)-1
                        if width > longest.get("word", {}).get("width", 0):
                            longest["word"] = dict(key=r["key"], leaf=i, text=word, width=width)
                if part["width"] > longest.get(role, {}).get("width", 0):
                    longest[role] = dict(key=r["key"], leaf=i, text=part["text"], width=part["width"])
        assert {"text", "article", "section", "portrait", "index", "specimen"} == templates.keys()
        assert min(contrast(BRASS[i]) for i in (2, 3)) >= 4.5
        return dict(records=Counter(r["kind"] for r in self.records), leaves=leaves, links=links,
                    pages=len(all_leaves), edges=len(all_edges), templates=templates, widest=longest,
                    contrast=dict(brass=contrast(BRASS[2]), paper=contrast(BRASS[3])))

    def walk(self):
        """Enumerate every ordered edge, including aliases. Backtrack after each one."""
        entered = set()

        def visit():
            ident, kind = self.at[0], self.record["kind"]
            assert ident not in entered
            entered.add(ident)
            for j in range(len(self.record["pages"])):
                if j:
                    self.press("right")
                assert self.at == (ident, j, 0)
                first = self.capture()
                if self.leaf["plate"] in ("THREATS", "DRILL"):
                    for _ in range(16):
                        self.tick()
                    other = self.capture(f"{self.key}-{j+1}-later")
                    assert {first["art"]["phase"], other["art"]["phase"]} == {0, 1}, (first, other)
                for k, dest in enumerate(self.targets):
                    if k:
                        self.press("down")
                        if self.leaf["aside"]:
                            self.verify(art=True)
                    src = self.at
                    if (self.key, self.records[dest]["key"]) in (("contents", "freight"), ("freight", "lift")):
                        self.capture(self.key+"-focus")
                    assert src == (ident, j, k)
                    self.press("a")
                    assert self.at == (dest, 0, 0)
                    if kind in ("contents", "ranges", "section") and dest not in entered:
                        visit()
                    self.press("b")
                    assert self.at == src
            if kind in ("section", "index"):
                print("visited", self.key, len(self.opened), "leaves,", len(self.edges), "edges", flush=True)

        visit()
        return self.coverage()

    def repeat(self, hold=128):
        """Hold Right across several consecutive redraws. Observe each leaf in order."""
        count = len(self.record["pages"])
        initial, frame, t = self.at, self.t.p.frame_count, self.t
        turned = 0
        self.send("right", hold)
        for elapsed in range(1, hold+240):
            self.tick()
            seen = self.observed()
            if seen and seen[1] != self.at[1]:
                self.expect("right")
                turned += 1
            if seen:
                assert seen == (*self.at, len(self.history)), (self.at, seen)
                if elapsed > hold+3 and not t.m[self.trail+5]:
                    break
        else:
            raise AssertionError("held paging did not settle")
        assert count >= 3 and turned >= 3, (count, turned)
        for _ in range(4):
            self.tick()
        self.verify()
        self.moves.append(dict(frame=frame, button="hold right", origin=initial, dest=self.at,
                               depth=len(self.history), elapsed=t.p.frame_count-frame, turned=turned))
        return turned

    def rapid_back(self):
        """Press Back during an illustrated transfer and hold through both paints."""
        assert self.key == "ore_route"
        at, frame = self.at, self.t.p.frame_count
        self.expect("a")
        destination = (*self.at, len(self.history))
        self.send("a")
        for _ in range(5):
            self.tick()
        assert not self.ready(), "The transfer had already finished"
        self.send("b", hold=64)
        entered = restored = None
        for elapsed in range(6, 100):
            self.tick()
            seen = self.observed()
            if seen == destination:
                assert restored is None
                if entered is None:
                    entered = elapsed
                    self.expect("b")
            elif seen:
                assert entered is not None and seen == (*at, len(self.history)), seen
                if restored is None:
                    restored = elapsed
        assert entered and entered < restored < 69, (entered, restored)
        self.verify(art=True)
        self.moves.append(dict(frame=frame, button="A then held B", origin=at, dest=self.at,
                               depth=len(self.history), entered=entered, restored=restored, elapsed=elapsed))

    def stress(self):
        """A player follows a symptom, loops between machines, then unwinds."""
        self.press("select")
        self.press("select")
        assert self.at == (0, 0, 0)
        self.press("up")
        self.press("down")
        self.press("left")
        self.press("right")
        assert self.at == (0, 0, 0)
        self.press("a+b")
        self.press("a", hold=60)
        self.press("b")
        assert self.at == (0, 0, 0)
        for term, key in (("Empty truck", "stalled_loads"), ("Lift", "lift"),
                          ("No dividend", "dividends")):
            row, = [(r["key"], i, j) for r in self.records if r["kind"] == "index"
                    for i, p in enumerate(r["pages"])
                    for j, it in enumerate(x for x in p["runs"] if x["role"] == "item")
                    if it["text"].casefold() == term.casefold()]
            self.seek(row[0], row[1])
            self.focus(row[2])
            exact = self.at
            assert self.press("a") == key
            if term != "Lift":
                self.choose("lift" if term == "Empty truck" else "statements")
                self.choose("steam" if term == "Empty truck" else "relay")
                self.press("b")
                self.press("b")
            self.press("b")
            assert self.at == exact
            self.press("select")
            self.press("select")
            self.press("b")
            assert self.at == exact
            for _ in range(2):
                self.press("b")
            assert self.key == "contents"

        longest = max((r for r in self.records if r["kind"] == "index"), key=lambda r: len(r["pages"]))
        self.seek(longest["key"])
        self.press("left")
        assert self.at[1] == len(longest["pages"])-1
        self.press("right")
        self.repeat()
        self.seek("cart")
        for _ in range(12):
            self.choose("drill")
            self.choose("cart")
        assert len(self.history) == 16
        self.capture("trail-full")
        for _ in range(16):
            self.press("b")
        assert self.key == "contents" and not self.history
        self.capture("trail-root")

    def finish(self):
        full = [m for m in self.moves if "displayed" in m and m.get("origin") and m.get("dest")
                and m["origin"][:2] != m["dest"][:2]]
        times = {} if not full else dict(fastest=min(full, key=lambda m: m["displayed"]),
                                         slowest=max(full, key=lambda m: m["displayed"]))
        return dict(steps=len(self.moves), frames=self.frames, glyph_runs=self.checked,
                    held_turns=sum(m.get("turned", 0) for m in self.moves),
                    B_returns=sum(m["button"] == "b" for m in self.moves),
                    checked_pages=len(self.opened), followed_edges=len(self.edges), **times)


def seal_pixels():
    """Decode the eight cartridge tiles on the otherwise empty loading screen."""
    from pages_test import font_table
    data = font_table("house_seal[]")
    assert len(data) == 8*16
    lcd = bytearray(BRASS[0] * 160 * 144)
    for i in range(8):
        x, y = 64 + i%4*8, 64 + i//4*8
        for dy in range(8):
            off = 16*i + 2*dy
            lo, hi = data[off:off+2]
            for dx in range(8):
                index = ((lo >> (7-dx)) & 1) | (((hi >> (7-dx)) & 1) << 1)
                pos = 3*((y+dy)*160+x+dx)
                lcd[pos:pos+3] = BRASS[index]
    return bytes(lcd)


class Boundaries(Reader):
    """Observe regular redraws before trying contacts deliberately inside them."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.seal = seal_pixels()
        self.audit, self.intervals, self.frames_seen = True, [], []

    def tick(self):
        image = super().tick()
        if self.audit:
            raw = image.tobytes()
            self.frames_seen.append(raw)
            if raw == self.seal and "seal" not in self.t.captures:
                self.t.capture("seal")
        return image

    def press(self, button, hold=4, opening=False):
        if not self.audit:
            return super().press(button, hold, opening)
        start = self.t.p.screen.image.convert("RGB").tobytes()
        self.frames_seen = []
        dest = super().press(button, hold, opening)
        end = self.frames_seen[-1]
        # A ready flag alone cannot catch a mixed scanout. Require a whole old
        # frame, the exact seal or the whole destination, in that order.
        phases = []
        for i, raw in enumerate(self.frames_seen):
            if raw == start:
                phase = 0
            elif raw == self.seal:
                phase = 1
            elif raw == end:
                phase = 2
            else:
                Image.frombytes("RGB", (160, 144), raw).save(self.t.out / "mixed.png")
                raise AssertionError(("mixed frame", self.moves[-1], i+1))
            phases.append(phase)
        assert phases == sorted(phases), (self.moves[-1], phases)
        counts = [phases.count(i) for i in range(3)]
        self.moves[-1]["source_seal_target"] = counts
        if counts[1]:
            assert counts[2] and start != end
            self.intervals.append(counts[1])
            self.verify(art=True)
        return dest

    def contact(self, name, packets, result, first="a"):
        """Read the real sequence. An extra or a missing return fails the test."""
        frame = self.t.p.frame_count
        seen = [(0, self.observed())]
        self.expect(first)
        expected = [seen[0][1], (*self.at, len(self.history))]
        if result != self.key:
            self.expect("b")
            expected.append((*self.at, len(self.history)))
        assert result == self.key
        self.send(first)
        for elapsed in range(80):
            for when, button, hold in packets:
                if when == elapsed:
                    self.send(button, hold)
            self.tick()
            now = self.observed()
            if now and seen[-1][1] != now:
                seen.append((elapsed+1, now))
        assert [pos for _, pos in seen] == expected, (name, expected, seen)
        assert not self.t.m[self.trail+5], ("button not released", name)
        self.capture(name)
        self.moves.append(dict(frame=frame, button=first, case=name, contacts=packets, states=seen,
                               origin=seen[0][1][:3], dest=self.at, depth=len(self.history), elapsed=80))
        return dict(case=name, result=result, frames=[at for at, _ in seen[1:]])

    def exercise(self):
        for key in ("ore_route", "drum", "return_house", "bank", "creatures", "steward",
                    "travel_time", "regional_map", "city_map", "clock"):
            self.seek(key)
            for _ in self.record["pages"][1:]:
                self.press("right")
        # A shorter article on a later edition must still give us enough transfers.
        for key in ("cart", "bank", "travel_time", "drum"):
            if len(self.intervals) >= 46:
                break
            self.seek(key)
        self.audit = False
        assert len(self.intervals) >= 46 and "seal" in self.t.captures
        checked = sum(m["elapsed"] for m in self.moves)
        self.seek("ore_route")
        cases = [self.contact("quick-"+str(at), [(at, "b", 4)], "ore_route")
                 for at in (5, 8, 10, 13, 14, 17)]
        # A four-frame tap starting at +5 is complete before the first ready frame.
        assert cases[0]["frames"][0] > 9
        cases.append(self.contact("held", [(5, "b", 56)], "ore_route"))
        cases.append(self.contact("one-frame", [(17, "b", 1)], "ore_route"))
        for label, keys in (("chord", [(5, "a+b", 4)]), ("overlap", [(5, "b", 6), (6, "a", 2)])):
            cases.append(self.contact(label, keys, "truck_sales"))
            self.press("b")
        cases.append(self.contact("repeat", [(5, "b", 4), (11, "b", 4)], "ore_route"))
        self.choose("truck_sales")
        cases.append(self.contact("second-back", [(5, "b", 4)], "freight", first="b"))
        self.choose("ore_route")
        self.choose("truck_sales")
        cases.append(self.contact("page-turn", [(5, "b", 4)], "ore_route", first="right"))
        self.exit()
        self.t.capture("return")
        return dict(redraws=len(self.intervals), inspected_frames=checked,
                    seal_rgb_sha256=sha256(self.seal).hexdigest(), seal_frames=sum(self.intervals),
                    seal_range=[min(self.intervals), max(self.intervals)], contacts=cases)


def smoke(reader):
    """A short browser fixture with every button, a page turn and multiple returns."""
    r = reader
    r.capture("contents")
    r.choose("freight")
    r.capture("freight")
    r.press("right")
    r.capture("last")
    r.press("left")
    r.press("down")
    r.press("up")
    r.choose("ore_route")
    r.capture("ore-route")
    r.choose("stalled_loads")
    r.capture("stalled")
    r.choose("lift")
    r.capture("lift")
    r.choose("steam")
    r.capture("steam")
    r.press("b")
    r.capture("lift-back")
    r.press("select")
    r.capture("home")
    r.press("b")
    r.capture("retraced")
    # Make the browser replay cross the old one-byte leaf boundary too.
    r.seek("freight_orders")
    r.press("left")
    assert r.at[1] == len(r.record["pages"]) - 1
    r.capture("freight-orders")
    r.choose("rail_lift")
    r.capture("lift-line")
    r.exit()
    r.t.capture("return")


def negative(reader):
    """Corrupt a copy of a cargo image, without touching the emulator."""
    r = reader
    assert r.key == "ore_route" and r.leaf["plate"] == "ROUTE"
    wrong = r.t.p.screen.image.copy().convert("RGB")
    wrong.paste((255, 0, 255), (15, 60, 39, 84))
    try:
        r.atlas.check(wrong, r.leaf["art"], "ROUTE")
    except AssertionError as e:
        assert e.args[0][0] == "OBJ", e
        return list(e.args[0][-1])
    raise AssertionError("Changed loaded cart passed the reference comparison")


def cold(folder, trace, rom, ram=None):
    """Power on a second emulator and feed only timed pad inputs.

    No manifest, symbols or page-state observer influences this replay.
    Compare the physical pixels at every original capture frame.
    """
    p = PyBoy(io.BytesIO(rom.read_bytes()), window="null", sound_emulated=False,
              ram_file=io.BytesIO(ram) if ram else None)
    p.set_emulation_speed(0)
    by_frame = {}
    for name, item in trace["captures"].items():
        by_frame.setdefault(item["frame"], []).append(name)
    pads = {}
    for frame, key in trace["pad"]:
        pads.setdefault(frame, []).append(key)
    held = {(f, k): n for f, k, n in trace.get("holds", [])}
    same = 0
    try:
        for frame in sorted(set(pads) | set(by_frame) | {trace["frames"]}):
            if p.frame_count < frame:
                p.tick(frame-p.frame_count, frame in by_frame, False)
            assert p.frame_count == frame
            for name in by_frame.get(frame, []):
                path = folder / (name+".png")
                assert digest(path) == trace["captures"][name]["sha256"]
                with Image.open(path) as sample:
                    assert p.screen.image.tobytes() == sample.tobytes(), (frame, name)
                same += 1
            for key in pads.get(frame, []):
                p.button(key, delay=held.get((frame, key), trace["hold_frames"]))
    finally:
        p.stop(save=False)
    assert same == len(trace["captures"]) and same
    return same


def route(folder, kind, rom, manifest, atlas, ram=None):
    t = Run(folder, ram=ram, rom=rom)
    player = Boundaries if kind == "boundaries" else Reader
    r = player(t, manifest, known=bool(ram), atlas=atlas)
    summary = dict(rom_sha256=digest(rom))
    try:
        if ram:
            t.key("a", "RESUME")
            t.pick("OP_LOAD")
            assert t.r("crisis") and not t.r("ending") and t.r("ready")
            t.key("start", "GUIDE")
            summary.update(journal_sha256=sha256(ram).hexdigest(), seed=f'{t.r("seed"):04X}',
                           turn=t.r("turn"), clock=t.r("clock"))
        r.open()
        if kind == "smoke":
            smoke(r)
        elif kind == "boundaries":
            summary.update(r.exercise())
        elif kind == "known":
            changed = []
            for record in r.records:
                for i, p in enumerate(record["pages"]):
                    if p.get("known"):
                        r.seek(record["key"], i)
                        assert r.runs != p["runs"]
                        r.capture()
                        changed.append([record["key"], i])
            assert changed
            summary.update(known_leaves=changed)
            r.exit()
            t.capture("guide")
        elif kind == "public":
            summary["coverage"] = r.walk()
            r.stress()
            r.seek("ore_route")
            summary["altered_cart_rejected"] = negative(r)
            r.rapid_back()
            summary["back_while_loading"] = r.moves[-1]
            r.press("b")
            r.press("b")
            r.exit("b")
            t.capture("root-return")
        else:
            raise ValueError(kind)
    finally:
        trace, saved = t.stop()
    if ram:
        assert saved == ram, "Reading changed the signed journal"
        summary["journal_unchanged"] = True
    trace.update(holds=r.holds, rom_sha256=digest(rom))
    write(folder / "pad.json", trace)
    write(folder / "index.json", dict(screens=r.traced, steps=r.moves))
    summary.update(r.finish(), png=len(t.captures), cold_matches=cold(folder, trace, rom, ram),
                   stack_margin=trace["sampled_stack_margin"], objects=t.objects, peak=t.scanline,
                   pad_sha256=digest(folder / "pad.json"), index_sha256=digest(folder / "index.json"))
    write(folder / "result.json", summary)
    print("PASS", kind, summary["steps"], "steps,", summary["png"], "captures", flush=True)
    return summary


def qualify(folder: Path, crisis=None, rom=ROM, manifest=MANIFEST, legacy=None, boundaries_only=False):
    sys.path.insert(0, str(PACKET / "specimens"))
    from validation import Atlas
    atlas = Atlas()
    folder = Path(folder)
    symbols = rom.with_suffix(".noi")
    if not symbols.exists():
        symbols = ROM.with_suffix(".noi")
    data = dict(rom_sha256=digest(rom), symbols_sha256=digest(symbols),
                manifest_sha256=digest(manifest), pyboy=version("pyboy"))
    if boundaries_only:
        return route(folder / "boundaries", "boundaries", rom, manifest, atlas)
    for name in ("smoke", "boundaries", "public"):
        data[name] = route(folder / name, name, rom, manifest, atlas)
    volatile = rom.with_name("undertaking-volatile.gbc")
    if volatile != rom and volatile.exists():
        data["volatile"] = route(folder / "volatile", "smoke", volatile, manifest, atlas)
    for key, ram in (("known", crisis), ("legacy", legacy)):
        if not ram:
            continue
        if isinstance(ram, tuple):
            ram = ram[0]
        if not isinstance(ram, bytes):
            ram = Path(ram).read_bytes()
        header = b"UT" + bytes([JOURNAL_VERSION if key == "known" else 4])
        assert len(ram) == 8192 and any(ram[j:j+3] == header for j in (4080, 8176))
        data[key] = route(folder / key, "known", rom, manifest, atlas, ram)
    write(folder / "coverage.json", data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--boundaries", action="store_true", help="only redraw and in-flight Back checks")
    parser.add_argument("--crisis", type=Path)
    parser.add_argument("--legacy", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--manifest", type=Path, default=MANIFEST)
    options = parser.parse_args()
    qualify(options.output, options.crisis, options.rom, options.manifest, options.legacy, options.boundaries)
