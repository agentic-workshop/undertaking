"""ONO-094. Return to a chosen row, a moving load and a paused order on both lenses."""
import json
import sys
from dataclasses import asdict
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "mine/campaign"))
sys.path.insert(0, str(ROOT / "acceptance/undertaking-codex/replay"))
from chord_test import Chords, ACTIVE, PAUSED, FIELD, CONTEXT, CONFIRM_SITE, CONFIRM_REPAIR
from playtest import BUILD, ROM, digest, intro
from camera_test import HOUSE_BYTES
from crawl import Reader, realm_record


class Pit(Chords):
    def sealed(self):
        m, s = self.m, self.s
        # Exclude the reader's 57 bytes of scratch, the display and the stack.
        # Include all cells, freight, deadlines, the House and every lease.
        world = m[s["_world_terrain_cells"]:s["_world_surface_buildings"]+20]
        contract = m[1,self.h:self.h+HOUSE_BYTES]
        realm = realm_record(self)
        other = sum((m[i,0xd400:0xdc10] for i in (3,4,5)), [])
        live = m[self.sim:self.ui] + world + contract + realm + other
        return sha256(bytes(live)).hexdigest()

    def consult(self, label, topic, exit_key="b", held=4):
        self.wait(self.settled_mine)
        mode = self.m[self.ui+5]
        self.action("start",mode,PAUSED)
        self.action("up",mode,PAUSED)
        self.advance(3)
        view = self.ready_view()
        assert "CODEX" in " ".join(self.menu()[0])
        state, snapshot, menu = self.sealed(), self.lens.snapshot(), self.menu()
        self.capture(label+"-before")
        old = self.p.screen.image.convert("RGB").tobytes()
        reader = Reader(self)
        reader.press("a", hold=held, opening=True)
        reader.seek(topic)
        reader.capture(label+"-reader")
        reader.press("a+b")
        assert reader.key == topic
        if exit_key == "b":
            while reader.history:
                reader.press("b")
        assert state == self.sealed(), ("changed while reading", label)
        start = self.p.frame_count
        reader.send(exit_key, held)
        distinct = []
        first = None
        for i in range(1,301):
            image = reader.tick()
            assert self.m[0xff40] & 128, "LCD off"
            rgb = image.tobytes()
            if not distinct or distinct[-1] != rgb:
                distinct.append(rgb)
            if first is None and rgb == old:
                first = i
            if i >= max(held+2,5) and self.m[0xff70]&7==1 and self.settled_mine():
                break
        else:
            raise AssertionError(("did not settle",label,self.m[self.ui:self.ui+10],self.lens.view()))
        settled = self.p.frame_count-start
        self.advance(3)
        after = self.ready_view()
        self.capture(label+"-after")
        assert self.sealed() == state, ("order, lease, time or freight changed", label)
        target = PAUSED if exit_key=="b" else ACTIVE
        assert self.m[self.ui+4:self.ui+6] == [target,mode], (label,self.m[self.ui:self.ui+10])
        assert [after[k] for k in ("scale","x","y","reticle","tick")] == [
            view[k] for k in ("scale","x","y","reticle","tick")], (view,after)
        now = self.lens.snapshot()
        for name in ("mine","machines","carts","lift","enemies"):
            assert getattr(now,name) == getattr(snapshot,name), (name,label)
        if exit_key=="b":
            assert snapshot.ui == now.ui and self.menu()==menu
            actual = self.p.screen.image.convert("RGB").tobytes()
            if old != actual:
                diff = [i//3 for i in range(0,len(old),3) if old[i:i+3]!=actual[i:i+3]]
                raise AssertionError((label,"LCD",len(diff),min(diff)//160,max(diff)//160,first))
            assert first is not None
            self.action("b",mode)
        self.capture(label+"-resume")
        info = dict(label=label,topic=topic,scale=after["scale"],reticle=after["reticle"],
                    exit_key=exit_key,held=held,first_matching_lcd=first,settled=settled,
                    distinct_exit_lcds=len(distinct),state_sha256=state,simulation=asdict(now),
                    moves=reader.moves,holds=reader.holds)
        print("PASS",label,"first",first,"settled",settled,flush=True)
        self.checks.append(info)

    def play(self):
        self.checks=[]
        self.key("a","ORIGIN")
        self.pick_seed(0x51a7)
        self.tap("down",intro.DEED)
        self.tap("a",duration=60)
        assert self.state(intro.CLOCK)<32
        self.consult("first", "drum")
        self.wait(lambda:self.house(intro.PAGE)==intro.EARLY and
                  self.m[self.v+intro.READY],900)
        self.tap("a",intro.TOWN)
        self.tap("up",intro.TOWN)
        self.tap("a",intro.BANK)
        self.tap("down",intro.BANK)
        self.tap("a",intro.OFFER)
        self.tap("a",intro.SIGNED)
        self.tap("a",duration=68)
        self.action("a",CONTEXT)
        self.action("a",CONFIRM_REPAIR)
        due = self.state(intro.ORDERS)
        self.switch("fit-at-detail")
        self.consult("fit", "first_note", "start", 85)
        assert self.state(intro.ORDERS)==due and not self.m[self.sim+intro.LIFT_HP]
        self.action("a")
        assert self.state(intro.ORDERS)==due+12 and self.m[self.sim+intro.LIFT_HP]==20
        self.key("b","INTRO")
        self.pick("OP_HERE", target="MINE")
        self.pick("OP_ENTER",target="field")
        if self.ready_view()["scale"]!=1:
            self.switch("switch-back")
        self.until(lambda s:any(c["load"] for c in s.carts),180)
        self.consult("full-cart", "cart", held=80)
        self.goto(11,8)
        self.action("a",CONTEXT)
        self.focus("TUNNEL")
        self.action("a",CONFIRM_SITE)
        price = self.state(intro.ORDERS)
        self.consult("offer-1x", "gallery")
        self.switch("detail")
        self.consult("offer-3x", "lift")
        self.consult("decide", "leverage", "start")
        assert self.state(intro.ORDERS)==price
        self.action("a")
        assert self.state(intro.ORDERS)>price
        self.goto(19,63)
        self.consult("bedrock", "depth")
        self.switch("to-daylight")
        self.goto(19,0)
        self.consult("sky", "till")
        self.skyline("after-daylight")


def qualify(folder):
    t=Pit(folder)
    try:
        t.play()
    finally:
        capture,_=t.stop()
    return dict(rom_sha256=digest(ROM),symbols_sha256=digest(ROM.with_suffix(".noi")),
                checks=t.checks,sky=t.sky,replay=capture)


if __name__=="__main__":
    out=Path(sys.argv[1]) if sys.argv[1:] else BUILD / "playtest/codex/mine"
    data=qualify(out)
    (out/"mine.json").write_text(json.dumps(data,indent=2)+"\n")
