#!/usr/bin/env python3
"""Play both sides of eight real decisions. Every change is a pad input."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
import json
import os
import sys

HERE=Path(__file__).resolve().parent
TRIALS=HERE.parents[1]
os.environ["UNDERTAKING_TRIAL"]="1"
sys.path.insert(0,str(TRIALS.parents[1]/"mine/campaign"))
from playtest import E, ROM, Run, digest, journal_records


def seam(g, alt):
    assert g.lease(0,"stock","known")== (46 if alt else 69)
    g.act("WAIT",1)
    g.capture("one")
    assert g.r("cash")==36 and g.r("inventory",2)==1
    g.desk()
    g.nav("SHIFT")
    g.act("WAIT",3)
    g.capture("three")
    assert (g.r("cash"),g.lease(0,"stock","known"),g.r("inventory",2)) == (
        (60,34,4) if alt else (48,60,4))
    g.save()


def sale(g, alt):
    g.key("a","MARKET")
    g.capture("market")
    g.nav("GOOD",E["ICHOR"])
    g.key("down","GOOD")
    g.key("left","GOOD")
    assert g.u("mark")==21
    g.capture("quote")
    g.key("a","GOOD")
    assert (g.r("cash"),g.r("turn"),g.r("inventory",2))==((722 if alt else 531),22,0)
    g.capture("receipt")


def permit(g, alt):
    p=g.r("trial_permit",0)
    assert p==(0 if alt else 1)
    g.act("WAIT",1)
    assert (g.r("cash"),g.r("trial_permit",0))==((218,0) if alt else (195,E["PERMIT_DONE"]))
    g.capture("shift")
    g.desk()
    g.nav("TITLES")
    g.nav("REPORT",0)
    assert g.lease(0,"tick","known")==27
    g.capture("post")
    g.key("right","REPORT")
    g.capture("permit")


def rescue(g, alt):
    g.desk()
    g.capture("alarm")
    g.nav("SHIFT")
    assert "At risk   Greyfriar" in g.lines()
    if alt:
        g.act("WAIT",3)
        assert g.agent(0,"dead")==E["UNREPORTED"] and g.r("trial_permit")==1
        g.capture("in-transit")
        g.act("WAIT",1)
        g.desk()
        g.nav("LETTERS")
        assert g.agent(0,"dead")==E["DEAD"] and g.r("trial_permit")==E["PERMIT_REVIEW"]
        g.capture("loss")
    else:
        g.nav("REPORT",0)
        g.key("right","REPORT")
        g.capture("warning")
        g.pick("OP_ATLAS",0,"WORLD")
        g.key("a","RIDE")
        g.act("TRAVEL",g.r("posts",0))
        g.nav("WORKS",0)
        g.nav("UPKEEP",0)
        g.capture("repair")
        g.act("REPAIR",0)
        assert g.r("turn")==31 and g.r("cash")==93
        g.desk()
        g.nav("SHIFT")
        g.act("WAIT",3)
        g.here()
        g.nav("WORKS",0)
        assert g.r("trial_permit")==E["PERMIT_DONE"] and g.agent(0,"dead")==E["ALIVE"]
        g.capture("paid")


def frontage(g, alt):
    g.point(50,True)
    g.key("a","BLOCK")
    g.capture("offer")
    assert g.lines()[5]=="D12   Orchid Gardens"
    assert ("-$1 upkeep" in g.lines()[9]) != alt
    g.pick(E["OP_REVIEW"]+E["ACT_BLOCK"],50,"CONFIRM")
    assert "$7" in g.lines()[8]
    g.capture("deed")
    g.pick("OP_ACCEPT")
    assert g.r("turn")==18 and g.r("city_data",2)==4
    g.capture("purchased")


def quay(g, alt):
    assert g.r("cash")==12 and all(g.lease(5+i,"fault") for i in range(4))
    g.desk()
    g.nav("SHIFT")
    for i in range(2):
        if alt:
            g.act("WAIT",1)
        else:
            g.act("WORK")
        assert g.r("cash")==12+(0 if alt else (i+1)*9)
    g.capture("shift")
    g.district(0)
    g.nav("UPKEEP",5)
    assert "$13" in g.lines()[11]
    g.capture("bill")
    if alt:
        g.pick(E["OP_ACTION"]+E["ACT_REPAIR"],5,"BAD",allow_error=True)
        assert g.u("result")==E["SHORT_CASH"] and g.lease(5,"fault")
    else:
        g.act("REPAIR",5)
        assert not g.lease(5,"fault")
    assert g.r("turn")==157 and g.r("cash")== (12 if alt else 17)
    g.capture("result")


def chapel(g, alt):
    before=g.r("inventory",E["TONIC"])
    g.act("WARD")
    assert g.r("turn")==99 and g.r("clock")==15
    assert g.r("inventory",E["TONIC"])==before-(1 if alt else 2)
    g.capture("offering")


def summit(g, alt):
    assert g.r("victory") and g.r("clock")==22
    g.finale(E["SEALED"])
    assert g.r("cash")== (1719 if alt else 396) and g.r("turn")==150


PAIRS=[
    (sale,22,"journeys/exchange/{}-v6.sav",("all","classic")),
    (seam,0,"charter/{}.sav",("trial","control")),
    (permit,28,"journeys/warrant/{}-before-remote-build.sav",("signed","revoked")),
    (rescue,30,"journeys/rescue/evidence/warning.sav",("","")),
    (frontage,17,"journeys/city/{}/fourth-block.sav",("combined","control")),
    (quay,155,"journeys/cash/ordinary/cash-stall.sav",("","")),
    (chapel,99,"journeys/city/{}/repeat-chapel.sav",("combined","control")),
    (summit,147,"journeys/city/{}/before-ascent.sav",("combined","control"))
]


def collect(out):
    assert __debug__
    report=dict(rom=digest(ROM),symbols=digest(ROM.with_suffix(".noi")),
                pyboy=version("pyboy"),visits={})
    for play,turn,path,files in PAIRS:
        for alt,file in enumerate(files):
            slug=play.__name__+("-control" if alt else "")
            source=TRIALS/path.format(file)
            raw=source.read_bytes()
            assert len(raw)==8192 and any(j["version"]==6 and j["turn"]==turn for j in journal_records(raw))
            g=Run(out/slug,ram=raw)
            try:
                g.resume(turn)
                rules=g.r("trial_rules")
                assert rules==(0 if alt and play not in (permit,rescue,quay) else 31)
                assert g.r("seed")=={rescue:0x66d5,quay:0x133e}.get(play,0x51a7)
                assert len(g.buttons)==2
                play(g,alt)
            finally:
                run,battery=g.stop()
            if play==seam:
                assert battery[:4096]==raw[:4096] and battery!=raw
                (out/slug/"after.sav").write_bytes(battery)
            else:
                assert battery==raw
            report["visits"][slug]=dict(path=source.relative_to(TRIALS).as_posix(),
                source_sha256=digest(source),final_sha256=sha256(battery).hexdigest(),rules=rules,
                **{k:run[k] for k in ("frames","pad","hold_frames","captures","sampled_stack_margin")})
            print("PASS",slug,len(run["pad"]),"presses",len(run["captures"]),"screens",flush=True)
    (out/"native.json").write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    collect(parser.parse_args().out)
