#!/usr/bin/env python3
"""Drive the real cartridge using only pad input. Observe, never write, WRAM."""
import hashlib
import json
import sys
from argparse import ArgumentParser
from importlib.metadata import version
from pathlib import Path

from pyboy import PyBoy

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools/replay"))
from qualify_rom import check_bank_references, read_symbols, zoom_wram_layout

FIELD, TOWN, DEED, REPORT, BANK, CLUB, WELL, OFFER, SIGNED, BOOK, STATION, HIRE, \
    VISIT, EARLY, BELT, PAYOFF = range(16)

# Offsets in the SDCC build. The cartridge checks the maximum sizes, the
# replay checks the record boundaries, seed, tick, visible pages and prices.
PAGE, SITE, CURSOR, OFFER_ID, CONDITION, LOAN, DUE, SALES, AUDIT, DRUM, LAG, STEPS, \
    FOREMAN, AWAY, INCIDENT, DRILLS, STREET_FRAME, BACK = range(18)
BROKE, LEARNED, PAID, TILL, RECEIPTS = range(18,28,2)
LAST_DUE, LAST_AUDIT, LAST_LIFT, LAST_BELT, WARD, MARKET = range(28,34)
CASH, EXTRACTED, SOLD, SALES_GROSS, FUEL, WAGES, ORDERS, CLOCK, SEED = range(0,18,2)
LIFT_HP = 18 + 18 + 24*11 + 4*7 + 6
PATCHES, FRAME, FOCUS, ROWS, ART, INVALID, MASK, ALTERNATE, READY = range(440,449)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def inspect_rom(rom, sym):
    data = rom.read_bytes()
    assert len(data) == (32768 << data[0x148]) == 16*16384 <= 4*1024**2
    assert data[0x143] == 0xc0 and data[0x147] == 0x19 and data[0x149] == 0
    assert data[0x14d] == (-sum(data[0x134:0x14d])-25) % 256
    assert int.from_bytes(data[0x14e:0x150], "big") == (sum(data)-sum(data[0x14e:0x150])) % 65536
    assert data[0x134:0x13f] == b"UNDERTAKING"
    end = sym["s__GSFINAL"]+sym["l__GSFINAL"]
    assert end <= 0x4000
    used = [end]
    for bank in range(1,16):
        s = f"__CODE_{bank}"
        size = sym.get("l"+s,0)
        if size:
            assert sym["s"+s] == (bank << 16) | 0x4000
            assert size <= 0x4000
        used.append(size)
    assert sym["_mine_zoom_cache_ceiling"] <= sym["_house"] == 0xda10
    assert sym["_house_video"] == 0xda40
    objects=sorted(rom.parent.glob("*.o"))+sorted((rom.parent/"obj").glob("*.o"))
    calls=check_bank_references(sym,objects)
    # Story calls only fixed-bank routines. These four callers cross a
    # switchable boundary in the House build.
    for source,entry,bank in [("game","_house_play",8),("ui","_house_enter",9),
                              ("sim","_house_collect",9),("screen","_house_resume_view",1)]:
        assert calls[source+".o"][entry]["bank"]==bank
    layout=zoom_wram_layout(data,sym,required=True)
    fixed = 0xd000 - sym["s__INITIALIZED"] - sym["l__INITIALIZED"]
    assert fixed >= 0
    return dict(rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")),
                rom_bytes=len(data), header="CGB only, MBC5, no SRAM", bank_bytes=used,
                fixed_wram_free=fixed, house_scratch_ceiling="0xdc40",
                zoom_cache_bytes=layout["size"], objects_checked=len(objects),
                banked_call_sites=sum(len(c["assembly_lines"]) for obj in calls.values() for c in obj.values()))


class Play:
    def __init__(self, rom, symbols, folder):
        self.p = PyBoy(str(rom),window="null",sound_emulated=False)
        self.p.set_emulation_speed(0)
        self.m = self.p.memory
        self.s = symbols
        self.h = symbols["_house"]
        self.v = symbols["_house_video"]
        self.sim = symbols["_mine_sim"]
        self.ui = symbols["_ui"]
        self.out = folder
        self.buttons = []
        self.min_sp = 0xe000
        self.objects = self.scanline = 0
        self.captures = {}
        self.street_hashes = set()
        self.pages = set()
        self.p.tick(200,True,False)
        assert self.m[self.ui+4] == 6

    def word(self, address):
        return self.m[address] | self.m[address+1] << 8

    def state(self, offset):
        return self.word(self.sim+offset)

    def house(self, offset):
        return self.m[self.h+offset]

    def advance(self, frames):
        for _ in range(frames):
            self.p.tick(1,True,False)
            self.min_sp = min(self.min_sp,self.p.register_file.SP)
            assert self.min_sp >= 0xdc40
            # All House pages, including handoffs to the real mine, keep
            # the LCD running. The stock title and Codex have separate rules.
            if self.house(PAGE) and self.m[self.v+READY]:
                assert self.m[0xff40] & 128
                assert not self.m[self.v+INVALID], (self.house(PAGE),self.m[self.v+INVALID])
                self.pages.add(self.house(PAGE))

    def wait(self, check, limit=80):
        for _ in range(limit):
            if check():
                return
            self.advance(1)
        raise AssertionError((self.buttons[-4:],self.p.frame_count,
                              self.m[self.h:self.h+34],self.m[self.ui:self.ui+10]))

    def tap(self, button, page=FIELD, duration=18):
        self.buttons.append((self.p.frame_count,button))
        self.p.button(button,delay=4)
        self.advance(duration)
        if page:
            self.wait(lambda: self.house(PAGE)==page and self.m[self.v+READY])
            self.advance(3)
        assert self.house(PAGE)==page, (self.buttons[-2:],self.house(PAGE),page)
        if page:
            assert self.m[self.v+READY]
            assert self.m[0xff4a]==0 and self.m[0xff4b]==7
            assert self.m[self.v+PATCHES] <= 24
            assert self.m[self.v+ROWS] > self.house(CURSOR) or page==TOWN

    def capture(self, name):
        assert name not in self.captures
        image = self.p.screen.image
        assert image.size == (160,144) and len(image.getcolors()) > 3
        oam = self.m[0xfe00:0xfea0]
        objects = [(y-16,x-8) for y,x in zip(oam[::4],oam[1::4])
                   if 8<y<160 and 0<x<168]
        if self.house(PAGE):
            self.objects = max(self.objects,len(objects))
            self.scanline = max(self.scanline,max(
                sum(y<=line<y+8 for y,_ in objects) for line in range(144)))
            assert self.scanline<=10 and self.objects<=40
            if self.house(PAGE)==TOWN:
                assert len(objects)==(9 if self.house(WARD)&2 else 10)
            else:
                assert objects==[(120+8*self.house(CURSOR),3)], (name,objects)
        path = self.out/(name+".png")
        image.save(path)
        self.captures[name]=dict(frame=self.p.frame_count,sha256=digest(path),
                                 clock=self.state(CLOCK),cash=self.state(CASH),
                                 sold=self.state(SOLD),due=self.house(DUE))

    def animate(self, name, human=True):
        wanted = (2,0,1) if human else (1,2,4)
        poses = set()
        for index,mask in enumerate(wanted):
            self.wait(lambda: (self.m[self.v+MASK] & (3 if human else 7))==mask,270)
            self.advance(1)
            # Hash only the illustration rows so a text/menu change cannot
            # pass as an animated portrait.
            poses.add(hashlib.sha256(self.p.screen.image.tobytes()[:80*160*4]).hexdigest())
            if index==1:
                self.capture(name)
        assert len(poses)==3, name

    def street_cycle(self):
        """Allow the other emulator to run at a different animation phase."""
        # The street updates sprites every other frame. Sampling at the
        # LCD boundary can see the same phase twice, then skip ahead two.
        previous=self.m[self.v+FRAME]
        elapsed=0
        to_five_bits=bytes(v>>3 for v in range(256))
        for _ in range(410):
            assert self.house(PAGE)==TOWN and self.house(SITE)==0
            pixels=self.p.screen.image.convert("RGB").tobytes().translate(to_five_bits)
            self.street_hashes.add(hashlib.sha256(pixels).hexdigest())
            frame=self.m[self.v+FRAME]
            elapsed+=(frame-previous)&255
            previous=frame
            if elapsed>=256:
                assert len(self.street_hashes)>=128
                return
            self.advance(1)
        raise AssertionError(("incomplete street cycle",elapsed))

    def news(self):
        self.wait(lambda: self.house(PAGE)==REPORT and self.m[self.v+READY],360)
        self.advance(6)
        assert self.house(CONDITION)==3 and not self.m[self.sim+LIFT_HP]
        assert self.word(self.h+LEARNED)-self.word(self.h+BROKE)==self.house(LAG)
        assert self.house(DRUM)==52 and self.word(self.h+TILL)==self.state(CASH)

    def restore(self, capture_orders=False):
        session = self.m[self.ui+8]
        before = self.state(ORDERS)
        self.tap("a",duration=68)
        assert self.m[self.ui:self.ui+2]==[10,4]
        assert not self.m[self.sim+LIFT_HP]
        self.tap("a",duration=25)
        assert self.m[self.ui+5]==1
        if capture_orders: self.capture("damaged-lift")
        self.tap("a")
        assert self.m[self.ui+5]==8
        if capture_orders: self.capture("fitting")
        self.tap("b",duration=22)
        assert self.state(ORDERS)==before
        self.tap("a",duration=24)
        self.tap("a",duration=32)
        assert self.house(CONDITION)==4 and self.state(ORDERS)==before+12
        assert self.m[self.sim+LIFT_HP]==20 and self.m[self.ui+8]==session
        assert self.m[self.ui+5]==0 and self.state(SEED)==0x51a7

    def end(self):
        result = dict(frames=self.p.frame_count,min_sp=hex(self.min_sp),
                      sampled_stack_margin=self.min_sp-0xdc40,
                      max_house_sprites_in_captures=self.objects,
                      max_house_sprites_per_line_in_captures=self.scanline,
                      pages=sorted(self.pages),buttons=self.buttons,captures=self.captures)
        if self.street_hashes:
            result["street_rgb555_sha256"]=sorted(self.street_hashes)
        self.p.stop(save=False)
        return result


def tour(t):
    t.capture("title")
    t.tap("a",DEED)
    t.animate("inez")
    assert t.state(CLOCK)==0
    t.tap("a",TOWN)
    t.wait(lambda: t.house(CONDITION)==2)
    assert t.state(CLOCK)==3 and not t.m[t.sim+LIFT_HP]
    assert t.house(LAST_LIFT)==20 and t.word(t.h+TILL)==44
    t.tap("up",TOWN)
    t.capture("last-dispatch")
    assert t.house(SITE)==0 and t.house(CONDITION)==2
    t.tap("select",BOOK)
    clock = t.state(CLOCK)
    t.advance(36)
    assert clock==t.state(CLOCK) and t.house(LAST_LIFT)==20
    t.capture("travelling-ledger")
    t.tap("b",TOWN)
    t.news()
    assert t.state(CLOCK)==13
    t.capture("rider")
    t.tap("a",TOWN)
    t.capture("saint-orra")
    purse=t.state(CASH)
    for i,(site,page,name) in enumerate([(0,BANK,"vale"),(1,CLUB,"bell"),(3,WELL,"beneficiary")]):
        if i: t.tap("right" if i==1 else "down",TOWN)
        assert t.house(SITE)==site
        t.tap("a",page)
        t.animate(name,site!=3)
        if i==0:
            t.tap("down",BANK)
            t.tap("a",OFFER)
            assert t.house(OFFER_ID)==2
            t.capture("growth-note")
            t.tap("b",BANK)
            assert t.house(CURSOR)==1
            t.tap("up",BANK)
        t.tap("a",OFFER)
        t.capture(["repair-note","club-note","tithe"][i])
        t.tap("down",OFFER)
        t.tap("a",page)
        t.tap("b",TOWN)
        assert not t.house(LOAN) and t.state(CASH)==purse and not t.state(ORDERS)
    t.tap("up",TOWN)
    t.tap("left",TOWN)
    t.tap("a",BANK)
    t.tap("a",OFFER)
    t.tap("a",SIGNED)
    assert t.house(LOAN)==1 and t.house(DUE)==76 and t.state(ORDERS)==52
    assert t.state(CASH)==purse+12
    t.capture("receipt")
    t.restore(capture_orders=True)
    t.capture("repaired")
    t.wait(lambda:t.house(SALES)>0,3400)
    t.advance(20)
    assert t.state(SOLD) and t.word(t.h+PAID)==t.state(SALES_GROSS)//4
    t.tap("a",duration=25)
    t.capture("running-lift")
    t.tap("a",BOOK)
    t.capture("ledger")
    t.tap("up",BOOK)
    t.tap("a",PAYOFF)
    assert t.m[t.v+ROWS]==1
    t.tap("a",BOOK)
    assert t.house(CURSOR)==2 and t.house(DUE)==69
    t.tap("up",BOOK)
    t.tap("a",HIRE)
    t.capture("appointment")
    cash=t.state(CASH)
    t.tap("a",BOOK)
    assert t.house(FOREMAN) and t.state(CASH)==cash-8
    t.tap("a",TOWN)
    t.wait(lambda:t.house(INCIDENT)==2,200)
    assert t.state(ORDERS)==77 and t.house(LAST_BELT)==0
    t.advance(250)
    assert t.house(PAGE)==TOWN
    t.tap("a",STATION)
    t.tap("a",duration=45)
    t.tap("a",duration=25)
    t.tap("a",BOOK)
    assert t.house(LAST_BELT)==2
    t.capture("steward")
    t.tap("b",duration=45)
    t.wait(lambda:t.state(CASH)>=t.house(DUE)+24,4000)
    t.advance(15)
    t.tap("a",duration=25)
    t.tap("a",BOOK)
    t.tap("down",BOOK)
    t.tap("a",PAYOFF)
    t.capture("settlement")
    cash, due=t.state(CASH),t.house(DUE)
    assert due and t.m[t.v+ROWS]==2
    t.tap("b",BOOK)
    assert t.state(CASH)==cash and t.house(DUE)==due
    t.tap("a",PAYOFF)
    t.tap("a",BOOK)
    assert t.state(CASH)==cash-due and not t.house(DUE) and t.word(t.h+PAID)==76
    t.tap("b",duration=46)
    # The title's seed editor remains authoritative. 51A7 -> 57A7
    # selects the other skyline and bank of the river using only keys.
    t.tap("start")
    t.tap("down")
    t.tap("a")
    t.tap("select")
    t.tap("right")
    for _ in range(6):
        t.tap("up")
    t.tap("a")
    t.tap("a",DEED,duration=32)
    assert t.state(SEED)==0x57a7 and t.house(WARD)==3
    assert not t.house(LOAN) and not t.house(FOREMAN) and t.state(CASH)==44
    t.tap("a",TOWN)
    t.tap("up",TOWN)
    t.capture("foundry")
    assert t.house(SITE)==0
    t.tap("left",TOWN)
    assert t.house(SITE)==1
    t.tap("a",VISIT)
    t.tap("b",TOWN)
    t.news()
    t.tap("a",TOWN)
    t.tap("right",TOWN)
    t.tap("a",BANK)
    t.tap("a",OFFER)
    assert t.house(OFFER_ID)==1


def source(t, loan):
    t.tap("a",DEED)
    t.tap("a",TOWN)
    t.news()
    t.tap("a",TOWN)
    t.tap("up",TOWN)
    if loan==4:
        t.street_cycle()
        t.tap("down",TOWN)
    if loan>2: t.tap("right",TOWN)
    room = [None,BANK,BANK,CLUB,WELL][loan]
    t.tap("a",room)
    if loan==2: t.tap("down",room)
    t.tap("a",OFFER)
    t.tap("a",SIGNED)
    assert t.house(LOAN)==loan and t.house(DUE)==[0,76,88,128,3][loan]
    assert t.state(CASH)==[0,54,70,78,70][loan]
    t.restore()
    count=2 if loan==2 else 3 if loan==4 else 1
    t.wait(lambda:t.house(SALES)>=count,7800)
    t.advance(25)
    if loan==2:
        assert t.house(AUDIT)==1 and t.house(DUE)+t.word(t.h+PAID)==128
    elif loan==3:
        assert t.house(DUE)+t.word(t.h+PAID)==128
        assert t.word(t.h+PAID)==t.state(SALES_GROSS)//2
    elif loan==4:
        assert t.house(DUE)==0 and t.word(t.h+PAID)==t.state(SALES_GROSS)
    t.tap("a",duration=26)
    t.tap("a",BOOK)
    t.capture({2:"inspection",3:"club-collection",4:"tithe-settled"}[loan])
    if loan==3:
        t.tap("a",TOWN)
        t.wait(lambda:t.house(PAGE)==BELT and t.m[t.v+READY],390)
        t.advance(5)
        assert t.house(INCIDENT)==3
        t.capture("escalation")


def zoom(t):
    t.tap("a",DEED)
    t.tap("b",duration=45)
    t.tap("select")
    t.tap("up")
    t.tap("down")
    t.tap("a",duration=60)
    assert t.m[t.s["_mine_zoom_telemetry"]+1]==3
    t.tap("a",duration=27)
    t.tap("a",DEED)
    t.tap("a",TOWN)
    t.wait(lambda:t.house(CONDITION)==2)
    t.tap("a",STATION)
    t.animate("kessel")
    t.tap("a",EARLY)
    t.capture("beat-the-rider")
    assert t.word(t.h+LEARNED)-t.word(t.h+BROKE)<t.house(LAG)
    t.tap("a",TOWN)
    t.tap("up",TOWN)
    t.tap("a",BANK)
    t.tap("a",OFFER)
    t.tap("a",SIGNED)
    t.restore()
    assert t.m[t.s["_mine_zoom_telemetry"]+1]==3 and not t.m[t.s["_mine_zoom_failure"]]
    t.capture("lift-3x")
    t.tap("left")
    t.tap("select")
    t.tap("up")
    t.tap("down")
    t.tap("down")
    t.tap("a",BOOK)
    assert t.m[t.ui:t.ui+2]==[10,4]
    t.tap("b",duration=60)
    assert t.m[t.s["_mine_zoom_telemetry"]+1]==3 and not t.m[t.s["_mine_zoom_failure"]]


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--rom",type=Path,default=Path("build/house/undertaking-house.gbc"))
    parser.add_argument("--out",type=Path,default=Path("build/house/playtest"))
    args=parser.parse_args()
    args.out.mkdir(exist_ok=True,parents=True)
    symbols=read_symbols(args.rom.with_suffix(".noi"))
    result=inspect_rom(args.rom,symbols)
    result["emulator"]="PyBoy "+version("pyboy")
    result["runs"]={}
    pages=set()
    for name,run in [("opening",tour),("growth",lambda t:source(t,2)),("club",lambda t:source(t,3)),
                     ("well",lambda t:source(t,4)),("zoom",zoom)]:
        t=Play(args.rom,symbols,args.out)
        try:
            run(t)
        except Exception:
            t.p.screen.image.save(args.out/"failure.png")
            print(name,"frame",t.p.frame_count,t.buttons[-5:],t.m[t.h:t.h+34],t.m[t.ui:t.ui+10])
            raise
        info=t.end()
        result["runs"][name]=info
        pages.update(info["pages"])
        print("PASS",name,info["frames"],"frames, minimum sampled SP",info["min_sp"],flush=True)
    assert pages.issuperset(range(1,16)),pages
    report=args.out/"native-replay.json"
    report.write_text(json.dumps(result,indent=2)+"\n")
    print("PASS",result["rom_sha256"],report)


if __name__=="__main__":
    main()
