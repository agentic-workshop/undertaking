"""Exercise the full v7 journal and temporary bookmark through the pad."""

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

PITS, CLAIM, TAIL, BEDROCK = 3, 1721, 58, 120
SPAN, SLOT, HEADER = 3088, 4096, 4080


def claim_frame(game):
    pit = game.s["_dormant"]
    return b"".join(bytes(game.m[bank, pit:pit + CLAIM]) for bank in range(3, 6))


def book_frame(game, size):
    book = game.s["_realm"]
    return bytes(game.m[2, book:book + size])


def checkpoint_payload(frame, realm_size):
    return frame[:realm_size] + b"".join(
        frame[base:base + CLAIM - TAIL - BEDROCK] + frame[base + CLAIM - TAIL:base + CLAIM]
        for base in range(realm_size, realm_size + PITS * CLAIM, CLAIM)
    )


def checkpoint_frame(game):
    return b"".join(bytes(game.m[bank, 0xD000:0xD000 + SPAN]) for bank in (6, 7))


def seed_volatile_test(game, payload):
    """Arrange the capacity fixture in a disposable emulator session."""
    image = payload.ljust(2 * SPAN, b"\xA5")
    for i in range(2):
        game.m[6 + i, 0xD000:0xD000 + SPAN] = list(image[i * SPAN:(i + 1) * SPAN])


def restore_bookmark(game):
    game.key("start", "GUIDE")
    game.tab(1)
    game.nav("RESTORE")
    game.pick("OP_LOAD")
    assert game.page != "TERMS"


def legacy_round_trip(run, rom, out, source, slot, version, offsets):
    base = slot * SLOT
    header = source[base + HEADER:base + SLOT]
    turn = int.from_bytes(header[7:9], "little")
    cash = offsets["cash"][0]
    stock = offsets["inventory"][0]
    expected = (int.from_bytes(source[base + cash:base + cash + 2], "little"),
                list(source[base + stock:base + stock + 7]),
                source[base + 1009] if version == 6 else 0)
    assert header[:3] == b"UT" + bytes([version])
    for phase in ("import", "resume"):
        game = run(out / phase, ram=source, rom=rom)
        try:
            game.resume(turn)
            assert "TERMS" not in game.pages
            assert (game.r("cash"), [game.r("inventory", i) for i in range(7)],
                    game.r("trial_chapel")) == expected
            assert game.r("trial_rules") == 15 and not any(game.r("trial_permit", i) for i in range(3))
            if phase == "import":
                game.save("write-v7")
        finally:
            _, image = game.stop()
        assert image[base:base + SLOT] == source[base:base + SLOT]
        target_header = (1 - slot) * SLOT + HEADER
        assert image[target_header:target_header + 3] == b"UT\x07"
        if phase == "resume":
            assert image == source
        source = image
    print(f"PASS native v{version} shift {turn} cold import and v7 resume")


def battery_round_trip(run, rom, out, source, expected, realm_size, hours_offset):
    turn = int.from_bytes(expected[2:4], "little")
    game = run(out / "battery", ram=source, rom=rom)
    try:
        game.resume(turn)
        assert "TERMS" not in game.pages
        assert book_frame(game, realm_size)[hours_offset:] == expected[hours_offset:realm_size]
        assert claim_frame(game) == expected[realm_size:]
        game.save("v7-commit")
    finally:
        _, saved = game.stop()
    assert len(saved) == 2 * SLOT
    assert saved[:SLOT] == source[:SLOT]
    header = saved[SLOT + HEADER:2 * SLOT]
    assert header[:3] == b"UT\x07" and header[12] == 7
    assert int.from_bytes(header[10:12], "little") == 4061
    damaged = bytearray(saved)
    damaged[SLOT + realm_size + 9] ^= 1
    game = run(out / "fallback", ram=bytes(damaged), rom=rom)
    try:
        game.resume(turn)
        assert claim_frame(game) == expected[realm_size:]
    finally:
        _, unchanged = game.stop()
    assert unchanged == damaged
    print("PASS native full v7 cold resume, 4,061-byte commit, previous slot and CRC fallback")


def volatile_round_trip(run, rom, out, frame, realm_size, hours_offset):
    turn = int.from_bytes(frame[2:4], "little")
    game = run(out / "bookmark", rom=rom)
    try:
        game.launch()
        game.save("first-bookmark")
        payload = checkpoint_payload(frame, realm_size)
        seed_volatile_test(game, payload)
        restore_bookmark(game)
        assert game.r("turn") == turn and claim_frame(game) == frame[realm_size:]
        assert book_frame(game, realm_size)[hours_offset:] == frame[hours_offset:realm_size]
        seed_volatile_test(game, b"")
        game.save("full-bookmark")
        written = checkpoint_frame(game)
        live = book_frame(game, realm_size) + claim_frame(game)
        assert written[:len(payload)] == checkpoint_payload(live, realm_size)
        assert written[realm_size:len(payload)] == payload[realm_size:]
        assert written[len(payload):] == b"\xA5" * (2 * SPAN - len(payload))
        pit = game.s["_dormant"]
        game.m[5, pit + CLAIM - 1] ^= 0xFF
        restore_bookmark(game)
        assert game.r("turn") == turn and claim_frame(game) == frame[realm_size:]
    finally:
        _, ram = game.stop()
    assert not ram
    game = run(out / "volatile-cold", rom=rom)
    try:
        game.key("a", "ORIGIN")
        assert not game.r("ready")
    finally:
        game.stop()
    print(f"PASS native {len(payload):,}-byte bookmark across two WRAM banks and power-cycle loss")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--volatile", type=Path, required=True)
    parser.add_argument("--fixtures", type=Path, required=True)
    args = parser.parse_args()
    os.environ["UNDERTAKING_HOURS"] = "1"
    from playtest import Run, SIZE, TABLE

    frame = (args.fixtures / "hours-full.bin").read_bytes()
    realm_size = SIZE["Realm"]
    hours_offset = TABLE["Realm"]["hours"][0]
    assert len(frame) == realm_size + PITS * CLAIM
    source = (args.fixtures / "hours-full.sav").read_bytes()
    with TemporaryDirectory() as scratch:
        out = Path(scratch)
        battery, volatile = out / "battery.gbc", out / "volatile.gbc"
        for src, dest in ((args.rom, battery), (args.volatile, volatile)):
            copyfile(src, dest)
            copyfile(args.rom.with_suffix(".noi"), dest.with_suffix(".noi"))
        assert battery.read_bytes()[0x149] == 2 and volatile.read_bytes()[0x149] == 0
        acceptance = ROOT / "acceptance"
        legacy = (
            (args.fixtures / "hours-legacy-v4.sav", 0, 4),
            (acceptance / "undertaking-balance/pad/visits/shift-24.sav", 0, 5),
            (acceptance / "undertaking-trials/journeys/warrant/completed-warrant.sav", 0, 6),
            (acceptance / "undertaking-trials/journeys/city/combined/visits.sav", 1, 6),
        )
        for path, slot, version in legacy:
            legacy_round_trip(Run, battery, out / f"v{version}-{path.stem}",
                              path.read_bytes(), slot, version, TABLE["Realm"])
        battery_round_trip(Run, battery, out, source, frame, realm_size, hours_offset)
        volatile_round_trip(Run, volatile, out, frame, realm_size, hours_offset)
        print("Hours ROMs", *(sha256(path.read_bytes()).hexdigest() for path in (battery, volatile)))


if __name__ == "__main__":
    main()
