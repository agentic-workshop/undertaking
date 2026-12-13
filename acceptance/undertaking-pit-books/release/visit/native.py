#!/usr/bin/env python3
"""Cold-load the seven controller-earned journals and capture their routes."""

from argparse import ArgumentParser
from functools import partial
from importlib.util import module_from_spec, spec_from_file_location
from importlib.metadata import version
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "mine/campaign"))
from playtest import E, ROM, Run, TABLE, digest, journal_records

ROM_HASH = "6de07564ae20804f8bd833fcb6365c115cd89cf8a468b8da2c53501bc9b44c74"
TONIC_REPLAY = HERE.parents[1] / "orders/tonic/replay.py"
spec = spec_from_file_location("tonic_replay", TONIC_REPLAY)
tonic_replay = module_from_spec(spec)
spec.loader.exec_module(tonic_replay)


def close_tip(game, action, title, page):
    try:
        action()
    except AssertionError:
        # The notebook asks the player to close this card before continuing.
        assert title in game.lines() and any("Tips off" in line for line in game.lines())
        game.key("start", page)


def nine_bells(game):
    assert "Ore at drills 46  Ichor held 0" in game.lines()
    game.act("WAIT", 1)
    assert "Ore at drills 43  Ichor held 1" in game.lines()
    one = game.lines()[14]
    assert one == "Pit statement  Sold 3  Ichor +1", one
    game.capture("after-one")
    game.desk()
    game.nav("SHIFT")
    game.act("WAIT", 3)
    assert "Ore at drills 34  Ichor held 4" in game.lines()
    assert game.r("turn") == 4 and game.r("cash") == 60
    three = game.lines()[8]
    assert three == "3 shifts  Sold 9 ore  Ichor +3", three
    game.capture("after-three")
    game.save("signed")
    game.here()
    game.nav("REPORT", E["HOME_PIT"])
    lines = game.lines()
    assert lines[1] == "Open    Report   4" and lines[6] == "Sold   3    Gross   $15", lines
    assert lines[8:10] == ["Warehouse now    4 Ichor", "Brought   1 Ichor"], lines
    game.capture("last-shift-statement")
    return {"receipt_lines": {
        "after_one": one, "after_three": three, "dated_statement": [lines[i] for i in (1, 6, 8, 9)]
    }}


def red_abbey(game):
    game.nav("REPORT", E["RED_PIT"])
    assert "Ore under drills    38" in game.lines()
    assert "Warehouse now    7 Cinder" in game.lines()
    game.capture("red-statement")
    game.nav("TITLES")
    game.nav("REPORT", E["HOME_PIT"])
    assert "Warehouse now    14 Ichor" in game.lines()
    game.capture("home-statement")
    close_tip(game, lambda: game.travel(E["CITY"]), "Streets of Saint Orra", "TOWN")
    assert game.r("where") == E["CITY"] and game.r("turn") == 12
    game.capture("town")


def council(game):
    close_tip(game, lambda: game.district(6), "College studies", "LAB")
    game.act("STUDY")
    game.act("STUDY")
    assert game.r("research") == 2 and game.r("turn") == 24
    game.nav("MARKET")
    game.nav("GOOD", E["SEAL"])
    assert "Buy one    $53" in game.lines()
    game.act("BUY_GOOD", E["SEAL"])
    assert game.r("cash") == 676 and game.r("inventory", E["SEAL"]) == 1
    game.capture("seal-receipt")
    game.district(5)
    assert "Mines 2/2  Votes 2/3  Seal 1" in game.lines()
    game.capture("one-vote-blocked")
    game.district(0)
    game.fix(5)
    assert game.r("cash") == 669
    game.district(5)
    assert "Mines 2/2  Votes 3/3  Seal 1" in game.lines()
    game.capture("vote-restored")
    game.act("STAND")
    assert game.page == "WOKE" and game.r("victory") and game.r("cash") == 651
    game.capture("elected")


def tonic_orders(game, staffed):
    observations = tonic_replay.observe_orders(game, staffed)
    balances = tuple((observations[label]["accounts"]["cash"], observations[label]["accounts"]["ichor"])
                     for label in ("after-one", "after-three"))
    assert balances == (((558, 4), (567, 1)) if staffed else ((559, 5), (571, 5))), balances
    return {"order_observations": observations}


def mount_orra(game):
    close_tip(game, lambda: game.travel(E["PEAK"], "ascent"), "At the summit", "MOUNT")
    assert game.r("turn") == 25
    game.capture("summit")
    game.act("RITE", E["SEALED"])
    for step, ware in enumerate(("Glass", "Coil", "Seal"), start=1):
        assert any(f"Give 1 {ware}" in line for line in game.lines())
        game.capture(f"trial-{step}")
        game.act("ADVANCE", 0)
    assert game.r("ending") == E["SEALED"] and game.r("turn") == 27
    assert "THE WARDEN" in game.lines()
    game.capture("warden")


def full_register(game):
    game.overlay()
    cells = E["TOWN_SIZE"]
    printed = game.s["_album"] + TABLE["Album"]["printed"][0]
    edges = game.m[2, printed + cells:printed + 2 * cells]
    assert cells == 143 and sum(bool(edge & 16) for edge in edges) == 126
    game.capture("full-plan")
    game.overlay()

    game.district(5)
    assert "Mines 2/2  Votes 0/3  Seal 1" in game.lines()
    game.nav("VOTES")
    assert "Glassworks   2/5   Raid" in game.lines() and "Engine Hall   2/5   Raid" in game.lines()
    game.capture("votes-before")
    for ward in (0, 1, 2):
        game.district(ward)
        game.fix(ward + 5)
        game.act("CANVASS", ward)
        assert game.r("votes", ward) == 3 and not game.lease(ward + 5, "fault")
    game.district(5)
    assert "Mines 2/2  Votes 3/3  Seal 1" in game.lines()
    game.nav("VOTES")
    game.capture("votes-restored")
    game.back("COUNCIL")
    game.pick(E["OP_REVIEW"] + E["ACT_STAND"], 0, "CONFIRM")
    assert "Bond due   $36" in game.lines()
    game.capture("surety")
    game.pick("OP_ACCEPT", target="WOKE")
    assert game.r("victory") and (game.r("turn"), game.r("cash"), game.r("clock")) == (148, 1402, 9)
    game.capture("elected")


ROUTES = {
    "nine-bells": nine_bells, "red-abbey": red_abbey,
    "council": council, "physic-row-idle": partial(tonic_orders, staffed=False),
    "physic-row-at-work": partial(tonic_orders, staffed=True),
    "mount-orra": mount_orra, "full-register": full_register,
}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    rom = args.rom.resolve()
    assert digest(rom) == ROM_HASH
    assert version("pyboy") == "2.9.0"
    scenes = json.loads((HERE / "scenes.json").read_text())
    visits = {}
    for scene in scenes:
        turn, slug = scene["turn"], scene["slug"]
        source = ROOT / scene["save"]
        data = source.read_bytes()
        assert len(data) == 8192 and digest(source) == scene["save_sha256"]
        assert max(record["turn"] for record in journal_records(data)) == turn
        game = Run(args.out / slug, ram=data, rom=rom)
        try:
            game.resume(turn)
            assert game.r("seed") == 0x51a7 and game.r("cash") == scene["cash"]
            observations = ROUTES[slug](game)
        finally:
            run, signed = game.stop()
        source_hash = scene["save_sha256"]
        if turn == 0:
            assert len(signed) == 8192 and signed != data
            assert signed[:4096] == data[:4096]
            assert [record["turn"] for record in journal_records(signed)] == [0, 4]
            signed_path = args.out / slug / "signed.sav"
            signed_path.write_bytes(signed)
            run["signed_sha256"] = digest(signed_path)
        else:
            assert signed == data
        if observations:
            run.update(observations)
        visits[slug] = dict(run, source_sha256=source_hash)
        print(f"Pass {slug} at shift {turn}", flush=True)

    report = dict(rom_sha256=ROM_HASH, symbols_sha256=digest(rom.with_suffix(".noi")),
                  pyboy=version("pyboy"), visits=visits)
    (args.out / "native.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
