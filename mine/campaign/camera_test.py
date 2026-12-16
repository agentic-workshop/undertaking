#!/usr/bin/env python3
"""ONO-062. Observe native campaign play from cold boot, with pad input only."""
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from functools import cache
from importlib.metadata import version
from pathlib import Path
from struct import unpack, unpack_from
from tempfile import TemporaryDirectory

if __package__:
    from .playtest import Run, BUILD, intro
    from .speech_check import SpeechCheck
else:
    from playtest import Run, BUILD, intro
    from speech_check import SpeechCheck


ROM = BUILD / "undertaking.gbc"
# Anchor every route to the same simulation tick, independent of its LCD cadence.
ORDER_TICK = 60
LAST_TICK = ORDER_TICK + 124
# Packed SDCC fields in sim.h and house.h. The live camera and controls are excluded.
HOUSE_BYTES = 18 + 3*2 + 8 + 2 + 8 + 2
CARTS = 36 + 24 * 11
LIFT = CARTS + 4 * 7
HUD = [149,61,128,129,130,150,61,131,132,133,151,61,61,134,135,152,61,61,136,137,
       153,138,139,140,141,154,61,61,142,143,155,61,61,144,145,156,61,146,147,148]


@cache
def pattern_tables():
    """Regenerate reference bytes privately, without relying on linker scratch files."""
    with TemporaryDirectory() as dest:
        flags = ["--hours"] if BUILD.name == "campaign-hours" else []
        subprocess.run(["node", "campaign/mine/export.mjs", dest, *flags], cwd=Path(__file__).resolve().parents[1],
                       stdout=subprocess.DEVNULL, check=True)
        tables = []
        for letter in "abc":
            source = (Path(dest) / "obj" / f"zoom_patterns_{letter}.c").read_text()
            body = source.split("patterns[]={", 1)[1].split("};", 1)[0]
            tables.append(bytes(map(int, re.findall(r"\d+", body))))
        return tables


def patterns(rom, symbols):
    """Locate each private 2bpp array in its writer's linked section, then read the ROM."""
    atlas = json.loads((BUILD / "atlas.json").read_text())
    counts = [1008, atlas["backgroundPatterns"]-1008, atlas["objectPatterns"]]
    images = []
    for letter, count, expected in zip("abc", counts, pattern_tables()):
        writer = symbols[f"_zoom_patterns_{letter}_write"]
        bank = writer >> 16
        section = symbols[f"s__CODE_{bank}"]
        length = symbols[f"l__CODE_{bank}"]
        assert section == (bank << 16) + 0x4000 and section <= writer < section + length
        base = bank * 0x4000
        assert 0 < length <= 0x4000 and base + length <= len(rom)
        # The engraving can follow the sprite table in the same bank. Require
        # one complete, byte-exact copy without assuming where that table ends.
        assert len(expected) == 16*count > 0
        start = rom.find(expected, base, base + length)
        assert start != -1 and rom.find(expected, start+1, base+length) == -1, (letter, bank)
        end = start + len(expected)
        assert not start <= base + writer - section < end
        images.append([rom[i:i+16] for i in range(start, end, 16)])
    return images[0]+images[1], images[2]


def actor_cell(memory, x, y):
    """The 3x3 signed BG tiles under one complete 24px site on the scroll ring."""
    cell = []
    for i in range(9):
        pos = 0x9800 + 32*((y*3+i//3)&31) + ((x*3+i%3)&31)
        tile, attr = memory[0,pos], memory[1,pos]
        addr = 0x8800 + (tile^128)*16
        cell.append((bytes(memory[(attr>>3)&1,addr:addr+16]), attr))
    return cell


def actor_matches(cell, bg, actors):
    """Require all nine displayed patterns, palette indices and hardware flips."""
    for actor in actors:
        for mirror in (False, True):
            for i,(data, attr) in enumerate(cell):
                j = i+2-2*(i%3) if mirror else i
                packed = actor["patterns"][j] ^ (0x4000 if mirror else 0)
                flags = ((packed>>9)&0x60) | ((packed>>11)&7)
                if (attr&0x67)!=flags or data!=bg[packed&0x7ff]:
                    break
            else:
                yield actor, mirror


def colors(data):
    return [tuple(((shade>>n)&31)*8 for n in (0,5,10))
            for shade in unpack(f"<{len(data)//2}H",data)]


def follow(origin, cell, size, extent):
    """Move as little as possible while fitting a whole selected cell."""
    return min(max(origin,(cell+1)*size-extent),cell*size)


def timing(samples):
    return dict(count=len(samples), p95=sorted(samples)[(len(samples)*95-1)//100], worst=max(samples))


class Camera(Run):
    def __init__(self, folder):
        super().__init__(folder)
        self.watch = self.transition = self.tracking = False
        self.frame_totals = Counter()
        self.high = Counter()
        self.low_colors = 256
        self.moving = False
        self.pending = None
        self.cargo = None
        self.holds, self.taps, self.switches, self.moves = [], [], [], []
        self.states, self.tick_frames = {}, {}
        self.banks = Counter()
        self.z = self.s["_mine_zoom_telemetry"]
        self.request = self.s["_mine_zoom_request"]
        self.settle = self.s["_mine_frame_settled"]
        self.has_dial = "_shift_dial_draw" in self.s or "_shift_dial_pit_update" in self.s
        self.has_meter = "_hud_cash_lens" in self.s
        self.hud_map = 0x9c00 + (3 * 32 if self.has_dial else 0)
        rom = ROM.read_bytes()

        def read(name, n):
            addr = self.s[name]
            offset = (addr >> 16)*16384 + (addr & 0x3fff)
            return rom[offset:offset+n]

        self.bg, self.obj = patterns(rom, self.s)
        self.speech = (SpeechCheck(self.s, rom, Path(__file__).resolve().parents[1])
                       if "_speech_draw" in self.s else None)
        self.actors = json.loads((BUILD/"atlas.json").read_text()).get("actors", [])
        self.cache = self.s["_mine_zoom_cache"]
        self.size, self.slots, self.offset = [int.from_bytes(read("_mine_zoom_"+name, 2), "little")
            for name in ("cache_bytes", "bg_slot_count", "bg_patterns_offset")]
        assert self.offset == 2*16*41 and self.slots == 350
        assert self.cache+self.size <= self.s["_mine_zoom_oam_roles"] <= self.s["_mine_zoom_cache_ceiling"]-40
        font = read("_mine_panel_font", 95*6)
        self.glyphs = {font[i:i+6]: chr(32+i//6) for i in range(0,len(font),6)}
        self.ice = colors(read("_mine_obj_palettes",48)[40:])
        self.bg_palette = colors(read("_mine_bg_palettes",64))

    @property
    def frame(self):
        return self.p.frame_count

    @property
    def site(self):
        return self.m[self.ui:self.ui+2]

    def capture(self, name):
        if self.watch:
            super().capture(name)
            x,y = unpack("<HH",bytes(self.m[self.z+2:self.z+6]))
            self.captures[name].update(page="FIELD", site=self.site, scale=self.m[self.z+1],
                                       mine_cash=self.state(intro.CASH), origin=[x,y])
            self.window_pixels()

    def canonical(self):
        """Simulation and timers, world, House and bank 2 accounts, excluding display caches."""
        world = self.s["_world_terrain_cells"]
        data = (self.m[self.sim:self.ui] + self.m[world:self.s["_world_surface_buildings"]+20] +
                self.m[1,self.h:self.h+HOUSE_BYTES] + self.m[2,self.s["_realm"]:self.s["_dormant"]])
        return hashlib.sha256(bytes(data)).hexdigest()

    def window_pixels(self):
        """Check the actual bottom 16 scanlines against the cartridge's tile and palette data."""
        image = self.p.screen.image
        for i in range(40):
            pos = self.hud_origin() + 32*(i//20) + i%20
            tile, attr = self.m[0,pos], self.m[1,pos]
            addr = 0x8800 + (tile^128)*16
            data = self.m[(attr>>3)&1,addr:addr+16]
            for j in range(8):
                lo,hi = data[2*j:2*j+2]
                for k in range(8):
                    shade = (lo>>k&1) + 2*(hi>>k&1)
                    point = (8*(i%20)+7-k,128+8*(i//20)+j)
                    assert image.getpixel(point)[:3]==self.bg_palette[(attr&7)*4+shade], (self.frame,point)
        self.frame_totals["window_pixel_checks"] += 160*16

    def hud_origin(self):
        detail_meter = self.has_meter and self.m[self.z+1] == 3
        return self.hud_map + (128 if detail_meter else 0)

    def hud(self):
        """Decode the eight live gauges, including alerts, independently of the HUD's RAM cache."""
        m = self.m
        threats = sum(bool(m[self.sim+LIFT+8+7*i+2]) for i in range(3))
        tiles = HUD.copy()
        cash = self.state(intro.CASH)
        debt = m[self.sim+18]
        has_meter = self.has_meter
        due = debt + m[self.s["_hours_field_pay"]] if has_meter else 0
        if has_meter:
            tiles[1] = 114
        elif debt:
            tiles[1] = 62
        if threats:
            tiles[16] = 62
        attrs = [15 if tile>=128 else 5 if tile==62 else 7 for tile in tiles]
        if has_meter:
            attrs[1] = 15
            if cash < due + 6:
                attrs[2:5] = [13] * 3
        for bank, values in enumerate([tiles, attrs]):
            pos = self.hud_origin()
            meters = m[bank,pos:pos+20] + m[bank,pos+32:pos+52]
            assert meters == values, (self.frame, bank)
        # Each tile from 128 to 148 contains two 4x6 glyphs. The red till
        # uses copper shade two. Its unused last nibble holds the bevel.
        data = m[1,0x8800:0x8950]
        letters = []
        for i in range(0,len(data),16):
            if has_meter and cash < due and i < 48:
                ink = [~data[k] & data[k+1] & (0xf0 if i == 32 else 0xff)
                       for k in range(i+2,i+14,2)]
            else:
                ink = [data[k] & data[k+1] for k in range(i+2,i+14,2)]
            letters.extend(self.glyphs[bytes((b>>n)&15 for b in ink)] for n in (4,0))
        text = "".join(letters)
        gauges = [text[i:j].strip() for i,j in zip([0,6,12,16,20,28,32,36],[6,12,16,20,28,32,36,42])]
        expected = [cash, self.state(intro.EXTRACTED), m[self.sim+29], threats,
                    f"{m[self.sim+19]}/{m[self.sim+20]}", m[self.sim+22], self.site[1], f"{m[self.sim+30]}/8"]
        assert gauges == list(map(str,expected)), (self.frame, gauges, expected)
        self.frame_totals["hud_decoded"] += 1

    def residency(self, tx, ty, objects):
        """Unwrap both VRAM planes. Match the visible map, slot pins and every visible ROM pattern."""
        m = self.m
        cache = bytes(m[1,self.cache:self.cache+self.size])
        rows = []
        for row in range(16):
            pos = 0x9800 + ((ty+row)&31)*32
            x = tx&31
            rows.append(b"".join((bytes(m[b,pos:pos+32])*2)[x:x+20] for b in (0,1)))
        # The two HUD tiles in bank 0 and the first 160 tiles in bank 1
        # never belong to the 350-slot detail BG pool.
        ids = {}
        for line in rows:
            for tile, attr in zip(line[:20],line[20:]):
                bank = (attr >> 3)&1
                assert tile>=160 if bank else tile not in (61,62)
                slot = tile+94 if bank else tile-2 if tile>62 else tile
                ids[slot] = (bank,tile)
        pins = self.offset+2*self.slots
        mask = sum(1<<i for i in ids)
        # A staged plane may coexist with the active one. One complete plane
        # must describe the visible 20x16 rectangle and pin every referenced tile.
        for plane in (0,1):
            pos = pins+plane*44
            marked = int.from_bytes(cache[pos:pos+44], "little")
            if marked & mask == mask and all(cache[i:i+40]==line for i,line in
                                              zip(range(plane*656,(plane+1)*656,41),rows)):
                break
        else:
            raise AssertionError(("map or pins",self.frame,self.site,tx,ty))
        vram = [bytes(m[b,0x8800:0x9800]) for b in (0,1)]
        tags = unpack_from("<350H",cache,self.offset)
        for slot,(bank,tile) in ids.items():
            index = (tile^128)*16
            assert vram[bank][index:index+16] == self.bg[tags[slot]], (self.frame,slot,bank,tile,tags[slot])
        stamps = unpack_from("<64H",cache,self.size-128)
        for _,_,tile,attr in objects:
            addr = 0x8000+tile*16
            assert attr&8 and tile<64
            assert bytes(m[1,addr:addr+16]) == self.obj[stamps[tile]&0x7ff], (self.frame,tile,stamps[tile])
        self.high["visible_bg_slots"] = max(self.high["visible_bg_slots"],len(ids))
        self.high["pinned_bg_slots"] = max(self.high["pinned_bg_slots"],marked.bit_count())
        self.high["resident_bg_slots"] = max(self.high["resident_bg_slots"],350-tags.count(65535))
        self.high["visible_obj_slots"] = max(self.high["visible_obj_slots"],len(set(o[2] for o in objects)))
        self.frame_totals.update(cache_frames=1,bg_checks=len(ids),obj_checks=len(objects))

    def reticle(self, size, x0, y0, objects):
        points = [(x0,y0)] if size==8 else [(x0+dx,y0+dy) for dy in (0,16) for dx in (0,16)]
        assert [(x-8,y-16) for y,x,_,_ in objects[:len(points)]] == points, (self.frame,points,objects[:4])
        expected = []
        for (x,y), (_,_,tile,attr) in zip(points,objects):
            assert attr&7 == 5
            start = 0x8000 + tile*16
            data = self.m[(attr>>3)&1,start:start+16]
            colored = 0
            for j in range(8):
                lo,hi = data[2*j:2*j+2]
                for k in range(8):
                    shade = (lo>>k&1) + 2*(hi>>k&1)
                    if shade:
                        px = x + (k if attr&32 else 7-k)
                        py = y + (7-j if attr&64 else j)
                        expected.append(((px,py),self.ice[shade]))
                        colored += 1
            assert colored
        self.pending = (self.m[self.z+6:self.z+8],expected)

    def inspect_frame(self):
        m = self.m
        lcd = m[0xff40]
        assert lcd in (0xe3,0xe9) and m[0xff4a:0xff4c]==[128,7], (self.frame,hex(lcd))
        self.banks[m[0xff70]&7] += 1
        raster = self.p.screen.tilemap_position_list
        split = any(pos[:2] != raster[0][:2] for pos in raster)
        self.frame_totals["split_scroll_frames"] += int(split)
        assert raster[0][2:]==[0,128] and not split, (self.frame,raster[:3])
        if self.has_dial:
            for y, (_, _, x, top) in enumerate(raster[:128]):
                if x == 136:
                    assert top in (4, 104, 72) and top <= y < top + 24, (self.frame, x, top, y)
                elif x == 152:
                    assert self.has_meter and top in (48, 96) and top <= y < top + 32, (self.frame, x, top, y)
                else:
                    assert x == 160 or (x, top) == (0, 128), (self.frame, x, top, y)
            assert all(pos[2:] == [0, 128] for pos in raster[128:]), self.frame
        else:
            assert all(pos[2:] == raster[0][2:] for pos in raster), self.frame
        # PyBoy exposes newly latched OAM at VBlank. Verify those cursor pixels and
        # the scroll on the following scanout.
        if self.pending is not None:
            xy,ink = self.pending
            assert raster[0][:2]==xy, (self.frame,xy,raster[0])
            image = self.p.screen.image
            assert all(image.getpixel(pt)[:3]==color for pt,color in ink), (self.frame,self.site)
            self.frame_totals["reticles"] += 1
            if self.cargo:
                self.capture(self.cargo)
                self.cargo = None
            self.pending = None
        colors = len(self.p.screen.image.crop((0,0,160,128)).getcolors())
        assert len(self.p.screen.image.crop((0,128,160,144)).getcolors())>1
        if self.transition:
            self.frame_totals.update(transition_frames=1, transition_uniform=int(colors==1),
                                     transition_alternate=int(bool(lcd&8)))
        else:
            self.frame_totals.update(ordinary_uniform=int(colors==1),ordinary_alternate=int(bool(lcd&8)))
            assert lcd==0xe3 and colors>3, ("hidden field", self.frame,self.buttons[-3:],colors)
            self.low_colors = min(self.low_colors, colors)
            self.frame_totals["ordinary_frames"] += 1
            if self.moving:
                self.frame_totals["motion_frames"] += 1
        oam = m[0xfe00:0xfea0]
        # Hardware tests Y even for sprites fully clipped along X.
        objects = [oam[i:i+4] for i in range(0,160,4) if 8<oam[i]<160]
        lines = [0]*144
        for y,x,_,_ in objects:
            assert y<=136 or not 0<x<168 or not lcd&2, (self.frame,y,x)
            for line in range(max(0,y-16),min(144,y-8)):
                lines[line] += 1
        self.high["sprites"] = max(self.high["sprites"],len(objects))
        self.high["sprites_per_line"] = max(self.high["sprites_per_line"],max(lines))
        assert len(objects)<=40 and max(lines)<=10, (self.frame,len(objects),max(lines))
        settled = m[self.settle]
        if self.speech and lcd&2:
            speech = self.speech.check(m,oam,m[self.z+1],self.frame,settled=settled)
            if speech:
                objects = [oam[i:i+4] for i in range(0,160,4) if 8<oam[i]<160 and i//4 not in speech]
                self.frame_totals.update(speech_frames=1,speech_checks=len(speech))
        if not settled:
            return
        ver,scale,x,y,sx,sy,col,row,wy,panel,tick,gen,fault,state = unpack("<BBHH6BH3B",bytes(m[self.z:self.z+17]))
        req,tx,ty,serial = m[self.request:self.request+4]
        assert ver==1 and req==scale in (1,3) and not fault and state==scale//2
        assert serial and serial==m[self.s["_mine_view_serial"]] and not m[self.s["_mine_view_pending"]]
        assert [col,row]==self.site and tick==self.state(intro.CLOCK)
        assert [x,y]==[tx*8,ty*8] and [sx,sy]==[x%256,y%256]==[m[0xff43],m[0xff42]]
        assert wy==128 and lcd==0xe3 and panel==m[self.s["_mine_panel_phase"]] and m[0xff70]&7==1
        size = scale*8
        assert 0<=x<=20*size-160 and 0<=y<=64*size-128
        assert 0<=col*size-x<=160-size and 0<=row*size-y<=128-size
        if scale==1:
            assert ty==m[self.ui+2]
        self.hud()
        if panel:
            return
        self.frame_totals[f"settled_{scale}x"] += 1
        move = [scale,col,row,x,y,gen]
        if not self.moves or self.moves[-1][2:]!=move:
            if self.moving:
                _,_,old_scale,c,r,left,top,generation = self.moves[-1]
                assert old_scale==scale and max(abs(col-c),abs(row-r))==1
                assert x==follow(left,col,size,160) and y==follow(top,row,size,128)
                assert (gen!=generation)==((x,y)!=(left,top))
                self.frame_totals.update(steps=1, diagonal_pans=int(x!=left and y!=top),
                                         x_wraps=int(x//256!=left//256), y_wraps=int(y//256!=top//256))
            self.moves.append([self.frame,tick,*move])
        if scale==3:
            self.residency(tx,ty,objects)
        self.reticle(size,col*size-x,row*size-y,objects)
        if self.tracking and tick>ORDER_TICK and tick not in self.states:
            self.states[tick] = self.canonical()
            self.tick_frames[tick] = self.frame
            for name,load in (("loaded-cart",sum(m[self.sim+CARTS+i*7+2] for i in range(4))),
                              ("loaded-lift",m[self.sim+LIFT+2])):
                if load and name not in self.captures:
                    cart = name=="loaded-cart"
                    if scale==3 and self.actors:
                        if cart:
                            addr = next(self.sim+CARTS+7*i for i in range(4) if m[self.sim+CARTS+7*i+2])
                            a,b = m[addr:addr+2]
                        else:
                            addr = self.sim+LIFT
                            a,b = 10,m[addr]
                        assert 0<=24*a-x<=136 and 0<=24*b-y<=104, (name,a,b,x,y)
                        names = [actor["name"] for actor,_ in
                                 actor_matches(actor_cell(m,a,b), self.bg, self.actors)]
                        prefix = "CART_" if cart else "CAGE_"
                        grade = f"_G{m[addr+3]}"
                        assert any(n.startswith(prefix) and n.endswith(grade) for n in names), (name,names)
                    else:
                        base = self.s["_mine_zoom_oam_roles"]
                        roles = m[1,base:base+len(objects)] if scale==3 else [o[2] for o in objects]
                        assert (9 in roles or 10 in roles) if cart else 13 in roles
                    self.cargo = name

    def advance(self, frames):
        if not self.watch:
            return super().advance(frames)
        for _ in range(frames):
            super().advance(1)
            self.inspect_frame()

    def ready(self):
        return self.m[self.settle] and not self.m[self.z+11] and self.m[self.ui+4:self.ui+6]==[1,0]

    def zoom(self):
        old, site = self.m[self.z+1], self.site
        if not self.hours:
            self.tap("select", duration=24)
            assert self.m[self.ui+3:self.ui+6]==[3,1,9]
        start = self.frame
        blanks = self.frame_totals["transition_uniform"]
        self.transition = True
        if self.hours:
            for button in ("a", "b"):
                self.buttons.append((start, button))
                self.p.button(button, delay=4)
            self.advance(5)
        else:
            self.tap("a",duration=5)
        self.wait(lambda: self.ready() and self.m[self.z+1]==4-old, 64)
        self.transition = False
        assert self.site==site
        self.switches.append(dict(frame=start, site=site, to_scale=4-old, settled=self.frame-start,
                                  uniform=self.frame_totals["transition_uniform"]-blanks))

    def build(self):
        """Pause and cancel a quoted order before paying once at the same tick."""
        self.tap("right")
        self.tap("right")
        self.wait(lambda: self.ready() and self.state(intro.CLOCK)==ORDER_TICK,420)
        assert self.site==[12,4]
        if "_menu_region" in self.s:
            self.journal_detour()
        start = self.canonical()
        before = self.state(intro.CASH), self.state(intro.ORDERS)
        route = [("a",1),("a",2),("a",6),("b",2),("a",6)]
        if "_menu_region" in self.s:
            field = self.m[self.z+1:self.z+10]
            self.tap("a",duration=48)
            assert self.m[self.ui+4:self.ui+6]==[1,1] and self.m[self.z+11]==4
            assert self.m[self.z+1:self.z+10]==field and self.canonical()==start
            self.capture("pause")
            route = route[1:]
        else:
            self.tap("start",duration=48)
            assert self.m[self.ui+4]==2 and self.canonical()==start
            self.capture("pause")
            self.tap("start",duration=10)
        for key,menu in route:
            self.tap(key,duration=22)
            assert self.m[self.ui+5]==menu and self.canonical()==start
        self.capture("quote")
        self.tap("a",duration=8)
        self.wait(self.ready)
        assert self.site==[12,4] and self.m[self.s["_world_surface_buildings"]+12]==3
        assert self.state(intro.ORDERS)==before[1]+22 and self.state(intro.CASH)==before[0]-22
        self.capture("boiler")
        return start

    def journal_detour(self):
        world = self.s["_world_terrain_cells"]
        world_end = self.s["_world_surface_buildings"]+20
        model = self.m[self.sim:self.ui], self.m[world:world_end]
        view = self.m[self.z+1:self.z+10]
        accounts = tuple(self.r(field) for field in ("turn", "field_timer", "cash", "receipts", "expenses"))
        self.watch = False
        self.pending = None
        self.key("start","GUIDE")
        super().capture("journal")
        self.advance(48)
        assert accounts==tuple(self.r(field) for field in ("turn", "field_timer", "cash", "receipts", "expenses"))
        self.tap("b",duration=8)
        self.wait(self.ready, 180)
        assert self.m[self.z+1:self.z+10]==view
        assert (self.m[self.sim:self.ui], self.m[world:world_end])==model
        assert accounts==tuple(self.r(field) for field in ("turn", "field_timer", "cash", "receipts", "expenses"))
        self.watch = True

    def hold(self, keys, target):
        self.wait(self.ready)
        frame = self.frame
        start = self.site
        for k in keys:
            self.p.button_press(k)
        self.wait(lambda: self.site==target, 1250)
        for k in keys:
            self.p.button_release(k)
        self.holds.append((frame, keys, self.frame-frame))
        self.advance(12)
        self.wait(self.ready)
        assert self.site==target, (start,keys,target,self.site)
        self.advance(1)  # Present the last OAM submission on the LCD.

    def step(self, direction):
        """Time a four-frame tap by looking for cursor ink and the requested LCD scroll."""
        self.wait(self.ready)
        _,_,scale,col,row,x,y,_ = self.moves[-1]
        assert self.pending
        size = scale*8
        dx,dy = dict(left=(-1,0),right=(1,0),up=(0,-1),down=(0,1))[direction]
        tx = follow(x,col+dx,size,160)
        ty = follow(y,row+dy,size,128)
        pan = (x,y)!=(tx,ty)
        # At an edge the trailing corners can lean four pixels toward the target.
        preview, target = [], []
        for (px,py),color in self.pending[1]:
            target.append(((px+dx*size+x-tx,py+dy*size+y-ty),color))
            if pan and scale==3:
                u = col*24-x
                v = row*24-y
                cx = u + (16 if px-u>=16 else 0)
                cy = v + (16 if py-v>=16 else 0)
                lean_x = min(max(cx+dx*4,0),152)
                lean_y = min(max(cy+dy*4,0),120)
                preview.append(((px+lean_x-cx,py+lean_y-cy),color))
        frame = self.frame
        self.buttons.append((frame,direction))
        self.p.button(direction,delay=4)
        response = None
        for elapsed in range(1,33):
            self.advance(1)
            xy = self.p.screen.tilemap_position_list[0][:2]
            image = self.p.screen.image
            if xy==[tx%256,ty%256] and all(image.getpixel(p)[:3]==c for p,c in target):
                self.taps.append((frame,direction,col+dx,row+dy,int(pan),response or elapsed,elapsed))
                break
            if preview and not response and all(image.getpixel(p)[:3]==c for p,c in preview):
                response = elapsed
        else:
            raise AssertionError(("tap missed",frame,direction,self.site))
        self.advance(max(0,12-elapsed))
        assert self.site==[col+dx,row+dy]

    def sweep(self, scale):
        self.moving = True
        self.hold(["left","up"],[0,0])
        self.capture("west")
        for direction in ["right"]*19 + ["left"]*19:
            self.step(direction)
        self.hold(["right"],[19,0])
        self.capture("east")
        self.hold(["left"],[0,0])
        depth = 8 if scale==3 else 19
        for direction in ["down"]*depth + ["up"]*depth:
            self.step(direction)
        self.hold(["right","down"],[19,63])
        self.moving = False
        # Releasing the pad can leave a tick partway through sim_tick:
        # SimState.tick increments before campaign_tick updates the dial.
        # Start from a newly completed tick and its first complete scanout.
        # Require both the accounts and the actual pixels to survive A+B.
        if self.has_meter:
            old_tick = self.state(intro.CLOCK)
            stable = None
            for _ in range(80):
                self.advance(1)
                if self.ready() and self.state(intro.CLOCK) != old_tick:
                    now = self.canonical()
                    if stable == now:
                        break
                    stable = now
                else:
                    stable = None
            else:
                raise AssertionError("no complete stable scanout at the bottom of the mine")
        self.capture("bottom-east")
        before = self.p.screen.image.crop((0,0,160,128)).tobytes()
        self.zoom()
        self.advance(2)
        if self.has_meter:
            assert self.canonical() == stable, "bottom lens change altered simulation"
        self.capture("bottom-switched")
        self.zoom()
        self.advance(1)
        if self.has_meter:
            assert self.canonical() == stable, "bottom round trip altered simulation"
        assert before==self.p.screen.image.crop((0,0,160,128)).tobytes(), "bottom round trip"
        self.moving = True
        self.hold(["left"],[0,63])
        self.capture("bottom-west")
        self.hold(["up"],[0,0])
        self.moving = False
        self.capture("west-returned")
        # The working-pit menu preserves the square where it was opened.
        # Earlier controller revisions moved back to the surface lift.
        expected = list(self.site) if "_menu_poll" in self.s else [10,4]
        assert self.site == [0,0]
        self.watch = False
        self.pending = None
        self.key("b","MINE")
        self.pick("OP_ENTER",target="field")
        self.watch = True
        self.wait(self.ready)
        assert self.site==expected and self.m[self.z+1]==scale, (expected,self.site,scale,self.m[self.z+1])
        assert self.m[self.s["_world_surface_buildings"]+12]==3
        self.advance(2)
        self.capture("return")
        self.watch = False
        self.pending = None
        self.key("b","MINE")

    def play(self, route):
        self.launch()
        self.pick("OP_ENTER",target="field")
        self.watch = True
        self.wait(self.ready)
        scale = 3 if route=="3x" else 1
        if scale==3:
            self.zoom()
        self.advance(1)
        self.capture("headframe")
        start = self.build()
        self.tracking = True
        self.wait(lambda: ORDER_TICK+1 in self.states)
        for key in ["left"]*4+["down"]*4:
            self.tap(key)
        self.wait(self.ready)
        assert self.site==[8,8]
        self.capture("gallery")
        if route=="mixed":
            for cargo in ("loaded-cart","loaded-lift"):
                self.wait(lambda: cargo in self.captures,2500)
                self.zoom()
                self.advance(1)
                self.capture(cargo+"-switched")
        self.wait(lambda: LAST_TICK in self.states,3000)
        self.tracking = False
        assert {"loaded-cart","loaded-lift"} <= self.captures.keys()
        assert self.state(intro.SOLD)>0 and self.r("turn")>0
        assert list(self.states)==list(range(ORDER_TICK+1,LAST_TICK+1)), list(self.states)
        self.advance(1)
        self.capture("sold")
        if route!="mixed":
            self.sweep(scale)
        return start

    def evidence(self, route):
        pad = [(frame,button,4) for frame,button in self.buttons]
        pad.extend((f,key,n) for f,keys,n in self.holds for key in keys)
        pad.sort()
        logs = {}
        for name,headers,rows in (
                ("pad","frame,button,held_frames",pad),
                ("positions","frame,tick,scale,column,row,x_pixels,y_pixels,generation",self.moves),
                ("taps","frame,button,column,row,pan,first_ink,destination",self.taps),
                ("simulation","tick,frame,sha256",[(k,self.tick_frames[k],v) for k,v in self.states.items()])):
            if rows:
                path = self.out/(name+".csv")
                path.write_text(headers+"\n"+"".join(",".join(map(str,row))+"\n" for row in rows))
                logs[path.name] = intro.digest(path)
        report = dict(frames=self.frame, inputs=len(pad), holds=len(self.holds), positions=len(self.moves),
                      sampled_sp_floor=hex(self.min_sp), sampled_stack_margin=self.min_sp-self.stack_floor,
                      wram_banks=dict(self.banks), peak=dict(self.high), observations=dict(self.frame_totals),
                      ordinary_min_field_colors=self.low_colors, switches=self.switches,
                      captures=self.captures, logs=logs)
        if route!="mixed":
            scale = int(route[0])
            origins = {(x,y) for _,_,s,_,_,x,y,_ in self.moves if s==scale}
            limits = [20*8*scale-160,64*8*scale-128]
            assert all((x,y) in origins for x in (0,limits[0]) for y in (0,limits[1]))
            report["origins"] = len(origins)
            report["maximum_xy_pixels"] = limits
            # Ignore the approach to the gallery. No menu, movement or scale change here.
            gaps = [self.tick_frames[k]-self.tick_frames[k-1] for k in range(ORDER_TICK+16,LAST_TICK+1)]
            report["idle_tick_frames"] = timing(gaps)
            assert report["idle_tick_frames"]["p95"]<=24, report["idle_tick_frames"]
            assert self.frame_totals["y_wraps"]>=2
            if scale==3:
                assert self.frame_totals["x_wraps"]>=2 and self.frame_totals["diagonal_pans"]
            pans = [t for t in self.taps if t[4]]
            assert len(pans)==(36 if route=="3x" else 8), pans
            assert all(t[5]<=6 for t in self.taps), [t for t in self.taps if t[5]>6]
            report["directional_response_frames"] = timing([t[5] for t in self.taps])
            report["pan_completion_frames"] = timing([t[6] for t in pans])
        return report


def qualify(folder: Path):
    """Exercise three fresh boots without changing emulator memory or restoring save states."""
    if not __debug__:
        raise RuntimeError("Camera qualification requires Python assertions")
    symbols = ROM.with_suffix(".noi")
    rom_hash, symbol_hash = intro.digest(ROM), intro.digest(symbols)
    report = dict(rom_sha256=rom_hash, symbols_sha256=symbol_hash, pyboy=version("pyboy"),
                  probe_sha256=intro.digest(Path(__file__)),
                  method="Pad from cold boot. 160 by 144 CGB LCD. SP and OAM sampled at frame boundaries.",
                  seed="51A7", loan=2, routes={})
    reference = None
    for route in ("1x","3x","mixed"):
        t = Camera(folder/route)
        try:
            start = t.play(route)
            if reference is None:
                reference = start,t.states
            else:
                assert start==reference[0], (route,"pre-order")
                for tick,check in reference[1].items():
                    assert check==t.states[tick], (route,"different simulation",tick)
            report["routes"][route] = t.evidence(route)
        finally:
            t.stop()
    assert (rom_hash,symbol_hash)==(intro.digest(ROM),intro.digest(symbols))
    report["comparison"] = dict(
        scope="Simulation, timers, terrain, sites, House and bank 2 accounts at equal ticks.",
        pause_and_cancel_unchanged=True, order="Boiler at (12,4), $22", order_tick=ORDER_TICK,
        before_order_sha256=reference[0], matched_ticks=len(reference[1]), first=ORDER_TICK+1,last=LAST_TICK,
        trace_sha256=hashlib.sha256("".join(reference[1].values()).encode()).hexdigest())
    report["passed"] = True
    return report


if __name__=="__main__":
    output = Path(sys.argv[1]) if len(sys.argv)>1 else BUILD/"camera"
    evidence = qualify(output)
    (output/"qualification.json").write_text(json.dumps(evidence,indent=2)+"\n")
    print("PASS",evidence["comparison"],output)
