"""ONO-114. Walk both sides of every map using the controller and native LCD.

Run after building the Reach with the PyBoy interpreter. The separate short
zoom trace doubles as a comparison for the browser's touch and gamepad paths.
"""
import json
import re
import statistics
import sys
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from playtest import ATLAS, BUILD, E, ROM, SIZE, TABLE, Run, addresses, digest
from pages_test import BRASS, font_table, lettering


# The two sight patterns may be packed in different slots across releases.
# The ID comes from the artwork export, independent of the observed OAM.
SIGHT = int(re.search(r"PLATE_SIGHT0\s*=\s*(\d+)", (BUILD / "cityplates.h").read_text())[1])


def tile_rgb(data, palette, tile):
    pattern = data[16*tile:16*tile+16]
    assert len(pattern) == 16
    return b"".join(palette[((lo>>i)&1)+2*((hi>>i)&1)]
                    for lo,hi in zip(pattern[::2],pattern[1::2])
                    for i in reversed(range(8)))


def atlas_digits():
    """Predict the 0..9 and A..M glyphs on the atlas instrument strip."""
    plates = (BUILD / "atlas_ink.inc").read_text()
    def values(name):
        body = re.search(name + r"\[\]\s*=\s*\{(.*?)\};",plates,re.S)[1]
        return list(map(int,re.findall(r"\d+",body)))
    palette = [bytes((n >> b & 31)*8 for b in (0,5,10)) for n in values("survey_inks")[:4]]
    face, fold = values("survey_face")[:23*16], values("survey_fold")[:23*16]
    assert face==fold
    marks = [tile_rgb(face,palette,tile) for tile in range(23)]
    assert len(set(marks))==23
    return marks


DIGITS = atlas_digits()


def interleaf():
    """Reconstruct the two-row House seal on the dark 160 × 144 curtain."""
    seal = font_table("house_seal[]")
    assert len(seal) == 128
    pixels = bytearray(BRASS[0] * 160 * 144)
    for tile in range(8):
        stamp = tile_rgb(seal,BRASS,tile)
        for y in range(8):
            pos = ((64 + 8*(tile//4) + y)*160 + 64 + 8*(tile%4))*3
            pixels[pos:pos+24] = stamp[24*y:24*y+24]
    return sha256(pixels).hexdigest()


def office_digest():
    """Independent reproduction of the permutations checked by the C model."""
    code = 2166136261
    for seed in range(65536):
        street = [0,5,2,6,4,1,7,3,8]
        draw = ((seed ^ 0x51a7) * 40503) & 65535
        for n in range(7):
            draw, extra = divmod(draw, 8-n)
            first, other = n + (n>=4), n + extra + (n+extra>=4)
            street[first], street[other] = street[other], street[first]
        for cell in addresses(seed, street):
            code = ((code ^ cell) * 16777619) & 0xffffffff
    assert code == 0xbfaf9bab
    return f"{code:08x}"


def clip(n, lo, hi):
    return max(lo,min(n,hi))


def corner(x,y,r,tile):
    """Predict the four cursor objects in hardware coordinates."""
    return [(y+16-r, x+8-r, tile), (y+16-r, x+r, tile),
            (y+8+r, x+8-r, tile), (y+8+r, x+r, tile)]


def atlas_camera(x, y, previous):
    # The staggered odd rows move in half columns. Older deeds address the
    # centre, so even a short horizontal move can cross the record boundary.
    u = 2*x + (y & 1)
    if previous is None:
        left, top = u-4, y-1
    else:
        left, top = clip(previous[0],u-8,u), clip(previous[1],y-3,y)
    return clip(left,0,25), clip(top,0,9)


def optics(t, x, y, camera):
    """Verify the chosen cell's pointing sprites, even at the LCD edges."""
    survey = t.u("overlay")
    oam = t.m[0xfe00:0xfe10]
    objects = [tuple(oam[i:i+4]) for i in range(0,16,4)]
    tile = objects[0][2]
    if t.page == "TOWN":
        assert tile in (SIGHT,SIGHT+1), (tile,t.dump())
        if survey:
            expected = corner(12+8*x,12+8*y,7,tile)
        else:
            left, top = clip(x-3,0,6), clip(y-2,0,6)
            expected = corner(8+24*(x-left),8+24*(y-top),10,tile)
    elif survey:
        assert tile in (16,17), tile
        expected = [(24+8*y,18+8*x+4*(y&1),tile)]
    else:
        camera = atlas_camera(x,y,camera)
        assert camera == (t.u("printed",0), t.u("printed",1)), (x,y,camera,t.dump())
        cx,cy = 16*(2*x+(y&1)+1-camera[0]), 24*(y-camera[1]+1)
        r = cx+8-objects[0][1]
        assert r in (11,12), (x,y,cx,cy,r,t.dump())
        expected = corner(cx,cy,r,0)
    actual = [obj[:3] for obj in objects[:len(expected)]]
    assert actual == expected, (x,y,survey,actual,expected,t.dump())
    if len(expected)==4:
        assert [obj[3]&96 for obj in objects] == [0,32,64,96]
    return camera, objects[:len(expected)]


def cursor_pixels(t, objects, image, inks):
    """Decode the displayed 2bpp cursor tiles with hardware flips.

    Each opaque pixel must show up in the actual framebuffer in the same
    colour at every stop. This rejects a clipped or hidden indicator even
    if the CPU kept the right selection number and submitted the right OAM.
    """
    painted = set()
    for v,u,tile,attr in objects:
        addr = 0x8000 + 16*tile
        pattern = t.m[(attr>>3)&1,addr:addr+16]
        for j in range(8):
            y = v-16 + (7-j if attr&64 else j)
            lo,hi = pattern[2*j:2*j+2]
            for i in range(8):
                x = u-8 + (7-i if attr&32 else i)
                if not (0<=x<160 and 0<=y<144) or (x,y) in painted:
                    continue
                ink = ((lo>>(7-i))&1) + 2*((hi>>(7-i))&1)
                if ink:
                    assert y < 112, (x,y,"cursor over text")
                    colour = image.getpixel((x,y))
                    k = f"{attr&7}/{ink}"
                    assert inks.setdefault(k,colour)==colour, (x,y,k,inks,colour,t.dump())
                    painted.add((x,y))
    assert len(painted) >= 4, (len(painted),objects)
    return len(painted)


def captions(t, image, column, row):
    """Every address on the LCD must match the cursor's actual coordinates."""
    assert t.u("start")==14 and t.u("choices")==0
    lines = t.lines()
    if t.page=="TOWN":
        assert lines[14].startswith(f"{chr(65+row)}{column+1}   "), (column,row,t.dump())
    else:
        for n,glyph in enumerate((10+row,(column+1)//10,(column+1)%10),1):
            assert image.crop((8*n,0,8*n+8,8)).tobytes()==DIGITS[glyph], (column,row,n,t.dump())
    for i in range(14,18):
        x,end,_,expected = lettering(lines[i],t.u("style",i),i==17)
        assert image.crop((x,i*8,end,i*8+8)).tobytes() == expected, (i,lines,t.dump())


class Survey(Run):
    watching = False
    observed = 0
    switching = None

    def advance(self, frames):
        if not self.watching and self.switching is None:
            return super().advance(frames)
        for _ in range(frames):
            self.latched = self.m[0xfe00:0xfe10]
            super().advance(1)
            self.oam()
            assert self.m[0xff40]&128 and len(self.p.screen.image.getcolors())>1
            if self.switching is not None:
                self.switching.append(sha256(self.p.screen.image.convert("RGB").tobytes()).hexdigest())
            self.observed += 1

    def change_lens(self):
        """No mixed frames as an entire set of patterns is replaced."""
        before = sha256(self.p.screen.image.convert("RGB").tobytes()).hexdigest()
        self.switching = frames = []
        self.overlay()
        self.switching = None
        after = sha256(self.p.screen.image.convert("RGB").tobytes()).hexdigest()
        seal = interleaf()
        assert len({before,seal,after}) == 3
        first, duration = frames.index(seal), frames.count(seal)
        assert first and duration and first+duration < len(frames)
        expected = [before]*first + [seal]*duration + [after]*(len(frames)-first-duration)
        assert frames == expected, (self.page, self.p.frame_count, frames)
        return dict(first=self.p.frame_count-len(frames)+1+first,
                    lcd_frames=duration, rgb_sha256=seal)

    def accounts(self):
        # Only the regional selection lives in the journal. All other bytes
        # must stay unchanged when visiting streets or reviewing rail plans.
        at = self.s["_realm"]
        book = bytearray(self.m[2,at:at+SIZE["Realm"]])
        del book[TABLE["Realm"]["focus"][0]]
        return sha256(book).hexdigest()

    def point_at(self, cell):
        self.point(cell,self.page=="TOWN")

    def cursor(self):
        return self.r("focus") if self.page=="WORLD" else self.u("city")

    def sweep(self):
        town = self.page=="TOWN"
        lens = self.u("overlay")
        name = self.page.lower() + ("-overview" if lens else "-detail")
        w,h = (E["TOWN_COLS"],E["TOWN_ROWS"]) if town else (E["ATLAS_COLS"],E["ATLAS_ROWS"])
        inks, seen, timings = {}, set(), []
        pixels = rows = edges = 0
        stream = sha256()
        self.watching = True
        # The northwest corner pins the viewport at the first row and column.
        self.point_at(0 if town else ATLAS.index((0,0)))
        camera = None
        accounts = self.accounts()
        for y in range(h):
            for x in (range(w) if not y%2 else reversed(range(w))):
                cell = y*w+x if town else ATLAS.index((x,y))
                before = self.p.frame_count
                self.point_at(cell)
                if self.p.frame_count > before:
                    timings.append(self.p.frame_count-before)
                for at_edge,key in ((x==0,"left"),(x==w-1,"right"),(y==0,"up"),(y==h-1,"down")):
                    if at_edge:
                        self.key(key,self.page)
                        assert self.cursor()==cell, (cell,key,self.dump())
                        edges += 1
                assert self.accounts()==accounts and self.u("overlay")==lens
                # PyBoy reports the LCD just finished and OAM already prepared
                # for the next frame. Avoid sampling between blink phases.
                if self.latched != self.m[0xfe00:0xfe10]:
                    self.advance(1)
                assert self.latched==self.m[0xfe00:0xfe10]
                camera,objects = optics(self,x,y,camera)
                image = self.p.screen.image.convert("RGB")
                pixels += cursor_pixels(self,objects,image,inks)
                captions(self,image,x,y)
                rows += 4
                stream.update(image.tobytes())
                seen.add(cell)
                if x in (0,w-1) and y in (0,h-1) or (x,y)==(w//2,h//2):
                    self.capture(f"{name}-{chr(65+y)}{x+1}")
        self.watching = False
        assert seen==set(range(w*h)) and edges==2*(w+h) and len(timings)==len(seen)-1
        return dict(map=name, positions=len(seen),edge_checks=edges, caption_rows=rows,
                    cursor_pixels=pixels, inks=inks, rgb_sha256=stream.hexdigest(),
                    steps=len(timings), median_frames=statistics.median(timings),
                    slowest_frames=max(timings))


    def station_cards(self):
        accounts = self.accounts()
        cards = {}
        for n in range(E["STATIONS"]):
            h = self.station(n)
            self.point(h)
            self.key("a","RIDE")
            assert self.u("ref")==h and self.find("OP_PLAN",n)==1
            if h==self.r("home"):
                assert self.find("OP_HERE")==0
            else:
                assert self.find(E["OP_ACTION"]+E["ACT_TRAVEL"],h)==0
            cards[n] = dict(hex=h,title=self.lines()[5])
            self.back("WORLD")
            assert self.r("focus")==h and self.accounts()==accounts
        assert len({c["hex"] for c in cards.values()})==len(cards)
        return cards

    def cancel(self, mode):
        accounts = self.accounts()
        station = E["CITY"]
        self.point(self.station(station))
        self.key("a","RIDE")
        self.pick("OP_PLAN",station,"WORLD")
        assert self.u("overlay")==mode and self.u("anchor")==station
        # Pressing twice on one station cannot buy a zero-length line.
        self.key("a","WORLD")
        self.point(self.station(8))
        self.capture("plan-"+str(mode))
        for expected in (1-mode,mode):
            self.overlay()
            assert self.u("overlay")==expected and self.u("anchor")==station
            assert self.r("focus")==self.station(8) and self.accounts()==accounts
        self.key("a","LINK")
        self.capture("quote-"+str(mode))
        self.back("WORLD")
        assert self.u("anchor")==station
        self.desk()
        self.nav("WORLD")
        assert self.u("anchor")==E["NONE"] and self.r("focus")==self.r("home") and not self.u("overlay")
        self.back("DESK")
        self.back("WORLD")
        assert self.u("anchor")==station and self.r("focus")==self.station(8)
        self.back("WORLD")
        assert self.u("anchor")==E["NONE"] and self.u("overlay")==mode
        assert self.r("focus")==self.station(8) and self.accounts()==accounts
        self.capture("cancel-"+str(mode))

    def offices(self):
        cells = []
        accounts = self.accounts()
        for n in range(9):
            cell = self.address(n)
            self.district(n)
            self.back("TOWN")
            assert self.u("city")==cell and self.accounts()==accounts
            cells.append(cell)
        self.point(0,True)
        self.key("a","BLOCK")
        assert self.u("ref")==0
        self.back("TOWN")
        assert self.u("city")==0 and self.accounts()==accounts
        return cells


def reach(t, seed):
    t.launch(seed=seed)
    t.desk()
    t.nav("WORLD")
    assert t.reach and not t.u("overlay") and t.u("anchor")==E["NONE"]


def downtown(t):
    t.point(t.station(E["CITY"]))
    t.key("a","RIDE")
    t.act("TRAVEL",t.station(E["CITY"]))
    t.check("TOWN")
    assert t.u("city")==t.address(4) and not t.u("overlay")


def zoom(folder):
    """Keep this short tape free of timing variations for independent replay."""
    t = Survey(folder)
    switches = {}
    try:
        reach(t,0x51a7)
        t.point(t.station(E["CITY"]))
        for name in ("world","town"):
            if name=="town":
                downtown(t)
            t.capture(name+"-detail")
            at = t.cursor()
            for mode in ("overview","return"):
                switches[name+"-"+mode] = t.change_lens()
                assert t.cursor()==at
                t.capture(name+"-"+mode)
    finally:
        replay,_ = t.stop()
    replay["switches"] = switches
    return replay


def walks(folder):
    t = Survey(folder)
    sweeps = []
    try:
        reach(t,0x51a7)
        for page in ("WORLD","TOWN"):
            if page=="TOWN":
                downtown(t)
            for lens in (0,1):
                t.check(page)
                assert t.u("overlay")==lens
                sweeps.append(t.sweep())
                if page=="WORLD":
                    t.cancel(lens)
                cursor = t.cursor()
                t.overlay(gap=-2 if lens else 2)
                assert t.cursor()==cursor
            if page=="WORLD":
                stops = t.station_cards()
            else:
                cells = t.offices()
    finally:
        replay,_ = t.stop()
    return dict(sweeps=sweeps,stations=stops,offices=cells,observed_frames=t.observed,
                region_checks=2*len(ATLAS), town_checks=2*E["TOWN_SIZE"], replay=replay)


class Physical(Survey):
    """Controller edges remain held while a map is replaced or scrolls."""

    def coordinates(self):
        cell = self.cursor()
        w = E["TOWN_COLS"]
        return (cell%w,cell//w) if self.page=="TOWN" else ATLAS[cell]

    def hold_scroll(self):
        town = self.page=="TOWN"
        x,y = self.coordinates()
        assert x>0
        start = self.p.frame_count
        self.p.button_press("left")
        steps = []
        previous = x
        for _ in range(480):
            self.advance(1)
            u,v = self.coordinates()
            assert v==y and u in (previous,previous-1), (u,v,previous,self.dump())
            if u<previous:
                previous=u
                steps.append(self.p.frame_count-start)
            if u==0 and self.p.frame_count-start>=steps[-1]+40:
                break
        else:
            raise AssertionError(("left did not reach the edge",steps,self.dump()))
        self.p.button_release("left")
        self.buttons.append((start,"left",self.p.frame_count-start))
        self.advance(4)
        self.wait(self.settled,240)
        self.advance(4)
        self.check("TOWN" if town else "WORLD")
        assert len(steps)==x and self.cursor()==(y*E["TOWN_COLS"] if town else ATLAS.index((0,y)))
        return steps

    def hold_lens(self, first):
        # Hold both contacts for longer than a full redraw. Releasing just
        # one must neither accept an order nor send us back to the House.
        other = "b" if first=="a" else "a"
        page, cursor, mode = self.page, self.cursor(), self.u("overlay")
        at = self.p.frame_count
        self.p.button(first, delay=80)
        self.buttons.append((at,first,80))
        self.advance(1)
        self.p.button(other, delay=105)
        self.buttons.append((at+1,other,105))
        for _ in range(110):
            self.advance(1)
            assert self.page==page and self.cursor()==cursor
            if self.p.frame_count-at >= 76:
                assert self.u("overlay")==1-mode
        self.check(page)


def pressure(folder):
    """Use real hold durations, preserving them in the reproducible pad trace."""
    t = Physical(folder)
    travel = {}
    try:
        reach(t,0x51a7)
        for page in ("WORLD","TOWN"):
            if page=="TOWN":
                downtown(t)
            t.watching = True
            before = t.accounts()
            travel[page] = t.hold_scroll()
            t.capture(page.lower()+"-edge")
            t.hold_lens("a")
            t.capture(page.lower()+"-held")
            t.hold_lens("b")
            assert t.accounts()==before
            t.watching = False
            # A single contact is tested separately, immediately after the
            # release. The multi-button suppression must be gone by now.
            t.key("a","BLOCK" if page=="TOWN" else "RIDE")
            t.capture(page.lower()+"-single")
            t.back(page)
    finally:
        replay,_ = t.stop()
    # A third pad entry, when present, overrides hold_frames for this edge.
    return dict(repeat_steps=travel,observed_frames=t.observed,replay=replay)


def qualify(folder: Path):
    identity = digest(ROM)
    pair = zoom(folder/"zoom")
    held = pressure(folder/"held")
    checks = walks(folder/"walks")
    assert digest(ROM)==identity
    return dict(rom_sha256=identity, symbols_sha256=digest(ROM.with_suffix(".noi")),
                pyboy=version("pyboy"), address_fnv1a=office_digest(), zoom=pair, held=held, **checks)


if __name__=="__main__":
    if not __debug__:
        raise ValueError("Use Python with assertions enabled")
    out = Path(sys.argv[1]) if len(sys.argv)>1 else BUILD/"playtest/maps"
    report = qualify(out)
    (out/"maps.json").write_text(json.dumps(report,indent=2)+"\n")
    print("PASS",report["region_checks"],"regional and",report["town_checks"],"town positions")
