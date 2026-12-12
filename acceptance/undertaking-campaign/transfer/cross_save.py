#!/usr/bin/env python3
"""ONO-100 late-game compatibility, using pad input and raw 8 KiB images.

Usage: python -B cross_save.py RELEASE.gbc CANDIDATE.gbc --mine MINE --out OUTPUT

Swap the ROM paths and use a second output directory for the reverse
chain. Each run starts a fresh campaign on the first ROM, whose native
replays control for differences in opening timing between releases.

Both ROMs need their own adjacent .noi files. Use the newer MINE for the
pad replay and packed v4 field declarations. No emulator snapshots, memory
writes, battery repairs, ROM builds or edits to either source directory.
"""
from argparse import ArgumentParser
from binascii import crc_hqx
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import re
import sys
from unittest.mock import patch

sys.dont_write_bytecode = True
REALM, CLAIM, SIM, SLOT = 912, 1721, 383, 4096
HOME, RED, DEEP = 0, 1, 2


def digest(data):
    return sha256(data).hexdigest()


def word(data, i):
    return int.from_bytes(data[i:i+2], "little")


def cart(path):
    data = path.read_bytes()
    assert len(data) == 1048576 and data[0x147:0x14a] == bytes((0x1b, 5, 2))
    return dict(rom_sha256=digest(data), symbols_sha256=digest(path.with_suffix(".noi").read_bytes()))


def slot(raw, i):
    data = raw[i*SLOT:(i+1)*SLOT]
    h = data[-16:]
    if h[:2] != b"UT":
        return None
    assert h[2] == 4 and h[3] ^ h[4] == 255 and h[9] == 0x7c and h[12] == 7
    length = word(h,10)
    assert REALM < length < SLOT - 16 and word(h,7) == word(data,2)
    checksum = crc_hqx(h[7:13], crc_hqx(data[:length], 0xffff) ^ h[3])
    assert checksum == word(h,5)
    return dict(sequence=h[3], shift=word(h,7), length=length,
                realm_sha256=digest(data[:REALM]), slot_sha256=digest(data))


def freight(data):
    # SimState is the first record of a v4 Claim. Check every place a
    # unit of ore can be waiting for delivery in the live mine.
    load = dict(buffers=[data[42+11*i] for i in range(data[25])],
                carts=[data[302+7*i] for i in range(4)], lift=data[330],
                crane=data[34], truck=data[30])
    aboard = sum(load["buffers"] + load["carts"]) + load["lift"] + load["crane"] + load["truck"]
    assert word(data, 2) == word(data, 4) + aboard
    return dict(tick=word(data,14), extracted=word(data,2), sold=word(data,4),
                aboard=aboard, loads=load)


def snapshot(t):
    def bank(n, address, size):
        return bytes(t.m[n,address+i] for i in range(size))
    realm = bank(2, t.s["_realm"], REALM)
    claims = [bank(3+i, t.s["_dormant"], CLAIM) for i in range(3)]
    assert all(t.lease(i,"owned") for i in range(3))
    assert t.r("victory") and t.r("crisis") and t.r("research") == 2
    active = claims[t.r("active")]
    assert active[:SIM] == bytes(t.m[t.sim:t.sim+SIM])
    base = t.s["_world_terrain_cells"]
    assert active[SIM:SIM+1280] == bytes(t.m[base:base+1280])
    flow = freight(claims[DEEP])
    assert flow["loads"]["carts"][0] == 6 and flow["aboard"] >= 6
    ledgers = {name:{k:t.lease(DEEP,k,name) for k in pm.TABLE["Ledger"]}
               for name in ("known","letter")}
    mail = {k:t.lease(DEEP,k) for k in ("due","bag","remitted","cargo","product","fault")}
    fields = ("seed","turn","where","active","cash","extracted","receipts","expenses",
              "clock","victory","crisis","research","regent","crafted","rng","sleeper")
    return dict(realm_sha256=digest(realm), claim_sha256=[digest(b) for b in claims],
                house={k:t.r(k) for k in fields}, freight=flow,
                inventory=[t.r("inventory",i) for i in range(7)],
                votes=[t.r("votes",i) for i in range(4)], mail=mail, **ledgers)


def page(t, label):
    """Each text line occupies a 160 by 8 LCD strip, including its cursor."""
    assert t.page == "REPORT" and t.u("ref") == DEEP
    t.capture(label)
    image = t.p.screen.image
    rows, ink = t.lines(), []
    controls = {t.u("row",i): list(op) for i,op in enumerate(t.options())}
    for y,text in enumerate(rows):
        strip = image.crop((0, y*8, 160, (y+1)*8))
        # Detect stale ink on empty lines and missing text on occupied ones.
        assert (len(strip.getcolors()) > 1) == bool(text), (label,y,text)
        ink.append(dict(style=t.u("style",y), control=controls.get(y),
                        sha256=digest(strip.tobytes())))
    return dict(rows=rows, ink=ink, lcd_sha256=digest(image.tobytes()))


def report(t, name):
    t.desk()
    t.nav("TITLES")
    t.nav("REPORT", DEEP)
    first = page(t, name)
    lines = first["rows"]
    split = "_page_primer" in t.s  # The earlier Album has no leaf fields.
    if split:
        assert t.u("leaf") == 0 and t.u("leaves") == 2
        t.leaf(1)
        orders = page(t, name + "-orders")
        assert orders["rows"][:3] == lines[:3] and orders["ink"][:3] == first["ink"][:3]
        assert lines[11] == "Right   Steward & orders" and lines[14] == "How reports travel"
        assert orders["rows"][4] == "Orders and authority"
        assert lines[17].startswith("L/R  1/2") and orders["rows"][17].startswith("L/R  2/2")
        assert first["ink"][14]["control"] == [pm.E["PG_PRIMER"], pm.E["PR_REPORT"]]
        assert orders["ink"][15] == first["ink"][15] and orders["rows"][15] == lines[15]
        t.leaf(0)
        assert t.lines() == lines and digest(t.p.screen.image.tobytes()) == first["lcd_sha256"]
        first["orders"] = orders
    else:
        assert lines[17] == "A Choose    B Back    Sel House"
    gross, cost = (t.lease(DEEP,k,"known") for k in ("gross","cost"))
    balance = 7 if split else 10
    fields = {1:[t.lease(DEEP,"tick","known")],
              2:[t.r("turn"), t.lease(DEEP,"due")],
              4:[t.lease(DEEP,"till","known")],
              5:[t.lease(DEEP,"stock","known")],
              6:[t.lease(DEEP,"units","known"), gross],
              balance:[cost,abs(gross-cost)]}
    assert ("Net" if gross >= cost else "Loss") in lines[balance]
    if t.lease(DEEP,"fault","known"):
        fields[10 if split else 9] = [t.lease(DEEP,"strength","known")]
    elif t.lease(DEEP,"cargo","known"):
        fields[9] = [t.lease(DEEP,"cargo","known")]
    for row,numbers in fields.items():
        assert [int(n) for n in re.findall(r"\d+",lines[row])] == numbers, lines
    t.here()
    return first


def same_report(a, b):
    """Compare every legacy row except the deliberately replaced footer."""
    if ("orders" in a) == ("orders" in b):
        assert a == b, "Same layout changed after a cold resume"
        return
    old, book = (a,b) if "orders" in b else (b,a)
    orders = book["orders"]
    # The old report already mixed accounts, people and commands. Follow
    # each moved line to its new home and compare text, style, actual
    # pixels and action parameters. Only new explanatory lines lack peers.
    moved = {3:(orders,6), 7:(orders,5), 10:(book,7),
             11:(orders,10), 12:(orders,11), 13:(orders,12), 14:(orders,13)}
    if old["rows"][9].startswith("Severity"):
        moved[9] = (book,10)
    for y in range(17):
        target, z = moved.get(y, (book,y))
        for key in ("rows","ink"):
            assert old[key][y] == target[key][z], (key,y,z,old[key][y],target[key][z])


def late_game(t):
    t.spread()
    t.city()
    t.election(1)
    t.shifts(earn=103)
    t.travel(DEEP)
    t.commission(DEEP)
    t.nav("WORKS")
    t.act("LOCAL_BUILD", DEEP)
    t.back("MINE")
    t.shifts(1)
    t.pick("OP_ENTER", target="field")
    t.wait(lambda: t.m[t.sim+302] > 0, limit=1200)
    t.capture("loaded-cart")
    t.tap("start", duration=38)
    t.tap("down")
    t.key("a","GUIDE")
    t.back("MINE")
    t.travel(RED)
    t.shifts(2)
    assert t.lease(DEEP,"due") == 2 and t.lease(DEEP,"cargo") > 0
    assert t.lease(DEEP,"bag") and t.lease(DEEP,"cargo","letter")
    assert t.lease(DEEP,"tick","known") < t.lease(DEEP,"tick","letter") < t.r("turn")


def arrive(t, previous):
    old = previous["state"]
    assert old["mail"]["due"] in (1,2)
    before = t.r("inventory",old["mail"]["product"])
    t.shifts(1)
    if old["mail"]["due"] == 2:
        assert before == t.r("inventory",old["mail"]["product"])
        assert t.lease(DEEP,"due") == 1
        for k,n in old["known"].items():
            assert t.lease(DEEP,k,"known") == n, k
    else:
        for k,n in old["letter"].items():
            assert t.lease(DEEP,k,"known") == n, k
        assert t.r("inventory",old["mail"]["product"]) == before + old["letter"]["cargo"]
        assert t.r("receipts") >= old["house"]["receipts"] + old["mail"]["bag"]


def finish(t, previous):
    t.travel(DEEP)
    assert not t.lease(DEEP,"due")
    actual = freight(bytes(t.m[t.sim:t.sim+SIM]))
    assert actual["loads"] == previous["state"]["freight"]["loads"]
    t.pick("OP_ENTER", target="field")
    t.wait(lambda: t.state(pm.intro.SOLD) > actual["sold"], limit=1200)
    t.capture("delivered")
    delivered = freight(bytes(t.m[t.sim:t.sim+SIM]))
    assert delivered["sold"] >= actual["sold"] + 6
    t.tap("start", duration=38)
    t.tap("down")
    t.key("a","GUIDE")
    t.back("MINE")
    t.finale(1)
    assert t.r("ending") == pm.E["SEALED"]
    return dict(at_return=actual, delivered=delivered, ending=t.r("ending"), turn=t.r("turn"))


def session(folder, path, sequence, ram=None, previous=None, end=False):
    with patch.object(pm, "SYMBOLS", pm.read_symbols(path.with_suffix(".noi"))):
        t = pm.Run(folder, ram=ram, rom=path)
    result = dict(image=cart(path), sequence=sequence)
    try:
        if previous:
            t.resume(previous["state"]["house"]["turn"])
            restored = snapshot(t)
            assert restored == previous["state"], (restored, previous["state"])
            visible = report(t,"restored-statement")
            same_report(visible, previous["statement"])
            assert snapshot(t) == restored
            result.update(restored=restored, restored_statement=visible)
        else:
            late_game(t)
        if end:
            result["finish"] = finish(t,previous)
        else:
            if previous:
                arrive(t, previous)
            t.save("committed")
            result["state"] = snapshot(t)
            result["statement"] = report(t,"committed-statement")
            assert snapshot(t) == result["state"]
    finally:
        result["trace"], saved = t.stop()
    assert len(saved)==8192
    if end:
        assert saved == ram
    else:
        written=(sequence-1)%2
        current=slot(saved,written)
        assert current["sequence"] == sequence and current["shift"] == result["state"]["house"]["turn"]
        assert current["realm_sha256"] == result["state"]["realm_sha256"]
        if ram:
            assert slot(saved,1-written) == slot(ram,1-written)
        else:
            assert slot(saved,1) is None
        (folder/"battery.sav").write_bytes(saved)
    result["battery_sha256"] = digest(saved)
    result["slots"] = [slot(saved,i) for i in range(2)]
    return result,saved


def main():
    global pm
    if not __debug__:
        raise RuntimeError("requires assertions")
    p = ArgumentParser(description=__doc__)
    p.add_argument("release",type=Path)
    p.add_argument("candidate",type=Path)
    p.add_argument("--mine",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    sys.path.insert(0,str(a.mine.resolve()/"campaign"))
    import playtest as pm
    assert pm.SIZE["Realm"]+44 == REALM
    fixed, nxt = a.release.resolve(), a.candidate.resolve()
    report = dict(release=cart(fixed), candidate=cart(nxt), pyboy=version("pyboy"),
                  script_sha256=digest(Path(__file__).read_bytes()), sessions={})
    stages=report["sessions"]
    one, r1 = session(a.out/"1-release",fixed,1)
    stages["release"] = one
    two, r2 = session(a.out/"2-candidate",nxt,2,r1,one)
    stages["candidate"] = two
    three, r3 = session(a.out/"3-release",fixed,3,r2,two)
    stages["return"] = three
    last, _ = session(a.out/"4-candidate",nxt,4,r3,three,end=True)
    stages["finish"] = last
    # Compare the same two shifts on the original build, including both
    # journal pages, commit counters and checksums.
    ref2, check2 = session(a.out/"control-2",fixed,2,r1,one)
    ref3, check3 = session(a.out/"control-3",fixed,3,check2,ref2)
    assert check2 == r2 and check3 == r3 and ref3["state"] == three["state"]
    assert ref2["state"] == two["state"]
    assert ref2["statement"] == three["restored_statement"]
    assert ref3["statement"] == three["statement"]
    same_report(ref2["statement"], two["statement"])
    report["control_sha256"] = [digest(check2),digest(check3)]
    assert report["release"] == cart(fixed) and report["candidate"] == cart(nxt)
    (a.out/"cross-save.json").write_text(json.dumps(report,indent=2)+"\n")
    print("PASS",report["release"]["rom_sha256"][:12],report["candidate"]["rom_sha256"][:12])
    for run in (one,two,three):
        old=run["state"]
        print(run["sequence"],old["house"]["turn"],old["house"]["cash"],old["known"]["tick"],
              old["mail"]["due"],old["freight"]["loads"],run["battery_sha256"][:12])
    print("PASS first-ROM controls identical, resumed freight and ended",last["finish"])


if __name__ == "__main__":
    main()
