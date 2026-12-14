#!/usr/bin/env python3
"""ONO-071. Compare actual 1x and 3x actor pixels on the campaign LCD, from a cold boot."""
import hashlib
import json
from argparse import ArgumentParser
from importlib.metadata import version
from pathlib import Path
from struct import unpack_from

if __package__:
    from .camera_test import actor_cell, actor_matches, colors, patterns
    from .deep_test import Deep
    from .playtest import BUILD, ROM, digest, intro
else:
    from camera_test import actor_cell, actor_matches, colors, patterns
    from deep_test import Deep
    from playtest import BUILD, ROM, digest, intro


# Independent of the actor directory. Match overview ART_S_* roles, then require
# native body ink at the same anchor in detail. Dimensions exclude scenery.
ROLES = {
    "drill": ((4,5,6,7), "PLANT_DRILL", 19,18),
    "heavy": ((4,5), "PLANT_HEAVY_DRILL", 19,18),
    "turret": ((14,15), "PLANT_TURRET", 18,12),
    "arc": ((35,36), "PLANT_ARC", 18,12),
    "worker": ((0,1,2,3), "WORKER_", 12,18),
    "truck": ((32,), "TRUCK_", 18,16),
    "cart": ((9,10), "CART_", 19,15),
    "cage": ((13,), "CAGE_", 19,20),
    "fungus": ((18,19), "FUNGUS_", 18,18),
}
BUSY = [("heavy",7,8), ("arc",9,8), ("drill",12,8), ("turret",8,12), ("turret",11,12)]


def ink(data, attr, palette, left, top, mask=None):
    """Unpack the actual native 2bpp tile, respecting CGB orientation and palette."""
    for y in range(8):
        lo,hi = data[2*y:2*y+2]
        for x in range(8):
            shade = (lo>>x&1) + 2*(hi>>x&1)
            px = left + (x if attr&32 else 7-x)
            py = top + (7-y if attr&64 else y)
            if mask is not None and mask[py][px]=="1":
                assert shade, ("empty actor pixel",px,py)
            if shade and (mask is None or mask[py][px]=="1"):
                yield (px,py), palette[4*(attr&7)+shade]


class Sprites(Deep):
    def __init__(self, out, *, rules=None):
        super().__init__(out)
        if rules is not None:
            assert 0 <= rules <= (31 if self.trial else 0)
            self.rules = rules
        self.atlas = json.loads((BUILD/"atlas.json").read_text())
        self.bg, self.obj = patterns(ROM.read_bytes(),self.s)
        read = self.lens.rom_span
        self.bg_pal = colors(read("_mine_bg_palettes",64))
        self.obj_pal = colors(read("_mine_obj_palettes",56))
        self.overview = read("_mine_obj_tiles",55*16)
        self.roles = read("_zoom_obj_roles",55)
        self.stamps = read("_zoom_obj_stamps",self.s["_zoom_obj_pieces"]-self.s["_zoom_obj_stamps"])
        self.pieces = read("_zoom_obj_pieces",4*self.atlas["spritePieces"])
        # Validate the body dictionary against the actual cartridge before
        # using the foreground masks. Every shape still has all nine tiles.
        actors = self.atlas["actors"]
        refs = read("_zoom_bg_roles",max(a["tile"] for a in actors)+1)
        cells = read("_zoom_bg_cells",18*(max(a["role"] for a in actors)+1))
        for actor in actors:
            assert refs[actor["tile"]]==actor["role"]
            assert list(unpack_from("<9H",cells,18*actor["role"]))==actor["patterns"]
            assert "COMPACT" not in actor["name"]
        self.pairs = []
        self.movement = []

    def object_body(self, scale, pieces, stagger=False):
        art = pieces[0][0]
        assert all(o[0]==art for o in pieces)
        pixels, observed = {}, []
        for _,x,y,tile,attr in pieces:
            addr = 0x8000+tile*16
            data = bytes(self.m[(attr>>3)&1,addr:addr+16])
            observed.append((x,y,data,attr))
            pixels.update(ink(data,attr,self.obj_pal,x,y))
        info = dict(layer="OBJ",art=art,pieces=len(pieces))
        if scale==1:
            assert len(pieces)==1 and observed[0][:3]==(0,0,self.overview[art*16:art*16+16])
            return pixels,info

        # A valid tag alone is insufficient. Require a complete native stamp,
        # including orientation, and allow the three-quarter stance in a crowd.
        roles = [self.roles[art]]
        if stagger and str(art) in self.atlas.get("profiles",{}):
            roles.append(self.atlas["profiles"][str(art)])
        for role in roles:
            first,count = unpack_from("<HB",self.stamps,4*role)
            if len(pieces)!=count:
                continue
            expected = []
            for i in range(first,first+count):
                word,x,y = unpack_from("<HBB",self.pieces,4*i)
                flags = ((word>>9)&0x60) | ((word>>11)&7) | 8
                expected.append((x,y,self.obj[word&0x7ff],flags))
            reverse = [(16-x,y,data,attr^32) for x,y,data,attr in expected]
            for pose in (expected,reverse):
                dx = min(o[0] for o in observed)-min(o[0] for o in pose)
                dy = min(o[1] for o in observed)-min(o[1] for o in pose)
                if max(abs(dx),abs(dy))>(12 if stagger else 0):
                    continue
                if sorted(observed)==sorted((x+dx,y+dy,data,attr) for x,y,data,attr in pose):
                    return pixels,dict(info,role=role,offset=[dx,dy])
        raise AssertionError(("not a full stamp",art,pieces))

    def background_body(self, kind, x, y):
        cell = actor_cell(self.m,x,y)
        matches = list(actor_matches(cell,self.bg,self.atlas["actors"]))
        prefix = ROLES[kind][1]
        eligible = [(a,flip) for a,flip in matches if a["name"].startswith(prefix)]
        assert eligible, (kind,x,y,[a["name"] for a,_ in matches])
        actor, flip = eligible[0]
        name, mask = actor["name"], actor["mask"]
        assert "COMPACT" not in name and len(mask)==24 and all(len(row)==24 for row in mask)
        if kind in ("cart","cage"):
            assert "_G" in name, ("missing load",name)
        if kind in ("drill","heavy","worker","arc","turret"):
            assert flip==(x>10), (kind,x,y,flip)
        if flip:
            mask = [row[::-1] for row in mask]
        pixels = {}
        for i,(data,attr) in enumerate(cell):
            pixels.update(ink(data,attr,self.bg_pal,(i%3)*8,(i//3)*8,mask))
        return pixels, dict(layer="BG", name=name, pieces=9, mirror=flip)

    def field_capture(self, label, view):
        self.capture(label)
        self.captures[label].update(page="FIELD",site=view["reticle"],scale=view["scale"],
                                    origin=[view["x"],view["y"]],tick=view["tick"])

    def sample(self, label, scale, sites):
        self.wait(self.settled_mine,180)
        view = self.lens.view()
        assert view["scale"]==scale and not view["fallback_reason"] and view["hud"]==128
        assert self.m[0xff40]==0xe3 and self.state(intro.CLOCK)==view["tick"]
        # Same packed simulation and timer range as the camera replay. Camera
        # settings and pad state begin at _ui and are deliberately excluded.
        simulation = hashlib.sha256(bytes(self.m[self.sim:self.ui])).hexdigest()
        objects, lines = self.lens.oam()
        base = self.s["_mine_zoom_oam_roles"]
        tags = self.m[1,base:base+40]
        bodies = []
        for kind,x,y in sites:
            size = 8*scale
            left,top = x*size-view["x"], y*size-view["y"]
            assert 0<=left<=160-size and 0<=top<=128-size
            pieces = []
            for i,u,v,tile,attr in objects:
                art = tags[i] if scale==3 else tile
                if left<=u<left+size and top<=v<top+size and art in ROLES[kind][0]:
                    pieces.append((art,u-left,v-top,tile,attr))
            if pieces:
                pixels, info = self.object_body(scale,pieces)
            else:
                assert scale==3, (label,kind,x,y,objects)
                pixels, info = self.background_body(kind,x,y)
            bodies.append((kind,x,y,left,top,pixels,info))

        # PyBoy exposes the newly published OAM and VRAM at VBlank. Inspect
        # the following LCD readout against those bytes, not the previous frame.
        self.advance(1)
        image = self.p.screen.image
        assert self.p.screen.tilemap_position_list[0][:2]==[view["scx"],view["scy"]]
        self.field_capture(label,view)
        rows = []
        for kind,x,y,left,top,pixels,info in bodies:
            for (u,v),rgb in pixels.items():
                actual = image.getpixel((left+u,top+v))[:3]
                assert actual==rgb, (label,kind,x,y,u,v,actual,rgb)
            xs,ys = zip(*pixels)
            box = [min(xs),min(ys),max(xs)+1,max(ys)+1]
            w,h = box[2]-box[0], box[3]-box[1]
            assert len(set(pixels.values()))>=2
            if scale==3:
                assert w>=ROLES[kind][2] and h>=ROLES[kind][3], (label,kind,w,h)
            rows.append(dict(kind=kind,site=[x,y],box=box,width=w,height=h,
                             pixels=len(pixels),colors=len(set(pixels.values())),**info))
        return dict(image=label+".png",tick=view["tick"],origin=[view["x"],view["y"]],
                    objects=len(objects),max_per_line=lines,bodies=rows,simulation_sha256=simulation)

    def compare(self, label, sites):
        small = self.sample(label+"-1x",1,sites)
        self.zoom()
        large = self.sample(label+"-3x",3,sites)
        assert small["tick"]==large["tick"], (label,small["tick"],large["tick"])
        assert small["simulation_sha256"]==large["simulation_sha256"], ("simulation changed",label)
        for a,b in zip(small["bodies"],large["bodies"]):
            assert b["width"]>a["width"] and b["height"]>a["height"]
            assert b["pixels"]>=3*a["pixels"], (label,a,b)
        self.pairs.append(dict(scene=label,overview=small,detail=large))
        if label=="surface":
            # Pan a stationary truck through the right edge and back. Its
            # visible columns must survive both clipping and restoration.
            x,y = large["origin"]
            u,v = 16*24-x,4*24-y
            truck = self.p.screen.image.crop((u,v,u+24,v+24))
            for col,width,name in [(10,16,"clipped"),(17,24,"returned")]:
                self.goto(col,4)
                view = self.lens.view()
                u,v = 16*24-view["x"],4*24-view["y"]
                assert min(24,160-u)==width and view["scale"]==3 and not view["fallback_reason"]
                self.advance(1)
                actual = self.p.screen.image.crop((u,v,u+width,v+24))
                assert actual.tobytes()==truck.crop((0,0,width,24)).tobytes()
                self.field_capture(name+"-3x",view)
                self.movement.append(dict(image=name+"-3x.png",tick=view["tick"],
                                          truck_columns=width,matched_pixels=24*width))
        if label=="loaded-cart":
            # Watch a real cart cross a machine and uncover it without
            # rebuilding the scene via another scale switch.
            self.wait_cart(9)
            assert not any(a["name"].startswith("CART_") for a,_ in
                           actor_matches(actor_cell(self.m,8,8),self.bg,self.atlas["actors"]))
            self.movement.append(self.sample("crossing-3x",3,[("cart",9,8)]))
            self.wait_cart(10)
            self.movement.append(self.sample("restored-3x",3,BUSY+[("cart",10,8)]))
        self.zoom()

    def wait_cart(self,x):
        self.wait(lambda: self.settled_mine() and any(
            c["x"]==x and c["y"]==8 and c["load"] for c in self.lens.snapshot().carts),4000)

    def freight(self,label,sites):
        self.wait_cart(8)
        self.compare(label+"-cart",sites+[("cart",8,8)])
        self.wait(lambda: self.settled_mine() and self.lens.snapshot().lift["load"]
                  and self.lens.snapshot().lift["y"]==8,3000)
        self.compare(label+"-cage",sites+[("cage",10,8)])

    def encounter(self, label, enemies):
        """Check each complete shape and its surviving pixels in OAM priority order."""
        view = self.lens.view()
        objects, lines = self.lens.oam()
        base = self.s["_mine_zoom_oam_roles"]
        tags = self.m[1,base:base+40]
        assert view["scale"]==3 and not view["fallback_reason"] and lines<=10
        assert view["reticle"]==[9,8]
        owners = {}
        for i,x,y,tile,attr in objects:
            addr = 0x8000+tile*16
            data = self.m[(attr>>3)&1,addr:addr+16]
            for point,rgb in ink(data,attr,self.obj_pal,x,y):
                owners.setdefault(point,(tags[i],rgb))
        bodies = []
        for enemy in enemies:
            x,y = enemy["x"],enemy["y"]
            u,v = x*24-view["x"],y*24-view["y"]
            kind,poses = {1:("fungus",(18,19)),2:("vine",(37,38)),3:("ooze",(39,40))}[enemy["kind"]]
            pieces = [(tags[i],a-u,b-v,tile,attr) for i,a,b,tile,attr in objects if tags[i] in poses]
            assert pieces, ("missing body",kind,view,enemies)
            pixels,info = self.object_body(3,pieces,stagger=True)
            width,height = [max(axis)-min(axis)+1 for axis in zip(*pixels)]
            assert width>=14 and height>=10 and len(pieces)>=6, (kind,width,height,info)
            seen = [pt for pt,(art,_) in owners.items() if art in poses]
            # Require a recognisable remnant of each silhouette even on a
            # shared site. Distinct bodies may partially cover one another.
            assert len(seen)*5>=len(pixels), ("occluded",view,kind,len(seen))
            bodies.append(dict(kind=kind,site=[x,y],width=width,height=height,
                               pixels=len(pixels),visible=len(seen),**info))

        self.advance(1)
        image = self.p.screen.image
        for pt,(art,rgb) in owners.items():
            if art in (18,19,37,38,39,40):
                assert image.getpixel(pt)[:3]==rgb, (view,art,pt,rgb)
        self.field_capture(label,view)
        return dict(image=label+".png",tick=view["tick"],bodies=bodies,
                    objects=len(objects),max_per_line=lines)

    def crowd(self):
        # Retain a working target until the third arrival. The cursor stays on
        # their row, so its two corners count against the same ten-object limit.
        self.launch()
        self.capitalize(250)
        for tech in ("EXTRACTION","HAULAGE","ARMOUR"):
            self.buy(tech)
        self.buy("HEAVY DRILL",7,8)
        self.buy("ARMOUR LIFT",10,4)
        self.goto(9,8)
        self.tick(605)
        self.zoom()
        samples = {}
        while self.state(intro.CLOCK)<840:
            self.tick(self.state(intro.CLOCK)+1)
            state = self.lens.snapshot()
            drill = next(m for m in state.machines if (m["x"],m["y"])==(7,8))
            if drill["hp"]<=9:
                self.buy("REPAIR",7,8)
                self.goto(9,8)
                continue
            group = [e for e in state.enemies if e["kind"] and e["y"]==8]
            xs = sorted(e["x"] for e in group)
            label = {(8,8):"pair", (8,8,10):"three", (8,8,9):"cursor", (8,8,8):"stack"}.get(tuple(xs))
            if label and label not in samples:
                samples[label] = self.encounter(label,group)
                if len(samples)==4:
                    return samples
        raise AssertionError(("incomplete encounter",list(samples)))


    def run(self):
        self.launch()
        self.capitalize(448)
        self.goto(9,8)
        self.tick(self.state(intro.CLOCK)+1)
        self.compare("sparse",[("drill",7,8)])
        self.goto(14,4)
        self.tick(self.state(intro.CLOCK)+1)
        self.compare("surface",[("worker",11,4),("truck",16,4)])
        self.goto(9,8)
        self.freight("sparse",[("drill",7,8)])
        for tech in ("EXTRACTION","GUNNERY","HAULAGE","ARMOUR"):
            self.buy(tech)
        self.buy("ARMOUR LIFT",10,4)
        self.buy("BOILER",12,4)
        self.buy("TURRET",9,8)
        self.buy("ARC TURRET",9,8)
        self.buy("HEAVY DRILL",7,8)
        self.buy("RAIL",7,8)
        self.buy("FAST CART",8,8)
        self.sink(12)
        self.drift(8,11,13,[12],12,[(12,"DRILL")])
        self.drift(12,9,8,[8],8,[(8,"TURRET")])
        self.drift(12,11,12,[12],11,[(11,"TURRET")])
        self.goto(10,10)
        self.tick(self.state(intro.CLOCK)+1)
        self.compare("busy",BUSY)
        self.freight("loaded",BUSY)
        self.tick(300)
        self.buy("TUNNEL",7,12)
        dense = BUSY.copy()
        for x,y in [(7,12),(9,12),(12,12)]:
            self.buy("TURRET",x,y)
            dense.append(("turret",x,y))
        self.goto(10,10)
        self.tick(400)
        # The arc and drill sites share the cart route. A passing cart has
        # foreground priority and can cover a machine at this tick.
        fixed_sites = {(x,y) for _,x,y in dense}
        self.until(lambda s: all((c["x"],c["y"]) not in fixed_sites for c in s.carts),12)
        self.compare("dense",dense)
        self.wait(lambda: self.settled_mine() and any(
            e["kind"]==1 and e["hp"] and e["x"]==10 and e["y"]==12
            for e in self.lens.snapshot().enemies),10000)
        self.compare("arrival",dense+[("fungus",10,12)])


def qualify(folder: Path, *, rules=None):
    sources = {"rom":ROM, "symbols":ROM.with_suffix(".noi"), "atlas":BUILD/"atlas.json",
               "probe":Path(__file__), "deep":Path(__file__).with_name("deep_test.py"),
               "camera":Path(__file__).with_name("camera_test.py")}
    hashes = {key+"_sha256":digest(path) for key,path in sources.items()}
    t = Sprites(folder,rules=rules)
    try:
        t.run()
    finally:
        result,_ = t.stop()
    c = Sprites(folder/"crowd",rules=rules)
    try:
        samples = c.crowd()
    finally:
        stack,_ = c.stop()
    stack.update(orders=c.orders,samples=samples)
    assert all(hashes[key+"_sha256"]==digest(path) for key,path in sources.items())
    result.update(hashes)
    result.update(crowd=stack,seed="51A7",loan=2,rules=t.rules,orders=t.orders,pyboy=version("pyboy"),
                  method="Two cold boots using only the pad. The 160 by 144 LCD is checked "
                         "against decoded BG and OBJ pixels after each sampled VBlank.",
                  comparisons=t.pairs,movement=t.movement,
                  paired_bodies=sum(len(p["detail"]["bodies"]) for p in t.pairs),passed=True)
    return result


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path,nargs="?",default=BUILD/"sprites")
    parser.add_argument("--rules",type=int,choices=range(32),help="trial rule mask, with 0 for the control")
    args = parser.parse_args()
    folder = args.folder
    evidence = qualify(folder,rules=args.rules)
    (folder/"qualification.json").write_text(json.dumps(evidence,indent=2)+"\n")
    print("PASS",len(evidence["comparisons"]),"paired scenes",folder)
