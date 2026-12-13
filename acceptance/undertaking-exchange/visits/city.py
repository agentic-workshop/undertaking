#!/usr/bin/env python3
"""Sign two Saint Orra visits with the pad, then play each from a fresh boot."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "city"))
sys.path.insert(0, str(HERE.parents[1] / "undertaking-reach/campaign"))
from capital import Capital, COUNCIL, GLASSWORKS, election, express, patronage
from playtest import E, ROM, Run, SIZE, digest, journal_records
from recovery import lease


class AtPoll(Exception):
    """The original route has reached the last choice before the election."""


class PollRun(Capital):
    def act(self, action, arg=0, error=None):
        if action == "STAND":
            self.check("COUNCIL")
            self.save("polling-day")
            raise AtPoll
        super().act(action, arg, error)


def close(t, name, boots):
    log, battery = t.stop()
    assert len(battery) == 8192
    boots.append(dict(name=name, save_sha256=sha256(battery).hexdigest(),
                      **{k:log[k] for k in ("pad","frames","hold_frames","journal_records")}))
    return battery


def resign(folder, rom, battery, record):
    """Check the compressed mines too, without overwriting the exported journal."""
    t = Run(folder/"roundtrip", ram=battery, rom=rom)
    t.resume(record["turn"])
    t.save()
    log, echo = t.stop()
    start = 4096*record["number"]
    target = 4096-start
    size = record["size"]
    original = battery[start:start+size]
    assert echo[target:target+size] == original
    assert echo[start:start+4096] == battery[start:start+4096]
    assert int.from_bytes(echo[target+4090:target+4092],"little") == size
    return dict(slot=record["number"], bytes=size, payload_sha256=sha256(original).hexdigest(),
                save_sha256=sha256(echo).hexdigest(), pad=log["pad"], frames=log["frames"],
                hold_frames=log["hold_frames"])


def sign(slug, folder, rom, boots):
    if slug == "rents":
        t = Run(folder/"deed", rom=rom)
        lease(t, 0x8FFF)
        t.shifts(10)
        t.district(0)
        assert t.lease(GLASSWORKS,"fault") == E["RUIN"]
        t.nav("PRECINCT")
        t.key("a","UPKEEP")
        t.act("REPAIR",GLASSWORKS)
        t.shifts(1)
        assert not t.lease(GLASSWORKS,"fault") and not t.r("votes")
        t.save("after-raid")
    else:
        t = Capital(folder/"deed", rom=rom)
        express(t)
        patronage(t)
        t = PollRun(folder/"campaign", ram=close(t,"deed",boots), rom=rom)
        t.resume(22)
        try:
            election(t)
        except AtPoll:
            pass
        else:
            raise AssertionError("Missed the Council ballot")
    return close(t,"deed" if slug=="rents" else "poll",boots)


def visit(slug, title, goal, seed, turn, cash, out, rom):
    boots = []
    with TemporaryDirectory() as scratch:
        folder = Path(scratch)
        battery = sign(slug, folder, rom, boots)
        records = journal_records(battery)
        assert [s["turn"] for s in records] == ([19] if slug=="rents" else [22,42])
        trip = resign(folder, rom, battery, records[-1])
        start = records[-1]["number"]*4096
        # Compare every byte of the latest signed Realm to a fresh cartridge.
        t = Run(folder/"resume", ram=battery, rom=rom)
        t.resume(turn)
        t.check("TOWN")
        addr = t.s["_realm"]
        book = bytes(t.m[2,addr:addr+SIZE["Realm"]])
        assert book == battery[start:start+len(book)]
        assert (t.r("seed"), t.r("cash"), t.u("city")) == (seed,cash,71)
        assert not t.r("ending") and not t.r("victory")
        if slug == "rents":
            t.point(43,True)  # D5, just east of the Glassworks.
            assert "Rents halted" in t.lines()[15]
            t.wait(lambda: 5 <= t.u("frame")%16 <= 10, 24)
        else:
            t.district(COUNCIL)
            assert t.u("city")==17 and "3/3" in t.lines()[7]
        t.capture("preview")
        preview = [event[1] for event in t.buttons]
        if slug == "rents":
            t.key("a","BLOCK")
            t.key("a","WARD")
            assert t.u("cursor")==1 and "$10" in t.lines()[10]
            t.key("a","WARD")
            assert t.r("turn")==20 and t.r("votes")==1 and t.r("act_cost")==10
            assert t.lease(GLASSWORKS,"gross","known")==3
        else:
            t.key("a","CONFIRM")
            assert "$0" in t.lines()[12]
            t.key("a","WOKE")
            assert t.r("victory") and not t.r("ending")
        action = [event[1] for event in t.buttons[len(preview):]]
        frame = t.captures["preview"]["frame"]
        assert close(t,"resume",boots)==battery
        image = (folder/"resume/preview.png").read_bytes()
    report = dict(slug=slug, title=title, goal=goal, seed=f"{seed:04X}", turn=turn, cash=cash,
                  rom_sha256=digest(rom), save_sha256=sha256(battery).hexdigest(),
                  image_sha256=sha256(image).hexdigest(), realm_sha256=sha256(book).hexdigest(),
                  preview=preview, preview_frame=frame, action=action, boots=boots, roundtrip=trip)
    (out/(slug+".sav")).write_bytes(battery)
    (out/(slug+".png")).write_bytes(image)
    (out/(slug+".json")).write_text(json.dumps(report,indent=2)+"\n")
    print("PASS", slug, turn, cash, preview, action, report["save_sha256"], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable the cartridge checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    visit("rents", "The darkened Glassworks", "Canvass for $10 at D5 to restore $1 in street rent each shift.",
          0x8FFF, 19, 74, args.out, args.rom)
    visit("election", "The eve of the vote", "Stand for Lord Provost at B5 with three votes and no bond due.",
          0x51A7, 42, 170, args.out, args.rom)
