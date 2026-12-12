#!/usr/bin/env python3
"""Reject one save write on SameBoy, then cold boot from the exact battery image."""

from argparse import ArgumentParser
from binascii import crc_hqx
import ctypes as ct
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "hardware"))
from sameboy import BOOT_HASH, Console, Route, playtest

SLOT = 4096
HEADER = SLOT - 16
SECOND = 0xB000
SIGNED = "SIGNED AND SEALED"
REFUSAL = "Could not verify save."


def digest(data):
    return sha256(data).hexdigest()


def battery(lib):
    buf = ct.create_string_buffer(2 * SLOT)
    assert lib.save_image(buf) == 0
    return buf.raw


def terrain(game):
    start = game.s["_world_terrain_cells"]
    return bytes(game.m[start:start + 20 * 64])


def state(g):
    fields = ("seed", "turn", "cash", "receipts", "expenses", "active", "where", "extracted", "rng")
    cells = terrain(g)
    return dict(**{k: g.r(k) for k in fields}, sold=g.state(playtest.intro.SOLD),
                till=g.state(playtest.intro.CASH), due=g.house(playtest.intro.DUE),
                goods=[g.r("inventory", i) for i in range(7)], ore=cells[9*20+7],
                terrain_sha256=digest(cells))


def offsets(slot, game):
    """Verify the independent v4 checksum and locate actual packed terrain.

    This route owns one pit. The terrain is the final run of the payload.
    Reconstruct its masks from the on-screen mine's WRAM image so there is
    no dependency on a compiled sizeof(Realm), machine or House record.
    """
    h = slot[HEADER:]
    assert h[:3] == b"UT\x04" and h[3] ^ h[4] == 255 and h[9] == 0x7c and h[12] == 1
    assert int.from_bytes(h[7:9], "little") == game.r("turn")
    end = int.from_bytes(h[10:12], "little")
    assert 0 < end <= HEADER
    crc = crc_hqx(h[7:13], crc_hqx(slot[:end], 0xffff) ^ h[3])
    assert int.from_bytes(h[5:7], "little") == crc
    cells = terrain(game)
    masks, values, index = bytearray(), bytearray(), {}
    for y in range(8, 58):
        for left in (2, 11):
            mask = 0
            for bit in range(8):
                x = left + bit
                value = cells[20*y+x]
                if value in (0, 0xc0):  # bare rock or inferred headroom
                    continue
                assert value < 0xc0
                mask |= 1 << bit
                index[x, y] = (len(masks), len(values))
                values.append(value)
            masks.append(mask)
    start = end - len(values) - len(masks)
    assert start > 0 and len(masks) == 100 and slot[start:end] == masks + values
    mask, ore = index[7, 9]  # first seam, immediately below the working drill
    cash = playtest.TABLE["Realm"]["cash"][0]
    assert int.from_bytes(slot[cash:cash+2], "little") == game.r("cash")
    return dict(cash=cash, terrain_mask=start+mask, ore=start+len(masks)+ore,
                ownership_mask=HEADER+12)


def first_save(lib, folder):
    game = Route(folder)
    try:
        game.launch()
        game.shifts(3)
        first = state(game)
        assert first["turn"] == 3 and first["seed"] == 0x51a7
        game.key("start", "GUIDE")
        game.pick("OP_SAVE", target="FILE")
        assert SIGNED in game.lines()
        game.capture("first-save")
        raw = battery(lib)
        targets = offsets(raw[:SLOT], game)
        assert raw[HEADER+3] == 1 and raw[SLOT+HEADER] != 0x55
        return raw, targets, first, game.p.stats()
    finally:
        lib.finish()


def stale_slot(raw, targets):
    # Model an interrupted earlier write in *unused* SRAM before boot.
    # Keep the terrain payload length valid by moving the drill's ore
    # one column west. A destination-only CRC could bless that old map.
    old = bytearray(raw[:SLOT])
    old[HEADER] = 0
    old[targets["ownership_mask"]] = 3
    pos = targets["terrain_mask"]
    assert old[pos] & 0x30 == 0x20
    old[pos] ^= 0x30
    return raw[:SLOT] + old


def trial(lib, folder, initial, first, targets, case, reference=None):
    failed = case != "control"
    addr = SECOND + targets[case] if failed else -1
    game = Route(folder, ram=initial)
    try:
        game.resume(first["turn"])
        assert state(game) == first
        game.shifts(3)
        current = state(game)
        assert current["turn"] == 6 and current["cash"] != first["cash"]
        assert current["ore"] < first["ore"] and battery(lib) == initial
        game.key("start", "GUIDE")
        lib.simulate_loss(addr)
        game.pick("OP_SAVE", allow_error=True)
        game.capture("save-result")
        after = battery(lib)
        assert after[:SLOT] == initial[:SLOT]
        assert state(game) == current
        assert lib.dropped() == int(failed)
        proof = dict(case=case, dropped=lib.dropped(), page=game.page, current=current,
                     battery_sha256=digest(after), first_slot_sha256=digest(after[:SLOT]),
                     screenshot_sha256=game.captures["save-result"]["sha256"])
        if failed:
            expected, valid = reference
            assert current == expected
            i = SLOT + targets[case]
            assert after[i] == initial[i] != valid[i]
            assert after[SLOT+HEADER] == 0, (case, game.lines())
            assert game.page == "BAD" and game.u("result") == playtest.E["CANNOT_SAVE"], game.dump()
            assert REFUSAL in game.lines() and SIGNED not in game.lines()
            proof.update(address=f"0x{addr:04X}", wanted=valid[i], retained=after[i], message=REFUSAL)
        else:
            assert game.page == "FILE" and SIGNED in game.lines()
            assert offsets(after[SLOT:], game) == targets and after[SLOT+HEADER+3] == 2
            proof.update(message=SIGNED)
        proof["run"] = game.p.stats()
        (folder / "after.sav").write_bytes(after)
    finally:
        lib.finish()

    # No emulator snapshot, repair, or intermediate byte editing.
    expected = first if failed else current
    cold = Route(folder / "cold", ram=after)
    try:
        cold.resume(expected["turn"])
        proof["restored"] = state(cold)
        assert proof["restored"] == expected
        proof["restart"] = cold.p.stats()
        assert proof["restart"]["ram_writes"] == 0 and battery(lib) == after
    finally:
        lib.finish()
    return proof, after


def qualify(lib, boot, folder):
    assert digest(boot) == BOOT_HASH
    rom = playtest.ROM.read_bytes()
    assert len(rom) == 1048576 and rom[0x147:0x14a] == bytes((0x1b, 5, 2))
    with patch.object(playtest, "PyBoy", lambda *a, **kw: Console(lib, boot, False, *a, **kw)):
        raw, targets, first, opening = first_save(lib, folder / "opening")
        initial = stale_slot(raw, targets)
        (folder / "before.sav").write_bytes(initial)
        control, valid = trial(lib, folder / "control", initial, first, targets, "control")
        trials = [control]
        for name in targets:
            proof, _ = trial(lib, folder / name, initial, first, targets, name,
                             (control["current"], valid))
            trials.append(proof)
    return dict(model="SameBoy 1.0.5 CGB-E", rom_sha256=digest(rom), boot_sha256=BOOT_HASH,
                before_sha256=digest(initial), first=first, opening=opening, trials=trials)


def main():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("observer", type=Path)
    parser.add_argument("vmem", type=Path)
    parser.add_argument("--out", type=Path, help="keep screenshots, battery images and recovery.json")
    args = parser.parse_args()
    lib = ct.CDLL(str(args.observer.resolve()))
    boot = bytes.fromhex(args.vmem.read_text())
    with TemporaryDirectory() as tmp:
        report = qualify(lib, boot, args.out or Path(tmp))
    result = json.dumps(report, indent=2)
    if args.out:
        (args.out / "recovery.json").write_text(result + "\n")
    print(result)


if __name__ == "__main__":
    main()
