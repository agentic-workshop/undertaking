#!/usr/bin/env python3
"""Replay the Nine Bells hire, office, working post and shift-closing patrol."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, TABLE, Run

CHECKPOINT = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav"
MINE = 0
ELSA_CANDIDATE = 14
ELSA_SLOT = 1
ELSA_SEAT = ELSA_SLOT + 1
PIT_SHEET = E["SHEET_SITE"] + MINE
ELSA_SHEET = E["SHEET_PERSON"] + ELSA_SLOT


def digest(data):
    return sha256(data).hexdigest()


def norm(line):
    return " ".join(line.replace("[i]", "").replace("\ufffd", "").split())


def expect(game, *rows):
    lines = [norm(line) for line in game.lines()]
    assert all(row in lines for row in rows), (rows, game.dump())


def choices(game):
    lines = game.lines()
    return [norm(lines[game.u("row", index)]) for index in range(len(game.options()))]


def choice(game, label, destination):
    labels = choices(game)
    assert labels.count(label) == 1, (label, labels, game.dump())
    op, arg = game.options()[labels.index(label)]
    game.pick(op, arg, destination)


def review(game, action, arg):
    game.pick(E["OP_REVIEW"] + E[f"ACT_{action}"], arg, "CONFIRM")
    assert (game.u("code"), game.u("arg")) == (E[f"ACT_{action}"], arg), game.dump()


def sign(game):
    game.pick("OP_ACCEPT", 0, "NEWS")


def selection(game):
    return game.page, game.u("ref"), game.u("tab"), game.u("leaf"), game.u("cursor"), choices(game)


def balance(game):
    hours = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    return game.r("turn"), game.read("Hours", hours, "quarter"), game.r("cash")


def office(game):
    hours = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    return game.read("Hours", hours, "office", 0)


def hire_and_appoint(game, observed):
    game.key("a", "RESUME")
    game.pick("OP_LOAD", target="MINE")
    assert balance(game) == (2, 0, 27), game.dump()
    assert game.lease(MINE, "officer") == 1 and office(game) == 0, game.dump()

    game.desk()
    game.tab(1)
    game.nav("CANDIDATES", 0)
    game.nav("CANDIDATE", ELSA_CANDIDATE)
    review(game, "RECRUIT", ELSA_CANDIDATE)
    expect(game, "Elsa Brunn", "Fee $12", "House cash $27")
    sign(game)
    expect(game, "Retainer $12", "House $15", "Mine No working post")
    assert choices(game) == ["Choose a working post", "Choose a House office", "Close record"], game.dump()
    assert balance(game) == (2, 1, 15) and game.agent(ELSA_SLOT, "hired"), game.dump()
    game.capture("elsa-retainer-both-appointment-routes")
    observed["hire"] = {"officer": "Elsa Brunn", "fee": 12, "choices": choices(game)}

    game.highlight("PG_WATCH", ELSA_SLOT)
    receipt = selection(game)
    game.key("a", "WATCH")
    review(game, "ASSIGN", ELSA_SEAT)
    expect(game, "Nine Bells", "Current Inez Shaw", "Appoint Elsa Brunn", "Repair authority 4")
    game.capture("unsigned-working-post-without-office")
    game.back("WATCH")
    game.back("NEWS")
    assert selection(game) == receipt and balance(game) == (2, 1, 15), game.dump()

    choice(game, "Choose a House office", "OFFICE")
    review(game, "OFFICE", ELSA_SEAT)
    expect(game, "Master of Works", "Mine and rail authority +1.", "Working posts stay in force.", "No fee is due.")
    game.capture("unsigned-master-of-works")
    sign(game)
    expect(game, "Office granted", "Elsa Brunn")
    assert office(game) == ELSA_SEAT and game.lease(MINE, "officer") == 1, game.dump()
    assert balance(game) == (2, 2, 15), game.dump()
    game.capture("master-of-works-granted")
    observed["office"] = {"name": "Master of Works", "fee": 0, "working_steward": "Inez Shaw"}

    game.desk()
    game.tab(1)
    game.nav("OFFICERS", 0)
    game.nav("OFFICER", ELSA_SLOT)
    expect(game, "Mine No working post", "Master of Works")
    game.nav("SHEET", ELSA_SHEET)
    expect(game, "No working post", "Master of Works")
    game.capture("personnel-office-without-working-post")
    game.tab(3)
    choice(game, "Choose a working post", "WATCH")
    review(game, "ASSIGN", ELSA_SEAT)
    expect(game, "Nine Bells", "Current Inez Shaw", "Appoint Elsa Brunn", "Repair authority 5", "$0 Quiet 58 to 58 in 64")
    game.capture("unsigned-nine-bells-with-works-authority")
    sign(game)
    expect(game, "Steward Elsa Brunn")
    assert office(game) == game.lease(MINE, "officer") == ELSA_SEAT, game.dump()
    assert balance(game) == (2, 3, 15), game.dump()
    game.capture("nine-bells-steward-assigned")
    observed["working_post"] = {"holding": "Nine Bells", "steward": "Elsa Brunn", "authority": 5, "office_retained": True}


def risk_and_patrol(game, observed):
    game.pick("PG_RISK", MINE, "HOURS_REVIEW")
    game.back("RISK")
    expect(game, "Patrols left 0 Quiet 58 in 64", "Wilds Rare", "Crime Rare")
    game.capture("forecast-before-patrol")
    game.key("a", "RISK")
    choice(game, "Wilds Rare", "MANUAL")
    assert "patrol" in " ".join(game.lines()).lower(), game.dump()
    game.capture("wilds-patrol-definition")
    game.back("RISK")
    game.back("RISK")

    forecast = selection(game)
    before = balance(game)
    game.desk()
    game.nav("TITLES", 0)
    game.nav("REPORT", MINE)
    game.tab(1)
    game.highlight("PG_RISK", MINE)
    assert choices(game)[game.u("cursor")] == "Compare risks and cover", game.dump()
    statement = selection(game)
    game.key("a", "RISK")
    expect(game, "Patrols left 0 Quiet 58 in 64")
    game.back("REPORT")
    assert selection(game) == statement, game.dump()
    game.capture("core-holding-statement-selection-restored")
    game.back("TITLES")
    game.back("DESK")
    game.back("RISK")
    assert selection(game) == forecast and balance(game) == before, game.dump()

    game.tab(1)
    game.nav("UPKEEP", MINE)
    game.tab(1)
    assert "Hire patrol $12" in choices(game), game.dump()
    review(game, "GUARD", MINE)
    expect(game, "House $15", "Patrol for two checks $12", "Wilds 3 to 0", "Crime 3 to 0",
           "Quiet 58 to 64 in 64", "Covers quiet checks too.", "Signing ends this shift.")
    game.capture("shift-closing-patrol-review")
    before_turn, before_quarter, before_cash = balance(game)
    assert before_quarter == 3 and game.lease(MINE, "patrol") == 0, game.dump()
    sign(game)
    turn, quarter, cash = balance(game)
    assert (turn, quarter, game.lease(MINE, "patrol")) == (before_turn + 1, 0, 2), game.dump()
    game.capture("shift-closing-patrol-receipt")

    quoted = 12
    receipt = {"before": before_cash, "paid": quoted, "remaining": before_cash - quoted,
               "other_activity": cash - (before_cash - quoted), "now": cash}
    assert receipt == {"before": 15, "paid": 12, "remaining": 3, "other_activity": 19, "now": 22}, receipt
    observed["patrol"] = {"checks": 2, "ended_shift": before_turn, "receipt": receipt,
                          "receipt_text": [norm(line) for line in game.lines() if line]}
    expect(game, "House before $15", "House paid $12", "After payment $3",
           "Other shift cash +$19", "House now $22", "Grade 0", "Patrols left 2")
    game.nav("RISK", MINE)
    game.tab(0)
    expect(game, "Patrols left 2 Quiet 64 in 64", "Wilds Unheard of", "Crime Unheard of")
    game.capture("new-forecast-two-patrols")

    game.tab(1)
    game.nav("UPKEEP", MINE)
    game.tab(1)
    game.nav("SHEET", PIT_SHEET)
    expect(game, "Nine Bells", "Mine lease", "Steward Elsa Brunn")
    game.capture("mine-sheet-from-local-service-and-patrols")
    game.nav("SHEET", ELSA_SHEET)
    game.tab(0)
    expect(game, "Elsa Brunn", "Personnel sheet", "Nine Bells", "Master of Works", "Authority at post 5")
    game.capture("personnel-sheet-from-mine-steward-link")
    game.desk()
    game.tab(1)
    game.nav("OFFICERS", 0)
    game.nav("OFFICER", ELSA_SLOT)
    game.nav("SHEET", ELSA_SHEET)
    game.tab(0)
    expect(game, "Elsa Brunn", "Personnel sheet", "Nine Bells", "Master of Works", "Authority at post 5")
    game.highlight("PG_SHEET", PIT_SHEET)
    person = selection(game)
    game.key("a", "SHEET")
    game.back("SHEET")
    assert selection(game) == person, game.dump()
    game.capture("personnel-mine-link-selection-restored")
    observed["returns"] = ["Core holding statement", "forecast after closing Core", "personnel Nine Bells link"]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    if not __debug__ or not symbols.is_file():
        parser.error("Enable Python assertions and supply the ROM's adjacent .noi file")
    ram = CHECKPOINT.read_bytes()
    game = Run(args.out, ram, rom=rom)
    report = {"kind": "native controller", "rom_sha256": digest(rom.read_bytes()),
              "symbols_sha256": digest(symbols.read_bytes()), "pyboy": version("pyboy"),
              "checkpoint": CHECKPOINT.relative_to(ROOT).as_posix(),
              "checkpoint_sha256": digest(ram), "observed": {}}
    try:
        hire_and_appoint(game, report["observed"])
        risk_and_patrol(game, report["observed"])
        report["passed"] = True
    except AssertionError as error:
        report.update(passed=False, failure=str(error) or repr(game.dump()))
        game.p.screen.image.save(args.out / "failure.png")
    finally:
        report.update(captures=game.captures, buttons=game.buttons)
        game.p.stop(save=False)
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    if not report["passed"]:
        print(report["failure"])
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
