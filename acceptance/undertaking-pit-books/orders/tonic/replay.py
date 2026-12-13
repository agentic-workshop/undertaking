#!/usr/bin/env python3
"""Trace a negative Ichor receipt to a staffed Tonic order using the pad."""

from argparse import ArgumentParser
from importlib.metadata import version
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "mine/campaign"))
from playtest import E, ROM, Run, digest, journal_records

ROM_HASH = "6de07564ae20804f8bd833fcb6365c115cd89cf8a468b8da2c53501bc9b44c74"
SOURCE = ROOT / "acceptance/undertaking-balance/pad/visits/shift-22.sav"
SOURCE_HASH = "62f0921bf993cb28eb656bbee74f4dbc3bcdc2220b73399c8fe4dec656fb9fe7"
WARD = 1
PHYSIC = E["DISTRICT"] + WARD
FINCH = 1
NINE_BELLS = E["HOME_PIT"]
SALT, ICHOR, TONIC = (E[good] for good in ("SALT", "ICHOR", "TONIC"))


def accounts(game):
    inventory = [game.r("inventory", good) for good in range(E["GOODS"])]
    in_letter = game.lease(PHYSIC, "cargo", "letter") if game.lease(PHYSIC, "due") else 0
    return dict(
        **{field: game.r(field) for field in ("turn", "cash", "crafted", "extracted", "rng")},
        salt=inventory[SALT],
        ichor=inventory[ICHOR],
        tonic=inventory[TONIC],
        tonic_in_letter=in_letter,
        tonic_pending=game.lease(PHYSIC, "cargo"),
        ore_at_drills=game.lease(NINE_BELLS, "stock", "known"),
        ore_sold_last_shift=game.lease(NINE_BELLS, "units", "known"),
        mine_fault=game.lease(NINE_BELLS, "fault"),
        workshop_fault=game.lease(PHYSIC, "fault"),
        workshop_officer=game.lease(PHYSIC, "officer"),
        workshop_order=game.lease(PHYSIC, "autonomous"),
    )


def finish(game):
    run, battery = game.stop()
    tape = ["frame\tbutton", *[f"{frame}\t{button}" for frame, button in run.pop("pad")]]
    (game.out / "pad.tsv").write_text("\n".join(tape) + "\n")
    return run, battery


def prepare(game):
    game.resume(22)
    assert game.r("where") == E["CITY"] and game.r("cash") == 722
    assert game.lease(NINE_BELLS, "fault") == E["DRY"]
    assert game.lease(PHYSIC, "owned") and not game.lease(PHYSIC, "fault")
    assert not any(game.r("inventory", good) for good in (SALT, ICHOR, TONIC))
    game.key("start", "GUIDE")
    game.leaf(1)
    game.nav("TUTOR")
    game.pick("OP_TUTOR", 0, "TUTOR")  # Pause the optional pop-up tips.
    game.back("GUIDE")
    game.back("TOWN")

    game.district(4)
    for good in (SALT, ICHOR):
        game.nav("GOOD", good)
        for _ in range(5):
            game.act("BUY_GOOD", good)
        game.back("MARKET")

    game.recruit(FINCH, PHYSIC)
    game.district(WARD)
    game.nav("UPKEEP", PHYSIC)
    game.act("UPGRADE", PHYSIC)
    game.act("GUARD", PHYSIC)
    game.back("WARD")
    game.nav("MILL", WARD)
    assert game.lines()[10:14] == ["Physic Row", "Use 1 Salt    Held   5",
                                  "Use 1 Ichor    Held   5", "Yield 1 Tonic   Held 0"]
    game.capture("recipe")
    game.act("AUTOMATE", WARD)
    assert game.lines()[12:14] == ["Steward   Miss Finch", "Stop standing order"]
    game.capture("standing-order")
    game.nav("POST", PHYSIC)
    game.act("ASSIGN", PHYSIC * 8)  # Leave the order idle during the ride.
    assert game.r("turn") == 22 and not game.lease(PHYSIC, "officer")
    game.travel(NINE_BELLS)
    game.save("signed")
    return check_start(game, staffed=False)


def check_start(game, staffed):
    game.check("MINE")
    assert game.r("where") == game.r("active") == NINE_BELLS
    assert game.r("seed") == 0x51A7 and game.lines()[5] == "Nine Bells"
    assert game.lines()[7:9] == ["Ore at drills 0  Ichor held 5", "Seam dry    Inez Shaw"]
    state = accounts(game)
    assert state["turn"] == 23 and state["cash"] == 541
    assert state["salt"] == state["ichor"] == 5
    assert not state["crafted"] and not state["tonic"]
    assert state["workshop_order"] == 1 and not state["workshop_fault"]
    assert state["workshop_officer"] == (FINCH + 1 if staffed else 0)
    return state


def appoint(game):
    game.desk()
    game.nav("OFFICERS")
    game.nav("OFFICER", FINCH)
    game.nav("WATCH", FINCH)
    game.act("ASSIGN", PHYSIC * 8 + FINCH + 1)
    assert game.lines()[13] == "Physic Row"
    game.capture("appointed")
    game.here()


def observe_orders(game, staffed):
    first = check_start(game, staffed)
    observations = {"before": dict(accounts=first, lines=game.lines())}
    for count, label in ((1, "after-one"), (3, "after-three")):
        if count == 3:
            game.desk()
            game.nav("SHIFT")
        prior = accounts(game)
        game.act("WAIT", count)
        state = accounts(game)
        change = -count if staffed else 0
        assert state["turn"] - prior["turn"] == count
        assert state["salt"] - prior["salt"] == state["ichor"] - prior["ichor"] == change
        assert state["crafted"] - prior["crafted"] == -change
        assert state["extracted"] == prior["extracted"] == 160
        assert not state["ore_at_drills"] and not state["ore_sold_last_shift"]
        assert state["mine_fault"] == E["DRY"] and not state["workshop_fault"]
        lines = game.lines()
        receipt = (f"Pit statement  Sold 0  Ichor {change:+d}" if count == 1 else
                   f"3 shifts  Sold 0 ore  Ichor {change:+d}")
        assert lines[14 if count == 1 else 8] == receipt, lines
        assert lines[7] == f"Ore at drills 0  Ichor held {state['ichor']}"
        game.capture(label)
        observations[label] = dict(accounts=state, receipt=receipt, lines=lines)

    state = observations["after-three"]["accounts"]
    assert state["tonic"] + state["tonic_in_letter"] + state["tonic_pending"] == state["crafted"]
    assert (state["tonic"], state["tonic_in_letter"], state["tonic_pending"]) == (
        (1, 2, 1) if staffed else (0, 0, 0)
    )
    game.desk()
    game.nav("BAG")
    assert game.lines()[10:12] == [f"Salt    Held {state['salt']}", f"Ichor    Held {state['ichor']}"]
    game.capture("warehouse-raw")
    game.leaf(1)
    assert game.lines()[10] == f"Tonic    Held {state['tonic']}"
    game.capture("warehouse-products")
    game.desk()
    game.nav("TITLES")
    game.nav("REPORT", PHYSIC)
    assert game.lines()[7] == f"Made   {int(staffed)} Tonic"
    game.capture("physic-row-report")
    return observations


def replay(out, rom):
    source_data = SOURCE.read_bytes()
    assert len(source_data) == 8192 and digest(SOURCE) == SOURCE_HASH
    assert max(record["turn"] for record in journal_records(source_data)) == 22
    assert digest(rom) == ROM_HASH and version("pyboy") == "2.9.0"

    game = Run(out / "prepare", ram=source_data, rom=rom)
    try:
        before = prepare(game)
    finally:
        preparation, shared = finish(game)
    assert sorted(record["turn"] for record in journal_records(shared)) == [22, 23]
    shared_file = out / "shift-23.sav"
    shared_file.write_bytes(shared)

    game = Run(out / "appoint", ram=shared_file.read_bytes(), rom=rom)
    try:
        game.resume(23)
        assert check_start(game, staffed=False) == before
        appoint(game)
        ready = check_start(game, staffed=True)
        assert ready == dict(before, workshop_officer=FINCH + 1)
        game.save("signed")
    finally:
        appointment, enabled = finish(game)
    assert [record["turn"] for record in journal_records(enabled)] == [23, 23]
    assert enabled != shared
    enabled_file = out / "shift-23-staffed.sav"
    enabled_file.write_bytes(enabled)

    visits = {}
    for staffed, name, path, expected in (
        (False, "unstaffed", shared_file, before),
        (True, "staffed", enabled_file, ready),
    ):
        battery = path.read_bytes()
        assert len(battery) == 8192
        game = Run(out / name, ram=battery, rom=rom)
        try:
            game.resume(23)
            assert check_start(game, staffed) == expected
            observations = observe_orders(game, staffed)
        finally:
            run, after = finish(game)
        assert after == battery
        visits[name] = dict(run=run, save_sha256=digest(path), observations=observations)

    for checkpoint, expected_difference in (("after-one", 1), ("after-three", 4)):
        active = visits["staffed"]["observations"][checkpoint]["accounts"]
        idle = visits["unstaffed"]["observations"][checkpoint]["accounts"]
        assert idle["cash"] - active["cash"] == expected_difference
        assert active["rng"] == idle["rng"]
    report = dict(
        rom_sha256=ROM_HASH, symbols_sha256=digest(rom.with_suffix(".noi")),
        source_sha256=SOURCE_HASH, pyboy=version("pyboy"),
        preparation=preparation, appointment=appointment, visits=visits,
    )
    (out / "evidence.json").write_text(json.dumps(report, indent=2) + "\n")
    print("Pass: dry Nine Bells, one and three shifts with a staffed and an unstaffed Tonic order.")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--rom", default=ROM, type=Path)
    args = parser.parse_args()
    replay(args.out, args.rom.resolve())
