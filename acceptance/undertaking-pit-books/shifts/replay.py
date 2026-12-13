#!/usr/bin/env python3
"""Compare the archived R8 and candidate cartridge using a fresh pad route."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
ARCHIVE = ROOT / "acceptance/undertaking-survey/release/ce9aaf07/undertaking.gbc"
CANDIDATE = ROOT / "mine/build/campaign/undertaking.gbc"
sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "mine/campaign"))
from playtest import E, Run, digest


GOODS = ("Cinder", "Salt", "Ichor", "Glass", "Tonic", "Coil", "Seal")
LEDGER = ("tick", "till", "stock", "note", "gross", "cost", "fault", "units",
          "officer", "strength", "incident", "charge", "audit", "balance", "cargo", "sway")


def accounts(game, pit):
    # SDCC's packed SimState and SimMachine in mine/src/sim.h. We keep the
    # witnessed pit in the live engine when reading mine/terrain memory.
    assert game.r("active") == pit
    size = 11
    machines = game.sim + 36
    count = game.m[game.sim + 25]
    assert 0 < count <= 24
    drills = []
    for address in range(machines, machines + size * count, size):
        x, y, kind, hp, _, _, _, _, tier, _, connected = game.m[address:address + size]
        if kind in (1, 6):  # B_DRILL and B_HEAVY_DRILL in mine/src/world.h
            ore = game.m[game.s["_world_terrain_cells"] + 20 * (y + 1) + x]
            drills.append(dict(x=x, y=y, kind=kind, hp=hp, tier=tier, connected=connected, ore=ore))
    assert drills
    return dict(
        **{field: game.r(field) for field in ("turn", "where", "cash", "receipts", "expenses", "extracted")},
        pit=pit, product=GOODS[game.lease(pit, "product")],
        inventory={good: game.r("inventory", i) for i, good in enumerate(GOODS)},
        active_till=game.word(game.sim), drills=drills,
        live_reserve=sum(drill["ore"] for drill in drills
                         if drill["hp"] and drill["connected"] and drill["ore"] < 128),
        **{field: game.lease(pit, field) for field in ("fault", "due", "bag", "remitted", "cargo", "earned", "spent")},
        known={field: game.lease(pit, field, "known") for field in LEDGER},
        letter={field: game.lease(pit, field, "letter") for field in LEDGER},
    )


def review(game, state, candidate, order):
    lines = [" ".join(line.split()) for line in game.lines()]
    good, reserve = state["product"], state["known"]["stock"]
    held, till = state["inventory"][good], state["active_till"]
    if game.page in ("MINE", "SHIFT") and state["where"] == state["pit"]:
        assert state["live_reserve"] == reserve
        if candidate:
            assert lines[7] == f"Ore at drills {reserve} {good} held {held}", lines
            if game.page == "MINE":
                assert lines[9] == f"Mine works Pit till ${till}", lines
                expected = "Pit statement"
                if order:
                    sold, change = order
                    expected += f" Sold {sold} {good} {change:+d}"
                assert lines[14] == expected, lines
            elif order:
                sold, change = order
                assert lines[8] == f"3 shifts Sold {sold} ore {good} {change:+d}", lines
            else:
                assert lines[8] == "Samples arrive with reports.", lines
        elif game.page == "MINE":
            assert lines[7] == f"Pit ${till} {good} {reserve}", lines
        else:
            assert not lines[7] and lines[8] == "All holdings work each shift.", lines
    elif game.page == "REPORT" and game.u("leaf") == 0:
        known = state["known"]
        margin = known["gross"] - known["cost"]
        outcome = "Net" if margin >= 0 else "Loss"
        assert lines[1].endswith(f" Report {known['tick']}"), lines
        assert lines[2] == f"Now {state['turn']} Next mail {state['due']}", lines
        assert lines[4] == f"Pit till ${known['till']}", lines
        assert lines[5] == f"Ore under drills {reserve}", lines
        assert lines[6] == f"Sold {known['units']} Gross ${known['gross']}", lines
        assert lines[7] == f"Costs ${known['cost']} {outcome} ${abs(margin)}", lines
        assert lines[8] == (f"Warehouse now {held} {good}" if candidate else ""), lines
        assert lines[9] == (f"Brought {known['cargo']} {good}" if known["cargo"] else ""), lines
    elif game.page == "BAG":
        assert game.u("leaf") == 0
        for row, raw in enumerate(GOODS[:3], start=9):
            assert lines[row] == f"{raw} Held {state['inventory'][raw]}", lines


def check_numbers(state, turn, reserve, held, cash):
    assert (state["turn"], state["known"]["stock"], state["inventory"][state["product"]],
            state["cash"]) == (turn, reserve, held, cash), state


def replay(rom, out, candidate, ram):
    game = Run(out, ram=ram, rom=rom)
    checkpoints = {}
    # Preserve the two earlier display-only comparisons, including their
    # exact capture labels. Every later build must also show the receipts.
    old_links = json.loads((Path(__file__).resolve().parents[1]/"footprint/link.json").read_text())["links"]
    receipts = candidate and digest(rom) not in (old_links["first"]["rom"],old_links["scoped"]["rom"])

    def observe(label, pit=0, screenshot=True, order=None):
        game.check()
        state = accounts(game, pit)
        review(game, state, candidate, order if receipts else None)
        if screenshot:
            game.capture(label)
        checkpoints[label] = dict(frame=game.p.frame_count, page=game.page,
                                  lines=game.lines(), accounts=state)
        return state

    def warehouse(label, pit=0):
        game.desk()
        game.nav("BAG")
        return observe(label, pit)

    try:
        game.resume(0)
        assert game.r("seed") == 0x51a7 and game.lines()[5] == "Nine Bells"
        before = observe("restored", screenshot=False)
        check_numbers(before, 0, 46, 0, 0)
        assert before["product"] == "Ichor" and before["active_till"] == 56

        game.act("WAIT", 1)
        one = observe("one-mine", order=(3,1))
        check_numbers(one, 1, 43, 1, 36)
        assert one["extracted"] - before["extracted"] == one["known"]["units"] == 3
        assert one["known"]["tick"] == 1 and not one["due"] and one["known"]["cargo"] == 1
        game.nav("REPORT", 0)
        assert observe("one-statement") == one
        game.leaf(1)
        assert "Visit in person" in game.lines()
        assert observe("same-pit-visit-order") == one
        game.pick("OP_HERE", target="MINE")
        assert observe("same-pit-visit") == one
        assert warehouse("one-warehouse") == one

        game.desk()
        game.nav("SHIFT")
        assert observe("three-order-before", screenshot=False) == one
        game.act("WAIT", 3)
        three = observe("three-orders", order=(9,3))
        check_numbers(three, 4, 34, 4, 60)
        assert three["extracted"] - one["extracted"] == one["live_reserve"] - three["live_reserve"] == 9
        assert three["known"]["tick"] == 4 and not three["due"] and three["known"]["cargo"] == 1
        assert "House cash change    +$24" in game.lines()
        game.here()
        assert observe("three-mine") == three
        game.nav("REPORT", 0)
        assert observe("three-statement") == three
        assert warehouse("three-warehouse") == three

        game.travel(E["CITY"])
        game.desk()
        game.nav("TITLES")
        game.nav("REPORT", 0)
        pending = observe("mail-unsent-to-warehouse")
        check_numbers(pending, 5, 34, 4, 60)
        assert pending["known"] == three["known"] and pending["live_reserve"] == 31
        assert (pending["letter"]["tick"], pending["letter"]["stock"], pending["letter"]["cargo"],
                pending["due"], pending["bag"]) == (5, 31, 1, 1, 8)
        assert warehouse("mail-pending-warehouse") == pending
        game.desk()
        game.nav("TITLES")
        game.nav("REPORT", 0)
        game.shifts(1)
        delivered = observe("mail-delivered-statement")
        check_numbers(delivered, 6, 31, 5, 68)
        assert delivered["known"] == pending["letter"] and delivered["live_reserve"] == 28
        assert (delivered["letter"]["tick"], delivered["due"], delivered["bag"]) == (6, 2, 8)
        assert warehouse("mail-delivered-warehouse") == delivered
        game.desk()
        game.nav("TITLES")
        game.nav("REPORT", 0)
        game.shifts(1)
        waiting = observe("mail-countdown", screenshot=False)
        check_numbers(waiting, 7, 31, 5, 68)
        assert waiting["known"] == delivered["known"] and waiting["due"] == 1
        game.shifts(1)
        delivered_again = observe("mail-second-delivery", screenshot=False)
        check_numbers(delivered_again, 8, 28, 6, 76)
        assert delivered_again["known"] == delivered["letter"]
        game.shifts(1)

        game.travel(E["HOME_PIT"])
        home = observe("returned-to-pit")
        check_numbers(home, 10, 28, 6, 76)
        assert home["known"]["tick"] == 10 and not home["due"] and home["fault"] == E["RAID"]
        game.shifts(3)
        game.fix(0)
        for _ in range(3):
            game.shifts(3)
        last_ore = observe("last-ore", screenshot=False)
        check_numbers(last_ore, 22, 1, 15, 139)
        game.act("WAIT", 1)
        game.nav("REPORT", 0)
        last_cargo = observe("last-sample-statement")
        check_numbers(last_cargo, 23, 0, 16, 139)
        assert last_cargo["known"]["cargo"] == last_cargo["known"]["units"] == 1
        assert last_cargo["extracted"] - last_ore["extracted"] == 1
        game.back("MINE")
        game.act("WAIT", 1)
        dry = observe("dry-mine", order=(0,0))
        check_numbers(dry, 24, 0, 16, 139)
        assert dry["fault"] == E["DRY"] and dry["known"]["fault"] == E["DRY"] and dry["drills"][0]["ore"] == 0
        game.shifts(3)
        game.nav("REPORT", 0)
        dry_after = observe("dry-three-statement")
        check_numbers(dry_after, 27, 0, 16, 139)
        assert dry_after["known"]["tick"] == 27 and dry_after["extracted"] == dry["extracted"] == last_cargo["extracted"]
        assert not any(dry_after["known"][field] for field in ("units", "cargo", "gross", "cost"))
        assert warehouse("dry-warehouse") == dry_after

        game.travel(E["RED_PIT"])
        game.commission(E["RED_PIT"])
        cinder = observe("red-abbey-lease", 1, screenshot=False)
        check_numbers(cinder, 28, 67, 0, 86)
        assert cinder["product"] == "Cinder" and cinder["inventory"]["Ichor"] == 16
        game.act("WAIT", 1)
        cinder_one = observe("red-abbey-one-mine", 1, order=(3,1))
        check_numbers(cinder_one, 29, 64, 1, 97)
        assert cinder_one["inventory"]["Ichor"] == cinder["inventory"]["Ichor"]
        game.nav("REPORT", 1)
        assert observe("red-abbey-one-statement", 1) == cinder_one
        assert warehouse("red-abbey-warehouse", 1) == cinder_one
    finally:
        route, _ = game.stop()
    return route, checkpoints


def run(rom, out, candidate):
    assert rom.is_file() and rom.with_suffix(".noi").is_file(), rom
    with TemporaryDirectory() as temp:
        game = Run(Path(temp), rom=rom)
        try:
            game.launch()
            game.out = out
            out.mkdir(parents=True, exist_ok=True)
            game.save()
        finally:
            opening, ram = game.stop()
    assert len(ram) == 8192 and len(opening["journal_records"]) == 1
    assert opening["journal_records"][0]["turn"] == 0
    opening["captures"] = {"journal": opening["captures"]["journal"]}
    route, checkpoints = replay(rom, out, candidate, ram)
    result = dict(
        rom=rom.name, rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")),
        journal_sha256=sha256(ram).hexdigest(), opening=opening, route=route, checkpoints=checkpoints,
    )
    return result, ram


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, default=CANDIDATE)
    parser.add_argument("--out", type=Path, required=True, help="New evidence directory outside the signed comparison")
    args = parser.parse_args()
    assert args.out.resolve() != Path(__file__).resolve().parent, "Keep the signed comparison intact"
    assert version("pyboy") == "2.9.0"
    assert digest(ARCHIVE) == "ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68"
    assert digest(ARCHIVE.with_suffix(".noi")) == "da65523bcd73671ad5874bad55fba108fb59657d3074d273285a4c5dd3f03fbf"
    old, old_ram = run(ARCHIVE, args.out / "r8", False)
    new, new_ram = run(args.candidate.resolve(), args.out / "candidate", True)
    assert old_ram == new_ram
    for phase in ("opening", "route"):
        assert [key for _, key in old[phase]["pad"]] == [key for _, key in new[phase]["pad"]]
        assert [action[1:] for action in old[phase]["actions"]] == [action[1:] for action in new[phase]["actions"]]
    assert {label: entry["accounts"] for label, entry in old["checkpoints"].items()} == {
        label: entry["accounts"] for label, entry in new["checkpoints"].items()}
    (args.out / "nine-bells-shift-0.sav").write_bytes(new_ram)
    receipt = dict(verdict="pass", pyboy=version("pyboy"), seed="51A7", r8=old, candidate=new)
    (args.out / "receipt.json").write_text(json.dumps(receipt, indent=2) + "\n")
    print(f"PASS {len(new['checkpoints'])} account checkpoints, matching pad actions and signed SRAM")


if __name__ == "__main__":
    main()
