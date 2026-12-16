#!/usr/bin/env python3
"""Check the exact Hours release pair, then cold-boot both ROMs on native v7 saves."""
import argparse
from binascii import crc_hqx
from collections import Counter
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

OLD = "86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3"
NEW = "185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07"
CARDS = {
    7: ("Miss Finch", 12, "077b397cd83b4f012ba8568bbbe01069edf2154fbdd48b3eb99017558ec94c96"),
    22: ("Mira Jost", 10, "65b53e602b7758cedd47f1787ef952c9522316efadf348212ab2691babc00c52"),
}
HERE = Path(__file__).resolve().parent
OPENING = "693b6ae3b29008b4bdc39762be555172cda60149dd884303e4921d5c2cf316f6"
APPOINTMENTS = {
    7: "bd081d31b4a9181f507ff5acab18948ccfea490b44c85d03d8d567f3b0d2bdc3",
    22: "034abd9662d285ffaf8a71ce3e90f997970534f33f6111badc428b8396a4973a",
}
ILLUSTRATED_GALLERY = "a279bcfe123579b8500ce4683fbf3132f18d539584182dedb6fa99e356e2fdd1"


def digest(data):
    return sha256(data).hexdigest()


def word(data):
    return int.from_bytes(data, "little")


def labels(rom):
    return {name: int(address, 16) for kind, name, address in
            (line.split() for line in rom.with_suffix(".noi").read_text().splitlines()
             if line.startswith("DEF "))}


def compare_roms(roms):
    raw = {edition: path.read_bytes() for edition, path in roms.items()}
    syms = {edition: labels(path) for edition, path in roms.items()}
    for key, expected in (("signed", OLD), ("illustrated", NEW)):
        data = raw[key]
        assert digest(data) == expected
        assert data[0x134:0x143].rstrip(b"\x00") == b"UNDERTAKINGHRS"
        assert data[0x143] == 0xC0
        assert data[0x147:0x14A] == bytes([0x1B, 6, 2])
        assert len(data) == 32768 << data[0x148]
        assert data[0x14D] == (-sum(data[0x134:0x14D]) - 25) & 255
        assert int.from_bytes(data[0x14E:0x150], "big") == (
            sum(data[:0x14E]) + sum(data[0x150:])) & 0xFFFF
        assert syms[key]["b_hours_portrait"] == 97
        assert syms[key]["b_hours_portrait_reach"] == 98
        # The banked call loads E=bank, HL=callee, then calls the shared trampoline.
        target = syms[key]["_hours_portrait"] & 0xFFFF
        trampoline = syms[key]["___sdcc_bcall_ehl"]
        assert data[0x5271C:0x52724] == (
            bytes([0x1E, 97, 0x21]) + target.to_bytes(2, "little") +
            bytes([0xCD]) + trampoline.to_bytes(2, "little"))
    changes = Counter()
    other = []
    for offset, (old, new) in enumerate(zip(raw["signed"], raw["illustrated"])):
        if old != new:
            bank = offset // 16384
            changes[bank] += 1
            if bank not in (97, 98):
                other.append(offset)
    assert other == [0x14E, 0x14F, 0x5271F]
    assert changes == {0: 2, 20: 1, 97: 14108, 98: 14316}
    assert syms["signed"].keys() == syms["illustrated"].keys()
    moved = {name: [hex(syms[key][name]) for key in roms] for name in syms["signed"]
             if syms["signed"][name] != syms["illustrated"][name]}
    assert set(moved) == {"l__CODE_97", "l__CODE_98", "_hours_portrait", "_hours_portrait_reach"}
    return {"changed_bytes_by_bank": changes, "other_offsets": [hex(x) for x in other],
            "changed_symbols": moved}


def records(battery):
    assert len(battery) == 8192
    slots = {}
    for pos in (0, 4096):
        head = battery[pos + 4080:pos + 4096]
        if head[:2] != b"UT":
            continue
        assert head[2] == 7 and head[3] ^ head[4] == 255
        assert head[9] == 0x7C and 0 < head[12] < 8
        size = word(head[10:12])
        assert 0 < size <= 4080
        payload = battery[pos:pos + size]
        assert crc_hqx(head[7:13], crc_hqx(payload, 0xFFFF) ^ head[3] ^ 7) == word(head[5:7])
        slots[pos // 4096 + 1] = {"version": 7, "sequence": head[3], "turn": word(head[7:9]),
                                  "size": size, "pit_mask": head[12], "payload_sha256": digest(payload)}
    assert slots
    return slots


def lcd_digest(game):
    return digest(game.p.screen.image.convert("RGB").crop((0, 0, 160, 40)).tobytes())


def verify_appointment(game, card):
    name, cash, _ = CARDS[card]
    base = game.s["_realm"] + TABLE["Realm"]["hours"][0] + TABLE["Hours"]["leader"][0]
    assert game.read("HoursLeader", base + SIZE["HoursLeader"], "identity") == card
    assert game.agent(0, "hired") and game.agent(1, "hired")
    state = {"deed": f'{game.r("seed"):04X}', "turn": game.r("turn"), "house_cash": game.r("cash"),
             "mine_tick": game.state(intro.CLOCK), "sold": game.state(intro.SOLD),
             "lift_hp": game.m[game.sim + intro.LIFT_HP], "location": game.r("where"),
             "nine_bells_officer": game.lease(E["HOME_PIT"], "officer"), "candidate_id": card}
    assert (state["deed"], state["turn"], state["house_cash"], state["mine_tick"],
            state["sold"], state["location"], state["nine_bells_officer"]) == (
                "51A7", 2, cash, 149, 8, 0, 2), state
    game.desk()
    game.nav("OFFICERS")
    game.nav("OFFICER", 1)
    assert game.u("ref") == 1 and game.u("start") == 5
    assert game.lines()[5].strip() == name and "Nine Bells" in game.lines()[6]
    assert game.m[0xFF40] & 0x60 == 0x60 and (game.m[0xFF4A], game.m[0xFF4B]) == (0, 7)
    game.capture("restored-officer")
    return state, lcd_digest(game)


def open_from_empty(rom, route, folder):
    game = Run(folder, rom=rom)
    try:
        for frame, button in route["buttons"]:
            game.advance(frame - game.p.frame_count)
            game.p.button(button, delay=4)
        game.advance(max(route["checkpoints"].values()) + 48 - game.p.frame_count)
        assert game.r("seed") == 0x51A7
        assert game.r("turn") == 2 and game.lease(E["HOME_PIT"], "officer") == 1
    except BaseException:
        game.p.stop(save=False)
        raise
    _, battery = game.stop()
    assert records(battery)
    return battery


def sign_and_save(rom, initial, card, folder):
    game = Run(folder, ram=initial, rom=rom)
    try:
        game.resume(2)
        game.desk()
        game.nav("CANDIDATES")
        game.nav("CANDIDATE", card)
        assert game.u("ref") == card and game.lines()[5].strip() == CARDS[card][0]
        interview = lcd_digest(game)
        game.pick(E["OP_REVIEW"] + E["ACT_RECRUIT"], card, "CONFIRM")
        game.pick("OP_ACCEPT", target="NEWS")
        game.nav("OFFICER")
        assert game.u("ref") == 1
        game.nav("WATCH", 1)
        game.pick(E["OP_REVIEW"] + E["ACT_ASSIGN"], (E["HOME_PIT"] << 4) | 2, "CONFIRM")
        game.pick("OP_ACCEPT", target="NEWS")
        state, appointed = verify_appointment(game, card)
        assert appointed == interview
        game.save()
    except BaseException:
        game.p.stop(save=False)
        raise
    _, battery = game.stop()
    assert len(records(battery)) == 2 and battery != initial
    return battery, state, appointed


def continue_and_save(rom, battery, card, folder):
    game = Run(folder, ram=battery, rom=rom)
    try:
        game.resume(2)
        state, portrait = verify_appointment(game, card)
        game.save()
    except BaseException:
        game.p.stop(save=False)
        raise
    _, rewritten = game.stop()
    original_records = records(battery)
    new_records = records(rewritten)
    replaced = [slot for slot in original_records if original_records[slot] != new_records[slot]]
    assert len(replaced) == 1
    slot = replaced[0]
    assert new_records[slot] == original_records[3-slot] | {
        "sequence": (original_records[3-slot]["sequence"] + 1) % 256}
    return state, portrait, rewritten


def gallery(rom, battery, folder):
    game = Run(folder, ram=battery, rom=rom)
    try:
        game.resume(2)
        game.desk()
        result = {48: lcd_digest(game)}
        game.nav("CANDIDATES")
        for tab in range(3):
            game.tab(tab)
            for leaf in range(4):
                game.leaf(leaf)
                choices = [card for op, card in game.options() if op == E["PG_CANDIDATE"]]
                assert len(choices) == 4
                for card in choices:
                    assert card not in result
                    game.nav("CANDIDATE", card)
                    assert game.u("ref") == card and game.u("start") == 5
                    result[card] = lcd_digest(game)
                    game.back("CANDIDATES")
        assert sorted(result) == list(range(49))
        assert len(set(result.values())) == 49
    except BaseException:
        game.p.stop(save=False)
        raise
    _, unchanged = game.stop()
    assert unchanged == battery
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization to retain the checks")
    repo = args.repo.resolve()
    roms = {edition: repo / "acceptance" / release / "release/undertaking.gbc"
            for edition, release in (("signed", "undertaking-hours"),
                                     ("illustrated", "undertaking-first-shift"))}
    result = {"emulator": "PyBoy " + version("pyboy"), "binary": compare_roms(roms), "cards": [],
              "artifacts": {edition: {"rom_sha256": digest(rom.read_bytes()),
                                      "noi_sha256": digest(rom.with_suffix(".noi").read_bytes())}
                            for edition, rom in roms.items()}}
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    sys.path[:0] = [str(repo / "mine/campaign"), str(repo / "mine/tools/replay")]
    global Run, E, TABLE, SIZE, intro
    from playtest import E, Run, SIZE, TABLE, intro
    route = json.loads((HERE / "opening-pad.json").read_text())
    assert route["recorded_rom_sha256"] == OLD and route["hold_frames"] == 4
    with TemporaryDirectory(prefix="hours-release-pair-") as temp:
        work = Path(temp)
        initial = {edition: open_from_empty(rom, route, work / edition / "first")
                   for edition, rom in roms.items()}
        assert initial["signed"] == initial["illustrated"]
        assert digest(initial["illustrated"]) == OPENING
        result["opening_battery_sha256"] = digest(initial["signed"])
        for card, (name, _, expected_lcd) in CARDS.items():
            made = {edition: sign_and_save(rom, initial[edition], card, work / edition / f"{card}-sign")
                    for edition, rom in roms.items()}
            signed, illustrated = made["signed"], made["illustrated"]
            assert signed[:2] == illustrated[:2]  # both real writes and decoded state agree
            assert signed[2] != illustrated[2] == expected_lcd
            assert digest(illustrated[0]) == APPOINTMENTS[card]
            report = {"candidate": name, "save_sha256": digest(signed[0]),
                      "input_slots": records(signed[0]), "state": signed[1], "directions": {}}
            for writer, reader in (("signed", "illustrated"), ("illustrated", "signed")):
                state, portrait, rewritten = continue_and_save(
                    roms[reader], made[writer][0], card, work / reader / f"{card}-continue")
                assert (state, portrait) == made[reader][1:]
                report["directions"][writer + "_to_" + reader] = {
                    "reader_portrait_sha256": portrait, "rewritten_sha256": digest(rewritten),
                    "rewritten_slots": records(rewritten)}
            a, b = report["directions"].values()
            assert a["rewritten_sha256"] == b["rewritten_sha256"]
            result["cards"].append(report)
        lcd = {edition: gallery(rom, initial[edition], work / edition / "gallery")
               for edition, rom in roms.items()}
        actual = [card for card in sorted(lcd["signed"]) if lcd["signed"][card] != lcd["illustrated"][card]]
        combined = digest(b"".join(bytes.fromhex(lcd["illustrated"][card]) for card in range(49)))
        assert combined == ILLUSTRATED_GALLERY
        result["gallery"] = {"changed_ids": actual, "unchanged_ids": sorted(set(range(49)) - set(actual)),
                             "illustrated_crops_sha256": combined,
                             "illustrated_cards_match_native_reference": True}
        assert actual == list(range(7, 48)), result["gallery"]
    result["verdict"] = "pass"
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
