#!/usr/bin/env python3
"""Sweep contextual help on the native Hours cartridge with the menu controller."""
import argparse
from collections import Counter
import gzip
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import sys
import traceback

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
from playtest import E, JOURNAL_VERSION, PAGES, ROM, Run, SIZE, TABLE, digest
from targets import SKILLS, sheet_expected


def read_enums(filename):
    text = re.sub(r"/\*.*?\*/", "", (MINE / "campaign/hours" / filename).read_text(), flags=re.S)
    constants = {}
    for body in re.findall(r"enum\s*\w*\s*\{([^{}]+)};", text):
        value = 0
        for item in body.split(","):
            name, _, explicit = item.strip().partition("=")
            if name:
                if explicit:
                    key = explicit.strip()
                    value = constants[key] if key in constants else int(key.rstrip("u"), 0)
                constants[name.strip()] = value
                yield name.strip(), value
                value += 1


for header in ("glossary.h", "talents.h", "security.h", "cases.h", "leaders.h", "fuel.h"):
    E.update(read_enums(header))
INFO_FACE = (0x7c, 0x82, 0x92, 0x82, 0x92, 0x92, 0x7c)
SHEET_TITLES = (
    ("SHEET_PERSON", "STAFF"), ("SHEET_SITE", "TITLES"), ("SHEET_WARD", "WARDS"),
    ("SHEET_HOUSE", None), ("SHEET_OWNER", None), ("SHEET_CREW", "PITS"),
)
POSITION = ("page", "ref", "tab", "leaf", "cursor", "depth", "bar", "scroll", "marker")
PATENT_NAMES = (
    "Haulage", "Extraction", "Armour", "Gunnery", "Survey", "Drainage", "Boilers",
    "Ventilation", "Logistics", "Metallurgy", "Chemistry", "Binding", "Accounting",
    "Banking", "Brokerage", "Franchise", "Recruiting", "Mentoring", "Discipline",
    "Diplomacy", "Watch", "Patronage", "Archives", "Warding",
)


def sheet_refs():
    return [E[base] + i for base, count in SHEET_TITLES for i in range(E[count] if count else 1)]


def clean(s):
    return s.replace("\ufffd", "").strip()


class Sweep(Run):
    def __init__(self, folder, rom):
        super().__init__(folder, rom=rom)
        self.screens = Counter()
        self.article_ids = {}
        self.articles = []
        self.links = []
        self.failures = []
        self.semantic_findings = Counter()
        self.save_calls = []
        self.roots = []
        self.rank = None
        address = self.s["_campaign_save"]
        self.p.hook_register(address >> 16, address & 65535,
                             lambda out: out.append(self.p.frame_count), self.save_calls)

    def position(self):
        return tuple(self.u(field) for field in POSITION)

    def realm(self):
        start = self.s["_realm"]
        return bytes(self.m[2, start:start + SIZE["Realm"]])

    def simulation(self):
        return bytes(self.m[self.s["_mine_sim"]:self.s["_wave_rng"] + 2])

    def bookmark_bytes(self):
        start = self.s["_album"] + TABLE["Album"]["back"][0]
        length = self.u("depth") * SIZE["Bookmark"]
        return bytes(self.m[2, start:start + length]) if length else b""

    def write(self, record, base, **fields):
        """Seed a fixture between walks. The tests themselves read machine state."""
        for name, value in fields.items():
            at, width = TABLE[record][name]
            if isinstance(value, int):
                value = [value]
            data = b"".join(x.to_bytes(width, "little") for x in value)
            self.m[2, base + at:base + at + len(data)] = list(data)

    def seed(self, high):
        """Seed varied held, staffed and troubled settlements at legal display extrema."""
        base = self.s["_realm"]
        house = base + TABLE["Realm"]["hours"][0]
        self.write("Realm", base, turn=65535 if high else 0, cash=65535 if high else 0,
                   receipts=65535 if high else 0, expenses=65535 if high else 0,
                   extracted=65535 if high else 0, crafted=65535 if high else 0,
                   agitation=99 if high else 0, crisis=int(high), route=int(high),
                   clock=1 if high else 0, strength=15 if high else 0,
                   heat=99 if high else 0, leverage=99 if high else 0,
                   shock=E["COIL"] if high else E["NONE"], trade=E["GLASS"] if high else E["NONE"],
                   debt=99 if high else 0, votes=[5 if high else 0] * E["WARDS"],
                   inventory=[99 if high else 0] * E["GOODS"])
        self.write("Hours", house, science=[5 if high else 0] * E["HX_TOTAL"],
                   standing=[100 if high else 0] * E["HOURS_FACTIONS"],
                   quarter=3 if high else 0, office=[1, 2, 3, 4] if high else [0] * 4,
                   gear=[i % 4 for i in range(E["TITLES"])] if high else [0] * E["TITLES"],
                   security=[5 if i % 2 else 10 for i in range(E["TITLES"])] if high else [0] * E["TITLES"],
                   spare=[255, 255, 255, 1, 3, 4, 255, 255] if high else [0] * 8,
                   cases=[E["CASE_FIRST_VERDICT"]] * E["HOURS_CASES"] if high else [0] * E["HOURS_CASES"],
                   kit=[(E["HS_SECOND_SURVEY"] << 4) | E["HS_LAMP_ROUND"],
                        (E["HS_WAGE_BOOK"] << 4) | E["HS_NIGHT_WATCH"],
                        (E["HS_OPEN_BOOKS"] << 4) | E["HS_WARD_HEARING"]] + [0] * 9 if high else [0] * 12)
        for i in range(E["STAFF"]):
            off = base + TABLE["Realm"]["officer"][0] + SIZE["Officer"] * i
            self.write("Officer", off, hired=int(high or i < 3), grade=3 if high else 0,
                       dead=E["DEAD"] if not high and i == 2 else E["ALIVE"], trade=i % 3)
            leader = house + TABLE["Hours"]["leader"][0] + SIZE["HoursLeader"] * i
            self.write("HoursLeader", leader, identity=i, xp=255 if high else 0, rank=3 if high else 0,
                       talent=((1+i%6)<<4)|7 if high else 0, loyalty=100 if high and i % 2 == 0 else 0,
                       corruption=100 if high and i % 2 else 0, training=7 if high else 0)
        for i in range(E["TITLES"]):
            site = base + TABLE["Realm"]["site"][0] + SIZE["Holding"] * i
            # Alternate causes and positive/negative net totals. Both report and local condition are tested.
            fault = (E["CLEAR"], E["BELT"], E["RAID"], E["STRIKE"], E["DRY"], E["FALLEN"])[i % 6] if high else E["CLEAR"]
            officer = i + 1 if high else int(i == 0)
            self.write("Holding", site, owned=int(high or i % 2 == 0), rank=3 if high else 0,
                       product=i % 3 if i < E["PITS"] else E["GLASS"] + i - E["DISTRICT"] if i >= E["DISTRICT"] else 0,
                       officer=officer, fault=fault, strength=6 if high else 0, patrol=i % 4 if high else 0)
            ledger = site + TABLE["Holding"]["known"][0]
            self.write("Ledger", ledger, tick=32700 if high else 0, officer=officer, fault=fault,
                       till=65535 if high else 0, stock=65535 if high else 0, units=255 if high else 0,
                       strength=6 if high else 0, incident=i % 5 if high else 0,
                       gross=65535 if high and i % 2 == 0 else 0, cost=65535 if high and i % 2 else 0,
                       sway=5 if high else 0)
        for i in range(E["PITS"]):
            crew = house + TABLE["Hours"]["crew"][0] + SIZE["HoursCrew"] * i
            self.write("HoursCrew", crew, hands=24 if high else 0, bunker=48 if high else 0,
                       rule=(4, 1, 3)[i] if high else 0, price=(1, 3, 4)[i] if high else 0,
                       usage=255 if high else 0)
        self.rank = 5 if high else 0

    def location(self, place):
        self.write("Realm", self.s["_realm"], where=place, travelling=0, active=place if place < E["PITS"] else 0)

    def enter(self, page, ref=0):
        """Plant one return address as a fixture entry point, then press real B."""
        assert self.settled(), self.dump()
        base = self.s["_album"]
        self.write("Album", base, depth=1, invalid=0, flags=0)
        bookmark = base + TABLE["Album"]["back"][0]
        self.write("Bookmark", bookmark, page=E["PG_" + page], ref=ref, cursor=0, tab=0)
        self.back(page)
        assert self.u("ref") == ref and self.u("cursor") == 0, self.dump()

    def verify_ink(self, row, image):
        assert self.u("style", row) == 4 and self.u("active_card") == row + 1
        assert self.u("start") <= row < 17
        # Text rows use 8 LCD pixels. Option ink begins at x=14.
        top = row * 8
        background = image.getpixel((22, top))
        ink = image.getpixel((15, top))
        assert ink != background, (row, self.dump())
        for y, mask in enumerate(INFO_FACE):
            for x in range(8):
                assert image.getpixel((14 + x, top + y)) == (ink if mask & (128 >> x) else background), (row, x, y, self.dump())
        # OAM's coordinates include its hardware X=8 / Y=16 offset.
        assert list(self.m[0xfe00:0xfe02]) == [16 + top, 11], (row, self.dump())

    def check_topic(self, page, source_ref, row, topic, label, source, article):
        label = clean(label)
        body = " ".join(article[4:17]).casefold()
        expected = None
        if page == "SHEET":
            expected = sheet_expected(label, [clean(line) for line in source])
            assert expected is not None, (label, source)
        if page == "TECHNIQUE":
            expected = f"TECH_BASE+{source_ref}"
        if page == "HOURS_DISPATCH":
            name = label[4:].removeprefix("Current: ")
            expected = f"SKILL_BASE+{SKILLS.index(name) + 1}"
            assert article[1] == name
            assert all(article[i] for i in (4, 5, 6, 9, 10, 11, 12)), article
        if page == "HOURS_MARKET" and row in (6, 10):
            expected = "BULLETIN" if row == 6 else "COUNCIL_ORDER"
        if page == "FACTION":
            for prefix, target in (("Canvass fee", "CANVASS"), ("Vote guard", "VOTE_GUARD"),
                                   ("Commission pays", "COMMISSION")):
                if label.startswith("[i] " + prefix):
                    expected = target
        if page == "PORT" and label.startswith(("[i] Relay frontage", "[i] Made this book")):
            expected = "PORT_BONUS"
        if ((page == "SUPPLY" and "[Standing bid]" in source[0] and row in (3, 6, 7))
                or (page == "NEWS" and source_ref == E["ACT_PLEDGE"])):
            expected = "DELIVERY"
            assert all(term in body for term in ("2 sacks", "buy 4", "$12", "withdraw")), article
        if expected:
            name, _, offset = expected.partition("+")
            wanted = E.get("HI_" + name, -256) + int(offset or 0)
            if topic != wanted:
                # Group repetitions of the same mismatch across states and sheet instances.
                title = re.sub(r"\s+[+$\d/].*$", "", label)
                self.semantic_findings[(page, title, f"{article[1]} -> HI_{expected}")] += 1
        if label.startswith("[i] Lease price ") and not all(word in body for word in ("holding", "sign")):
            self.semantic_findings[(page, "[i] Lease price", "Article does not explain lease pricing")] += 1
        if page == "HOURS_MARKET" and row == 6:
            if "buyer" not in body or "shift" not in body:
                self.semantic_findings[(page, "Buyers bulletin", "Article does not explain buyers or timing")] += 1
        if page == "HOURS_MARKET" and label.startswith("[i] Council order"):
            if not all(word in body for word in ("demand", "price", "order")):
                self.semantic_findings[(page, "[i] Council order", "Article does not explain the effect of the market order")] += 1
        if page == "FACTION" and label.startswith("[i] Canvass fee") and "canvass" not in body:
            self.semantic_findings[(page, "[i] Canvass fee", "Article does not explain canvassing fees")] += 1
        if page == "FACTION" and label.startswith("[i] Vote guard") and not all(word in body for word in ("guard", "support")):
            self.semantic_findings[(page, "[i] Vote guard", "Article does not explain vote protection")] += 1

    def link(self, topic, row, label):
        bookmark = self.position()
        stack = self.bookmark_bytes()
        source = self.lines()
        image = self.p.screen.image
        self.verify_ink(row, image)
        # Mask portrait animation above the shared menu, where present.
        bounds = (0, self.u("start") * 8, 160, 144)
        pixels = image.crop(bounds).tobytes()
        before = self.realm(), self.simulation(), len(self.save_calls)
        self.key("a", "MANUAL")
        assert self.u("ref") == topic and self.u("tab") == self.u("leaf") == self.u("cursor") == 0
        assert self.u("depth") == bookmark[5] + 1 and self.bookmark_bytes()[:-4] == stack
        assert (self.realm(), self.simulation(), len(self.save_calls)) == before, (label, "open mutated state")
        article = tuple(clean(line) for line in self.lines())
        assert article[1] and article[1] != "NO ENTRY FILED" and any(article[4:17]), (topic, label, article)
        if topic != E["HI_INDEX"]:
            assert self.u("choices") == 0 and self.u("leaves") == 1 and article[17] == "B Back"
        if E["HI_TECH_BASE"] <= topic < E["HI_TECH_BASE"] + len(PATENT_NAMES):
            assert article[1] == PATENT_NAMES[topic - E["HI_TECH_BASE"]], (topic, label, article)
            if self.rank is not None:
                assert article[2] == f"Held rank {self.rank} / 5", (topic, label, article)
                assert article[14] == "Patent complete." if self.rank == 5 else article[13].startswith("Next rank $")
        if self.page == "MANUAL" and bookmark[0] == E["PG_MANUAL"]:
            assert clean(label[4:]).casefold() == article[1].casefold(), (topic, label, article[1])
        self.check_topic(PAGES[bookmark[0]], bookmark[1], row, topic, label, source, article)
        if PAGES[bookmark[0]] == "TECHNIQUE" and bookmark[1] == E["HX_HAULAGE"]:
            self.capture("haulage-article")
        if label.startswith("[i] Quarter ") and "quarter-article" not in self.captures:
            self.capture("quarter-article")
        article_key = (topic, article)
        if article_key not in self.article_ids:
            self.article_ids[article_key] = len(self.articles)
            self.articles.append({"topic": topic, "lines": article})
        ref = self.article_ids[article_key]
        self.back(PAGES[bookmark[0]])
        assert self.position() == bookmark and self.bookmark_bytes() == stack, (label, bookmark, self.position())
        assert self.lines() == source and self.options()[bookmark[4]] == (E["PG_MANUAL"], topic)
        assert self.p.screen.image.crop(bounds).tobytes() == pixels, (label, "return changed menu pixels", bookmark)
        assert (self.realm(), self.simulation(), len(self.save_calls)) == before, (label, "back mutated state")
        if label.startswith("[i] Quarter ") and "quarter-return" not in self.captures:
            self.capture("quarter-return")
        self.links.append((bookmark, row, clean(label), ref))

    def walk(self):
        page, ref = self.page, self.u("ref")
        roots = self.realm(), self.simulation(), len(self.save_calls)
        for tab in range(self.u("tabs")):
            self.tab(tab)
            for leaf in range(self.u("leaves")):
                self.leaf(leaf)
                assert (self.page, self.u("ref"), self.u("tab"), self.u("leaf")) == (page, ref, tab, leaf)
                assert self.u("cursor") == 0
                self.screens[page] += 1
                lines = self.lines()
                options = self.options()
                marked = {i for i, line in enumerate(lines) if line.startswith("[i]")}
                linked = {self.u("row", i) for i, (op, _) in enumerate(options) if op == E["PG_MANUAL"]}
                assert linked == marked, (page, ref, tab, leaf, linked, marked, lines)
                if page == "SHEET":
                    visible = [clean(line) for line in lines]
                    selectable = {self.u("row", i) for i in range(len(options))}
                    for row in range(3, 17):
                        if row not in selectable and sheet_expected("[i] " + visible[row], visible):
                            self.semantic_findings[(page, visible[row], "Expected a selectable information row")] += 1
                for index, (op, topic) in enumerate(options):
                    assert self.u("cursor") == index and self.options() == options
                    if op == E["PG_MANUAL"]:
                        row = self.u("row", index)
                        self.link(topic, row, lines[row])
                    if index + 1 < len(options):
                        self.key("down", page)
        assert (self.realm(), self.simulation(), len(self.save_calls)) == roots

    def run_case(self, label, action):
        start = (sum(self.screens.values()), len(self.links), len(self.buttons))
        try:
            action()
        except AssertionError as error:
            failure = {"case": label, "frame": self.p.frame_count, "error": repr(error),
                       "check": traceback.extract_tb(error.__traceback__)[-1].line, "state": self.dump()}
            self.failures.append(failure)
            print(f"FAIL {label} frame {failure['frame']}: {failure['check']} {failure['error']}", flush=True)
            if not self.settled():
                raise
        finally:
            self.roots.append({"case": label, "screens": sum(self.screens.values()) - start[0],
                               "links": len(self.links) - start[1], "pad_span": [start[2], len(self.buttons)]})

    def scan(self, page, ref=0, label=None):
        def action():
            self.enter(page, ref)
            self.walk()
        self.run_case(label or f"{page}:{ref}", action)


def live(run):
    run.desk()
    run.nav("SHEET", E["SHEET_OWNER"])
    run.walk()
    run.nav("SHEET", E["SHEET_HOUSE"])
    run.walk()
    run.nav("SHEET", E["SHEET_SITE"])
    run.walk()
    run.nav("SHEET", E["SHEET_CREW"])
    run.walk()
    run.desk()
    run.nav("MANUAL", E["HI_INDEX"])
    run.walk()

    run.shifts(earn=55)
    run.travel(E["CITY"])
    run.district(0)
    run.act("BUY", E["DISTRICT"])
    run.desk()
    run.nav("CANDIDATES")
    run.nav("CANDIDATE", 0)
    run.act("RECRUIT", 0)
    run.desk()
    run.nav("OFFICERS")
    run.nav("OFFICER", 0)
    run.nav("WATCH", 0)
    run.act("ASSIGN", (E["DISTRICT"] << 4) | 1)
    assert run.lease(E["DISTRICT"], "officer") == 1
    # Begin the trail from a real root after the signed setup exhausted bookmarks.
    run.here()
    run.desk()
    run.nav("SHEET", E["SHEET_OWNER"])
    trail = []
    for ref in (E["SHEET_WARD"], E["SHEET_SITE"] + E["DISTRICT"], E["SHEET_PERSON"]):
        run.highlight("PG_SHEET", ref)
        trail.append(run.position())
        run.key("a", "SHEET")
    assert run.lines()[1] == "Inez Shaw"
    run.walk()
    for position in reversed(trail):
        run.back("SHEET")
        assert run.position() == position
    index = [run.articles[article] for position, _, _, article in run.links
             if position[0] == E["PG_MANUAL"] and position[1] == E["HI_INDEX"]]
    titles = [article["lines"][1].casefold() for article in index]
    assert titles == sorted(set(titles))
    expected = set(range(E["HI_TERM_COUNT"]))
    for name, count, skip in (("TECH", "HX_TOTAL", 0), ("SKILL", "HS_TOTAL", 1), ("GOOD", "GOODS", 0),
                              ("GEAR", "HG_COUNT", 0), ("CLASS", "HV_COUNT", 0)):
        base = E[f"HI_{name}_BASE"]
        expected.update(range(base + skip, base + E[count]))
    expected.update(range(E["HI_LEASE"], E["HI_DETAIL_END"]))
    assert len(index) == len(expected) and {article["topic"] for article in index} == expected


def receipt_routes(run):
    """Make orders with normal pad inputs, then inspect their separate receipts."""
    base = run.s["_realm"]
    hours = base + TABLE["Realm"]["hours"][0]
    run.write("Realm", base, cash=100, where=E["CITY"], route=0, crisis=0)
    run.enter("TECHNIQUE", E["HX_HAULAGE"])
    run.pick(E["OP_REVIEW"] + E["ACT_RESEARCH"], E["HX_HAULAGE"], "CONFIRM")
    run.pick("OP_ACCEPT", target="NEWS")
    run.rank = 1
    run.walk()
    run.back("TECHNIQUE")

    leader = hours + TABLE["Hours"]["leader"][0]
    run.write("HoursLeader", leader, rank=3, xp=132)
    science = hours + TABLE["Hours"]["science"][0]
    run.m[2, science + E["HX_VENTILATION"]] = 1
    run.enter("HOURS_DISPATCH", 0)
    run.pick(E["OP_REVIEW"] + E["ACT_POLICY"], E["HS_LAMP_ROUND"], "CONFIRM")
    run.pick("OP_ACCEPT", target="NEWS")
    run.walk()
    run.back("HOURS_DISPATCH")

    run.enter("SUPPLY", E["HOME_PIT"])
    run.tab(1)
    for price in (E["HH_BID_MAX"], 0):
        run.pick(E["OP_REVIEW"] + E["ACT_PLEDGE"], E["HOME_PIT"] | price << 2, "CONFIRM")
        run.pick("OP_ACCEPT", target="NEWS")
        run.walk()
        run.back("SUPPLY")


def fixtures(run, high):
    run.seed(high)
    if high:
        # Crisis/route facts belong to the Owner sheet. Quotes elsewhere should be open.
        run.write("Realm", run.s["_realm"], route=0)
    for page, count in (
        ("DESK", 1), ("CABINET", 1), ("SCIENCE", 1), ("TECHNIQUE", E["HX_TOTAL"]),
        ("GUIDE", 1), ("LAB", 1), ("PATHS", 1), ("COUNCIL", 1), ("VOTES", 1),
        ("BANK", 1), ("CLUB", 1), ("FINANCE", 1), ("NOTEBOOK", E["WARDS"]),
        ("DEMAND", 1), ("LOANS", 1), ("REPORT", E["TITLES"]),
        ("OFFICERS", 1), ("OFFICER", E["STAFF"]),
        ("HOURS_DISPATCH", 3), ("TRAINING", 3), ("WATCH", 3), ("OFFICE", 3),
        ("POST", E["TITLES"]), ("CANDIDATES", 1), ("CANDIDATE", E["HOURS_CANDIDATES"]),
        ("CASES", 1), ("CASE", E["HOURS_CASES"]), ("TREASURY", 1), ("RELIC", E["HOURS_CASES"]),
        ("FACTIONS", 1), ("FACTION", E["HOURS_FACTIONS"]), ("PORT", 5),
        ("HOURS_MARKET", E["GOODS"]), ("GOOD", E["GOODS"]),
    ):
        for ref in range(count):
            run.location(E["CITY"])
            run.scan(page, ref)
    run.scan("OFFICE", E["NONE"], "House articles")
    run.scan("APPEAL", E["NONE"], "Court register")
    for ref in (E["PR_INDEX"], *range(E["PR_HELD"], E["PR_TOTAL"])):
        run.scan("PRIMER", ref)
    observed = {run.articles[article]["topic"] for pos, _, _, article in run.links
                if pos[0] == E["PG_HOURS_DISPATCH"]}
    expected = set(range(E["HI_SKILL_BASE"] + 1, E["HI_SKILL_BASE"] + E["HS_TOTAL"]))
    assert observed == expected, (observed, expected)
    for page, count in (("RISK", E["TITLES"]), ("SECURITY", E["TITLES"]),
                        ("UPKEEP", E["TITLES"]),
                        ("CREWS", E["PITS"]), ("SUPPLY", E["PITS"]), ("PLANS", E["PITS"]), ("ORDERS", E["PITS"])):
        for ref in range(count):
            run.location(min(ref, E["RELAY"]) if ref < E["DISTRICT"] else E["CITY"])
            run.scan(page, ref)
    for ref in sheet_refs():
        if high and ref == E["SHEET_OWNER"]:
            run.write("Realm", run.s["_realm"], route=1)
        elif high:
            run.write("Realm", run.s["_realm"], route=0)
        local = (ref - E["SHEET_SITE"] if E["SHEET_SITE"] <= ref < E["SHEET_SITE"] + E["DISTRICT"]
                 else ref - E["SHEET_CREW"] if ref >= E["SHEET_CREW"] else E["CITY"])
        for place, context in ((local, "local"), (E["CHAPEL"], "remote")):
            if context == "remote" and ref in (E["SHEET_HOUSE"], E["SHEET_OWNER"]):
                continue
            run.location(place)
            run.scan("SHEET", ref, f"SHEET:{ref}:{context}")
    if not high:
        run.run_case("signed patent, skill, and coal bid receipts", lambda: receipt_routes(run))
    else:
        base = run.s["_realm"]
        hours = base + TABLE["Realm"]["hours"][0]
        run.write("Hours", hours, cases=[E["CASE_CLOSED"]] * E["HOURS_CASES"], relic=[255] * 3)
        run.scan("TREASURY", label="TREASURY:awarded")
        for ref in range(E["HOURS_CASES"]):
            run.scan("RELIC", ref, f"RELIC:{ref}:awarded")
        for ref in range(8):
            run.scan("APPEAL", ref, f"APPEAL:{ref}:heard")
        run.write("Hours", hours, duties=255, acclaim=85, article=1, ratified=15)
        run.scan("OFFICE", E["NONE"], "Articles after ratification")
        for ref in range(8):
            run.scan("APPEAL", ref, f"APPEAL:{ref}:filed")
        for ending in range(E["SEALED"], E["DEVOURED"] + 1):
            run.write("Realm", base, ending=ending)
            run.scan("SHEET", E["SHEET_OWNER"], f"SHEET:owner:ending-{ending}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--profile", choices=("live", "low", "high"), required=True)
    parser.add_argument("--strict-topics", action="store_true", help="Fail when a topic or its explanatory text mismatches")
    args = parser.parse_args()
    assert args.rom.with_suffix(".noi").is_file(), "Use the matching symbol file alongside the cartridge"
    run = Sweep(args.folder, args.rom)
    try:
        run.launch()
        assert not run.save_calls
        if args.profile == "live":
            run.run_case("ordinary signed-deed route", lambda: live(run))
        else:
            fixtures(run, args.profile == "high")
    finally:
        result, battery = run.stop()
        result.update(profile=args.profile, edition="House of Hours", journal_version=JOURNAL_VERSION,
                      pyboy=version("pyboy"), rom_sha256=digest(args.rom),
                      symbols_sha256=digest(args.rom.with_suffix(".noi")),
                      screens=dict(run.screens), roots=run.roots, links=run.links, articles=run.articles,
                      save_calls=run.save_calls, battery_zero=bool(battery) and not any(battery), failures=run.failures,
                      semantic_findings=[(*key, count) for key, count in sorted(run.semantic_findings.items())])
        with gzip.open(args.folder / f"{args.profile}.json.gz", "wt", encoding="utf-8") as stream:
            json.dump(result, stream, separators=(",", ":"))
    print(f"{args.profile}: {sum(run.screens.values())} sections, {len(run.links)} readable returns, "
          f"{len(run.buttons)} presses, {len(run.failures)} controller failures, "
          f"{sum(run.semantic_findings.values())} semantic mismatches", flush=True)
    assert not run.failures and not run.save_calls and result["battery_zero"]
    assert not args.strict_topics or not run.semantic_findings, run.semantic_findings


if __name__ == "__main__":
    main()
