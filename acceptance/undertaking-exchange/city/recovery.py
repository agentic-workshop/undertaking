#!/usr/bin/env python3
"""ONO-120. Prove the cost of a lost canvass and recover a raided ward by pad."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
from playtest import E, ROM, Run, digest, intro

WORKS = E["DISTRICT"]  # The Glassworks is the first workshop on every deed.


def stamp(t, name):
    if t.page == "TOWN":
        t.wait(lambda: 5 <= t.u("frame") % 16 <= 10, 24)
    t.check()
    t.capture(name)
    t.captures[name].update(
        screen=t.lines(), mark=t.u("mark"), support=t.r("votes"), leverage=t.r("leverage"),
        expenses=t.r("expenses"), lots=t.r("city_data"), stage=t.r("city_stage"),
        report={k:t.lease(WORKS,k,"known") for k in ("tick","fault","gross","incident","sway")})


def lease(t, seed):
    t.launch(1, seed=seed)
    t.nav("WORKS")
    if t.state(intro.CASH)>24:
        t.act("WITHDRAW")
    t.shifts(earn=90)
    t.travel(E["CITY"])
    t.key("a","MARKET")
    t.nav("ADDRESSES")
    assert "map" in t.lines()[16]
    stamp(t,"directory")
    t.pick("OP_LOCATE",t.address(0),"TOWN")
    assert t.u("city")==t.address(0) and not t.u("overlay")
    t.key("a","WARD")
    t.commission(WORKS)
    if seed==0x0BB0:
        t.nav("NOTEBOOK",0)
        t.act("LEND")
        t.back("WARD")
    t.nav("PRECINCT",0)
    t.pick("OP_LOCATE",target="TOWN")
    t.key("a","BLOCK")
    t.act("BLOCK",t.u("city"))
    assert t.r("turn")==8 and t.r("votes")==t.r("city_data")==1
    t.back("TOWN")


def opposed(t):
    t.shifts(3)
    t.district(0)
    assert t.r("turn")==11 and t.r("votes")==t.r("leverage")==1
    assert "$12" in t.lines()[10] and "1 shift" in t.lines()[10]
    assert "1 leverage" in t.lines()[11] and "+2" in t.lines()[11]
    stamp(t,"terms")
    paid=t.r("expenses")
    t.act("CANVASS")
    assert t.r("expenses")==paid+12 and t.r("turn")==12 and t.r("votes")==1
    assert t.lease(WORKS,"incident","known")==E["EV_LOST"]
    assert t.u("mark")==1 and "Rival" in t.lines()[8]
    stamp(t,"opposed")
    cash=t.r("cash")
    t.act("MERCY")
    assert t.r("turn")==12 and t.r("cash")==cash and t.r("expenses")==paid+12
    assert not t.u("mark") and not t.r("leverage") and t.r("votes")==3
    stamp(t,"favour-spent")
    t.act("MERCY",error="NEED_BOOKS")
    assert t.r("turn")==12 and t.r("cash")==cash and t.r("votes")==3


def halted(t, reason, page):
    t.nav("PRECINCT",0)
    assert "$0 / shift" in t.lines()[4] and "Find next block" not in t.lines()[11]
    assert t.u("row",0)==11 and t.find("PG_"+page)==0
    stamp(t,reason)
    t.key("a",page)  # The first row must lead straight to the right remedy.
    stamp(t,reason+"-remedy")


def repair(t):
    t.shifts(10)
    t.district(0)
    assert t.lease(WORKS,"fault")==E["RUIN"] and t.r("votes")==1
    assert t.find(E["OP_ACTION"]+E["ACT_CANVASS"]) is None
    assert t.find("PG_UPKEEP",WORKS)==1
    stamp(t,"raid")
    halted(t,"closed","UPKEEP")
    paid=t.r("expenses")
    assert "$7" in t.lines()[11]
    t.act("REPAIR",WORKS)
    assert t.r("turn")==18 and t.r("expenses")==paid+7 and not t.lease(WORKS,"fault")
    t.back("PRECINCT")
    assert "$1 / shift" in t.lines()[4]
    stamp(t,"repaired")

    # An intrigue the very next shift suspends street rents a second time.
    t.shifts(1)
    assert t.r("turn")==19 and not t.r("votes") and not t.lease(WORKS,"fault")
    t.here()
    t.point(t.address(0),True)
    assert "Rents halted" in t.lines()[15]
    stamp(t,"no-support")
    t.point(t.address(0)+1,True)  # D5 is the single held lot on 8FFF.
    t.key("a","BLOCK")
    stamp(t,"stalled-lot")
    t.key("a","WARD")
    assert "Rents halted" in t.lines()[8] and t.u("cursor")==1
    halted(t,"stalled","WARD")
    assert "$10" in t.lines()[10] and t.u("cursor")==t.find(E["OP_ACTION"]+E["ACT_CANVASS"])==1
    t.act("CANVASS")
    assert t.r("turn")==20 and t.r("expenses")==paid+17 and t.r("votes")==1
    assert not t.u("mark") and t.lease(WORKS,"gross","known")==3
    t.nav("PRECINCT",0)
    assert "$1 / shift" in t.lines()[4] and t.find("OP_LOCATE")==0
    stamp(t,"collecting")

    # The original pit does not count. Two new leases unlock one bank at close.
    t.district(1)
    t.commission(WORKS+1)
    t.here()
    t.point(0,True)
    t.key("a","BLOCK")
    assert not t.r("city_stage") and "shift end" in t.lines()[9] and "2/2" in t.lines()[10]
    stamp(t,"marsh")
    t.shifts(1)
    assert t.r("city_stage")==1 and "2/5" in t.lines()[10] and "0/6" in t.lines()[11]
    stamp(t,"next-bank")


def qualify(folder, rom=ROM, trace=False):
    if not __debug__:
        raise RuntimeError("Run without -O to keep the cartridge checks enabled")
    report=dict(rom_sha256=digest(rom),symbols_sha256=digest(rom.with_suffix(".noi")),boots=[])
    for seed, route in ((0x0BB0,opposed),(0x8FFF,repair)):
        name=f"{seed:04X}"
        t=Run(folder/name,rom=rom,trace=trace)
        try:
            lease(t,seed)
            route(t)
        except Exception:
            print(t.dump(),file=sys.stderr)
            raise
        finally:
            boot,_=t.stop()
        report["boots"].append(dict(name=name,**boot))
    assert digest(rom)==report["rom_sha256"]
    return report


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--rom",type=Path,default=ROM)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--trace",action="store_true")
    args=parser.parse_args()
    proof=qualify(args.out,args.rom,args.trace)
    (args.out/"recovery.json").write_text(json.dumps(proof,indent=2)+"\n")
    print("PASS 0BB0 opposed canvass, 8FFF raid and rent recovery",proof["rom_sha256"])
