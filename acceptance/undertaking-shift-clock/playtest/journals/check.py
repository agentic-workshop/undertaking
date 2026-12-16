#!/usr/bin/env python3
"""Exercise the two real cartridges with pad input and disposable v7 journals."""

import argparse
from binascii import crc_hqx
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

REPO = Path(__file__).resolve().parents[4]
FIRST = REPO / "acceptance/undertaking-first-shift"
FIRST_HASH = "185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07"
CLOCK_HASH = "546c5bca21190c0caa6509afb5088961b81561e07c2d38f17e5b96d7f7b762f5"
STARTERS = {
    "spare": ("lessons/checkpoints/a-spare-hand.sav",
              "693b6ae3b29008b4bdc39762be555172cda60149dd884303e4921d5c2cf316f6"),
    "two_mines": ("lessons/continuation/checkpoints/51A7-shift-16-bakehouse.sav",
                  "327e3e3448b54e772e3b71d26a4d8044f2d1d5cb9b51b688a978114a7e398ef9"),
    "crisis": ("lessons/continuation/checkpoints/51A7-shift-33-before-the-rite.sav",
               "38d8f31a8f175efefd1c952e43827672539e5970e29bcea0ddd1efe9ff16ab6f"),
}
# Independent checkpoints from the original route and appointment checks.
# Shift, quarter, House purse, debt, location, pit officers, candidate identities,
# crisis flag, crisis shifts left, votes, active mine cash, ticks and ore sold.
CORE = {
    "hire": (2, 2, 12, 0, 0, [2], [[0, 0], [1, 7]], 0, 0, [0, 0, 0, 0], [28, 149, 8]),
    "two_mines": (16, 1, 100, 0, 0, [1, 0], [[0, 0]], 0, 0, [0, 0, 0, 0], [28, 188, 66]),
    "crisis": (33, 3, 115, 0, 7, [1, 0], [[0, 0]], 1, 27, [3, 3, 3, 0], [28, 188, 127]),
    "fallback": (32, 2, 133, 0, 5, [1, 0], [[0, 0]], 0, 0, [3, 3, 3, 0], [28, 188, 125]),
    "spare": (2, 0, 27, 0, 0, [1], [[0, 0]], 0, 0, [0, 0, 0, 0], [28, 149, 8]),
    "fresh": (0, 0, 0, 0, 0, [0], [], 0, 0, [0, 0, 0, 0], [58, 43, 0]),
    "bookmark": (1, 0, 40, 0, 0, [0], [], 0, 0, [0, 0, 0, 0], [28, 43, 3]),
}
HIRE_HASH = "bd081d31b4a9181f507ff5acab18948ccfea490b44c85d03d8d567f3b0d2bdc3"
SLOT_BYTES = 4096
HEADER_AT = 4080

os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)
sys.path[:0] = [str(REPO / name) for name in ("mine/campaign", "mine/tools/replay")]
from playtest import E, Run, SIZE, TABLE, intro  # noqa: E402


def digest(data):
    return sha256(data).hexdigest()


class Cartridge(Run):
    def capture(self, name):
        image = self.p.screen.image.convert("RGB")
        assert image.size == (160, 144)
        self.captures[f"{name}@{self.p.frame_count}"] = digest(image.tobytes())


def slot_block(battery, slot):
    assert len(battery) == 8192
    return battery[slot * SLOT_BYTES:(slot + 1) * SLOT_BYTES]


def valid_slots(battery):
    records = {}
    for slot in range(2):
        block = slot_block(battery, slot)
        header = block[HEADER_AT:]
        if header[:2] != b"UT":
            continue
        assert header[2] == 7 and header[3] ^ header[4] == 255
        assert header[9] == 0x7C and 0 < header[12] < 8
        size = int.from_bytes(header[10:12], "little")
        assert 0 < size <= HEADER_AT
        payload = block[:size]
        crc = crc_hqx(header[7:13], crc_hqx(payload, 0xFFFF) ^ header[3] ^ 7)
        if crc != int.from_bytes(header[5:7], "little"):
            continue
        records[slot] = dict(sequence=header[3], turn=int.from_bytes(header[7:9], "little"),
                             size=size, pit_mask=header[12], payload_sha256=digest(payload))
    assert records
    return records


def latest(battery):
    records = valid_slots(battery)
    if len(records) == 1:
        return next(iter(records.items()))
    delta = (records[1]["sequence"] - records[0]["sequence"]) % 256
    slot = int(0 < delta < 128)
    return slot, records[slot]


def check_write(before, after, preserve_payload):
    kept_slot, kept = latest(before)
    new_slot, new = latest(after)
    assert len(valid_slots(after)) == 2
    assert new_slot == 1 - kept_slot
    assert new["sequence"] == (kept["sequence"] + 1) % 256
    assert slot_block(before, kept_slot) == slot_block(after, kept_slot)
    if preserve_payload:
        assert new == kept | {"sequence": new["sequence"]}, (new, kept)
        assert slot_block(before, kept_slot)[:kept["size"]] == slot_block(after, new_slot)[:new["size"]]
    return new


def observe(game, expected, seed=0x51A7):
    hours = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    leader = hours + TABLE["Hours"]["leader"][0]
    pits = [i for i in range(E["PITS"]) if game.lease(i, "owned")]
    hires = [[i, game.read("HoursLeader", leader + i * SIZE["HoursLeader"], "identity")]
             for i in range(E["STAFF"]) if game.agent(i, "hired")]
    quarter = game.read("Hours", hours, "quarter")
    votes = [game.r("votes", i) for i in range(E["WARDS"])]
    active_mine = [game.state(field) for field in (intro.CASH, intro.CLOCK, intro.SOLD)]
    core = (game.r("turn"), quarter, game.r("cash"), game.r("debt"), game.r("where"),
            [game.lease(i, "officer") for i in pits], hires, game.r("crisis"), game.r("clock"),
            votes, active_mine)
    assert core == CORE[expected], (expected, core)
    assert game.r("seed") == seed == game.state(intro.SEED) and game.r("ready")
    assert pits == list(range(len(CORE[expected][5]))) and game.r("active") == 0
    berth = game.s["_dormant"]
    claims = []
    for i in pits:
        if i == game.r("active"):
            claims.append([seed, *active_mine])
            continue
        bank = E["PIT_BANK"] + i
        words = []
        for field in (intro.SEED, intro.CASH, intro.CLOCK, intro.SOLD):
            word = bytes(game.m[bank, berth + field:berth + field + 2])
            words.append(int.from_bytes(word, "little"))
        assert words[0] == seed ^ (0, 0x759B, 0xBD37)[i], (expected, words)
        claims.append(words)
    goods = [game.r("inventory", i) for i in range(E["GOODS"])]
    if expected in ("crisis", "fallback"):
        assert goods == [3, 0, 32, 1, 1, 1, 1], goods
    return dict(seed=f"{seed:04X}", turn=core[0], quarter=quarter,
                house_cash=core[2], debt=core[3], location=core[4], active_mine=game.r("active"),
                pit_officers=core[5], hires=hires, crisis=core[7], crisis_left=core[8],
                votes=votes, inventory=goods, mines=claims,
                holdings=[[game.lease(i, field) for field in ("owned", "officer", "fault")]
                          for i in range(E["TITLES"])],
                offices=[game.read("Hours", hours, "office", i) for i in range(E["HOURS_POSTS"])])


def select_save(game, volatile=False):
    game.key("start", "GUIDE")
    game.pick("OP_SAVE", target="FILE")
    receipt = game.lines()[5]
    assert receipt == ("TEMPORARY BOOKMARK" if volatile else "SIGNED AND SEALED"), game.lines()
    game.capture("save-receipt")
    return receipt


def hire(game):
    game.desk()
    game.nav("CANDIDATES")
    game.nav("CANDIDATE", 7)
    assert game.lines()[5] == "Miss Finch"
    game.pick(E["OP_REVIEW"] + E["ACT_RECRUIT"], 7, "CONFIRM")
    game.pick("OP_ACCEPT", target="NEWS")
    game.nav("OFFICER")
    game.nav("WATCH", 1)
    game.pick(E["OP_REVIEW"] + E["ACT_ASSIGN"], 2, "CONFIRM")
    game.pick("OP_ACCEPT", target="NEWS")


def verify_name(game):
    game.desk()
    game.nav("OFFICERS")
    game.nav("OFFICER", 1)
    assert game.u("ref") == 1 and game.lines()[5] == "Miss Finch"
    assert "Nine Bells" in game.lines()[6]


def session(folder, rom, battery, act):
    game = Cartridge(folder, rom=rom, ram=battery)
    try:
        observed = act(game)
        trace, output = game.stop()
    except BaseException:
        game.p.stop(save=False)
        raise
    return output, dict(observed=observed, pad=trace["pad"], lcd_rgb_sha256=trace["captures"])


def cold_save(game, scenario):
    game.resume(CORE[scenario][0])
    state = observe(game, scenario)
    if scenario == "hire":
        verify_name(game)
    return dict(state=state, receipt=select_save(game))


def interchange(folder, roms, starters):
    results = {}
    for scenario in ("hire", "two_mines", "crisis"):
        initial = starters["spare" if scenario == "hire" else scenario]

        def produce(game):
            if scenario == "hire":
                game.resume(2)
                hire(game)
                state = observe(game, "hire")
                return dict(state=state, receipt=select_save(game))
            return cold_save(game, scenario)

        outputs = {}
        for producer, consumer in (("first_shift", "clock"), ("clock", "first_shift")):
            direction = producer + "_to_" + consumer
            signed, wrote = session(folder, roms[producer], initial, produce)
            record = check_write(initial, signed, preserve_payload=scenario != "hire")
            if scenario == "hire":
                assert digest(signed) == HIRE_HASH
            assert record["pit_mask"] == (1 if scenario == "hire" else 3)
            rewritten, loaded = session(folder, roms[consumer], signed,
                                        lambda game: cold_save(game, scenario))
            check_write(signed, rewritten, preserve_payload=True)
            assert loaded["observed"]["state"] == wrote["observed"]["state"]
            outputs[direction] = dict(producer=wrote, consumer=loaded,
                                      offered_sha256=digest(signed), resigned_sha256=digest(rewritten),
                                      offered_v7_slots=valid_slots(signed),
                                      resigned_v7_slots=valid_slots(rewritten))
        forward, backward = outputs.values()
        for field in ("offered_sha256", "resigned_sha256"):
            assert forward[field] == backward[field]
        results[scenario] = outputs
        print(f"PASS {scenario} bidirectional battery transfer and byte-exact payload", file=sys.stderr)
    return results


def fallback(folder, roms, initial):
    damaged = bytearray(initial)
    bad_slot, newest = latest(initial)
    damaged[bad_slot * SLOT_BYTES + 37] ^= 8
    damaged = bytes(damaged)
    _, older = latest(damaged)
    assert newest["turn"] == 33 and older["turn"] == 32 and len(valid_slots(damaged)) == 1
    results = {}
    for edition, rom in roms.items():
        output, trace = session(folder, rom, damaged, lambda game: cold_save(game, "fallback"))
        fixed = check_write(damaged, output, preserve_payload=True)
        results[edition] = dict(trace, written_sha256=digest(output), repaired_slot=fixed)
    assert results["clock"]["written_sha256"] == results["first_shift"]["written_sha256"]
    print("PASS bad newest CRC falls back and replaces only the corrupt slot", file=sys.stderr)
    return dict(corrupt_slot=bad_slot, payload_offset=37, original=valid_slots(initial),
                after_damage=valid_slots(damaged), editions=results)


def new_deed(game, seed):
    game.key("start", "GUIDE")
    game.key("right", "GUIDE")
    if game.r("tutor"):
        game.nav("TUTOR", 0)
        game.pick("OP_TUTOR", 0)
        assert not game.r("tutor")
        game.key("b", "GUIDE")
    game.nav("RESTART")
    if seed == game.r("seed"):
        game.pick("OP_NEW", 1, "deed")
    else:
        game.nav("ORIGIN")
        game.pick_seed(seed)
    game.launch(fresh=False)
    return observe(game, "fresh", seed)


def review_replace(game, seed, old_turn, volatile=False):
    game.pick("OP_SAVE", target="RESTORE")
    lines = game.lines()
    assert lines[5] == "REPLACE SAVED HOUSE?" and game.u("cursor") == 0
    assert lines[7:10] == [f"Old House    Shift {old_turn}", "New House   Shift 0", f"New deed     {seed:04X}"]
    assert lines[14:16] == ["Cancel", "Replace bookmark" if volatile else "Replace saved House"]
    game.capture("replacement-review")
    return [lines[i] for i in (5, 7, 8, 9, 14, 15)]


def restore_bookmark(game):
    game.key("right", "GUIDE")
    game.nav("RESTORE")
    assert game.lines()[5] == "BREAK THE SEAL" and game.u("cursor") == 0
    game.key("down", "RESTORE")
    game.key("a", "MINE")


def sign_replacement(game, volatile=False):
    game.key("down", "RESTORE")
    game.key("a", "FILE")
    expected = "TEMPORARY BOOKMARK" if volatile else "SIGNED AND SEALED"
    assert game.lines()[5] == expected and game.lines()[8] == "House saved at shift 0"
    game.capture("replacement-receipt")
    return expected


def battery_replacement(folder, roms, starts):
    results = {}
    for seed in (0x51A7, 0x61A7):
        def try_replacement(game, sign):
            game.resume(2)
            observe(game, "spare")
            live = new_deed(game, seed)
            game.key("start", "GUIDE")
            review = review_replace(game, seed, 2)
            # Test A on the default selection and the B shortcut before signing.
            game.key("a", "GUIDE")
            review_replace(game, seed, 2)
            game.key("b", "GUIDE")
            game.capture("replacement-cancelled")
            if not sign:
                return dict(live=live, review=review)
            review_replace(game, seed, 2)
            return dict(live=live, review=review, receipt=sign_replacement(game))

        cancelled, cancel_trace = session(folder, roms["clock"], starts,
                                           lambda game: try_replacement(game, False))
        assert cancelled == starts

        def resume_old(game):
            game.resume(2)
            return observe(game, "spare")

        unchanged, old_trace = session(folder, roms["clock"], cancelled, resume_old)
        assert unchanged == starts
        signed, sign_trace = session(folder, roms["clock"], starts,
                                     lambda game: try_replacement(game, True))
        written = check_write(starts, signed, preserve_payload=False)
        assert written["turn"] == 0 and written["pit_mask"] == 1

        def resume_new(game):
            game.resume(0)
            return observe(game, "fresh", seed)

        accepted, cold_trace = session(folder, roms["first_shift"], signed, resume_new)
        assert accepted == signed
        assert cold_trace["observed"] == sign_trace["observed"]["live"]
        results[f"{seed:04X}"] = dict(cancel=cancel_trace, recovered=old_trace,
                                      sign=sign_trace, resumed_on_first_shift=cold_trace,
                                      cancelled_battery_sha256=digest(cancelled),
                                      signed_battery_sha256=digest(signed), written_slot=written)
        print(f"PASS battery replacement for {seed:04X}, including both cancel controls", file=sys.stderr)
    return results


def volatile_replacement(folder, rom, old_battery):
    def replace(game):
        game.launch()
        game.shifts(1)
        old = observe(game, "bookmark")
        select_save(game, volatile=True)
        game.key("b", "GUIDE")
        game.key("b", "MINE")
        new_deed(game, 0x51A7)
        game.key("start", "GUIDE")
        review = review_replace(game, 0x51A7, 1, volatile=True)
        game.key("a", "GUIDE")
        restore_bookmark(game)
        assert observe(game, "bookmark") == old
        new = new_deed(game, 0x61A7)
        game.key("start", "GUIDE")
        confirm = review_replace(game, 0x61A7, 1, volatile=True)
        receipt = sign_replacement(game, volatile=True)
        game.key("b", "GUIDE")
        restore_bookmark(game)
        assert observe(game, "fresh", 0x61A7) == new
        return dict(before=old, same_seed_cancel=review, changed_seed_review=confirm,
                    receipt=receipt, after=new)

    output, trace = session(folder, rom, old_battery, replace)
    assert output == b""

    def cold(game):
        game.key("a", "ORIGIN")
        assert game.lines()[5] == "A NEW DEED"
        game.capture("cold-no-bookmark")
        return game.page

    output, after_cold = session(folder, rom, None, cold)
    assert output == b""
    print("PASS volatile cancel, replace, in-session restore and cold loss", file=sys.stderr)
    return dict(trace=trace, after_cold=after_cold, output_battery_bytes=len(output))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clock", required=True, type=Path)
    parser.add_argument("--clock-sha256", default=CLOCK_HASH)
    parser.add_argument("--volatile", type=Path)
    parser.add_argument("--scratch", required=True, type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without optimization to retain the checks.")
    roms = {"first_shift": FIRST / "release/undertaking.gbc", "clock": args.clock.resolve()}
    volatile = (args.volatile or roms["clock"].with_name("undertaking-volatile.gbc")).resolve()
    raw_clock, raw_volatile = roms["clock"].read_bytes(), volatile.read_bytes()
    assert len(raw_clock) == len(raw_volatile) == 2_097_152
    assert raw_clock[0x147:0x14A] == bytes((0x1B, 6, 2))
    assert raw_volatile[0x147:0x14A] == bytes((0x19, 6, 0))
    assert {i for i, pair in enumerate(zip(raw_clock, raw_volatile)) if pair[0] != pair[1]} <= {
        0x147, 0x149, 0x14D, 0x14E, 0x14F}
    assert digest(roms["first_shift"].read_bytes()) == FIRST_HASH
    assert digest(raw_clock) == args.clock_sha256
    binaries = {name: {"rom_sha256": digest(path.read_bytes()),
                       "symbols_sha256": digest(path.with_suffix(".noi").read_bytes())}
                for name, path in roms.items()}
    sources, starters = {}, {}
    for scenario, (file, expected_hash) in STARTERS.items():
        path = FIRST / file
        initial = path.read_bytes()
        assert digest(initial) == expected_hash
        sources[scenario] = dict(path=str(path.relative_to(REPO)), sha256=expected_hash,
                                 v7_slots=valid_slots(initial))
        starters[scenario] = initial

    with TemporaryDirectory(dir=args.scratch, prefix="pyboy-journals-") as temp:
        folder = Path(temp)
        volatile_rom = folder / "undertaking-volatile.gbc"
        copyfile(volatile, volatile_rom)
        copyfile(roms["clock"].with_suffix(".noi"), volatile_rom.with_suffix(".noi"))
        result = dict(verdict="pass", emulator=f"PyBoy {version('pyboy')}", hold_frames=4,
                      binaries=binaries, volatile_rom_sha256=digest(raw_volatile), fixtures=sources,
                      transfer=interchange(folder, roms, starters),
                      corrupted_newest=fallback(folder, roms, starters["crisis"]),
                      battery_replacement=battery_replacement(folder, roms, starters["spare"]),
                      volatile_replacement=volatile_replacement(folder, volatile_rom, starters["spare"]))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
