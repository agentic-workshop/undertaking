#!/usr/bin/env python3
"""Cartridge campaign qualification. All state changes use the Game Boy pad."""
import hashlib
import io
import json
import os
import re
import statistics
import sys
from tempfile import TemporaryDirectory
from argparse import ArgumentParser
from importlib.metadata import version
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path

from pyboy import PyBoy

MINE = Path(__file__).resolve().parents[1]
ROOT = MINE / "campaign"
TRIAL = os.environ.get("UNDERTAKING_TRIAL") == "1"
HOURS = os.environ.get("UNDERTAKING_HOURS") == "1"
if TRIAL and HOURS:
    raise ValueError("Select one of UNDERTAKING_TRIAL or UNDERTAKING_HOURS")
BUILD = MINE / "build" / ("campaign-hours" if HOURS else "campaign-trial" if TRIAL else "campaign")
# Reuse the real opening checks without executing the 256 KiB qualification.
spec = spec_from_file_location("opening", MINE / "house/playtest.py")
intro = module_from_spec(spec)
spec.loader.exec_module(intro)
from qualify_rom import check_bank_references, read_symbols, zoom_wram_layout, FIXED_SECTIONS

ROM = BUILD / "undertaking.gbc"
CAMPAIGN = 16
STACK_FLOOR = 0xdd50 if HOURS else 0xdc80
JOURNAL_VERSION = 7 if HOURS else 6 if TRIAL else 5
DEFAULT_SYMBOLS = ROM.with_suffix(".noi")
# The offline kit includes its own linked ROM and symbols. Importing the
# controller driver in a fresh checkout need not depend on a previous build.
SYMBOLS = read_symbols(DEFAULT_SYMBOLS) if DEFAULT_SYMBOLS.is_file() else None
digest = intro.digest


def symbols_for(rom):
    adjacent = rom.with_suffix(".noi")
    if rom != ROM and adjacent.is_file():
        return read_symbols(adjacent)
    # Header-only comparison ROMs intentionally reuse the main link.
    return SYMBOLS if SYMBOLS is not None else read_symbols(DEFAULT_SYMBOLS)


def edition_source(path, defines):
    """Read the declarations included by the native edition flags."""
    enabled = [True]
    lines = []
    source = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
    for line in source.splitlines():
        if line.startswith("#"):
            directive, *args = line.split()
            if directive in ("#ifdef", "#ifndef"):
                enabled.append(enabled[-1] and ((args[0] in defines) == (directive == "#ifdef")))
            elif directive == "#else":
                enabled[-1] = enabled[-2] and not enabled[-1]
            elif directive == "#endif":
                enabled.pop()
            elif directive in ("#if", "#elif"):
                raise ValueError(f"Unsupported edition directive in {path.name}: {line}")
        elif enabled[-1]:
            lines.append(line)
    assert enabled == [True], path
    return "\n".join(lines)


def declarations():
    """Label observed bytes using the same packed SDCC layout."""
    enums, tables = {}, {}
    # The packed House from house/house.h forms the last 44 bytes of the
    # original journal. The Reach state follows it, with no intervening pad.
    size = {"uint8_t": 1, "char": 1, "uint16_t": 2, "House": 44}
    defines = {"MINE_BANKED_ROM", "MINE_HOUSE", "MINE_CAMPAIGN"}
    headers = ["campaign.h", "album.h", "primer.h", "socket.h"]
    if TRIAL or HOURS:
        defines.add("MINE_TRIAL")
        headers.append("trial.h")
    if HOURS:
        defines.add("MINE_HOURS")
        headers.insert(0, "hours/state.h")
    for filename in headers:
        src = edition_source(ROOT / filename, defines)
        for _, body in re.findall(r"enum\s*(\w*)\s*{([^{}]+)};", src):
            k = 0
            for item in body.split(","):
                if not item.strip():
                    continue
                name, _, value = item.partition("=")
                if value:
                    k = int(value.strip(), 0)
                enums[name.strip()] = k
                k += 1
        for body, record in re.findall(r"typedef struct\s*{([^{}]+)}\s*(\w+);", src):
            if record == "Claim":
                continue
            offsets = tables[record] = {}
            cursor = 0
            for decl in body.split(";"):
                if not decl.strip():
                    continue
                kind, names = decl.split(None, 1)
                unit = size[kind]
                for field in names.strip().split(","):
                    name, *dims = re.findall(r"\w+", field)
                    count = 1
                    for dim in dims:
                        count *= int(dim) if dim.isdigit() else enums[dim]
                    offsets[name] = (cursor, unit)
                    cursor += unit * count
            size[record] = cursor
    return enums, tables, size


E, TABLE, SIZE = declarations()
# PG_TOTAL is the exclusive upper bound. OP_BACK can use that same
# value and must not be followed as if it opened a page called TOTAL.
PAGES = {n: key[3:] for key, n in E.items() if key.startswith("PG_") and n < E["PG_TOTAL"]}
assert E["OP_BACK"] not in PAGES


def chart():
    """Keep the historical 7 × 5 witnesses at their original journal IDs."""
    cols, rows = E["ATLAS_COLS"], E["ATLAS_ROWS"]
    w, h = E["CHART_COLS"], E["CHART_ROWS"]
    x0, y0 = (cols-w)//2, (rows-h)//2
    inset = [(x+x0,y+y0) for y in range(h) for x in range(w)]
    outer = [(x,y) for y in range(rows) for x in range(cols) if (x,y) not in inset]
    assert len(inset) == E["HEXES"] and len(inset) + len(outer) == E["ATLAS_SIZE"]
    return tuple(inset+outer)


ATLAS = chart()


def distance(start, end):
    """Reference axial distance on the odd-row survey."""
    x,y = ATLAS[start]
    u,v = ATLAS[end]
    q,r = x - y//2 - u + v//2, y - v
    return max(abs(q), abs(r), abs(q+r))


def journal_records(ram):
    """Identify written payloads and headers independently of SRAM power-on fill."""
    stamps = []
    versions = range(4, JOURNAL_VERSION + 1) if TRIAL or HOURS else (5,)
    for number in (0,1):
        slot = ram[number*4096:(number+1)*4096]
        header = slot[4080:4093]
        if len(slot)!=4096 or header[:2]!=b"UT" or header[2] not in versions:
            continue
        size = int.from_bytes(header[10:12],"little")
        stamps.append(dict(number=number, turn=int.from_bytes(header[7:9],"little"), size=size,
                           sha256=hashlib.sha256(slot[:size]+header).hexdigest()))
        if TRIAL or HOURS:
            stamps[-1]["version"]=header[2]
    return stamps


def addresses(seed, street):
    """Predict every office from the deed, independent of the display."""
    assert sorted(street) == list(range(9)) and street[4] == 4
    cells = [None] * 9
    cells[4] = 6 + 5 * E["TOWN_COLS"]
    for i, ward in enumerate(w for w in street if w < 4):
        x = 2 + 7*(i&1) + ((seed>>i)&1)
        y = 2 + 5*(i//2) + ((seed>>(4+i//2))&1)
        cells[ward] = x + y * E["TOWN_COLS"]
    offices = [(4+4*((seed>>6)&1),1), (11,4+((seed>>7)&1)),
               (4+4*((seed>>8)&1),9), (1,4+((seed>>9)&1))]
    for (x,y), office in zip(offices, (w for w in street if w > 4)):
        cells[office] = x + y * E["TOWN_COLS"]
    assert len(set(cells)) == 9 and all(0 <= i < E["TOWN_SIZE"] for i in cells)
    return cells


def inspect():
    data, s = ROM.read_bytes(), symbols_for(ROM)
    banks, trailing = divmod(len(data), 16384)
    assert not trailing and len(data) == 32768 << data[0x148] <= 4 * 1024**2
    assert "_reach_node" in s and "_reach_cell" in s
    assert all(int(k[8:]) < banks for k in s if k.startswith("l__CODE_"))
    assert data[0x143] == 0xc0 and data[0x147] == 0x1b and data[0x149] == 2
    assert data[0x14d] == (-sum(data[0x134:0x14d]) - 25) % 256
    assert int.from_bytes(data[0x14e:0x150], "big") == (sum(data)-sum(data[0x14e:0x150])) % 65536
    if HOURS:
        assert banks == 128 and data[0x134:0x143].rstrip(b"\0") == b"UNDERTAKINGHRS"
    else:
        assert data[0x134:0x13f] == b"UNDERTAKING"
    alternate = ROM.with_name("undertaking-volatile.gbc")
    alt = alternate.read_bytes()
    assert len(alt) == len(data) and alt[0x147] == 0x19 and alt[0x149] == 0
    assert alt[0x14d] == (-sum(alt[0x134:0x14d]) - 25) % 256
    assert int.from_bytes(alt[0x14e:0x150], "big") == (sum(alt)-sum(alt[0x14e:0x150])) % 65536
    changes = [i for i, (a,b) in enumerate(zip(data, alt)) if a != b]
    assert set(changes) <= {0x147, 0x149, 0x14d, 0x14e, 0x14f}
    used = [max(s["s__"+key]+s["l__"+key] for key in FIXED_SECTIONS)]
    for bank in range(1, banks):
        key = f"__CODE_{bank}"
        length = s.get("l"+key, 0)
        if length:
            assert s["s"+key] == (bank << 16) | 0x4000
        used.append(length)
    assert max(used) <= 16384
    assert s["_mine_zoom_cache_ceiling"] <= s["_house_video"] == 0xda40
    assert s["_house"] == 0xdc10
    album = 0xd540 if HOURS else 0xd400
    assert s["_realm"] == 0xd000 and s["_dormant"] == s["_album"] == album
    assert s["_reading"] == 0xdc40 and s["_reading"] + 64 <= STACK_FLOOR
    extra_leaders = 42 if HOURS else 0
    assert TABLE["Realm"]["copy"] == (868 + extra_leaders,44)
    assert TABLE["Realm"]["rail"][0] == 912 + extra_leaders
    assert s["_realm"] + SIZE["Realm"] <= s["_album"]
    assert s["_album"] + SIZE["Album"] <= s["_house_video"]
    objects = [MINE / name for name in re.findall(r"^(build/"+re.escape(BUILD.name)+r"/\S+\.o)\s+",
                                                  ROM.with_suffix(".map").read_text(), re.M)]
    assert len(objects) >= 60
    calls = check_bank_references(s, objects, tail_calls=True)
    for caller, name, bank in [("game","_house_play",8), ("ui","_house_enter",9),
                               ("screen","_campaign_play",21), ("sim","_campaign_tick",16),
                               ("navigation","_campaign_act",19), ("sleeper","_campaign_manage",17)]:
        assert calls[caller+".o"][name]["bank"] == bank
    zoom = zoom_wram_layout(data, s, required=True)
    free = 0xd000-s["s__INITIALIZED"]-s["l__INITIALIZED"]
    assert free >= 0
    return dict(rom_sha256=digest(ROM), symbols_sha256=digest(ROM.with_suffix(".noi")),
                rom_bytes=len(data), header="CGB only, MBC5 + RAM + battery", sram_bytes=8192,
                volatile_sha256=digest(alternate), header_change_offsets=changes,
                bank_bytes=used, used_bytes=sum(used), fixed_wram_free=free,
                camera_cache_bytes=zoom["size"], stack_floor=hex(STACK_FLOOR),
                objects_checked=len(objects), album_bytes=SIZE["Album"], realm_bytes=SIZE["Realm"],
                cross_bank_call_sites=sum(len(c["assembly_lines"]) for obj in calls.values() for c in obj.values()))


class Run(intro.Play):
    """Read game values for assertions and route decisions. Never poke memory."""
    def __init__(self, folder, ram=None, trace=False, rom=ROM, rules=None):
        self.out = folder
        folder.mkdir(parents=True, exist_ok=True)
        self.trace = trace
        self.s = symbols_for(rom)
        self.p = PyBoy(io.BytesIO(rom.read_bytes()), window="null", sound_emulated=False,
                       ram_file=io.BytesIO(ram) if ram else None)
        self.p.set_emulation_speed(0)
        self.m = self.p.memory
        self.hours = "_hours_scroll_begin" in self.s
        if self.hours != HOURS:
            raise ValueError("Select UNDERTAKING_HOURS=1 for the Hours ROM")
        self.trial = not self.hours and "_trial_imported" in self.s
        if self.trial and not TRIAL:
            raise ValueError("Set UNDERTAKING_TRIAL=1 for the trial ROM")
        self.rules = (31 if self.trial else 0) if rules is None else rules
        assert 0 <= self.rules <= (31 if self.trial else 0)
        # The v4 transfer tests also play the old cartridge with its own
        # symbol table, wrapping maps and nine-cell office index.
        self.reach = "_reach_cell" in self.s
        # Historical Hours witnesses predate the dedicated return stack and
        # input queue. Read the memory boundary for the linked ROM.
        self.stack_floor = STACK_FLOOR if "_menu_state" in self.s else (0xdc80 if self.reach else 0xdc40)
        self.h = self.s["_house"]
        self.v = self.s["_house_video"]
        self.ui = self.s["_ui"]
        self.sim = self.s["_mine_sim"]
        self.buttons = []
        self.captures = {}
        self.events = []
        self.objects = self.scanline = 0
        self.min_sp = 0xe000
        self.pages = set()
        self.timings = {}
        self.p.tick(200, True, False)
        assert self.m[self.ui+4] == 6

    def read(self, rec, base, name, index=0):
        pos, width = TABLE[rec][name]
        address = base+pos+index*width
        assert width in (1, 2)
        return self.m[2,address] if width==1 else self.m[2,address] | (self.m[2,address+1]<<8)

    def r(self, name, index=0):
        return self.read("Realm", self.s["_realm"], name, index)

    def u(self, name, index=0):
        return self.read("Album", self.s["_album"], name, index)

    def lease(self, i, name, report=None):
        base = self.s["_realm"]+TABLE["Realm"]["site"][0]+i*SIZE["Holding"]
        if report:
            return self.read("Ledger", base+TABLE["Holding"][report][0], name)
        return self.read("Holding", base, name)

    def agent(self, i, name):
        base = self.s["_realm"]+TABLE["Realm"]["officer"][0]+i*SIZE["Officer"]
        return self.read("Officer", base, name)

    def lines(self):
        start = self.s["_album"]+TABLE["Album"]["line"][0]
        return [bytes(self.m[x:x+40]).split(b"\0")[0].decode("ascii","replace")
                for x in range(start, start + 720, 40)]

    def dump(self):
        return dict(frame=self.p.frame_count, page=self.page, cursor=self.u("cursor"),
                    ready=self.u("ready"), invalid=self.u("invalid"),
                    cash=self.r("cash"), turn=self.r("turn"), area=self.r("where"),
                    stock=[self.r("inventory",i) for i in range(7)],
                    controls=self.options(), last=self.buttons[-3:], screen=self.lines())

    @property
    def page(self):
        if self.house(intro.PAGE) != CAMPAIGN:
            return f'opening-{self.house(intro.PAGE)}'
        return PAGES.get(self.u("page"), "unknown")

    def advance(self, frames):
        for _ in range(frames):
            self.p.tick(1, True, False)
            self.min_sp = min(self.min_sp, self.p.register_file.SP)
            assert self.min_sp >= self.stack_floor
            if self.m[0xff70]&7<=2 and self.house(intro.PAGE):
                assert self.m[0xff40] & 128
                assert not self.m[self.v+intro.INVALID], (self.page, self.m[self.v+intro.INVALID])
            assert self.m[self.s["_mine_zoom_failure"]] == 0, (self.p.frame_count, self.buttons[-5:])

    def settled(self):
        return self.m[0xff70]&7==2 and self.house(intro.PAGE)==CAMPAIGN and self.u("ready")==1 and 0<self.u("page")<E["PG_TOTAL"]

    def check(self, page=None):
        if page:
            assert self.page == page, (page, self.dump())
        assert self.settled() and not self.u("invalid"), self.dump()
        assert self.m[0xff4a] == 0 and self.m[0xff4b] == 7
        assert self.m[self.v+intro.PATCHES] <= 24
        assert self.u("choices") <= 12 and self.u("cursor") < max(1, self.u("choices"))
        assert self.r("active") < E["PITS"]
        assert self.r("home") < (E["ATLAS_SIZE"] if self.reach else E["HEXES"])
        assert self.r("where") in (*range(8), 255)
        self.pages.add(self.page)
        self.oam()

    def oam(self):
        oam = self.m[0xfe00:0xfea0]
        counts = [0]*144
        total = 0
        # The LCD accepts an object on Y alone, even when X clips it.
        for y in oam[::4]:
            if 8<y<160:
                total += 1
                for line in range(max(0, y-16), min(144,y-8)):
                    counts[line] += 1
        self.objects = max(self.objects, total)
        self.scanline = max(self.scanline, max(counts))
        assert self.objects<=40 and self.scanline<=10, (self.page,total,max(counts))

    def capture(self, name):
        assert name not in self.captures, name
        image = self.p.screen.image
        assert image.size==(160,144) and len(image.getcolors())>3, name
        self.oam()
        path = self.out / (name+".png")
        image.save(path)
        self.captures[name] = dict(frame=self.p.frame_count, sha256=digest(path), page=self.page,
                                   seed=f'{self.r("seed"):04X}', turn=self.r("turn"), cash=self.r("cash"),
                                   where=self.r("where"), tick=self.state(intro.CLOCK),
                                   sold=self.state(intro.SOLD), due=self.house(intro.DUE))

    def key(self, button, expected=None, allow_error=False):
        n, old = self.p.frame_count, self.page
        self.buttons.append((n,button))
        self.p.button(button, delay=4)
        # The previous session's working page can remain in battery RAM
        # until the boot dispatcher clears it. Wait through that handoff.
        # On the linked menu, Back resolves on release. Let a four-frame
        # press be sampled and released before checking the next page's
        # ready flag. The old page remains ready during the hold itself.
        settle = 8 if button == "b" and "_menu_poll" in self.s else 5
        self.advance(22 if old=="opening-0" and expected in ("RESUME","ORIGIN") else settle)
        if expected == "field":
            self.wait(lambda: self.house(intro.PAGE)==intro.FIELD, 240)
            self.advance(64)
            assert self.r("looking")
        elif expected == "deed":
            self.wait(lambda: self.house(intro.PAGE)==intro.DEED and self.m[self.v+intro.READY], 240)
            self.advance(4)
        else:
            self.wait(self.settled, 480)
            self.advance(3)
            self.check(expected)
            assert allow_error or self.page!="BAD", self.dump()
        dt = self.p.frame_count-n
        if self.trace:
            print(f'{n:6} {old:>10} {button:>6} {self.page:>10} {dt:3}f {self.r("turn"):3} cash {self.r("cash")}',flush=True)
        key = "navigate" if old!=self.page else "action" if button in ("a","b") else "cursor"
        self.timings.setdefault(key, []).append(dt)

    def options(self):
        return [(self.u("opcode",i), self.u("param",i)) for i in range(min(12,self.u("choices")))]

    def find(self, opname, arg=None):
        op = E[opname] if isinstance(opname, str) else opname
        # On the earlier journal witnesses the common controls start
        # at 70. Keep the cartridge output raw and translate just the
        # requested command. Pages and economic orders retain their IDs.
        if "_page_waybill" not in self.s and E["OP_BACK"] <= op <= E["OP_STATION"]:
            op = 70 + op - E["OP_BACK"]
        return next((i for i,(x,y) in enumerate(self.options()) if op==x and (arg is None or y==arg)), None)

    def leaf(self, index):
        """Read a chunk within the current Hours subject or a legacy leaf."""
        if "_page_primer" not in self.s:
            return
        n=self.u("leaves")
        assert 0<=index<n<=16, (index, self.dump())
        if self.hours:
            key = "up" if index<self.u("leaf") else "down"
            for _ in range(1 + 12*abs(index - self.u("leaf"))):
                if self.u("leaf")==index:
                    return
                self.key(key,self.page)
            raise AssertionError((index, self.dump()))
        for _ in range(n):
            if self.u("leaf")==index:
                return
            self.key("right",self.page)
        raise AssertionError((index, self.dump()))

    def tab(self, index):
        """Select an Hours subject with Left or Right."""
        assert self.hours and 0<=index<self.u("tabs"), (index, self.dump())
        old = self.u("tab")
        direction = "left" if old>index else "right"
        for _ in range(abs(old-index)):
            self.key(direction,self.page)
        assert self.u("tab")==index, (index, self.dump())

    def seek_hours(self, op, arg, alternative):
        """Search by visiting the visible chunks and subjects on the pad."""
        row = self.find(op,arg)
        if row is not None or (alternative is not None and self.find(alternative,arg) is not None):
            return row
        original = (self.u("tab"),self.u("leaf"))
        for tab in range(self.u("tabs")):
            self.tab(tab)
            for chunk in range(self.u("leaves")):
                self.leaf(chunk)
                if (tab,chunk)==original:
                    continue
                row = self.find(op,arg)
                if row is not None or (alternative is not None and self.find(alternative,arg) is not None):
                    return row
        return None

    def seek(self, op, arg=None, alternative=None):
        if self.hours:
            return self.seek_hours(op,arg,alternative)
        n=self.u("leaves") if "_page_primer" in self.s else 1
        for i in range(max(1,n)):
            if i:
                self.key("right",self.page)
            row=self.find(op,arg)
            if row is not None:
                return row
            if alternative is not None and self.find(alternative,arg) is not None:
                return None
        return None

    def highlight(self, op, arg=None):
        row = self.seek(op,arg)
        assert row is not None, (op, arg, self.dump())
        count = self.u("choices")
        for _ in range(count):
            diff = row - self.u("cursor")
            if not diff:
                break
            up = diff<0 if self.hours else diff%count>count//2
            self.key("up" if up else "down")
        assert self.u("cursor")==row, (op, self.dump())

    def pick(self, op, arg=None, target=None, allow_error=False):
        self.highlight(op,arg)
        self.key("a", target, allow_error)

    def nav(self, page, arg=None):
        self.pick("PG_"+page, arg, page)

    def act(self, action, arg=0, error=None):
        code = E["ACT_"+action]
        op = E["OP_ACTION"]+code
        if self.seek(op,arg,E["OP_REVIEW"]+code) is None:
            self.pick(E["OP_REVIEW"]+code,arg,"CONFIRM")
            self.pick("OP_ACCEPT",allow_error=bool(error))
        else:
            self.pick(op,arg,allow_error=bool(error))
        if error:
            self.check("BAD")
            assert self.u("result")==E[error], (error, self.dump())
            self.key("b")
            return
        self.events.append([self.p.frame_count,action,arg,self.r("turn"),self.r("cash")])
        if self.page=="NEWS":
            self.key("b")

    def back(self, page=None):
        self.key("b",page)

    def desk(self):
        legacy_house = self.hours and self.page == "CABINET" and "_menu_region" not in self.s
        if self.page != "DESK" and not legacy_house:
            self.key("select","DESK")

    def here(self):
        self.desk()
        if "_menu_region" not in self.s:
            self.pick("OP_HERE")
            return
        place, home = self.r("where"), self.r("home")
        if place == E["CITY"]:
            page = "TOWN"
        elif place < E["PITS"] and self.lease(place, "owned"):
            page = "MINE"
        else:
            self.pick("PG_WORLD")
            self.check_map_destination("WORLD")
            self.point(home)
            self.key("a", PAGES[E["PG_TERMS"]])
            page = {E["CHAPEL"]: "CHAPEL", E["PEAK"]: "MOUNT",
                    E["NONE"]: "WILD" if home < E["HEXES"] else "RANGE"}.get(place, "LAND")
        self.pick("PG_" + page)
        self.check_map_destination(page)

    def check_map_destination(self, page):
        if self.page == "HOURS_REVIEW":
            self.back(page)
        self.check(page)

    def station(self, n):
        """Project an independent station address from the deed."""
        if n < E["PLACES"]:
            return self.r("posts", n)
        assert self.reach and n < E["STATIONS"]
        seed = self.r("seed")
        zone = (5*(n-E["PLACES"]) + ((seed ^ (seed >> 8)) & 255)) % 12
        draw = ((seed + 29 + 53*zone)*40503) & 65535
        draw ^= draw >> 7
        dx, dy = (draw & 255) % 3 + 1, draw >> 8
        if 4 <= zone < 8:
            x = dx + (zone & 1)*12
            y = (4 if zone < 6 else 7) + (dy & 1)
        else:
            x = dx + (zone % 4)*4
            y = (1 if zone < 4 else 9) + dy % 3
        return ATLAS.index((x,y))

    def overlay(self, gap=0):
        """Press A+B on a map. Positive gaps press A first, negative press B."""
        self.check()
        page, start = self.page, self.p.frame_count
        assert self.reach and page in ("WORLD","TOWN","TRACE") and abs(gap) <= 2
        before = self.u("overlay")
        for elapsed in range(abs(gap) + 5):
            for key, when in (("a",max(-gap,0)), ("b",max(gap,0))):
                if elapsed == when:
                    self.buttons.append((self.p.frame_count,key))
                    self.p.button(key, delay=4)
            self.advance(1)
        self.wait(self.settled, 480)
        self.advance(3)
        self.check(page)
        assert self.u("overlay") == 1-before, (page,gap,self.dump())
        self.timings.setdefault("overlay", []).append(self.p.frame_count-start)

    def point(self, want, town=False):
        get = lambda: self.u("city") if town else self.r("focus")
        page = "TOWN" if town else "WORLD"
        self.check(page)
        if self.reach:
            w,h = (E["TOWN_COLS"],E["TOWN_ROWS"]) if town else (E["ATLAS_COLS"],E["ATLAS_ROWS"])
        else:
            w,h = (3,3) if town else (E["CHART_COLS"],E["CHART_ROWS"])
        def pos(cell):
            assert 0 <= cell < w*h, (cell,page)
            return ATLAS[cell] if self.reach and not town else (cell%w, cell//w)
        here = list(pos(get()))
        end = pos(want)
        for i,(n,positive,negative) in enumerate(((w,"right","left"), (h,"down","up"))):
            step = end[i] - here[i]
            if not self.reach:
                step %= n
                if step > n//2:
                    step -= n
            for _ in range(abs(step)):
                self.key(positive if step>0 else negative, page)
                here[i] = (here[i] + (1 if step>0 else -1)) % n
                assert pos(get()) == tuple(here), (want,here,self.dump())
        assert get()==want, (want,self.dump())

    def travel(self, place, label=None, hex_id=None):
        goal = self.r("posts",place) if hex_id is None else hex_id
        contextual = "_menu_region" in self.s
        self.desk()
        if contextual:
            self.pick("PG_WORLD")
            self.check_map_destination("WORLD")
        else:
            self.nav("WORLD")
            assert self.r("focus")==self.r("home")
        self.point(goal)
        if label:
            if self.reach:
                # Snapshot midway through the 32-poll pulse. Exactly at the
                # changeover two LCD cores can latch different cursor radii.
                # Wait on the open map, retaining every input and video frame.
                self.wait(lambda: 8 <= self.u("frame") % 32 <= 24, 32)
                self.check("WORLD")
                assert self.r("focus") == goal
            self.capture(label)
        if contextual:
            self.key("a",PAGES[E["PG_TERMS"]])
            assert self.u("ref")==goal, self.dump()
            self.key("a")
            self.check_map_destination("RIDE")
        else:
            self.key("a","RIDE")
        before = self.r("turn")
        d = distance(self.r("home"), goal)
        self.act("TRAVEL",goal)
        if contextual and self.page == "HOURS_REVIEW":
            self.back()
        assert self.r("where")==place and self.r("home")==goal
        assert 1 <= self.r("turn")-before <= (d+1)//2

    def address(self, n):
        street = [self.r("street",i) for i in range(9)]
        if self.reach:
            return addresses(self.r("seed"),street)[n]
        assert sorted(street)==list(range(9)) and street[4]==4
        return street.index(n)

    def district(self, n):
        assert self.r("where")==5
        if self.page!="TOWN":
            self.here()
        cell = self.address(n)
        self.point(cell, True)
        contextual = "_menu_region" in self.s
        page = "WARD" if n<4 else ["MARKET","COUNCIL","LAB","BANK","CLUB"][n-4]
        if contextual:
            self.key("a",PAGES[E["PG_CLAUSE"]])
            assert self.u("ref")==cell, self.dump()
            self.key("a")
            self.check_map_destination(page)
        else:
            self.key("a",page)
        assert self.u("ref") == (0 if contextual and n>=4 else n), self.dump()

    def stop(self):
        save = io.BytesIO()
        result = dict(frames=self.p.frame_count, min_sp=hex(self.min_sp),
                      sampled_stack_margin=self.min_sp-self.stack_floor, sampled_sprites=self.objects,
                      sampled_sprites_per_line=self.scanline, pages=sorted(self.pages),
                      pad=self.buttons, hold_frames=4, actions=self.events, captures=self.captures,
                      timings={k:dict(count=len(v),median=statistics.median(v),worst=max(v))
                               for k,v in self.timings.items()})
        self.p.stop(save=True, ram_file=save)
        battery = save.getvalue()
        if self.reach:
            result["journal_records"] = journal_records(battery)
        return result, battery

    def sign_terms(self, target=None):
        self.check("TERMS")
        if self.rules == 0 and self.u("mark"):
            self.pick("OP_RULE",0,"TERMS")
        for bit in (1,2,4,8,16):
            if (self.u("mark") ^ self.rules) & bit:
                self.pick("OP_RULE",bit,"TERMS")
        assert self.u("mark")==self.rules
        self.pick("OP_SIGN_RULES",target=target)
        assert self.r("trial_rules")==self.rules

    def pick_seed(self, seed):
        self.check("ORIGIN")
        self.key("select","ORIGIN")
        assert self.u("draft")==0x51a7
        for i in range(4):
            shift = 12-i*4
            n = ((seed>>shift) - (self.u("draft")>>shift)) & 15
            for _ in range(min(n,16-n)):
                self.key("up" if n<=8 else "down","ORIGIN")
            if i<3 and seed!=self.u("draft"):
                self.key("right","ORIGIN")
        assert self.u("draft")==seed
        self.capture("deed")
        if self.trial:
            self.key("a","TERMS")
            self.sign_terms("deed")
        else:
            self.key("a","deed")
        assert self.r("seed")==seed

    def news(self):
        self.wait(lambda: self.house(intro.PAGE) == intro.REPORT and
                  self.m[self.v + intro.READY], 940)
        self.advance(6)
        assert self.house(intro.CONDITION) == 3 and not self.m[self.sim + intro.LIFT_HP]
        assert self.word(self.h + intro.LEARNED) - self.word(self.h + intro.BROKE) == self.house(intro.LAG)
        till = self.state(intro.CASH)
        assert self.word(self.h + intro.TILL) == till
        assert self.house(intro.DRUM) == 42 + (till - 22) // 2

    def opening_site(self, wanted):
        """Find the venue by its identity on the deed's four-corner plan."""
        # Up and Left reach the upper-left corner from any starting point.
        # The next three moves visit the other corners without opening a door.
        for direction in ("up", "left", "right", "down", "left"):
            if self.house(intro.SITE) == wanted:
                return
            self.tap(direction, intro.TOWN)
        assert self.house(intro.SITE) == wanted, self.dump()

    def launch(self, note=2, fresh=True, seed=0x51a7):
        if fresh:
            self.capture("title")
            self.key("a","ORIGIN")
            self.pick_seed(seed)
        self.capture("inez")
        self.tap("a",intro.TOWN)
        self.capture("saint-orra")
        self.news()
        self.capture("accident")
        self.tap("a",intro.TOWN)
        if "_hours_opening_city_move" in self.s:
            self.opening_site((0, 0, 1, 3)[note - 1])
        else:
            if note!=4:
                self.tap("up",intro.TOWN)
            if note>=3:
                self.tap("left" if self.house(intro.WARD)&1 else "right",intro.TOWN)
        lender = [intro.BANK,intro.BANK,intro.CLUB,intro.WELL][note-1]
        self.tap("a",lender)
        self.capture("creditor")
        if note==2:
            self.tap("down",intro.BANK)
        self.tap("a",intro.OFFER)
        self.capture("offer")
        self.tap("a",intro.SIGNED)
        assert self.house(intro.LOAN)==note
        before = self.state(intro.ORDERS)
        self.tap("a",duration=68)
        assert self.m[self.ui:self.ui+2]==[10,4] and not self.m[self.sim+intro.LIFT_HP]
        self.tap("a",duration=25)
        assert self.m[self.ui+5]==1
        self.tap("a")
        assert self.m[self.ui+5]==8
        self.capture("fitting")
        self.tap("a",duration=32)
        assert self.house(intro.CONDITION)==4 and self.state(intro.ORDERS)==before+12
        assert self.m[self.sim+intro.LIFT_HP]==20 and self.m[self.ui+5]==0
        assert self.r("seed")==self.state(intro.SEED) and self.r("ready")
        self.capture("overview")
        self.key("b","INTRO")
        self.capture("welcome")
        self.pick("OP_HERE",target="MINE")
        assert self.r("where")==0 and self.lease(0,"owned") and self.r("turn")==0

    def save(self, name="journal"):
        self.key("start","GUIDE")
        self.pick("OP_SAVE",target="FILE")
        self.capture(name)
        self.key("b","GUIDE")
        self.key("b")

    def resume(self, turn):
        self.key("a","RESUME")
        self.capture("ticket")
        self.pick("OP_LOAD")
        if self.page=="TERMS":
            self.sign_terms()
        assert self.r("turn")==turn and self.r("ready"), self.dump()
        self.capture("restored")

    def shifts(self, count=0, earn=0):
        if not count and self.r("cash")>=earn:
            return
        prev = self.page
        if prev!="SHIFT":
            self.desk()
            self.nav("SHIFT")
        while count:
            n = 3 if count>=3 else 1
            self.act("WAIT",n)
            count -= n
        for _ in range(45):
            if self.r("cash")>=earn:
                break
            self.act("WORK")
        assert self.r("cash")>=earn
        if prev!="SHIFT":
            self.back("DESK")
            if prev!="DESK":
                self.back(prev)

    def recruit(self, i, station):
        self.shifts(earn=self.agent(i,"cost"))
        self.desk()
        self.nav("OFFICERS")
        self.nav("OFFICER",i)
        self.act("HIRE",i)
        assert self.agent(i,"hired")
        self.nav("WATCH",i)
        self.act("ASSIGN",station*8+i+1)
        assert (self.r("regent") if station==9 else self.lease(station,"officer"))==i+1

    def commission(self, id):
        price = [0,46,67,28,32,29,31,38,44][id]
        seed = self.r("seed")
        price += (seed ^ (seed>>7) ^ (id*3)) & 7
        self.shifts(earn=price)
        before = self.r("cash")
        self.act("BUY",id)
        assert self.r("cash")==before-price and self.lease(id,"owned")
        if id<3:
            self.check("MINE")
            assert self.r("active")==id and self.state(intro.SEED)==seed^[0,0x759b,0xbd37][id]

    def spread(self, note=2, seed=0x51a7):
        self.launch(note,seed=seed)
        self.nav("WORKS")
        if self.state(intro.CASH)>24:
            self.act("WITHDRAW")
        if self.r("cash")>=23:
            self.act("LOCAL_BUILD")
        self.shifts(3,earn=63)
        self.nav("NOTE")
        self.capture("inspection")
        self.recruit(0,0)
        self.desk()
        self.capture("house")
        self.travel(1,"region")
        self.capture("claim")
        self.commission(1)
        assert self.lease(0,"tick","known")<self.r("turn") and self.lease(0,"due")
        self.capture("second-pit")
        self.shifts(3)
        self.travel(5)
        self.check("TOWN")
        self.capture("town")
        self.desk()
        self.nav("TITLES")
        self.capture("leases")
        self.nav("REPORT",0)
        self.capture("by-post")
        self.here()

    def fix(self, id):
        if not self.lease(id,"fault"):
            return
        self.shifts(earn=24)
        self.nav("UPKEEP",id)
        self.act("REPAIR",id)
        assert self.lease(id,"fault")==0
        self.back()

    def city(self):
        self.district(7)
        self.act("CREDIT",1)
        assert self.r("creditor")==1
        for i in range(3):
            self.district(i)
            self.commission(i+5)
        self.recruit(1,9)
        for i in range(3):
            self.district(i)
            self.nav("NOTEBOOK",i)
            self.shifts(earn=29)
            if not i:
                self.capture("lender")
            self.act("LEND",i)
            assert self.r("maturity",i)==4
        self.shifts(4)
        assert self.r("leverage")>=3
        for i in range(3):
            self.district(i)
            self.act("MERCY",i)
        self.district(6)
        self.shifts(earn=25)
        self.capture("college")
        self.act("STUDY")
        self.shifts(earn=38)
        self.act("STUDY")
        assert self.r("research")==2
        self.nav("RECIPES")
        self.capture("recipes")

    def obtain(self, ware, n=1):
        for _ in range(8):
            if self.r("inventory",ware)>=n:
                return
            if ware<3:
                self.district(4)
                if "exchange" not in self.captures:
                    self.capture("exchange")
                self.nav("GOOD",ware)
                if not self.r("supply",ware):
                    self.shifts(1)
                for _ in range(6):
                    if self.r("cash")>=self.r("price",ware):
                        break
                    self.act("WORK")
                self.act("BUY_GOOD",ware)
            else:
                ward = ware-3
                for ingredient in [(0,1),(1,2),(3,0),(5,4)][ward]:
                    self.obtain(ingredient)
                self.district(ward)
                self.shifts(earn=6)
                self.fix(ward+5)
                self.nav("MILL",ward)
                if ware==6 and "binding" not in self.captures:
                    self.capture("binding")
                self.act("MAKE",ward)
        raise AssertionError(("could not obtain",ware,n,self.dump()))

    def majority(self):
        for _ in range(30):
            if sum(self.r("votes",i)>=3 and not self.lease(i+5,"fault") for i in range(4))>=3:
                return
            for i in range(3):
                if self.r("votes",i)<3 or self.lease(i+5,"fault"):
                    self.district(i)
                    self.shifts(earn=18)
                    self.fix(i+5)
                    if self.r("votes",i)<3 and self.r("cash")>=14:
                        self.act("CANVASS",i)
        raise AssertionError(("no majority",self.dump()))

    def election(self, path):
        self.obtain(6)
        if path==1:
            self.obtain(3)
            self.obtain(5)
            self.obtain(3)
        elif path==2:
            self.obtain(4,2)
            self.obtain((self.r("sleeper")+1)%3)
        else:
            self.obtain(2,2)
            self.obtain(self.r("sleeper"))
        assert self.r("inventory",6)>0 and self.r("crafted")>=4
        for i in range(8):
            self.majority()
            working=sum(self.lease(j,"owned") and not self.lease(j,"fault","known") for j in range(3))
            if self.r("cash")>=18*max(0,2-working):
                break
            self.shifts(earn=36)
        self.here()
        self.capture("borough")
        self.district(5)
        self.capture("council")
        self.nav("VOTES")
        self.capture("votes")
        self.back("COUNCIL")
        self.act("STAND")
        self.check("WOKE")
        assert self.r("victory") and self.r("crisis")
        self.capture("awakening")
        self.pick("OP_HERE")
        if path==2:
            self.travel(6)
            self.capture("chapel")
            self.nav("OATH")
            self.act("PACT",(self.r("sleeper")+1)%3)
            assert self.r("pact") and self.r("patron")!=self.r("sleeper")

    def finale(self, path, lose=False):
        self.travel(7,"ascent")
        self.check("MOUNT")
        self.capture("summit")
        self.act("RITE",path)
        for i in range(3):
            self.check("CLASH")
            assert self.r("round")==i
            self.capture(f"trial-{i+1}")
            self.act("ADVANCE",2 if lose else 0)
            if self.r("ending"):
                break
        self.check("END")
        assert self.r("ending")==(4 if lose else path), self.dump()
        self.capture("ending")
        self.nav("SCORE")
        self.capture("score")

    def complete(self, path=1, note=2, lose=False, seed=0x51a7):
        self.spread(note,seed)
        self.city()
        self.election(path)
        self.finale(path,lose)
        print("PASS",hex(self.r("seed")),"note",note,"path",path,"ending",self.r("ending"),
              "shift",self.r("turn"),"cash",self.r("cash"),"inputs",len(self.buttons),
              "frames",self.p.frame_count,flush=True)

# Four different deeds, all opening contracts and three distinct powers.
ROUTES = {
    "sealed":   dict(path=1, note=2, seed=0x51a7),
    "usurped":  dict(path=2, note=3, seed=0xcafe),
    "ascended": dict(path=3, note=4, seed=0x62c9),
    "devoured": dict(path=1, note=1, seed=0x19e2, lose=True),
}


def journey(folder, route, rom=ROM):
    t = Run(folder, rom=rom)
    try:
        t.complete(**ROUTES[route])
        final = {k: t.r(k) for k in ("seed", "turn", "cash", "victory", "ending", "sleeper",
                                      "chartered", "crafted", "extracted", "receipts", "expenses")}
        assert final["victory"] and final["ending"] == E[route.upper()]
    finally:
        result, _ = t.stop()
    return dict(rom_sha256=digest(rom), pyboy=version("pyboy"), route=route, final=final, **result)


def qualify(folder):
    checks = inspect()
    trials = {}
    for route in ROUTES:
        target = folder / route
        result = journey(target, route)
        (target / "run.json").write_text(json.dumps(result, indent=2) + "\n")
        trials[route] = dict(**result["final"], frames=result["frames"],
                             buttons=len(result["pad"]), captures=len(result["captures"]),
                             stack_margin=result["sampled_stack_margin"], timings=result["timings"])
        if route == "sealed":
            with TemporaryDirectory() as scratch:
                replay = journey(Path(scratch), route)
                assert replay == result, "Primary route changed from a second cold boot"
            volatile = folder / "volatile"
            replay = journey(volatile, route, ROM.with_name("undertaking-volatile.gbc"))
            assert replay["final"] == result["final"], "Campaign depends on cartridge RAM"
            (volatile / "pad.json").write_text(json.dumps(replay, indent=2) + "\n")
            checks["volatile_finish"] = replay["final"]
    assert len({item["sleeper"] for item in trials.values()}) == E["SPIRITS"]
    return dict(**checks, routes=trials, primary_repeat_equal=True)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, nargs="?", default=BUILD / "playtest")
    if not __debug__:
        raise RuntimeError("Run without -O to enable cartridge assertions")
    destination = parser.parse_args().folder
    verdict = qualify(destination)
    (destination / "campaign.json").write_text(json.dumps(verdict, indent=2) + "\n")
