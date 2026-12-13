"""ONO-109. Buy the Glassworks, light its streets and see the marshes develop.

A 51A7 controller route through the retail ROM and its own journal.
Only the pad changes the game. Memory reads and screenshots check the result.
"""
import hashlib
import json
import sys
from argparse import ArgumentParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from playtest import BUILD, E, ROM, Run, digest, intro

A1, A13, C3, C4, C5, D3, D4, D5, D6, F7 = 0, 12, 28, 29, 30, 41, 42, 43, 44, 71
B4, B5 = 16, 17
GLASSWORKS = 5
TAKE = E["OP_REVIEW"] + E["ACT_BLOCK"]
SPONSOR = E["OP_REVIEW"] + E["ACT_IMPROVE"]


def folio(t):
    return bytes([t.r("blocks",i) for i in range(18)] +
                 [t.r("city_data",i) for i in range(8)])


def statement(t):
    data = {k:t.r(k) for k in ("turn","cash","receipts","expenses","city_stage","votes","rng")}
    data["lots"] = [n for n in range(143) if t.r("blocks",n//8) & (1 << (n%8))]
    data["project"] = t.r("city_data",4) - 1
    data["glassworks"] = {k:t.lease(GLASSWORKS,k,"known") for k in ("gross","stock","till","fault","sway")}
    return data


def stamp(t, name):
    t.capture(name)
    t.captures[name].update(screen=t.lines(), statement=statement(t), city=t.u("city"), lens=t.u("overlay"))


def block(t, cell):
    t.point(cell,True)
    t.key("a","BLOCK")
    assert t.u("ref") == cell


def lenses(t, cell, name):
    t.point(cell,True)
    assert t.u("overlay")==0
    # Settle between the 16-poll changes of the street lamps and sights.
    # Keep every pad edge, so another core compares the very same frame.
    t.wait(lambda: 5 <= t.u("frame") % 16 <= 10, 24)
    t.check("TOWN")
    assert t.u("city")==cell
    stamp(t,name+"-street")
    t.overlay()
    assert t.u("city")==cell
    stamp(t,name+"-plan")
    t.overlay()
    assert t.u("city")==cell


def opening(t):
    t.launch(2,seed=0x51a7)
    t.nav("WORKS")
    if t.state(intro.CASH)>24:
        t.act("WITHDRAW")
    t.shifts(5,earn=145)
    t.travel(E["CITY"])
    assert t.u("city")==F7 and t.address(0)==C4 and t.r("city_stage")==0
    lenses(t,F7,"arrival")
    block(t,A1)
    assert "Marsh" in t.lines()[5] and t.find(TAKE) is None
    stamp(t,"marsh")
    t.obtain(E["CINDER"])
    t.obtain(E["SALT"])
    t.district(4)
    t.nav("ADDRESSES")
    assert t.options()[:9]==[(E["OP_LOCATE"],t.address(i)) for i in range(9)]
    stamp(t,"directory")
    t.pick("OP_LOCATE",C4,"TOWN")
    block(t,C5)
    assert t.find(TAKE) is None and t.find("PG_WARD",0) is not None
    stamp(t,"before-lease")
    t.nav("WARD",0)
    t.commission(GLASSWORKS)
    assert t.r("votes")==1 and not any(folio(t))
    t.nav("PRECINCT",0)
    stamp(t,"lease")
    t.pick("OP_LOCATE",C5,"TOWN")
    lenses(t,C4,"one-door")
    # D3 only touches C4 at a corner. D6 is water. The family at C3
    # makes a rival bid that expires when the frontage moves at shift 20.
    before = statement(t)
    for cell, name in ((D3,"corner"),(D6,"water"),(C3,"rival")):
        block(t,cell)
        if cell==C3:
            assert t.find(TAKE,C3) is not None and "+$4" in t.lines()[8] and "$15" in t.lines()[11]
        else:
            assert t.find(TAKE) is None
        stamp(t,name)
        t.back("TOWN")
    block(t,C5)
    t.pick(TAKE,C5,"CONFIRM")
    stamp(t,"deed-offer")
    t.back("BLOCK")
    t.back("TOWN")
    assert statement(t)==before and not any(folio(t))


def sponsor(t, cell, ingredient):
    # Switching from lamps to baths trades a dollar for political defence.
    old = statement(t)
    qty = t.r("inventory",ingredient)
    t.pick(SPONSOR,cell,"CONFIRM")
    stamp(t,"lighting-contract" if cell==D4 else "transfer-contract")
    assert t.find("OP_ACCEPT") is not None
    if cell==D3:
        assert "D4" in t.lines()[11]
    t.back("BLOCK")
    assert statement(t)==old and t.r("inventory",ingredient)==qty
    t.act("IMPROVE",cell)
    assert t.r("turn")==old["turn"] and t.r("cash")==old["cash"]-6
    assert t.r("inventory",ingredient)==qty-1 and t.r("city_data",4)==cell+1
    assert t.lease(GLASSWORKS,"stock","known")==old["glassworks"]["stock"]+6
    assert t.find(SPONSOR) is None
    stamp(t,"lamps" if cell==D4 else "baths")


def grow(t):
    # Purchase costs, support after politics and gross including the workshop.
    # Two closures save $3 each. An intrigue costs a point on the fourth shift.
    route = [(C5,11,1,3), (D4,11,2,4), (D5,8,2,7), (D3,7,1,7), (C3,8,2,8)]
    for count,(cell,cost,votes,gross) in enumerate(route,1):
        old = statement(t)
        block(t,cell)
        assert "$"+str(cost) in t.lines()[11]
        if cell in (D5,C3):
            assert "$3" in t.lines()[8]
            stamp(t,"two-fronts-"+str(count))
        t.act("BLOCK",cell)
        now = statement(t)
        assert now["turn"]==old["turn"]+1 and t.r("act_cost")==cost
        assert now["expenses"]==old["expenses"]+cost and now["votes"]==votes
        assert now["glassworks"]["stock"]==old["glassworks"]["stock"]+cost
        assert now["glassworks"]["till"]==old["glassworks"]["till"]+gross
        assert now["glassworks"]["gross"]==gross and now["cash"]==old["cash"]-cost+gross
        assert set(now["lots"])==set(old["lots"]+[cell]) and t.r("city_data")==count
        assert t.find(TAKE) is None
        if count==2:
            sponsor(t,D4,E["CINDER"])
        t.back("TOWN")
        lenses(t,C4,"block-"+str(count))
    block(t,D3)
    sponsor(t,D3,E["SALT"])
    t.nav("PRECINCT",0)
    assert "$4" in t.lines()[4] and t.lines()[7].endswith("2")
    stamp(t,"neighbourhood")
    t.nav("WARD",0)
    t.act("CANVASS",0)
    assert t.r("votes")==3 and t.lease(GLASSWORKS,"gross","known")==7
    t.nav("PRECINCT",0)
    t.pick("OP_LOCATE",D3,"TOWN")
    lenses(t,D3,"public-baths")
    t.save()


def develop(t):
    t.district(1)
    t.commission(6)
    t.shifts(1)
    assert t.r("city_stage")==1
    t.here()
    lenses(t,F7,"one-bank")
    block(t,A1)
    assert "Gardens" in t.lines()[5]
    stamp(t,"gardens")
    t.back("TOWN")
    block(t,A13)
    assert "Marsh" in t.lines()[5]
    stamp(t,"other-bank")
    for w in (2,3):
        t.district(w)
        t.commission(GLASSWORKS+w)
    t.shifts(earn=45)
    t.travel(E["DEPOT_YARD"])
    t.commission(E["DEPOT_YARD"])
    t.travel(E["CITY"])
    assert t.r("city_stage")==2 and t.r("chartered")==5
    block(t,A13)
    assert "Terrace" in t.lines()[5]
    stamp(t,"new-suburb")
    t.back("TOWN")
    # The Glassworks has broken down. A standing deed keeps its geometry,
    # its service comes back after the same ordinary repair as the workshop.
    lenses(t,D3,"suspended")
    block(t,D3)
    assert t.lease(GLASSWORKS,"fault") and t.find("PG_UPKEEP",GLASSWORKS) is not None
    assert t.lease(GLASSWORKS,"gross","known")==0
    stamp(t,"halted")
    t.fix(GLASSWORKS)
    t.shifts(1)
    assert t.lease(GLASSWORKS,"gross","known")>=6
    stamp(t,"repaired")
    t.back("TOWN")
    lenses(t,D3,"reopened")
    lenses(t,F7,"both-banks")


def privilege(t):
    """Use the quay already held south of Council and the avenue to its west."""
    assert t.address(5)==B5 and t.r("votes")==3
    t.obtain(E["CINDER"])
    t.obtain(E["SALT"])
    t.district(4)
    t.nav("ADDRESSES")
    t.nav("PRIVILEGE",0)
    stamp(t,"index")
    t.nav("PRIVILEGE",5)
    assert "one side" in t.lines()[4] and t.find("OP_LOCATE",B4) is not None
    stamp(t,"one-side")
    t.pick("OP_LOCATE",B4,"TOWN")
    assert t.u("city")==B4
    block(t,B4)
    t.act("BLOCK",B4)
    assert t.r("city_data")==6 and t.r("city_data",4)==D3+1
    t.nav("PRIVILEGE",5)
    assert "Fund" in t.lines()[4]
    stamp(t,"two-sides")
    t.back("BLOCK")
    t.pick(SPONSOR,B4,"CONFIRM")
    assert "Earn Council privilege" in t.lines()[13]
    stamp(t,"petition")
    t.back("BLOCK")
    t.act("IMPROVE",B4)
    assert t.r("city_data",4)==B4+1
    t.nav("PRIVILEGE",5)
    assert "active" in t.lines()[4]
    stamp(t,"benefits")
    t.pick("OP_LOCATE",B5,"TOWN")
    lenses(t,B5,"earned")
    t.district(0)
    before, votes = t.r("expenses"), t.r("votes")
    price = 10 + 2*votes - 4
    assert "Save $4" in t.lines()[10] and "$"+str(price) in t.lines()[10]
    stamp(t,"discount")
    t.act("CANVASS",0)
    assert t.r("act_cost")==price and t.r("expenses")==before+price
    assert t.r("votes")==votes+1
    t.pick("OP_TOWN",target="TOWN")
    block(t,D3)
    t.pick(SPONSOR,D3,"CONFIRM")
    assert "Lose Council privilege" in t.lines()[13]
    stamp(t,"transfer")
    t.back("BLOCK")
    t.act("IMPROVE",D3)
    assert t.r("city_data",4)==D3+1 and t.r("city_data")==6
    t.back("TOWN")
    lenses(t,B5,"withdrawn")
    t.district(0)
    assert "Save" not in t.lines()[10] and "$"+str(10+2*t.r("votes")) in t.lines()[10]
    stamp(t,"full-price")


def qualify(folder: Path, rom=ROM, trace=False):
    evidence = dict(rom_sha256=digest(rom),seed="51A7",boots=[])
    t = Run(folder/"lease",rom=rom,trace=trace)
    opening(t)
    grow(t)
    prior, deeds = statement(t), folio(t)
    record, ram = t.stop()
    evidence["boots"].append(dict(name="lease",closing=prior,**record))
    evidence["journal_sha256"] = hashlib.sha256(ram).hexdigest()
    for name in ("expansion","privilege"):
        t = Run(folder/name,ram=ram,rom=rom,trace=trace)
        t.resume(prior["turn"])
        assert statement(t)==prior and folio(t)==deeds and t.u("city")==F7
        if name=="expansion":
            lenses(t,D3,"after-reboot")
            develop(t)
            assert folio(t)==deeds
        else:
            privilege(t)
        end = statement(t)
        record, next_ram = t.stop()
        assert next_ram[:8192]==ram[:8192]
        ram = next_ram
        evidence["boots"].append(dict(name=name,closing=end,**record))
    assert digest(rom)==evidence["rom_sha256"]
    return evidence


if __name__=="__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,default=BUILD/"playtest/streets")
    parser.add_argument("--rom",type=Path,default=ROM)
    parser.add_argument("--trace",action="store_true")
    args = parser.parse_args()
    proof = qualify(args.out,args.rom,args.trace)
    (args.out/"neighbourhoods.json").write_text(json.dumps(proof,indent=2)+"\n")
    print("PASS Glassworks",proof["rom_sha256"],proof["boots"][-1]["closing"])
