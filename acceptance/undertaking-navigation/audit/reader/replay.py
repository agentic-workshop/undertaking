#!/usr/bin/env python3
"""Replay the Hours reader on the linked ROM and compare every panel to its manifest."""

import argparse
from collections import Counter
import hashlib
from importlib.metadata import version
import io
import json
import os
from pathlib import Path
import re
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
MINE = ROOT / "mine"
OUT = Path(__file__).resolve().parent
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, PAGES, SIZE, TABLE, Run, edition_source, intro, journal_records  # noqa: E402

DEFAULT_BUILD = MINE / "build/campaign-hours"
DEFAULT_JOURNAL = ROOT / "acceptance/undertaking-hours/release/journals/undertaking-deed.sav"
INDEX = 255
INFO = "\x87"
MANUAL, CODEX = E["PG_MANUAL"], E["PG_CODEX"]
LESSON_PAGE = "HOURS_REVIEW"  # PG_LESSON uses the former review page number.
READING_PAGES = {"term": MANUAL, "book": CODEX, "revealed": CODEX, "lesson": E["PG_" + LESSON_PAGE]}
RANGES = {"term": "terms", "book": "book", "revealed": "gated", "lesson": "lessons"}
SUITES = ("nested_buttons", "index_buttons", "scan_catalogue", "codex_directory", "relics",
          "disclosure", "lesson_buttons", "title_buttons")
# Packed SDCC structures declared in menu/layout.h and codex/reader/reader.h.
CANVAS_X = 4 * 18 + 12
CANVAS_WIDTH = CANVAS_X + 12
MENU_OFFSET = 12 * 11 + 4
MENU_WAVE = MENU_OFFSET + 4
MENU_GUARD = 12 * 11 + 15 + 4 * 5 + 1
READING_PLATE = 7 + 16 * 3
CASE_VERDICT_DUE = 3
CASE_CLOSED = 4
CREATURE_ART = 120


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(path):
    return sha(path.read_bytes())


def require(condition, message):
    if not condition:
        raise AssertionError(message)


class Book:
    def __init__(self, build):
        self.reader_path = build / "menu/reader.json"
        self.codex_path = build / "codex.json"
        self.face_path = build / "face.h"
        self.reader = json.loads(self.reader_path.read_text())
        self.codex = json.loads(self.codex_path.read_text())
        self.entries = self.reader["entries"]
        self.records = self.codex["records"]
        self.ids = self.reader["ids"]
        self.leaves = self.reader["leaves"]
        self.lesson_text = self.reader.get("lesson_text", [])
        self.lesson_art = []
        if self.lesson_text:
            source = edition_source(MINE / "campaign/tutor_pages.c", {"MINE_HOURS"})
            cards = source.split("static const Lesson lessons[]=")[1].split("};", 1)[0]
            scenes = re.findall(r'\{\s*(I_[A-Z0-9_]+),\s*"([^"]+)"', cards)
            require([title for _, title in scenes] == [lesson["title"] for lesson in self.lesson_text],
                    "Tutorial menu titles differ from the linked lessons")
            self.lesson_art = [E[art] for art, _ in scenes]
        self.relics = range(self.ids["HI_RELIC_BASE"], self.ids["HI_GEAR_BASE"])
        self.creatures = range(self.ids["HI_CREATURE_0"], self.ids["HI_CREATURE_6"] + 1)
        advances = self.face_path.read_text().split("advance[] = {")[1].split("};")[0]
        self.advances = list(map(int, re.findall(r"\d+", advances)))
        require(len(self.advances) == 93, "Unexpected cartridge font advance count")

    def width(self, s):
        return sum(8 if ord(c) >= 128 else
                   self.advances[ord(c) - 32] if 32 <= ord(c) < 32 + len(self.advances) else 5
                   for c in s)

    def range(self, kind, ref):
        return self.reader[RANGES[kind]][str(ref)]

    def panel(self, kind, ref, leaf):
        first, count = self.range(kind, ref)
        require(0 <= leaf < count, (kind, ref, leaf, count))
        return self.leaves[first + leaf]

    def static(self):
        counts = Counter()
        found = set()
        widest = 0
        for kind, key in RANGES.items():
            for ref_str, (first, n) in self.reader.get(key, {}).items():
                ref = int(ref_str)
                counts[kind + "_records"] += 1
                require(1 <= n <= 16, (kind, ref, "bookmarks have four leaf bits", n))
                for offset in range(n):
                    i = first + offset
                    page = self.panel(kind, ref, offset)
                    require(i not in found and page["kind"] == kind and page["ref"] == ref,
                            (i, kind, ref, page))
                    found.add(i)
                    counts[kind + "_panels"] += 1
                    require(3 <= page["start"] < 17 and 0 < len(page["lines"]) <= 17 - page["start"],
                            (i, "vertical bounds", page))
                    if kind == "lesson":
                        require(page["start"] == (7 if offset == 0 else 4), (i, "lesson body start", page))
                    links = 0
                    for s, spans in page["lines"]:
                        width = self.width(s)
                        widest = max(widest, width)
                        require(len(s) <= 39 and width <= 146, (i, "overwide body", width, s))
                        require([self.width(s[:k]) for k, c in enumerate(s) if c == INFO] ==
                                [span[0] for span in spans], (i, "glyph misaligned", s, spans))
                        edge = 0
                        for x, length, dest, is_book in spans:
                            require(edge <= x and 8 <= length and x + length < width,
                                    (i, "link overlap or clipping", s, spans))
                            edge = x + length + 1
                            if is_book:
                                require(0 <= dest < len(self.records), (i, "bad Codex destination", dest))
                            else:
                                require(str(dest) in self.entries, (i, "bad term destination", dest))
                            links += 1
                    require(links <= 12, (i, "link capacity", links))
                    counts["links"] += links
                    if not links:
                        counts["linkless_panels"] += 1
        require(found == set(range(len(self.leaves))), "Duplicate or orphaned generated panel")
        require(set(self.reader["terms"]) == set(self.entries), "Missing or unexpected definition ranges")
        require(set(map(int, self.reader["book"])) == {r["id"] for r in self.records if r["kind"] == "article"},
                "Missing or unexpected article ranges")
        require(set(map(int, self.reader["gated"])) ==
                {r["id"] for r in self.records if r["kind"] == "article" and any("known" in p for p in r["pages"])},
                "Missing or unexpected crisis alternatives")
        if "lessons" in self.reader or "lesson_text" in self.reader:
            require(len(self.lesson_text) == counts["lesson_records"] == 40, counts)
            require(set(map(int, self.reader["lessons"])) == set(range(1, 41)), "Lesson IDs must cover 1–40")
            for ref, lesson in enumerate(self.lesson_text, 1):
                _, n = self.range("lesson", ref)
                copy = " ".join(line.replace(INFO, "") for leaf in range(n)
                                for line, _ in self.panel("lesson", ref, leaf)["lines"])
                require(copy.split() == lesson["body"].split(), (lesson["id"], "compiled prose differs"))
        require(len(self.creatures) == 7 and len(self.relics) == 24, counts)
        public = sum(self.reader["index"], [])
        require(len(public) == len(set(public)) and set(public) == set(map(int, self.entries)) - set(self.relics),
                "Public index has missing, repeated or sealed entries")
        require(not set(self.relics) & set(self.reader["aliases"].values()),
                "Public alias leads directly to a sealed heirloom")
        return dict(counts, maximum_laid_out_width=widest, public_index=len(public),
                    generated_panels=len(found))

    def locate_term_link(self, kind, ref, target):
        _, count = self.range(kind, ref)
        for leaf in reversed(range(count)):
            page = self.panel(kind, ref, leaf)
            links = [span[-2:] for _, spans in page["lines"] for span in spans]
            if [target, 0] in links:
                return leaf, links.index([target, 0])
        raise AssertionError((kind, ref, "expected term link", target))


class ReaderProbe(Run):
    def __init__(self, output, rom, journal, book):
        super().__init__(output, journal, rom=rom)
        self.book = book
        self.album = self.s["_album"]
        self.menu = self.s["_menu_state"]
        self.canvas = self.album + TABLE["Album"]["printed"][0]
        self.plate = self.s["_reading"] + READING_PLATE
        self.report = {"observations": {}, "failures": []}
        self.operations = []

    def av(self, **fields):
        for key, value in fields.items():
            offset, size = TABLE["Album"][key]
            require(size == 1, ("Album", key))
            self.m[2, self.album + offset] = value

    def input_settled(self):
        return self.settled() and not self.u("first") and not self.m[2, self.menu + MENU_WAVE]

    def key(self, button, expected=None, allow_error=False):
        self.buttons.append((self.p.frame_count, button))
        self.p.button(button, delay=4)
        self.advance(6)
        # Page builders can yield for several VBlanks. A ready byte sampled
        # on one frame can precede the poll that consumes a released B.
        stable = 0
        for _ in range(480):
            self.advance(1)
            if self.input_settled():
                stable += 1
                if stable == 8:
                    break
            else:
                stable = 0
        require(stable == 8, ("cartridge did not settle after pad input", button, self.dump()))
        self.check(expected)
        require(allow_error or self.page != "BAD", self.dump())

    def realm_field(self, field, subfield=None):
        offset, _ = TABLE["Realm"][field]
        if subfield:
            offset += TABLE["Hours"][subfield][0]
        return self.s["_realm"] + offset

    def sram(self):
        # PyBoy rejects an exclusive $C000 bound on a banked SRAM read.
        return bytes(self.m[0, 0xa000:0xbfff] + [self.m[0, 0xbfff]])

    def wram_realm(self):
        start = self.s["_realm"]
        return bytes(self.m[2, start:start + SIZE["Realm"]])

    def checkpoint(self):
        require(self.settled(), self.dump())
        state = io.BytesIO()
        self.p.save_state(state)
        self.idle_state = state.getvalue()
        self.idle_realm = self.wram_realm()
        self.idle_sram = self.sram()

    def restore_checkpoint(self, label):
        require(self.sram() == self.idle_sram, (label, "SRAM changed since checkpoint"))
        self.p.load_state(io.BytesIO(self.idle_state))
        self.advance(3)
        require(self.settled() and self.wram_realm() == self.idle_realm, label)
        self.operations.append([self.p.frame_count, "restore in-memory checkpoint", label])

    def select_panel(self, page, ref, leaf=0, tab=0):
        # Direct selection is isolated to the corpus and disclosure probes.
        # Force the normal native redraw at a VBlank-backed idle checkpoint.
        require(self.settled(), ("selection must start idle", self.dump()))
        self.m[2, self.menu + MENU_OFFSET] = 0
        self.m[2, self.menu + MENU_OFFSET + 1] = 0  # details
        self.m[2, self.menu + MENU_OFFSET + 3] = 0  # turn
        self.m[2, self.menu + MENU_OFFSET + 8] = 0  # restoring
        self.av(page=page, ref=ref, leaf=leaf, tab=tab, cursor=0, first=1, ready=0)
        self.wait(lambda: self.settled() and not self.u("first"), 480)
        self.advance(2)
        require((self.u("page"), self.u("ref"), self.u("leaf")) == (page, ref, leaf),
                ("selected panel changed identity", page, ref, leaf, self.room()))
        self.valid()

    def valid(self):
        require(self.settled() and self.u("invalid") == 0, ("invalid page", self.dump()))
        require(self.m[2, self.menu + MENU_GUARD:self.menu + MENU_GUARD + 12] == [0x69] * 12,
                ("reader damaged menu state", self.room()))
        require(self.m[0xff40] & 128 and self.m[0xff4a] == 0 and self.m[0xff4b] == 7,
                ("LCD did not settle to the menu", self.room()))
        self.oam()
        if self.u("bar"):
            track, start, end = (self.u(k) for k in ("first_row", "scroll", "marker"))
            require(0 <= track <= start < end <= 136, ("invalid scrollbar", self.room()))

    def read_line(self, y):
        address = self.album + TABLE["Album"]["line"][0] + 40 * y
        raw = bytes(self.m[2, address:address + 40])
        require(0 in raw, ("unterminated row", self.room(), y, raw.hex()))
        return raw.split(b"\0", 1)[0].decode("latin-1")

    def links(self):
        return [(self.u("row", k), self.m[2, self.canvas + CANVAS_X + k],
                 self.m[2, self.canvas + CANVAS_WIDTH + k], self.u("param", k), self.u("opcode", k))
                for k in range(self.u("choices"))]

    def room(self):
        fields = ("ref", "tab", "leaf", "leaves", "cursor", "choices", "depth",
                  "art", "start", "bar", "invalid", "ready", "first")
        view = {k: self.u(k) for k in fields}
        view.update(page=self.page, plate=self.m[2, self.plate],
                    offset=self.m[2, self.menu + MENU_OFFSET], video_invalid=self.m[2, self.v + intro.INVALID])
        if view["bar"]:
            view.update((k, self.u(k)) for k in ("first_row", "scroll", "marker"))
        return view

    def reader_position(self):
        view = self.room()
        view["word"] = self.links()[view["cursor"]] if view["choices"] else None
        return view

    def artwork(self, kind, ref, leaf, expected):
        if kind == "lesson":
            return (self.book.lesson_art[ref - 1], 0, 5) if leaf == 0 else (0, 0, 0)
        if kind == "term":
            art = CREATURE_ART + ref - self.book.creatures.start if ref in self.book.creatures and expected["start"] == 8 else 0
            return art, 0, 0
        source = expected["source"]
        if source & 128:
            return 0, 0, 0
        original = self.book.records[ref]["pages"][source]
        art = self.book.codex["illustration_ids"][original["art"]]
        plate = self.book.codex["plates"].index(original["plate"])
        return art, plate, original["start"]

    def verify_panel(self, kind, ref, leaf):
        context = (kind, ref, leaf)
        expected = self.book.panel(kind, ref, leaf)
        require((self.u("page"), self.u("ref"), self.u("leaf")) ==
                (READING_PAGES[kind], ref, leaf), (context, self.room()))
        require(self.u("leaves") == self.book.range(kind, ref)[1], (context, "folio count", self.room()))
        expected_links = []
        lcd = self.p.screen.image
        for y, (copy, links) in enumerate(expected["lines"], expected["start"]):
            read = self.read_line(y)
            require(read == copy and self.book.width(read) <= 146, (context, y, copy, read))
            if copy:
                pixels = lcd.crop((5, 8 * y, 151, 8 * y + 7)).getcolors()
                require(pixels is None or len(pixels) > 1, (context, y, "blank LCD body row", copy))
            expected_links.extend((y, x + 5, length, target, CODEX if is_book else MANUAL)
                                  for x, length, target, is_book in links)
        # Field-only captions are generated at runtime from the selected
        # enemy and the current House's research. Check them independently
        # of the linked article body and in actual screen order.
        ids = self.book.ids
        if kind == "term" and ref in self.book.creatures and not leaf and self.read_line(3).startswith(INFO):
            expected_links[:0] = [(3,63,self.book.width(INFO+"Max health")-1,ids["HI_HEALTH"],MANUAL),
                                  (4,63,self.book.width(INFO+"Hit strength")-1,ids["HI_HIT_STRENGTH"],MANUAL)]
        if kind == "term" and 100 <= ref < 124 and self.read_line(2).startswith(INFO):
            expected_links.insert(0,(2,5,self.book.width(INFO+"Rank")-1,ids["HI_TECH"],MANUAL))
            if self.read_line(15).startswith("Requires "+INFO):
                name = self.read_line(15).split(INFO)[1].split(" rank ")[0]
                target, = [int(n) for n, entry in self.book.entries.items()
                           if 100 <= int(n) < 124 and entry["title"] == name]
                expected_links.append((15, 5+self.book.width("Requires "), self.book.width(INFO+name)-1,
                                       target, MANUAL))
        actual_links = self.links()
        require(actual_links == expected_links, (context, "native coordinates/targets",
                                                 expected_links, actual_links))
        artwork = self.artwork(kind, ref, leaf, expected)
        require((self.u("art"), self.m[2, self.plate], self.u("start")) == artwork,
                (context, "artwork", self.room(), artwork))
        if kind == "term":
            require(self.read_line(1) == self.book.entries[str(ref)]["title"], (context, self.read_line(1)))
        elif kind == "lesson":
            start = self.u("start")
            title = self.book.lesson_text[ref - 1]["title"]
            position = "QUILL'S NOTES"
            if self.u("leaves") > 1:
                position += f"    {leaf + 1} / {self.u('leaves')}"
            require(self.read_line(start) == position and self.read_line(start + 1) == title,
                    (context, "lesson heading", self.read_line(start), self.read_line(start + 1)))
        else:
            require(self.read_line(self.u("start")) == self.book.records[ref]["title"],
                    (context, self.read_line(self.u("start"))))
        self.valid()

    def shot(self, name):
        self.capture(name)
        return {"name": name, **self.captures[name], "position": self.room()}

    def sweep(self, kind, key, refs):
        totals = Counter()
        digest = hashlib.sha256()
        for ref in refs:
            for leaf in range(self.book.reader[key][str(ref)][1]):
                self.select_panel(READING_PAGES[kind], ref, leaf)
                self.verify_panel(kind, ref, leaf)
                witness = [ref, leaf, self.room(), self.links(), [self.read_line(y) for y in range(18)]]
                digest.update(json.dumps(witness, ensure_ascii=True, sort_keys=True).encode())
                totals["panels"] += 1
                totals["links"] += len(self.links())
            totals["records"] += 1
        return dict(totals, native_sha256=digest.hexdigest())

    def scan_catalogue(self):
        self.restore_checkpoint("all public panels")
        require(not self.r("crisis"), "The checkpoint already knows the crisis")
        terms = set(map(int, self.book.reader["terms"])) - set(self.book.relics)
        results = {"public_terms": self.sweep("term", "terms", sorted(terms)),
                   "public_articles": self.sweep("book", "book", map(int, self.book.reader["book"]))}
        creatures = []
        for i, ref in enumerate(self.book.creatures):
            self.select_panel(MANUAL, ref)
            self.verify_panel("term", ref, 0)
            health = self.read_line(3).removeprefix(INFO)
            blow = self.read_line(4).removeprefix(INFO)
            require(health == f"Max health {[6, 5, 12, 4, 9, 13, 19][i]}" and
                    blow == f"Hit strength {[2, 1, 4, 1, 3, 3, 5][i]}",
                    ("creature combat caption", ref, health, blow))
            creatures.append(self.shot(f"creature-{i + 1}"))
        results["creatures"] = creatures
        require(self.wram_realm() == self.idle_realm, "Reader changed the campaign in WRAM")
        return results

    def codex_directory(self):
        self.restore_checkpoint("Codex directory")
        count = 0
        directory = [r for r in self.book.records if r["kind"] != "article"]
        for rec in directory:
            rid = rec["id"]
            for leaf, panel in enumerate(rec["pages"]):
                self.select_panel(CODEX, rid, leaf)
                require(self.u("leaves") == len(rec["pages"]) and
                        [arg for _, arg in self.options()] == panel["targets"] and
                        self.read_line(panel["start"]) == rec["title"],
                        ("Codex directory mismatch", rid, leaf, self.dump()))
                require(all(0 <= arg < len(self.book.records) for _, arg in self.options()), (rid, leaf))
                count += 1
        self.assert_codex_reachable()
        return {"records": len(directory), "panels": count}

    def assert_codex_reachable(self):
        seen = set()
        queue = [0]
        while queue:
            i = queue.pop()
            if i in seen:
                continue
            seen.add(i)
            for p in self.book.records[i]["pages"]:
                queue.extend(p["targets"])
        require(seen == set(range(len(self.book.records))), ("orphaned Codex records", sorted(set(range(len(self.book.records))) - seen)))

    def verify_relic_stub(self, ref):
        require(self.read_line(0) == "Sealed heirloom" and self.u("leaves") == 1 and
                self.u("choices") == 0, ("heirloom leaked a linked definition", ref, self.dump()))

    def open_case_reading(self):
        self.highlight("OP_READ", 0)
        require(self.read_line(self.u("row", self.u("cursor"))) == "[i] Read the case",
                ("unexpected case reading label", self.dump()))
        card = self.room()
        self.key("a", "CASE")
        require(self.read_line(0) in ("READINGS", "Details") and self.read_line(1) == "The Six Coats"
                and self.u("leaf") == card["leaf"] and self.u("depth") == card["depth"],
                ("case reading opened on a different folio", card, self.room()))
        return card

    def relics(self):
        self.restore_checkpoint("heirloom disclosure")
        self.key("select", "DESK")
        self.nav("CABINET", 0)
        self.tab(2)
        self.nav("CASES", 0)
        self.highlight("PG_CASE", 0)
        casebook = self.room()
        self.key("a", "CASE")
        inline = self.find("OP_READ", 0) is not None
        if inline:
            card = self.open_case_reading()
        heirloom = self.book.relics.start
        self.highlight("PG_MANUAL", heirloom)
        dossier = self.room()
        case_reading = {}
        if inline:
            link = self.reader_position()["word"]
            y = link[0]
            require(self.read_line(y) == INFO + "Heirloom" and link[-2:] == (heirloom, MANUAL),
                    ("case heirloom link differs", link, self.read_line(y)))
            crop = (0, y * 8, 160, (y + 1) * 8)
            selected = self.p.screen.image.crop(crop).tobytes()
            case_reading["heirloom_link"] = self.shot("case-heirloom-link")
        self.key("a", "MANUAL")
        self.verify_relic_stub(heirloom)
        sealed = self.shot("heirloom-sealed")
        self.key("b", "CASE")
        require(self.room() == dossier, ("B drifted on the case dossier", dossier, self.room()))
        if inline:
            require(self.reader_position()["word"] == link and self.p.screen.image.crop(crop).tobytes() == selected,
                    ("B changed the case reading's selected link", link, self.reader_position()))
            case_reading["heirloom_restored"] = self.shot("case-heirloom-restored")
            self.key("b", "CASE")
            require(self.room() == card and self.options()[self.u("cursor")] == (E["OP_READ"], 0),
                    ("B failed to return to Read the case", card, self.room()))
            self.leaf(1)
            next_card = self.open_case_reading()
            require(any("A wet sixpence" in self.read_line(y) for y in range(3, 17)),
                    ("case continuation is missing its deposition", self.dump()))
            case_reading["continuation"] = self.shot("case-reading-continuation")
            self.key("b", "CASE")
            require(self.room() == next_card and self.options()[self.u("cursor")] == (E["OP_READ"], 0),
                    ("B failed to return to the later case card", next_card, self.room()))
            self.key("b", "CASES")
            require(self.room() == casebook, ("B failed to return to the case list", casebook, self.room()))
        for ref in self.book.relics:
            i = ref - self.book.relics.start
            self.select_panel(MANUAL, ref)
            self.verify_relic_stub(ref)
            self.select_panel(E["PG_RELIC"], i)
            require("Sealed case" in self.lines(), (ref, "undiscovered dossier", self.dump()))
        case = self.realm_field("hours", "cases")
        award = self.realm_field("hours", "relic")
        require(self.m[2, award:award + 3] == [0, 0, 0], "Checkpoint already earned heirlooms")
        self.m[2, case:case + 24] = [CASE_VERDICT_DUE] * 24
        self.operations.append([self.p.frame_count, "fixture", "24 cases at verdict due; award bits clear"])
        for ref in self.book.relics:
            self.select_panel(MANUAL, ref)
            self.verify_relic_stub(ref)
            self.select_panel(E["PG_RELIC"], ref - self.book.relics.start)
            require("Verdict due" in self.lines(), (ref, "discovered dossier", self.dump()))
        verdict = self.shot("heirloom-verdict-due")
        for tab in range(4):
            self.select_panel(E["PG_TREASURY"], 0, tab=tab)
            require(self.find("PG_RELIC") is None, ("unearned Treasury entry", self.dump()))
        self.m[2, case:case + 24] = [CASE_CLOSED] * 24
        self.m[2, award:award + 3] = [255] * 3
        self.operations.append([self.p.frame_count, "fixture", "24 closed cases and earned award bits"])
        result = self.sweep("term", "terms", self.book.relics)
        for tab in range(4):
            self.select_panel(E["PG_TREASURY"], 0, tab=tab)
            visible = [ref for op, ref in self.options() if op == E["PG_RELIC"]]
            require(visible == list(range(tab * 6, tab * 6 + 6)), ("earned Treasury entries", tab, visible))
        self.select_panel(MANUAL, self.book.relics.start)
        earned = self.shot("heirloom-earned")
        return {"undiscovered": 24, "verdict_due": 24, "earned": result, "case_reading": case_reading,
                "captures": [sealed, verdict, earned]}

    def disclosure(self):
        self.restore_checkpoint("crisis disclosure")
        entry = int(next(r["id"] for r in self.book.records if r.get("key") == "resolve"))
        mountain = int(next(r["id"] for r in self.book.records if r.get("key") == "summit"))
        sealed_leaf = next(i for i in range(self.book.range("book", entry)[1])
                           if any("Spoiler warning" in line
                                  for line, _ in self.book.panel("book", entry, i)["lines"]))
        self.key("start", "GUIDE")
        self.pick("OP_CODEX", target="CODEX")
        self.codex_link(mountain)
        self.codex_link(entry)
        self.leaf(sealed_leaf)
        self.verify_panel("book", entry, sealed_leaf)
        sealed = self.shot("codex-crisis-sealed")
        for page in ("CODEX", "CODEX", "GUIDE"):
            self.key("b", page)
        self.m[2, self.realm_field("crisis")] = 1
        self.m[2, self.realm_field("clock")] = 24
        self.operations.append([self.p.frame_count, "fixture", "crisis flag on; clock 24"])
        source_index = self.book.panel("book", entry, sealed_leaf)["source"] & 127
        known_leaf = next(i for i in range(self.book.range("revealed", entry)[1])
                          if self.book.panel("revealed", entry, i)["source"] == source_index)
        self.pick("OP_CODEX", target="CODEX")
        self.codex_link(mountain)
        self.codex_link(entry)
        self.leaf(known_leaf)
        self.verify_panel("revealed", entry, known_leaf)
        require(all("Spoiler warning" not in line for line in self.lines()), self.dump())
        revealed = self.shot("codex-crisis-revealed")
        results = self.sweep("revealed", "gated", map(int, self.book.reader["gated"]))
        results["captures"] = [sealed, revealed]
        return results

    def choice(self, index):
        require(0 <= index < self.u("choices"), (index, self.dump()))
        for _ in range(self.u("choices")):
            at = self.u("cursor")
            if at == index:
                break
            self.key("down" if at < index else "up", self.page)
        require(self.u("cursor") == index, (index, self.dump()))

    def codex_link(self, ref):
        record = self.book.records[self.u("ref")]
        index, choice = next((i, p["targets"].index(ref)) for i, p in enumerate(record["pages"])
                             if ref in p["targets"])
        self.leaf(index)
        self.choice(choice)
        self.key("a", "CODEX")
        require(self.u("ref") == ref, (record["title"], ref, self.dump()))

    def nested_buttons(self):
        self.restore_checkpoint("nested Codex links by pad")
        self.key("start", "GUIDE")
        self.highlight("OP_CODEX")
        guide = self.room()
        self.key("a", "CODEX")
        require(self.u("ref") == 0, self.dump())
        mine = next(r["id"] for r in self.book.records if r.get("key") == "mine")
        boiler = next(r["id"] for r in self.book.records if r.get("key") == "boiler")
        for source, target in [(0, mine), (mine, boiler)]:
            require(self.u("ref") == source and self.u("leaf") == 0, self.dump())
            self.choice(self.book.records[source]["pages"][0]["targets"].index(target))
            self.key("a", "CODEX")
        self.verify_panel("book", boiler, 0)
        require(self.m[2, self.plate] != 0, ("specimen plate missing", self.room()))
        facts = {"specimen": self.shot("codex-boiler-plate")}
        term = next(int(ref) for ref, entry in self.book.entries.items() if entry["title"] == "Coal bunker")
        article_leaf, term_choice = self.book.locate_term_link("book", boiler, term)
        self.leaf(article_leaf)
        self.verify_panel("book", boiler, article_leaf)
        self.choice(term_choice)
        article = self.reader_position()
        self.key("left", "CODEX")
        require(self.reader_position() == article, ("horizontal reading moved a link", self.room()))
        facts["article_before"] = self.shot("nested-article-before")
        self.key("a", "MANUAL")
        self.verify_panel("term", term, 0)
        child = next(int(ref) for ref, entry in self.book.entries.items() if entry["title"] == "House cash")
        term_leaf, child_choice = self.book.locate_term_link("term", term, child)
        self.leaf(term_leaf)
        self.verify_panel("term", term, term_leaf)
        links = self.links()
        adjacent = next((i for i, (left, right) in enumerate(zip(links, links[1:])) if left[0] == right[0]), None)
        if adjacent is not None:
            self.choice(adjacent)
            left = self.reader_position()["word"]
            crop = (0, left[0] * 8, 160, (left[0] + 1) * 8)
            before = self.p.screen.image.crop(crop).tobytes()
            self.key("down", "MANUAL")
            right = self.reader_position()["word"]
            require(left[0] == right[0] and left[1] < right[1]
                    and before != self.p.screen.image.crop(crop).tobytes(),
                    ("LCD focus did not move between links on the same line", left, right))
            facts["same_row_links"] = [left, right]
        self.choice(child_choice)
        parent = self.reader_position()
        facts["term_before"] = self.shot("nested-term-before")
        self.key("a", "MANUAL")
        self.verify_panel("term", child, 0)
        facts["child"] = self.shot("nested-child")
        self.key("b", "MANUAL")
        require(self.reader_position() == parent, ("B drifted on the term", parent, self.reader_position()))
        facts["term_restored"] = self.shot("nested-term-restored")
        self.key("b", "CODEX")
        require(self.reader_position() == article, ("B drifted on the illustrated article", article, self.reader_position()))
        facts["article_restored"] = self.shot("nested-article-restored")
        # Compare the selected native LCD row reconstituted by B, including the reticle.
        from PIL import Image
        for name, state in [("term", parent), ("article", article)]:
            y, _, _, _, _ = state["word"]
            crop = (0, y * 8, 160, (y + 1) * 8)
            before_img = self.out / f"nested-{name}-before.png"
            after_img = self.out / f"nested-{name}-restored.png"
            with Image.open(before_img) as b, Image.open(after_img) as a:
                require(b.crop(crop).tobytes() == a.crop(crop).tobytes(),
                        ("restored LCD row differs", name, y))
        self.leaf(self.u("leaves") - 1)
        if self.u("choices"):
            self.choice(self.u("choices") - 1)
        terminal = self.reader_position()
        require(terminal["leaf"] == terminal["leaves"] - 1, terminal)
        self.key("down", "CODEX")
        require(self.reader_position() == terminal, ("Down moved past the terminal article folio", self.room()))
        self.key("b", "CODEX")
        require(self.u("ref") == mine and self.options()[self.u("cursor")][1] == boiler, self.dump())
        self.key("b", "CODEX")
        require(self.u("ref") == 0 and self.options()[self.u("cursor")][1] == mine, self.dump())
        self.key("b", "GUIDE")
        require(self.room() == guide, ("Journal row was not restored", guide, self.room()))
        require(self.wram_realm() == self.idle_realm, "Linked reading changed the campaign in WRAM")
        return facts

    def index_buttons(self):
        self.restore_checkpoint("all definition index tabs by pad")
        self.key("start", "GUIDE")
        self.pick("PG_MANUAL", INDEX, target="MANUAL")
        require(self.u("tabs") == 4, self.dump())
        traversed = []
        for tab, listed in enumerate(self.book.reader["index"]):
            require(self.u("tab") == tab and self.u("leaf") == self.u("cursor") == 0, self.dump())
            pages = [listed[i:i + 10] for i in range(0, len(listed), 10)]
            require(self.u("leaves") == len(pages), self.dump())
            for leaf, expected in enumerate(pages):
                if leaf:
                    self.leaf(leaf)
                require(self.options() == [(MANUAL, ref) for ref in expected],
                        ("definition index options", tab, leaf, self.dump()))
                for i, ref in enumerate(expected):
                    text = self.read_line(self.u("row", i))
                    require(text.endswith(self.book.entries[str(ref)]["title"]),
                            ("definition index name", tab, leaf, ref, text))
            self.choice(len(pages[-1]) - 1)
            index = self.room()
            self.key("down", "MANUAL")
            require(self.room() == index, ("Down moved past the end of an index tab", tab, self.dump()))
            tab_shot = self.shot(f"index-tab-{tab + 1}-end")
            ref = listed[-1]
            self.key("a", "MANUAL")
            self.verify_panel("term", ref, 0)
            self.key("b", "MANUAL")
            require(self.room() == index, ("B failed to restore the index scroll and row", tab, index, self.room()))
            traversed.append({"tab": tab, "panels": len(pages), "entries": len(listed),
                              "last_definition": ref, "capture": tab_shot})
            if tab < 3:
                self.change_index_tab(tab + 1)
        self.key("right", "MANUAL")
        require(self.room() == index, ("Right moved past S–Z", self.room()))
        self.key("b", "GUIDE")
        self.pick("PG_MANUAL", INDEX, target="MANUAL")
        require(self.room() == index, ("Journal forgot the last definition tab or focus", index, self.room()))
        # Re-enter a one-page term with no targets. Neither A nor Down should move it.
        public = sum(self.book.reader["index"], [])
        linkless = next((ref for ref in public if self.book.range("term", ref)[1] == 1
                         and not any(spans for _, spans in self.book.panel("term", ref, 0)["lines"])), None)
        require(linkless is not None, "No public linkless single-folio definition")
        where = next((t, refs.index(linkless)) for t, refs in enumerate(self.book.reader["index"]) if linkless in refs)
        while self.u("tab") != where[0]:
            step = 1 if self.u("tab") < where[0] else -1
            self.change_index_tab(self.u("tab") + step)
        self.leaf(where[1] // 10)
        self.choice(where[1] % 10)
        self.key("a", "MANUAL")
        self.verify_panel("term", linkless, 0)
        end = self.reader_position()
        require(end["choices"] == 0 and end["leaves"] == 1, end)
        for key in ("up", "down", "a"):
            self.key(key, "MANUAL")
            require(self.reader_position() == end, ("linkless terminal moved", key, self.dump()))
        require(self.wram_realm() == self.idle_realm, "Index reading changed the campaign in WRAM")
        return {"tabs": traversed, "terminal": self.shot("definition-terminal")}

    def lesson_buttons(self):
        require(self.book.lesson_text, "This build has no linked lessons")
        self.restore_checkpoint("all lessons by pad")
        self.key("start", "GUIDE")
        self.highlight("PG_TUTOR", 0)
        journal = self.room()
        self.key("a", "TUTOR")
        chapters = [ref for op, ref in self.options() if op == E["PG_TUTOR"]]
        require(chapters == list(range(1, 8)), ("tutorial chapter menu", self.dump()))
        visited = []
        totals = Counter()
        captures = {}
        for chapter in chapters:
            self.highlight("PG_TUTOR", chapter)
            directory = self.room()
            self.key("a", "TUTOR")
            require(self.u("ref") == chapter, ("wrong tutorial chapter", chapter, self.room()))
            options = self.options()
            require(options and all(op == E["OP_TUTOR"] and ref > 0 for op, ref in options),
                    ("chapter contains an invalid lesson choice", chapter, options))
            for choice, (_, ref) in enumerate(options):
                require(ref == len(visited) + 1 and ref <= len(self.book.lesson_text),
                        ("missing, repeated or out-of-order lesson", chapter, choice, ref))
                title = self.book.lesson_text[ref - 1]["title"]
                self.choice(choice)
                lesson_menu = self.room()
                require(self.read_line(self.u("row", choice)).removesuffix("  +") == title,
                        ("chapter option title", chapter, ref, title, self.dump()))
                self.key("a", LESSON_PAGE)
                _, count = self.book.range("lesson", ref)
                self.verify_panel("lesson", ref, 0)
                if not visited:
                    captures["opening"] = self.shot("lesson-first-folio")
                for leaf in range(count):
                    if leaf:
                        self.leaf(leaf)
                        self.verify_panel("lesson", ref, leaf)
                    totals["panels"] += 1
                    totals["links"] += self.u("choices")
                    if "linked_folio" not in captures and leaf and self.u("choices") > 1:
                        captures.update(self.lesson_link(ref, leaf))
                self.key("b", "TUTOR")
                require(self.room() == lesson_menu and self.options() == options,
                        ("B failed to restore the lesson choice", chapter, ref, lesson_menu, self.room()))
                visited.append({"chapter": chapter, "ref": ref, "title": title, "panels": count})
            self.key("b", "TUTOR")
            require(self.room() == directory, ("B failed to restore the chapter choice", directory, self.room()))
        self.key("b", "GUIDE")
        require(self.room() == journal, ("B failed to restore the Journal choice", journal, self.room()))
        require(self.wram_realm() == self.idle_realm, "Tutorial reading changed the campaign in WRAM")
        require("linked_folio" in captures, "Replay did not follow a link from a later lesson folio")
        return dict(totals, lessons=visited, captures=captures)

    def lesson_link(self, ref, leaf):
        self.choice(1)
        before = self.reader_position()
        y, _, _, term, page = before["word"]
        require(page == MANUAL, ("expected a lesson definition link", before))
        crop = (0, y * 8, 160, (y + 1) * 8)
        selected_row = self.p.screen.image.crop(crop).tobytes()
        captures = {"linked_folio": self.shot("lesson-link-before")}
        self.key("a", "MANUAL")
        self.verify_panel("term", term, 0)
        captures["definition"] = self.shot("lesson-definition")
        self.key("b", LESSON_PAGE)
        self.verify_panel("lesson", ref, leaf)
        require(self.reader_position() == before and self.p.screen.image.crop(crop).tobytes() == selected_row,
                ("B failed to restore the lesson's folio and selected link", before, self.reader_position()))
        captures["restored"] = self.shot("lesson-link-restored")
        return captures

    def change_index_tab(self, tab):
        old = self.u("tab")
        require(abs(tab - old) == 1, (old, tab))
        self.wait(lambda: self.m[2, self.menu + MENU_WAVE] == 0, 90)
        self.key("right" if tab > old else "left", "MANUAL")
        require(self.u("tab") == tab, (old, tab, self.room()))


def companion_files(rom, journal):
    paths = {journal}
    for suffix in (".sav", ".ram", ".rtc", ".gbc.sav", ".gbc.ram", ".gbc.rtc"):
        paths.add(rom.with_suffix(suffix))
    return {str(p.relative_to(ROOT) if p.is_relative_to(ROOT) else p): file_sha(p) if p.is_file() else None
            for p in sorted(paths)}


class TitleProbe(ReaderProbe):
    # MineUi mode and title_selection, with values from fsm.def and ui.h.
    TITLE_MODE, CODEX_MODE = 6, 7
    MODE, TITLE_SELECTION = 4, 9
    READ_CODEX = 1

    @property
    def page(self):
        if self.m[self.ui + self.MODE] == self.TITLE_MODE:
            return "TITLE"
        return PAGES.get(self.u("page"), "unknown")

    def settled(self):
        mode = self.m[self.ui + self.MODE]
        bank = self.m[0xff70] & 7
        if mode == self.TITLE_MODE:
            return bank <= 1 and not self.u("ready")
        return mode == self.CODEX_MODE and bank == 2 and self.u("ready") == 1

    def input_settled(self):
        if self.page == "TITLE":
            return self.settled()
        return super().input_settled()

    def check(self, page=None):
        if self.page == "TITLE":
            require(page in (None, "TITLE") and self.settled(), ("title transition", page, self.dump()))
            self.oam()
        else:
            super().check(page)

    def title_buttons(self):
        self.check("TITLE")
        require(self.m[self.ui + self.TITLE_SELECTION] == 0 and not self.r("ready"),
                "Clean title did not begin with New Game selected")
        battery = self.sram()
        realm = self.wram_realm()
        self.key("down", "TITLE")
        require(self.m[self.ui + self.TITLE_SELECTION] == self.READ_CODEX, "Read Codex was not selected")
        self.capture("title-read-codex")
        self.key("a", "CODEX")
        require(self.u("ref") == self.u("leaf") == self.u("depth") == 0, self.room())
        contents = self.shot("title-codex-contents")
        mine = next(r["id"] for r in self.book.records if r.get("key") == "mine")
        self.codex_link(mine)
        self.key("b", "CODEX")
        require(self.u("ref") == 0 and self.options()[self.u("cursor")][1] == mine,
                ("B failed to restore the title Codex link", self.room()))
        self.key("b", "TITLE")
        require(self.m[self.ui + self.TITLE_SELECTION] == self.READ_CODEX, "B lost the Read Codex selection")
        self.capture("title-codex-returned")
        self.key("a", "CODEX")
        self.codex_link(mine)
        self.key("start", "TITLE")
        require(self.m[self.ui + self.TITLE_SELECTION] == self.READ_CODEX, "Start lost the Read Codex selection")
        require(self.wram_realm() == realm and self.sram() == battery, "Title reading changed the campaign or battery")
        return {"contents": contents, "returned": ["b", "start"], "campaign_and_battery_unchanged": True}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--build", type=Path, default=DEFAULT_BUILD)
    ap.add_argument("--journal", type=Path, default=DEFAULT_JOURNAL)
    ap.add_argument("--out", type=Path, default=OUT / "native")
    ap.add_argument("--static-only", action="store_true")
    ap.add_argument("--suite", action="append", choices=SUITES)
    args = ap.parse_args()
    build = args.build.resolve()
    rom = build / "undertaking.gbc"
    book = Book(build)
    static = book.static()
    print(json.dumps(static, sort_keys=True), flush=True)
    if args.static_only:
        return 0
    require(rom.with_suffix(".noi").is_file(), "Use a linked ROM with adjacent NOI symbols")
    journal = args.journal.resolve()
    companions_before = companion_files(rom, journal)
    inputs = {"rom": rom, "symbol": rom.with_suffix(".noi"), "reader": book.reader_path,
              "codex": book.codex_path, "face": book.face_path}
    fingerprints = {name + "_sha256": file_sha(path) for name, path in inputs.items()}
    g = ReaderProbe(args.out, rom, journal.read_bytes(), book)
    g.report.update(fingerprints, pyboy=version("pyboy"), static=static)
    try:
        slots = journal_records(journal.read_bytes())
        require(slots, "Reader replay requires a ready Hours journal")
        g.resume(max(slot["turn"] for slot in slots))
        g.checkpoint()
        g.report["checkpoint"] = {"frame": g.p.frame_count, "page": g.page, "seed": f'{g.r("seed"):04X}',
                                  "turn": g.r("turn"), "sram_sha256": sha(g.idle_sram)}
        suites = args.suite or [name for name in SUITES if name != "lesson_buttons" or book.lesson_text]
        for name in suites:
            probe = TitleProbe(args.out, rom, None, book) if name == "title_buttons" else g
            first = len(probe.buttons)
            try:
                witness = getattr(probe, name)()
                if probe is g:
                    witness["pad_trace_span"] = [first, len(g.buttons)]
                else:
                    witness["pad"] = probe.buttons
                g.report["observations"][name] = witness
                print(f"PASS {name}", flush=True)
            except AssertionError as error:
                failure = {"suite": name, "failure": str(error), "room": probe.room()}
                if probe is g:
                    failure["pad_trace_span"] = [first, len(g.buttons)]
                else:
                    failure["pad"] = probe.buttons
                g.report["failures"].append(failure)
                print(f"FAIL {name} {error}", file=sys.stderr, flush=True)
            finally:
                if probe is not g:
                    probe.p.stop(save=False)
                    g.captures.update(probe.captures)
            require(g.sram() == g.idle_sram, (name, "reader changed battery RAM"))
        g.report["sram_after_sha256"] = sha(g.sram())
        g.report["checkpoint_sram_unchanged"] = g.sram() == g.idle_sram
    finally:
        g.p.stop(save=False)
        companions_after = companion_files(rom, journal)
        inputs_unchanged = {name + "_sha256": file_sha(p) for name, p in inputs.items()} == fingerprints
        g.report.update(frames=g.p.frame_count, min_sp=f"{g.min_sp:#06x}", max_oam=g.objects,
                        max_oam_scanline=g.scanline, captures=g.captures, pad=g.buttons,
                        controlled_fixtures=g.operations, on_disk_saves_unchanged=companions_before == companions_after,
                        inputs_unchanged=inputs_unchanged, input_save_sha256=companions_before)
        (args.out / "report.json").write_text(json.dumps(g.report, ensure_ascii=True, indent=2) + "\n")
        require(companions_before == companions_after, "A save file on disk changed")
        require(inputs_unchanged, "The ROM, symbols or generated reader data changed during the replay")
    return int(bool(g.report["failures"]))


if __name__ == "__main__":
    sys.exit(main())
