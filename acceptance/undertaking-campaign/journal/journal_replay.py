"""ONO-067. Save and restore three live mines using only the cartridge pad.

With mine/campaign on PYTHONPATH, run after make -C mine campaign.
The only damage fixture is one flipped bit in a copy of the battery file
between boots. No running machine receives a memory write.
"""
from hashlib import sha256
from pathlib import Path

from playtest import BUILD, E, JOURNAL_VERSION, ROM, Run, SIZE, digest


VOLATILE = BUILD / "undertaking-volatile.gbc"


def records(t):
    def bank_hash(bank, address, length):
        return sha256(bytes(t.m[bank, address+i] for i in range(length))).hexdigest()

    # Includes the packed House copy and all the new Reach account fields.
    return {"realm": bank_hash(2, t.s["_realm"], SIZE["Realm"]),
            "claims": [bank_hash(3+i, t.s["_dormant"], 1721) for i in range(3)]}


def open_mines(t):
    t.launch(seed=0)
    t.nav("WORKS")
    t.act("WITHDRAW")
    t.back("MINE")
    for i in range(E["PITS"]):
        if i:
            t.travel(i)
            t.commission(i)
        t.shifts(earn=23)
        t.nav("WORKS")
        t.act("LOCAL_BUILD", i)
        t.back("MINE")
        if i == E["RED_PIT"]:
            t.key("b", "field")
            t.tap("start", duration=38)
            t.tap("down")
            t.key("a", "GUIDE")
            t.back("MINE")
    assert all(t.lease(i, "owned") for i in range(E["PITS"]))


def battery(folder):
    t = Run(folder / "save")
    try:
        open_mines(t)
        t.save("slot-one")
        first, turn = records(t), t.r("turn")
        t.travel(E["CITY"])
        t.save("slot-two")
        second, later = records(t), t.r("turn")
        assert turn < later and first != second
    finally:
        trace, data = t.stop()
    assert len(data) == 8192
    assert all(data[i:i+3] == b"UT" + bytes([JOURNAL_VERSION]) for i in (4080, 8176))
    report = dict(write=trace, records=[first, second],
                  bytes=[int.from_bytes(data[i:i+2], "little") for i in (4090, 8186)])
    for name, expected, shift in [("latest", second, later), ("recovered", first, turn)]:
        copy = bytearray(data)
        if name == "recovered":
            copy[4096 + 37] ^= 8
        t = Run(folder / name, ram=bytes(copy))
        try:
            t.resume(shift)
            assert records(t) == expected, t.dump()
        finally:
            report[name], _ = t.stop()
    return report


def temporary(folder):
    t = Run(folder / "temporary", rom=VOLATILE)
    try:
        open_mines(t)
        t.save()
        snapshot = records(t)
        t.travel(E["CITY"])
        assert records(t) != snapshot
        t.key("start", "GUIDE")
        t.nav("RESTORE")
        t.pick("OP_LOAD", target="MINE")
        t.capture("restored")
        assert records(t) == snapshot
    finally:
        trace, _ = t.stop()
    t = Run(folder / "power-loss", rom=VOLATILE)
    try:
        t.key("a", "ORIGIN")
        t.capture("no-ticket")
    finally:
        cold, _ = t.stop()
    return dict(bookmark=trace, power_cycle=cold, records=snapshot)


def qualify(folder: Path):
    return dict(rom_sha256=digest(ROM), volatile_sha256=digest(VOLATILE),
                battery=battery(folder), temporary=temporary(folder))


if __name__ == "__main__":
    import json
    print(json.dumps(qualify(BUILD / "journal-replay"), indent=2))
