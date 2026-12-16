#!/usr/bin/env python3
"""Qualify The Six Coats travel, Exchange lookup, and evidence on the cartridge."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
JOURNAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/back-from-town.sav"
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parents[1] / "audit/routes"), str(ROOT / "mine/campaign")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, TABLE, Run
from sweep import press, read_state

CASE = 0
WELL_CELL = 58
EXCHANGE_CELL = 71
SALT = E["SALT"]
REVIEW = E["OP_REVIEW"] + E["ACT_CASE"]
TRAVEL = E["OP_ACTION"] + E["ACT_TRAVEL"]
BUY = E["OP_ACTION"] + E["ACT_BUY_GOOD"]
DOVE = "Dove Relay"
IRON = "Iron Depot"
ORRA = "Saint Orra"
ASH = "Ash Chapel"
FIRST = "Take Corda's crossing"
SECOND = "Salt the ticket stubs"
THIRD = "Hear the six widows"


def digest(data):
    return sha256(data).hexdigest()


def account(game):
    hours = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    quarter = game.read("Hours", hours, "quarter")
    return {
        "where": game.r("where"),
        "travelling": game.r("travelling"),
        "shift": game.r("turn"),
        "quarter": quarter,
        "quarters_elapsed": 4 * game.r("turn") + quarter,
        "cash": game.r("cash"),
        "expenses": game.r("expenses"),
        "receipts": game.r("receipts"),
        "salt": game.r("inventory", SALT),
        "salt_stock": game.r("supply", SALT),
        "case_progress": game.read("Hours", hours, "cases", CASE),
    }


def text(game, *expected):
    lines = [" ".join(line.replace("\ufffd", "").split()) for line in game.lines()]
    for phrase in expected:
        assert any(phrase in line for line in lines), (phrase, game.dump())


def tap(game, button, page):
    game.buttons.append((game.p.frame_count, button))
    press(game, button)
    game.check(page)


def select(game, action, ref, page):
    game.highlight(action, ref)
    tap(game, "a", page)


def capture(game, report, key):
    game.advance(3)
    game.capture(key)
    report["witnesses"][key] = {
        "file": key + ".png",
        **game.captures[key],
        "screen": read_state(game),
        "account": account(game),
    }


def open_well_case(game, here=False):
    game.desk()
    game.tab(0)
    game.nav("TOWN")
    game.point(WELL_CELL, True)
    if here:
        tap(game, "a", "HOURS_RECEIPT")
        select(game, "PG_HOURS_RECEIPT", 1, "HOURS_RECEIPT")
        text(game, "The Six Coats")
    else:
        tap(game, "a", "CLAUSE")
        text(game, "Away from Saint Orra")
        select(game, "PG_CASES", None, "CASES")
    select(game, "PG_CASE", CASE, "CASE")


def depart(game, place, destination, page):
    node = game.r("posts", place)
    before = account(game)
    game.check("RIDE")
    assert game.u("ref") == node, game.dump()
    text(game, destination, "No fare", "Set out")
    select(game, TRAVEL, node, page)
    after = account(game)
    assert after["where"] == place and not after["travelling"], (before, after)
    assert after["shift"] > before["shift"], (before, after)
    for key in ("case_progress", "salt", "expenses"):
        assert after[key] == before[key], (key, before, after)
    return {"before": before, "after": after}


def case_route(game, report, key, place, destination, evidence):
    node = game.r("posts", place)
    before = account(game)
    text(game, "Route to " + destination)
    select(game, "PG_RIDE", node, "RIDE")
    assert account(game) == before
    capture(game, report, key + "-quote")
    report["assertions"][key + "-no-fare-or-evidence-on-travel"] = depart(
        game, place, destination, "CASE")
    assert game.u("ref") == CASE and game.u("leaf") == 0, game.dump()
    assert game.find("PG_RIDE", node) is None
    text(game, "Here " + destination, evidence)
    capture(game, report, key + "-arrived-file")


def confirm_payment(game, before, outlay, salt_change, progress_change):
    after = account(game)
    assert after["where"] == before["where"] and not after["travelling"]
    assert after["expenses"] - before["expenses"] == outlay, (before, after)
    assert after["cash"] - before["cash"] == after["receipts"] - before["receipts"] - outlay
    assert after["quarters_elapsed"] == before["quarters_elapsed"] + 1, (before, after)
    assert after["salt"] == before["salt"] + salt_change, (before, after)
    assert after["case_progress"] == before["case_progress"] + progress_change, (before, after)
    return after


def sign_case(game, report, key, step, label, cost, salt_cost, verdict, next_lead):
    select(game, REVIEW, CASE | (step << 5), "CONFIRM")
    text(game, label, "Ready to sign", f"Due ${cost}")
    before = account(game)
    select(game, "OP_ACCEPT", None, "NEWS")
    after = confirm_payment(game, before, cost, -salt_cost, 1)
    assert game.r("act_cost") == cost and game.r("act_value") == salt_cost
    text(game, label, verdict)
    capture(game, report, key + "-receipt")
    if step == 0:
        select(game, "PG_CASE", CASE, "CASE")
    else:
        tap(game, "b", "CASE")
    text(game, verdict, next_lead)
    assert game.find(REVIEW, CASE | step << 5) is None
    assert game.find(REVIEW, CASE | (step + 1) << 5) is not None
    assert account(game) == after
    capture(game, report, key + "-next-lead")
    report["assertions"][key + "-signed-once"] = {"before": before, "after": after}


def salt_detour(game, report):
    select(game, REVIEW, CASE | (1 << 5), "CONFIRM")
    text(game, SECOND, "At Iron Depot", "Find Salt at Exchange", "Missing from your stores")
    assert game.find("OP_ACCEPT") is None
    capture(game, report, "07-iron-salt-required")
    before = account(game)
    assert before["salt"] == 0
    select(game, "PG_GOOD", SALT, "GOOD")
    assert game.u("ref") == SALT and game.find(BUY, SALT) is None
    text(game, "Salt", "Held 0", "Review ride to Saint Orra")
    capture(game, report, "08-remote-salt-counter")
    tap(game, "b", "CONFIRM")
    assert (game.u("code"), game.u("arg")) == (E["ACT_CASE"], CASE | (1 << 5))
    assert game.u("cursor") == game.find("PG_GOOD", SALT)
    text(game, SECOND, "Find Salt at Exchange", "Missing from your stores")
    assert account(game) == before
    capture(game, report, "09-back-to-salt-review")
    report["assertions"]["salt-shortcut-and-back-unchanged"] = before

    select(game, "PG_GOOD", SALT, "GOOD")
    select(game, "OP_TOWN", 0, "RIDE")
    report["assertions"]["saint-orra-no-fare-or-evidence-on-travel"] = depart(
        game, E["CITY"], ORRA, "TOWN")
    assert game.u("city") == EXCHANGE_CELL
    tap(game, "a", "CLAUSE")
    select(game, "PG_MARKET", None, "MARKET")
    select(game, "PG_GOOD", SALT, "GOOD")
    before = account(game)
    text(game, "Buy lot. First unit", "Held 0")
    select(game, BUY, SALT, "GOOD")
    assert game.u("mark") == 1 and account(game) == before
    text(game, "House pays", "Quantity")
    quote = game.lines()
    price_line = next(line for line in quote if line.startswith("House pays"))
    cost = int(price_line.split("$", 1)[1].split()[0])
    capture(game, report, "10-local-salt-quote")
    tap(game, "b", "GOOD")
    assert game.u("mark") == 0 and account(game) == before
    select(game, BUY, SALT, "GOOD")
    tap(game, "a", "GOOD")
    assert game.u("mark") == (128 | 1)
    after = confirm_payment(game, before, cost, 1, 0)
    assert after["salt_stock"] == before["salt_stock"] - 1
    assert game.r("act_good") == SALT and game.r("act_cost") == cost
    capture(game, report, "11-local-salt-receipt")
    tap(game, "b", "GOOD")
    assert game.u("mark") == 0 and account(game) == after
    report["assertions"]["one-salt-lot-signed-once"] = {"before": before, "after": after}


def qualify(game, report):
    tap(game, "start", "RESUME")
    tap(game, "a", "MINE")
    start = account(game)
    assert start["salt"] == start["case_progress"] == 0
    open_well_case(game)
    select(game, REVIEW, CASE, "CONFIRM")
    text(game, FIRST, "Route to Dove Relay")
    assert game.find("OP_ACCEPT") is None
    case_route(game, report, "01-dove", E["RELAY"], DOVE, FIRST)

    arrived = account(game)
    tap(game, "b", "LAND")
    assert game.u("ref") == E["RELAY"] and account(game) == arrived
    text(game, DOVE)
    capture(game, report, "02-dove-back-at-destination")
    report["assertions"]["dove-back-to-arrival-unchanged"] = arrived

    open_well_case(game)
    sign_case(game, report, "03-corda", 0, FIRST, 2, 0, "First testimony", SECOND)
    case_route(game, report, "05-iron-first", E["DEPOT_YARD"], IRON, SECOND)
    salt_detour(game, report)
    open_well_case(game, here=True)
    case_route(game, report, "12-iron-return", E["DEPOT_YARD"], IRON, SECOND)
    sign_case(game, report, "13-stubs", 1, SECOND, 3, 1, "Evidence taken", THIRD)

    case_route(game, report, "15-ash", E["CHAPEL"], ASH, THIRD)
    finish = account(game)
    tap(game, "b", "CHAPEL")
    assert account(game) == finish
    text(game, ASH.upper())
    capture(game, report, "16-ash-back-at-destination")
    report["assertions"]["ash-back-to-arrival-unchanged"] = finish
    report["assertions"]["route-totals"] = {"before": start, "after": finish}
    assert finish["case_progress"] == 2 and finish["salt"] == 0
    salt_lot = report["assertions"]["one-salt-lot-signed-once"]
    salt_price = salt_lot["after"]["expenses"] - salt_lot["before"]["expenses"]
    assert finish["expenses"] - start["expenses"] == 2 + salt_price + 3


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    if not (args.rom.is_file() and args.rom.with_suffix(".noi").is_file()):
        parser.error("Supply the linked ROM with adjacent .noi symbols")
    battery = JOURNAL.read_bytes()
    args.out.mkdir(parents=True, exist_ok=True)
    report = {
        "rom_sha256": digest(args.rom.read_bytes()),
        "checkpoint": str(JOURNAL.relative_to(ROOT)),
        "journal_sha256": digest(battery),
        "pyboy": version("pyboy"),
        "assertions": {},
        "witnesses": {},
        "verdict": "fail",
        "passed": False,
    }
    game = Run(args.out, battery, rom=args.rom)
    try:
        qualify(game, report)
        report.update(verdict="pass", passed=True)
    except (AssertionError, RuntimeError) as error:
        report["failure"] = str(error) or game.dump()
        raise
    finally:
        game.p.stop(save=False)
        report["pad"] = game.buttons
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"PASS The Six Coats travel and evidence with {len(report['witnesses'])} native captures")


if __name__ == "__main__":
    main()
