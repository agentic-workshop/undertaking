"""Exercise journal controls on separate battery and no-RAM Trial ROM copies."""

import argparse
from hashlib import sha256
import os
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "mine/campaign"))

REALM, CLAIM, SPAN = 1013, 1721, 3088
SUFFIX = slice(1008, REALM)
SLOT = 4096
HEADER = SLOT - 16


def rules(game):
    base = game.s["_realm"]
    return bytes(game.m[2, base + SUFFIX.start:base + SUFFIX.stop])


def restore_bookmark(game):
    game.key("start", "GUIDE")
    game.leaf(1)
    game.nav("RESTORE")
    game.pick("OP_LOAD")
    assert game.page != "TERMS"


def bookmark(game):
    game.key("start", "GUIDE")
    game.pick("OP_SAVE", target="FILE")
    assert "TEMPORARY BOOKMARK" in game.lines()
    game.key("b", "GUIDE")
    game.key("b")


def bank_frame(game):
    book, pit = game.s["_realm"], game.s["_dormant"]
    return bytes(game.m[2, book:book + REALM]) + b"".join(
        bytes(game.m[bank, pit:pit + CLAIM]) for bank in (3, 4, 5)
    )


def checkpoint_frame(game):
    return b"".join(bytes(game.m[bank, 0xD000:0xD000 + SPAN]) for bank in (6, 7))


def set_checkpoint(game, data):
    assert len(data) == 2 * SPAN
    for i in range(2):
        game.m[6 + i, 0xD000:0xD000 + SPAN] = list(data[i * SPAN:(i + 1) * SPAN])


def import_pair(run, rom, out):
    source = (ROOT / "acceptance/undertaking-balance/pad/visits/shift-24.sav").read_bytes()
    game = run(out / "import", ram=source, rom=rom, rules=25)
    try:
        game.resume(24)
        assert "TERMS" in game.pages and rules(game) == bytes([25, 0, 0, 0, 0])
        inventory = [game.r("inventory", i) for i in range(7)]
        cash = game.r("cash")
        game.save("signed-v6")
    finally:
        _, signed = game.stop()
    assert len(signed) == len(source) and signed[:SLOT] == source[:SLOT]
    assert signed[SLOT + HEADER:SLOT + HEADER + 3] == b"UT\x06"

    game = run(out / "resume", ram=signed, rom=rom, rules=31)
    try:
        game.resume(24)
        assert "TERMS" not in game.pages and rules(game) == bytes([25, 0, 0, 0, 0])
        assert [game.r("inventory", i) for i in range(7)] == inventory
        assert game.r("cash") == cash
    finally:
        _, read_only = game.stop()
    assert read_only == signed
    print("PASS native v5 import, v6 save and direct cold resume with selected terms")


def full_checkpoint(run, battery, volatile, out, fixtures):
    signed = (fixtures / "three-pit.sav").read_bytes()
    fixture = (fixtures / "checkpoint.bin").read_bytes()
    assert len(fixture) == 2 * SPAN
    turn = int.from_bytes(fixture[2:4], "little")
    game = run(out / "three-pits", ram=signed, rom=battery)
    try:
        game.resume(turn)
        assert rules(game) == fixture[SUFFIX]
        assert bank_frame(game)[REALM:] == fixture[REALM:]
    finally:
        _, untouched = game.stop()
    assert untouched == signed

    game = run(out / "volatile", rom=volatile)
    try:
        game.launch()
        bookmark(game)
        # Seed the capacity test fixture, then let the game read its actual
        # bookmark and load the active mine. A second bookmark is the write test.
        set_checkpoint(game, fixture)
        restore_bookmark(game)
        assert game.r("turn") == turn and rules(game) == fixture[SUFFIX]
        set_checkpoint(game, b"\xa5" * (2 * SPAN))
        bookmark(game)
        landed = checkpoint_frame(game)
        assert landed == bank_frame(game)
        assert landed[REALM:] == fixture[REALM:]
        assert landed[SUFFIX] == bytes([31, 131, 1, 7, 8])

        base, pit = game.s["_realm"], game.s["_dormant"]
        game.m[2, base + SUFFIX.start:base + SUFFIX.stop] = [0] * 5
        game.m[5, pit + CLAIM - 1] = landed[-1] ^ 0xFF
        restore_bookmark(game)
        assert rules(game) == landed[SUFFIX]
        assert bank_frame(game)[REALM:] == fixture[REALM:]
        assert checkpoint_frame(game) == landed
    finally:
        _, ram = game.stop()
    assert not ram

    cold = run(out / "power-cycle", rom=volatile)
    try:
        cold.key("a", "ORIGIN")
        assert not cold.r("ready")
    finally:
        cold.stop()
    print(f"PASS full 6176-byte native bookmark and power-cycle loss at shift {turn}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--volatile", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    args = parser.parse_args()
    os.environ["UNDERTAKING_TRIAL"] = "1"
    from playtest import Run

    with TemporaryDirectory() as scratch:
        out = Path(scratch)
        rom, volatile = out / "battery.gbc", out / "volatile.gbc"
        for source, dest in ((args.rom, rom), (args.volatile, volatile)):
            copyfile(source, dest)
            copyfile(args.rom.with_suffix(".noi"), dest.with_suffix(".noi"))
        assert rom.read_bytes()[0x149] == 2 and volatile.read_bytes()[0x149] == 0
        import_pair(Run, rom, out)
        full_checkpoint(Run, rom, volatile, out, args.fixtures)
        print("Trial ROMs", *(sha256(p.read_bytes()).hexdigest() for p in (rom, volatile)))


if __name__ == "__main__":
    main()
