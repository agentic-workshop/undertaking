#!/usr/bin/env python3
"""ONO-102. Exercise House leaves and the return trail with real Game Boy buttons."""
import json
import re
import sys
from functools import lru_cache
from importlib.metadata import version
from pathlib import Path

if __package__:
    from .playtest import BUILD, E, PAGES, ROM, Run, digest, intro
else:
    from playtest import BUILD, E, PAGES, ROM, Run, digest, intro


def font_table(name):
    body = (BUILD / "face.h").read_text().split(name + " = {", 1)[1].split("};", 1)[0]
    return [int(n) for n in re.findall(r"\d+", body)]


WIDTH = font_table("advance[]")
FONT = font_table("face[][8][8]")
BRASS = [bytes((n >> b & 31) * 8 for b in (0, 5, 10)) for n in font_table("house_brass[4]")]


@lru_cache(maxsize=512)
def lettering(text, style, footer):
    """Use unshifted glyphs to predict visible ink independently of the tile cache."""
    glyphs = [ord(c) - 32 for c in text]
    width = max(0, sum(WIDTH[i] for i in glyphs) - 1)
    x = (160 - width) // 2 if style == 3 or footer else 14 if style == 4 else 5
    assert 0 <= x <= x + width <= 159, (text, width)
    # Exclude title rules and the animated pointer at the left of menu lines.
    left = x if style in (3, 4) else 0
    right = x + width if style == 3 else 160
    ink = BRASS[2 if style in (2, 3) else 3]
    row = bytearray(BRASS[0] * (right - left) * 8)
    for i in glyphs:
        for y, bits in enumerate(FONT[i*64:i*64+8]):
            for dx in range(8):
                if bits & (128 >> dx):
                    pos = 3 * (y * (right - left) + x + dx - left)
                    row[pos:pos+3] = ink
        x += WIDTH[i]
    return left, right, width, bytes(row)


class Pages(Run):
    def __init__(self, folder):
        super().__init__(folder)
        self.spreads, self.returns, self.turns = {}, [], []
        self.rows_checked = self.max_width = self.frames_checked = 0
        self.holds = []
        self.watching = False

    def advance(self, frames):
        if not self.watching:
            return super().advance(frames)
        for _ in range(frames):
            super().advance(1)
            self.frames_checked += 1
            assert len(self.p.screen.image.getcolors()) > 1, (self.page, self.p.frame_count)
            self.oam()

    def pick_seed(self, seed):
        # Left/right still edit the deed. They must not turn a ledger page here.
        self.key("select", "ORIGIN")
        for button, digit in (("left", 3), ("right", 0)):
            self.key(button, "ORIGIN")
            assert self.u("ref") == digit and self.u("draft") == seed and not self.u("leaf")
        super().pick_seed(seed)

    def accounts(self):
        snapshot = {k: self.r(k) for k in ("seed", "turn", "cash", "receipts", "expenses", "debt",
                                           "rng", "home", "where", "active", "field_timer")}
        return dict(snapshot, till=self.state(intro.CASH), tick=self.state(intro.CLOCK),
                    orders=self.state(intro.ORDERS))

    def location(self):
        item = self.u("cursor")
        point = self.r("focus") if self.page == "WORLD" else self.u("city") if self.page == "TOWN" else None
        return dict(page=self.page, ref=self.u("ref"), leaf=self.u("leaf"), cursor=item,
                    row=self.u("row", item) if self.options() else None, point=point,
                    choice=self.options()[item] if self.options() else None)

    def proof(self):
        self.check()
        rows = [self.u("row", i) for i in range(self.u("choices"))]
        assert rows == sorted(set(rows)) and all(self.u("start") <= y < 17 for y in rows)
        lcd = self.p.screen.image.convert("RGB")
        assert lcd.size == (160, 144)
        lines = self.lines()
        for i in range(self.u("start"), 18):
            style = self.u("style", i)
            assert (style == 4) == (i in rows), self.dump()
            a, b, width, expected = lettering(lines[i], style, i == 17)
            assert lcd.crop((a, i*8, b, i*8+8)).tobytes() == expected, (self.page, i, lines[i])
            self.max_width = max(width, self.max_width)
            self.rows_checked += 1
        if rows:
            y = rows[self.u("cursor")] * 8
            assert self.m[0xfe00:0xfe03] == [y+16, 11, 1], self.dump()
            colors = lcd.crop((3, y, 11, y+8)).getcolors()
            assert any(rgb == (248, 248, 208) for _, rgb in colors), self.dump()
        else:
            assert not 8 < self.m[0xfe00] < 160
        return lines

    def restore(self, at, source, key="b"):
        self.key(key, at["page"])
        assert self.location() == at, (at, self.location(), self.dump())
        self.returns.append(dict(at, via=source, frame=self.p.frame_count))
        if at["point"] is None:
            self.proof()

    def select(self, index):
        n = self.u("choices")
        assert 0 <= index < n
        delta = (index - self.u("cursor")) % n
        for _ in range(min(delta, n - delta)):
            self.key("down" if delta <= n // 2 else "up", self.page)
        assert self.u("cursor") == index, self.dump()

    def focus(self, op, arg=None):
        for _ in range(self.u("leaves")):
            index = self.find(op, arg)
            if index is not None:
                self.select(index)
                return self.location()
            self.flip("right")
        raise AssertionError((op, arg, self.dump()))

    def flip(self, key):
        before, n, depth = self.location(), self.u("leaves"), self.u("depth")
        frame = self.p.frame_count
        self.watching = True
        self.key(key, self.page)
        self.watching = False
        dest = (before["leaf"] + (1 if key == "right" else -1)) % n
        assert self.u("leaf") == dest and self.u("leaves") == n > 1, self.dump()
        assert self.u("depth") == depth and self.u("ref") == before["ref"] and not self.u("cursor")
        self.turns.append([self.page, key, dest, self.p.frame_count - frame])

    def repeat(self):
        """Hold Right across redraws, then release and check that motion stops."""
        page, n, depth = self.page, self.u("leaves"), self.u("depth")
        leaves = [self.u("leaf")]
        start = self.p.frame_count
        self.buttons.append((start, "right"))
        self.watching = True
        self.p.button("right", delay=80)
        for _ in range(81):
            self.advance(1)
            if self.settled() and self.u("leaf") != leaves[-1]:
                leaves.append(self.u("leaf"))
        self.wait(self.settled, 120)
        if self.u("leaf") != leaves[-1]:
            leaves.append(self.u("leaf"))
        self.advance(20)
        self.watching = False
        assert self.page == page and self.u("depth") == depth and self.u("leaf") == leaves[-1]
        assert len(leaves) >= 3 and all(b == (a+1) % n for a, b in zip(leaves, leaves[1:])), leaves
        self.holds.append(dict(frame=start, button="right", frames=80, page=page, leaves=leaves))
        self.proof()

    def spread(self, label):
        page, n, depth = self.page, self.u("leaves"), self.u("depth")
        assert self.u("leaf") == 0 and 1 <= n <= 16
        before = self.accounts()
        data = self.spreads[label] = []
        for j in range(n):
            assert self.u("leaf") == j and self.u("depth") == depth
            lines = self.proof()
            if n > 1:
                assert "L/R" in lines[17] and f"{j+1}/{n}" in lines[17], (j, n, lines)
            self.capture(f"{label}-{j+1}")
            data.append(dict(lines=lines, choices=self.options()))
            count = self.u("choices")
            # Cycle the whole list and reverse at the boundary. No leaf turns.
            if count:
                self.select(0)
            for k in range(count or 1):
                self.key("down", page)
                assert self.u("leaf") == j and self.u("cursor") == (k+1) % max(count, 1)
                self.proof()
            self.key("up", page)
            assert self.u("leaf") == j and self.u("cursor") == max(0, count-1)
            at = self.location()
            self.key("select", "DESK")
            self.restore(at, "select")
            if page != "GUIDE":
                self.key("start", "GUIDE")
                self.restore(at, "start")
            # Exercise every direct page link. Never sign an order to test a turn.
            targets = dict(PAGES)
            if self.r("where") != E["CITY"]:
                targets.update({E["OP_ATLAS"]: "WORLD", E["OP_STREET"]: "RIDE", E["OP_TOWN"]: "RIDE"})
            for i, (op, arg) in enumerate(self.options()):
                if op not in targets or targets[op] == page:
                    continue
                self.select(i)
                at = self.location()
                self.key("a", targets[op])
                if op in PAGES:
                    assert self.u("ref") == arg, (arg, self.dump())
                assert self.u("leaf") == 0 and self.u("depth") == depth+1
                self.restore(at, "A " + targets[op])
            if n > 1:
                self.flip("right")
        if n > 1:
            assert self.u("leaf") == 0
            for record in reversed(data):
                self.flip("left")
                assert self.proof() == record["lines"] and self.options() == record["choices"]
        assert self.accounts() == before and self.u("depth") == depth, self.dump()

    def nested_map(self):
        self.desk()
        self.nav("WORLD")
        self.key("left", "WORLD")
        away = self.location()
        assert away["point"] != self.r("home") and self.u("leaves") == 1
        self.key("a", "RIDE")
        self.restore(away, "ride")
        self.capture("regional-before")
        self.desk()
        parent = self.focus("PG_WORLD")
        self.key("a", "WORLD")
        assert self.r("focus") == self.r("home")
        self.restore(parent, "second map")
        self.restore(away, "nested desk")
        self.capture("regional-return")
        self.back("DESK")

    def history(self):
        self.nav("TITLES")
        before = self.accounts()
        trail = []
        for target in ("REPORT", "TITLES", "SHIFT", "TITLES") * 5:
            trail.append(self.focus("PG_" + target))
            depth = self.u("depth")
            self.key("a", target)
            assert self.u("depth") == min(16, depth+1) and self.u("leaf") == 0
        self.capture("trail-full")
        for i, mark in enumerate(reversed(trail[-16:])):
            self.restore(mark, "bounded history")
            assert self.u("depth") == 15-i
        assert self.accounts() == before
        self.capture("trail-empty")
        self.here()
        assert self.u("depth") == 0
        self.check("MINE")

    def journal(self):
        self.nav("REPORT")
        self.repeat()
        while self.u("leaf") + 1 != self.u("leaves"):
            self.flip("right")
        if self.u("choices"):
            self.select(self.u("choices")-1)
        at = self.location()
        before = self.accounts()
        self.key("start", "GUIDE")
        self.flip("left")
        self.restore(at, "start toggle", "start")
        self.key("start", "GUIDE")
        save = self.focus("OP_SAVE")
        self.key("a", "FILE")
        self.restore(save, "signed journal")
        again = self.focus("PG_RESTORE")
        self.key("a", "RESTORE")
        self.restore(again, "cancel restore")
        self.restore(at, "journal")
        assert self.accounts() == before
        self.back("MINE")

    def city(self):
        self.travel(E["CITY"])
        self.point(0, True)
        street = self.location()
        assert self.u("leaves") == 1 and street["point"] == 0
        self.key("a")
        self.restore(street, "town")
        self.key("select", "DESK")
        self.restore(street, "town desk")
        self.district(0)
        self.nav("MILL", 0)
        self.spread("mill")
        self.district(7)
        loan = self.focus(E["OP_REVIEW"] + E["ACT_CREDIT"], 1)
        before = self.accounts()
        self.key("a", "CONFIRM")
        self.key("down", "CONFIRM")
        at = self.location()
        for k in ("select", "start"):
            self.key(k, "CONFIRM")
            assert self.location() == at
        self.restore(loan, "cancel credit")
        assert self.accounts() == before
        self.key("a", "CONFIRM")
        self.pick("OP_ACCEPT", target="NEWS")
        assert self.r("debt") == 56 and self.r("cash") == before["cash"] + 48
        self.key("start", "GUIDE")
        self.restore(loan, "receipt skipped")
        self.nav("LOANS")
        self.spread("city-loans")

    def mail(self):
        # Fill and wrap the six-entry dispatch log with distinguishable destinations.
        posts = [E["HOME_PIT"], E["CITY_COUNCIL"]] * 3
        self.recruit(0, posts[0])
        for station in posts[1:]:
            self.nav("WATCH", 0)
            self.act("ASSIGN", station*8+1)
        self.desk()
        self.nav("LETTERS")
        assert self.r("notices") == E["LOG_SIZE"]
        self.spread("mail")
        assert self.refs("mail", "PG_POST") == posts[::-1]

    def refs(self, label, key):
        return [arg for leaf in self.spreads[label] for op, arg in leaf["choices"] if op == E[key]]

    def coverage(self):
        """A different folio number alone does not make a new page."""
        for label, data in self.spreads.items():
            count = {"help": 3, "book": 3, "shift": 3, "first-mail": 1}.get(label, 2)
            assert len(data) == count, (label, len(data), count)
            assert len({tuple(leaf["lines"][:17]) for leaf in data}) == count, label
        assert self.refs("officers", "PG_OFFICER") == list(range(E["STAFF"]))
        assert self.refs("bag", "PG_PRIMER") == list(range(E["PR_CINDER"], E["PR_SEAL"]+1))
        assert self.refs("titles", "PG_REPORT") == [E["HOME_PIT"]]
        assert self.refs("titles", "OP_ATLAS") == list(range(1, E["DISTRICT"]))
        assert self.refs("titles", "OP_STREET") == list(range(E["WARDS"]))
        assert self.refs("city-loans", "PG_NOTEBOOK") == list(range(E["WARDS"]))
        controls = " ".join(self.spreads["help"][0]["lines"][:17])
        assert all(word in controls for word in ("Up", "Down", "Left", "Right", "Select", "Start"))
        assert any(r["leaf"] > 0 and r["cursor"] > 0 for r in self.returns)


def qualify(folder: Path):
    hashes = digest(ROM), digest(ROM.with_suffix(".noi"))
    t = Pages(folder)
    try:
        t.launch()
        original = t.accounts()
        t.key("start", "GUIDE")
        t.spread("guide")
        t.nav("HELP")
        t.spread("help")
        t.back("GUIDE")
        t.back("MINE")
        t.nav("REPORT")
        t.spread("report")
        t.back("MINE")
        t.desk()
        t.nav("LETTERS")
        t.spread("first-mail")
        t.back("DESK")
        for page in ("BOOK", "TITLES", "OFFICERS", "BAG", "SHIFT"):
            t.nav(page)
            t.spread(page.lower())
            if page == "BOOK":
                t.nav("LOANS")
                t.spread("loans")
                t.back("BOOK")
            t.back("DESK")
        t.nested_map()
        t.history()
        t.journal()
        assert t.accounts() == original
        t.city()
        t.mail()
        t.coverage()
        assert hashes == (digest(ROM), digest(ROM.with_suffix(".noi")))
    finally:
        report, _ = t.stop()
    return dict(report, rom_sha256=hashes[0], symbols_sha256=hashes[1], pyboy=version("pyboy"),
                spreads=t.spreads, returns=t.returns, turns=t.turns, lcd_rows=t.rows_checked,
                widest_text_pixels=t.max_width, flip_frames=t.frames_checked, hold_overrides=t.holds)


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else BUILD / "playtest/pages"
    result = qualify(out)
    (out / "pages.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS", result["rom_sha256"], len(result["turns"]), "page turns,",
          len(result["returns"]), "returns,", result["lcd_rows"], "LCD rows")
