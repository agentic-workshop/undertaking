#!/usr/bin/env python3
"""Choose each profile with the pad. Check what survives a power cycle."""
from argparse import ArgumentParser
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import shutil
import sys

os.environ["UNDERTAKING_TRIAL"] = "1"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "mine/campaign"))
from playtest import Run, ROM, E, digest, intro

SIGNED = ROOT / "acceptance/undertaking-pit-books/release/6de07564/undertaking.gbc"
V5 = ROOT / "acceptance/undertaking-balance/pad/visits/shift-11.sav"
CARDS = ["EXCHANGE BIDS", "CHAPEL DUES", "IDLE HOLDINGS", "LONG SEAMS", "EAST PERMITS"]


def account(g):
    return [g.r("turn"), g.r("cash"), g.lease(0,"stock","known"), g.r("inventory",E["ICHOR"]),
            g.state(intro.SOLD), g.r("expenses"), g.r("receipts")]


def read_terms(g, mask, prefix):
    assert g.u("page")==E["PG_TERMS"] and g.u("cursor")==0
    start=g.r("turn"),g.r("cash"),g.r("unread"),g.r("notices"),g.r("rng")
    g.capture(prefix)
    for i, title in enumerate(CARDS):
        g.key("down","TERMS")
        assert g.lines()[i+8].startswith("On " if mask&(1<<i) else "Off ")
        g.key("right","CLAUSE")
        assert g.lines()[5]==title and g.lines()[6]==("On" if mask&(1<<i) else "Off")
        g.capture(prefix+"-"+str(i+1))
        g.key("b","TERMS")
        assert g.u("cursor")==i+1
    g.key("b")
    assert start==(g.r("turn"),g.r("cash"),g.r("unread"),g.r("notices"),g.r("rng"))


def one(task):
    folder, number = task
    mask = max(0,number)
    rom = SIGNED if number<0 else ROM
    name = "signed" if number<0 else f"{mask:02d}"
    target=folder/name
    fresh=Run(target/"open",rom=rom,rules=mask)
    fresh.launch()
    assert fresh.r("seed")==0x51a7
    fresh.save()
    opening, battery=fresh.stop()
    assert len(battery)==8192 and battery[4082]==(5 if number<0 else 6)
    if number>=0:
        assert battery[1008:1013]==bytes([mask,0,0,0,0])
    (target/"start.sav").write_bytes(battery)
    g=Run(target/"resumed",ram=battery,rom=rom,rules=0 if number<0 else 31-mask)
    g.key("a","RESUME")
    g.pick("OP_LOAD",target="MINE")
    g.capture("ready")
    if number>=0:
        assert g.r("trial_rules")==number
        g.key("start","GUIDE")
        g.key("right","GUIDE")
        g.nav("TERMS",0)
        read_terms(g,number,"review")
        assert g.page=="GUIDE" and g.u("leaf")==1
        g.key("b","MINE")
    data=[account(g)]
    g.act("WAIT",1)
    g.capture("one")
    data.append(account(g))
    g.desk()
    g.nav("SHIFT")
    g.act("WAIT",3)
    g.capture("three")
    data.append(account(g))
    assert g.lines()[8]==f"3 shifts  Sold {6 if mask&8 else 9} ore  Ichor +3"
    assert [row[:5] for row in data]==(
        [[0,0,69,0,0],[1,36,66,1,3],[4,48,60,4,9]] if mask&8 else
        [[0,0,46,0,0],[1,36,43,1,3],[4,60,34,4,12]]), data
    g.save("day-four")
    played,saved=g.stop()
    assert saved[:4096]==battery[:4096] and saved!=battery and +        int.from_bytes(saved[8183:8185],"little")==4
    if number>=0:
        # A v5 import is a separate opportunity to choose terms. It leaves
        # the original archive intact and gives no ore on old leases.
        prior=V5.read_bytes()
        restored=Run(target/"import",ram=prior,rules=mask)
        restored.key("a","RESUME")
        restored.pick("OP_LOAD",target="TERMS")
        restored.key("start","TERMS")
        restored.key("select","TERMS")
        restored.key("b","TERMS")
        assert restored.u("mark")==0
        restored.sign_terms("MINE")
        assert restored.r("turn")==11 and restored.r("cash")==277
        assert restored.r("trial_rules")==mask and restored.r("active")==1
        stocks=[restored.lease(pit,"stock","known") for pit in (0,1)]
        restored.save()
        _, imported=restored.stop()
        assert imported[:4096]==prior[:4096] and imported[4096+1008:4096+1013]==bytes([mask,0,0,0,0])
        assert imported[4096+1013:4096+2368]==prior[1008:2363]
    else:
        stocks=None
    return name,dict(accounts=data,imported_stocks=stocks,save=sha256(battery).hexdigest(),
        opening_frames=opening["frames"],resume_frames=played["frames"],
        before_lift=opening["captures"]["accident"]["sha256"],
        first_receipt=played["captures"]["one"]["sha256"],
        stack_margin=min(opening["sampled_stack_margin"],played["sampled_stack_margin"]))


def run(work, output, jobs):
    samples=[(work,n) for n in range(-1,32)]
    with ProcessPoolExecutor(max_workers=jobs) as pool:
        trials=dict(pool.map(one,samples))
    assert len({row["before_lift"] for row in trials.values()})==1
    assert len({tuple(row["imported_stocks"]) for key,row in trials.items() if key!="signed"})==1
    assert trials["00"]["accounts"]==trials["signed"]["accounts"]
    # Compare every pre-trial byte of a classic signed House and its intact claim.
    old=(work/"signed/start.sav").read_bytes()
    equivalent=(work/"00/start.sav").read_bytes()
    assert old[:1008]==equivalent[:1008] and old[1008:1683]==equivalent[1013:1688]
    review=Run(work/"unsigned")
    review.key("a","ORIGIN")
    review.key("select","ORIGIN")
    review.key("a","TERMS")
    read_terms(review,31,"choose")
    assert review.page=="ORIGIN" and review.u("draft")==0x51a7
    _, untouched=review.stop()
    assert b"UT" not in untouched[4080:4093]
    output.mkdir(exist_ok=True,parents=True)
    for number,label in (("00","control"),("31","trial")):
        shutil.copyfile(work/number/"start.sav",output/(label+".sav"))
        for scene in ("ready","one","three"):
            shutil.copyfile(work/number/"resumed"/(scene+".png"),output/(label+"-"+scene+".png"))
    for scene in ("choose",*(f"choose-{n}" for n in range(1,6))):
        shutil.copyfile(work/"unsigned"/(scene+".png"),output/(scene+".png"))
    report=dict(rom=digest(ROM),signed=digest(SIGNED),pyboy=version("pyboy"),
                prefix_equal=True,original_claim_equal=True,profiles=trials,
                accounts=["turn","house","ore_under_drills","ichor","ore_sold","expenses","receipts"])
    (output/"terms.json").write_text(json.dumps(report,indent=2)+"\n")
    print("PASS 32 charters, 160 signed guide reads, 32 imports, 33 cold restarts and unchanged first sale")


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--jobs",type=int,default=3)
    args=parser.parse_args()
    assert __debug__
    with TemporaryDirectory(prefix="terms-") as tmp:
        run(Path(tmp),args.out,args.jobs)
