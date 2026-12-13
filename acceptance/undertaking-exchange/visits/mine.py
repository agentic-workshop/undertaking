#!/usr/bin/env python3
"""Develop Nine Bells with the pad, sign the journal and play from a cold boot."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "mine/campaign"))
import deep_test
from playtest import E, ROM, Run, SIZE, digest, journal_records
from railways import close, keys, signed_payload


class Pit(deep_test.Deep):
    def __init__(self, folder, rom, ram=None):
        Run.__init__(self, folder, ram=ram, rom=rom)
        deep_test.ROM = rom  # Lens decodes the native font from this cartridge.
        self.lens = deep_test.Lens(self)
        self.orders = []
        self.mine_views = {}

    def develop(self):
        # Connect Nine Bells to Saint Orra and post Inez at the pit.
        self.launch(note=1, seed=0x51A7)
        self.shifts(earn=90)
        self.desk()
        self.nav("LINES")
        self.pick("OP_PLAN", E["CITY"], "WORLD")
        self.point(self.station(0))
        self.key("a", "LINK")
        pair = self.u("ref")
        self.act("CONNECT", pair)
        assert self.r("rail", pair >> 3) & (1 << (pair & 7))
        self.desk()
        self.here()
        self.recruit(0, 0)
        self.here()

        # Work paid shifts in batches, then transfer the earnings to the crew.
        while self.r("cash") < 685:
            self.shifts(earn=min(self.r("cash") + 165, 685))
        self.fix(0)
        self.nav("WORKS")
        while self.r("cash") >= 70:
            self.act("DEPOSIT")
        assert (self.r("turn"), self.r("cash")) == (94, 52)
        self.enter()
        for tech in ("EXTRACTION", "HAULAGE", "ARMOUR"):
            self.buy(tech)
        self.buy("ARMOUR LIFT", 10, 4)
        self.buy("BOILER", 12, 4)
        self.buy("HEAVY DRILL", 7, 8)
        self.buy("RAIL", 7, 8)
        self.buy("FAST CART", 8, 8)
        self.sink(12)
        self.drift(8, 11, 16, [12, 15], 15, [(12, "DRILL"), (13, "BOILER"), (14, "HEAVY DRILL")])
        self.drift(8, 6, 2, [5, 2], 3, [(6, "BOILER"), (5, "HEAVY DRILL"), (3, "DRILL")])
        self.drift(12, 9, 3, [8, 4], 4, [(6, "BOILER"), (3, "HEAVY DRILL")])
        self.drift(12, 11, 15, [12, 15], 14, [(15, "HEAVY DRILL")])
        self.goto(10, 10)
        ready = self.shot("galleries")
        assert self.depth() == 12 and len(ready.machines) == 13
        assert ready.mine["cash"] == 134 and ready.mine["sold"] == 18
        self.key("b", "MINE")
        self.save()

    def gallery(self):
        self.key("b", "field")
        self.goto(10, 8)
        # The A+B shortcut is one gesture, with two simultaneous pad edges.
        self.wait(self.settled_mine, 180)
        for button in ("a", "b"):
            self.buttons.append((self.p.frame_count, button))
            self.p.button(button, delay=4)
        self.advance(8)
        self.wait(lambda: self.settled_mine() and self.lens.view()["scale"] == 3, 180)
        self.tick(114)  # The lift descends to meet a full cart.
        shot = self.shot("preview")
        # The live crew has worked one shift since the deed. Orra pays $1.
        assert (self.r("turn"), self.r("cash")) == (95, 53)
        assert self.captures["preview"]["scale"] == 3 and self.depth() == 12
        assert len(shot.machines) == 13 and shot.mine["sold"] == 24
        assert shot.mine["cash"] == 149
        assert (shot.lift["y"], shot.lift["target"]) == (6, 8)
        assert [(c["x"], c["y"], c["load"]) for c in shot.carts[:2]] == [(10, 8, 6), (8, 12, 0)]


def visit(out, rom):
    with TemporaryDirectory() as scratch:
        folder = Path(scratch)
        t = Pit(folder / "deed", rom)
        try:
            t.develop()
        finally:
            deed, battery = close(t, "deed")
        assert [r["number"] for r in journal_records(battery)] == [0]
        payload = signed_payload(battery, 0, 94)

        t = Pit(folder / "resume", rom, ram=battery)
        try:
            t.resume(94)
            t.check("MINE")
            address = t.s["_realm"]
            book = bytes(t.m[2, address:address + SIZE["Realm"]])
            assert book == payload[:len(book)]
            assert (t.r("seed"), t.r("cash"), t.r("where"), t.r("active")) == (0x51A7, 52, 0, 0)
            assert not t.r("ending") and not t.r("victory") and not t.lease(0, "fault")
            assert t.lines()[5] == "Nine Bells" and "Inez Shaw" in t.lines()[8]
            t.gallery()
            frame = t.captures["preview"]["frame"]
            preview = keys(t.buttons)
            assert preview == ["a", "a", "b"] + ["down"] * 4 + ["a+b"]
            count = len(t.buttons)
            t.buy("SINK", 10, 12)
            action = keys(t.buttons[count:])
            assert action == ["down"] * 4 + ["a"] * 3
            assert t.depth() == 16 and t.orders[-1][-1] == 9
            assert t.lens.snapshot().mine["cash"] == 140
            assert (t.r("turn"), t.r("cash")) == (95, 53)
        finally:
            resume, unchanged = close(t, "resume")
        assert unchanged == battery
        image = (folder / "resume/preview.png").read_bytes()

        # Sign a separate copy again and compare the entire packed mine.
        t = Run(folder / "verify", ram=battery, rom=rom)
        try:
            t.resume(94)
            t.save()
        finally:
            verify, echo = close(t, "verify")
        assert echo[:4096] == battery[:4096]
        assert signed_payload(echo, 1, 94) == payload

    report = dict(slug="pit", title="Nine Bells", seed="51A7", turn=94, cash=52,
                  goal="Sink the shaft from depth 12 to 16 for $9 from the pit till.",
                  rom_sha256=digest(rom), save_sha256=deed["save_sha256"],
                  image_sha256=sha256(image).hexdigest(), realm_sha256=sha256(book).hexdigest(),
                  preview=preview, preview_frame=frame, action=action, boots=[deed, resume],
                  pyboy=version("pyboy"), payload_sha256=sha256(payload).hexdigest(),
                  payload_bytes=len(payload), roundtrip=verify)
    (out / "pit.sav").write_bytes(battery)
    (out / "pit.png").write_bytes(image)
    (out / "pit.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", "pit", 94, 52, preview, action, report["save_sha256"], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable the cartridge checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    visit(args.out, args.rom)
