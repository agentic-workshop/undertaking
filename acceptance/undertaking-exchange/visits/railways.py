#!/usr/bin/env python3
"""Sign three Reach visits on the cartridge and verify each from a cold boot."""
import json
import sys
from argparse import ArgumentParser
from binascii import crc_hqx
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

REACH = Path(__file__).resolve().parents[2] / "undertaking-reach"
for module in ("balance", "campaign", "rail"):
    sys.path.insert(0, str(REACH / module))
import capital
import commission as rail
import sales
from playtest import E, JOURNAL_VERSION, ROM, Run, SIZE, digest, journal_records


def lamps(t):
    capital.express(t)
    capital.patronage(t)
    assert t.r("turn") == 22 and t.r("freight") == 2


def surplus(t):
    sales.develop(t)
    assert t.r("turn") == 64 and t.r("freight") == 3


def junction(t):
    # Survey and charter Coal Hospice before the lines reach the city.
    t.launch(note=1, seed=0x51a7)
    t.travel(rail.CITY)
    t.shifts(earn=40)
    t.travel(rail.NONE, hex_id=t.station(rail.HOSPICE))
    t.act("EXPLORE", t.r("home"))
    t.nav("SERVICE", rail.HOSPICE)
    t.act("CHARTER", rail.HOSPICE)
    t.travel(rail.CITY)
    t.shifts(earn=88)
    rail.order(t, rail.ABBEY, rail.HOSPICE, 0, "branch")
    rail.order(t, rail.RELAY, rail.ABBEY, 0, "spur")
    assert t.r("freight") == 1 and t.r("rail_data", 10) == 2
    t.here()
    t.save()


def lamps_view(t):
    t.point(t.address(capital.COUNCIL), True)
    assert "$4 less" in t.lines()[15]
    t.wait(lambda: 5 <= t.u("frame") % 16 <= 10, 24)


def lamps_play(t):
    t.district(0)
    assert t.u("city") == 29 and "Save $4" in t.lines()[10] and "$10" in t.lines()[10]
    t.act("CANVASS", 0)
    assert t.r("votes") == 3 and t.r("act_cost") == 10 and t.r("turn") == 23


def surplus_view(t):
    t.district(4)
    t.nav("GOOD", E["CINDER"])
    t.key("down", "GOOD")
    for key in ("right", "up", "up", "right", "right"):
        t.key(key, "GOOD")
    assert t.u("mark") == 23 and "$138" in t.lines()[10]


def surplus_play(t):
    t.key("a", "GOOD")
    assert t.r("cash") == 254 and t.r("inventory") == 5 and t.r("turn") == 64


def junction_view(t):
    rail.select(t, rail.CITY)
    t.point(t.station(rail.RELAY))
    t.overlay()
    assert "Dove Relay" in t.lines()[15] and "$20" in t.lines()[16]
    t.wait(lambda: 8 <= t.u("frame") % 32 <= 24, 32)


def junction_play(t):
    t.key("a", "LINK")
    assert "$20" in t.lines()[7] and "Restarts 1 freight order" in t.lines()[12]
    t.act("CONNECT", rail.pair(rail.CITY, rail.RELAY))
    assert t.r("rail_data", 10) == 3 and t.r("rail_data", 11) == 1
    assert t.r("turn") == 19 and t.r("cash") == 22


def keys(events):
    """Show simultaneous buttons as a chord while retaining both timed edges."""
    result = []
    last = None
    for frame, button in events:
        if frame == last:
            result[-1] += "+" + button
        else:
            result.append(button)
        last = frame
    return result


def signed_payload(battery, slot, turn):
    """Validate the game's signed header and checksum independently."""
    assert len(battery) == 8192
    data = battery[slot * 4096:(slot + 1) * 4096]
    h = data[-16:]
    n = int.from_bytes(h[10:12], "little")
    assert h[:3] == b"UT" + bytes([JOURNAL_VERSION])
    assert h[3] == slot + 1 and h[3] ^ h[4] == 255 and h[9] == 0x7c
    assert SIZE["Realm"] < n <= 4080 and 0 < h[12] < 8
    assert int.from_bytes(h[7:9], "little") == turn
    checksum = crc_hqx(data[:n], 0xffff)
    assert crc_hqx(h[7:13], checksum ^ h[3] ^ h[2]) == int.from_bytes(h[5:7], "little")
    return data[:n]


def close(game, name):
    log, data = game.stop()
    run = {k: log[k] for k in ("pad", "hold_frames", "frames", "journal_records")}
    return dict(name=name, save_sha256=sha256(data).hexdigest(), **run), data


def visit(slug, title, goal, turn, cash, setup, view, play, out, rom):
    with TemporaryDirectory() as scratch:
        folder = Path(scratch)
        runner = capital.Capital if setup is lamps else Run
        t = runner(folder / "deed", rom=rom)
        try:
            setup(t)
        finally:
            deed, battery = close(t, "deed")
        assert [r["number"] for r in journal_records(battery)] == [0]
        payload = signed_payload(battery, 0, turn)

        # Open a fresh cartridge, reach the exact pictured scene, and perform
        # one meaningful action. The preview and play must leave SRAM intact.
        t = Run(folder / "resume", rom=rom, ram=battery)
        try:
            t.resume(turn)
            t.check("TOWN")
            address = t.s["_realm"]
            book = bytes(t.m[2, address:address + SIZE["Realm"]])
            assert book == payload[:len(book)]
            assert (t.r("seed"), t.r("cash"), t.u("city")) == (0x51a7, cash, 71)
            assert not t.r("ending") and not t.r("victory")
            view(t)
            assert t.r("turn") == turn and t.r("cash") == cash
            t.capture("preview")
            frame = t.p.frame_count
            count = len(t.buttons)
            preview = keys(t.buttons)
            assert preview[:2] == ["a", "a"]
            play(t)
            action = keys(t.buttons[count:])
        finally:
            resume, unchanged = close(t, "resume")
        assert unchanged == battery
        image = (folder / "resume/preview.png").read_bytes()

        # On a separate copy, ask the cartridge to sign again. The new
        # sequence number changes the header, but even the packed mines
        # must agree byte for byte. Only the original file is published.
        t = Run(folder / "verify", rom=rom, ram=battery)
        try:
            t.resume(turn)
            t.save()
        finally:
            verify, echo = close(t, "verify")
        assert echo[:4096] == battery[:4096]
        assert signed_payload(echo, 1, turn) == payload

    report = dict(slug=slug, title=title, goal=goal, seed="51A7", turn=turn, cash=cash,
                  rom_sha256=digest(rom), save_sha256=deed["save_sha256"],
                  image_sha256=sha256(image).hexdigest(), realm_sha256=sha256(book).hexdigest(),
                  preview=preview, preview_frame=frame, action=action, boots=[deed, resume],
                  pyboy=version("pyboy"), payload_sha256=sha256(payload).hexdigest(),
                  payload_bytes=len(payload), roundtrip=verify)
    (out / (slug + ".sav")).write_bytes(battery)
    (out / (slug + ".png")).write_bytes(image)
    (out / (slug + ".json")).write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", slug, turn, cash, preview, action, report["save_sha256"], flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable the cartridge checks")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    visit("lamps", "The Council lamps", "Use the $4 discount at C4 to secure a third Glassworks vote.",
          22, 61, lamps, lamps_view, lamps_play, args.out, args.rom)
    visit("surplus", "The Cinder surplus", "Sell 23 Cinder for $138 at F7 and keep five for the workshops.",
          64, 116, surplus, surplus_view, surplus_play, args.out, args.rom)
    visit("junction", "The missing link", "Connect Saint Orra to Dove Relay for $20 to restart the Cinder train.",
          18, 41, junction, junction_view, junction_play, args.out, args.rom)
