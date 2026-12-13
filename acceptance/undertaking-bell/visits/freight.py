#!/usr/bin/env python3
"""Sign the two-Glass visit and play a White Stair sponsorship on the cartridge."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "undertaking-exchange/visits"))
sys.path.insert(0, str(HERE.parents[2] / "mine/campaign"))
from city import close, resign
from playtest import E, ROM, Run, SIZE, digest, journal_records
from tenders_test import GLASS, LAMPS, STAIR, accounts, blocked, prepare, roster, sample


def counter(t):
    """The restored cursor is already at the Exchange. Wrap up to Commission."""
    t.key("a", "MARKET")
    t.nav("DEMAND")
    t.nav("TENDERS")
    roster(t)
    assert t.u("cursor") == 0 and t.u("art") == E["I_MAIL"]


def ship(t, start, mail, book):
    t.resume(22)
    t.check("TOWN")
    addr = t.s["_realm"]
    assert bytes(t.m[2, addr:addr + SIZE["Realm"]]) == book
    assert accounts(t) == start
    counter(t)
    # Capture between animation changes, with the signal and wax seal lit.
    t.wait(lambda: t.u("mask") == 7 and t.u("frame") % 8 == 4, 90)
    strip = t.p.screen.image.convert("RGB").crop((0, 0, 160, 40))
    assert sha256(strip.tobytes()).hexdigest() == mail[7]
    sample(t, "preview", "HOUSE TENDERS", "Eberl Glass +$36", "K14 White Stair")
    preview = [key for _, key in t.buttons]
    assert preview == ["a", "a", "a", "up", "up", "up", "a", "up", "a"]
    t.key("a", "WAYBILL")
    sample(t, "offer", "Invoice +$36", "Sponsor +$12", "+1 support")
    t.key("down", "WAYBILL")
    t.key("a", "CONFIRM")
    sample(t, "terms", "Support 2 to 3", "You give up $24")
    assert accounts(t) == start
    t.key("a", "FREIGHT")
    sample(t, "paid", "One Glass to White Stair", "Eberl paid +$12", "Glassworks 2 to 3")
    assert (t.r("act_good"), t.r("act_cost"), t.r("act_value")) == (GLASS, STAIR, 12)
    assert (t.r("turn"), t.r("cash"), t.r("votes"), t.r("inventory", GLASS)) == (23, 75, 3, 1)
    return preview, [key for _, key in t.buttons[len(preview):]]


def visit(out, rom):
    stamp = digest(rom)
    source = json.loads(LAMPS.with_suffix(".json").read_text())
    assert digest(LAMPS) == source["save_sha256"]
    boots, checks = [], []
    with TemporaryDirectory() as scratch:
        folder = Path(scratch)
        # Repeat the ONO-128 setup instead of depending on a previous test run.
        t = Run(folder / "setup", ram=LAMPS.read_bytes(), rom=rom)
        try:
            setup = prepare(t)
        finally:
            battery = close(t, "setup", boots)
        boots[0]["loaded_sha256"] = source["save_sha256"]
        records = journal_records(battery)
        assert [(r["number"], r["turn"]) for r in records] == [(0, 22), (1, 22)]
        assert battery[:4096] == LAMPS.read_bytes()[:4096]
        book = battery[4096:4096 + SIZE["Realm"]]
        trip = resign(folder, rom, battery, records[1])

        # The player replays this last boot, including the order, without saving.
        t = Run(folder / "resume", ram=battery, rom=rom)
        try:
            preview, action = ship(t, setup["saved"], setup["night_mail"], book)
            frame = t.captures["preview"]["frame"]
            assert t.buttons[len(preview)][0] == frame
            paid = accounts(t)
        finally:
            unchanged = close(t, "resume", boots)
        assert unchanged == battery
        image = (folder / "resume/preview.png").read_bytes()

        # Only a separate copy advances the journal. Sign from the receipt,
        # reload and confirm the extra piece cannot be shipped a second time.
        t = Run(folder / "sign", ram=battery, rom=rom)
        try:
            route = ship(t, setup["saved"], setup["night_mail"], book)
            assert route == (preview, action)
            assert t.buttons == boots[-1]["pad"] and accounts(t) == paid
            t.save()
        finally:
            settled = close(t, "sign", checks)
        assert settled[4096:] == battery[4096:] and journal_records(settled)[0]["turn"] == 23
        t = Run(folder / "reload", ram=settled, rom=rom)
        try:
            t.resume(23)
            assert accounts(t) == paid
            counter(t)
            t.key("a", "WAYBILL")
            blocked(t)
            sample(t, "signed", "Glass Held 1", "Support 3/5", "Signed. Wait for the bell")
        finally:
            unchanged = close(t, "reload", checks)
        assert unchanged == settled

    assert digest(rom) == stamp
    report = dict(slug="freight", title="The Sixth Bell", seed="51A7", turn=22, cash=61,
                  goal="Sponsor the Glassworks for $12 and a third supporter, or invoice Eberl for $36.",
                  rom_sha256=stamp, save_sha256=sha256(battery).hexdigest(),
                  image_sha256=sha256(image).hexdigest(),
                  realm_sha256=sha256(book).hexdigest(),
                  preview=preview, preview_frame=frame, action=action, boots=boots,
                  roundtrip=trip, settlement=dict(after=paid, boots=checks))
    out.mkdir(parents=True, exist_ok=True)
    (out / "freight.sav").write_bytes(battery)
    (out / "freight.png").write_bytes(image)
    (out / "freight.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS freight", frame, preview, action, report["save_sha256"], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable cartridge checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    visit(args.out, args.rom)
