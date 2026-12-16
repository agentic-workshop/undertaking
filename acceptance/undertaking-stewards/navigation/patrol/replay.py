#!/usr/bin/env python3
"""Exercise patrol hire and paired permanent works through the native controller."""

from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, SIZE, TABLE, Run, intro

LESSONS = ROOT / "acceptance/undertaking-first-shift/lessons"
MINE, ABBEY, DEPOT, WARD, CITY = (E[key] for key in
    ("HOME_PIT", "RED_PIT", "DEPOT_YARD", "DISTRICT", "CITY"))
HAZARDS = ("Darkness", "Wilds", "Politics", "Crime")
WORKS = (
    ("continuation/checkpoints/51A7-shift-16-bakehouse.sav", MINE,
     (("Shaft lamp rail", 22), ("Iron shaft grille", 24),
      ("Wage court", 16), ("Pay chest vault", 18))),
    ("continuation/checkpoints/51A7-shift-19-city-funds.sav", DEPOT,
     (("Stone oratory", 20), ("Palisade", 24),
      ("Public tariff board", 18), ("Bonded storehouse", 22))),
    ("continuation/checkpoints/51A7-shift-22-first-vote.sav", WARD,
     (("White lamp gallery", 20), ("Iron boundary rail", 18),
      ("Parish hearing room", 24), ("Counting room safe", 22))),
)
HIRE = "Hire patrol $12"
SERVICE_ROUTE = "Right for patrols & works"


def digest(data):
    return sha256(data).hexdigest()


def normal(line):
    return " ".join(line.replace("[i]", "").replace("\ufffd", "").split())


def expect(game, *rows):
    lines = [normal(line) for line in game.lines()]
    assert all(row in lines for row in rows), (rows, game.dump())


def expect_caption(game, text):
    # The list's visible subtitle is set by the compositor in the print cache.
    start = game.s["_album"] + TABLE["Album"]["printed"][0]
    assert text.encode("ascii") + b"\0" in bytes(game.m[start:start + 400]), (text, game.dump())


def choices(game):
    return [normal(game.lines()[game.u("row", i)]) for i in range(len(game.options()))]


def choice(game, label, destination):
    labels = choices(game)
    assert labels.count(label) == 1, (label, labels, game.dump())
    op, arg = game.options()[labels.index(label)]
    game.pick(op, arg, destination)


def expect_code(game, action, arg):
    assert (game.u("code"), game.u("arg")) == (E[f"ACT_{action}"], arg), game.dump()


def selection(game):
    return game.page, game.u("ref"), game.u("tab"), game.u("leaf"), game.u("cursor"), choices(game)


def hours(game, name, index=0):
    base = game.s["_realm"] + TABLE["Realm"]["hours"][0]
    return game.read("Hours", base, name, index)


def balance(game):
    return game.r("turn"), hours(game, "quarter"), game.r("cash")


def status(game, holding):
    return (*balance(game), game.lease(holding, "patrol"),
            game.lease(holding, "spent"), hours(game, "security", holding))


def risk_from_mine(game, holding):
    game.pick("PG_UPKEEP", holding)
    game.check_map_destination("UPKEEP")
    game.tab(0)
    expect_caption(game, SERVICE_ROUTE)
    choice(game, "Forecast and patrols", None)
    game.check_map_destination("RISK")
    game.tab(0)


def risk_from_holdings(game, holding):
    game.desk()
    game.tab(0)
    game.nav("TITLES", 0)
    game.tab(int(holding >= WARD))
    game.nav("REPORT", holding)
    if holding < E["PITS"]:
        game.tab(1)
    else:
        game.nav("SHEET", E["SHEET_SITE"] + holding)
    game.highlight("PG_RISK", holding)
    origin = selection(game)
    game.key("a")
    game.check_map_destination("RISK")
    game.tab(0)
    return origin


def protection_cancel(game, holding):
    game.pick("PG_UPKEEP", holding)
    game.check_map_destination("UPKEEP")
    game.tab(0)
    expect_caption(game, SERVICE_ROUTE)
    game.capture("service-forecast-and-patrols")
    game.tab(1)
    game.highlight(E["OP_REVIEW"] + E["ACT_GUARD"], holding)
    origin = selection(game)
    prior = status(game, holding)
    choice(game, HIRE, "CONFIRM")
    expect_code(game, "GUARD", holding)
    expect(game, "Patrol for two checks $12", "Covers quiet checks too.")
    game.back("UPKEEP")
    assert selection(game) == origin and status(game, holding) == prior, game.dump()
    game.capture("mine-protection-hire-cancel-restored")


def glossary(game):
    game.pick("OP_READ", 0, "RISK")
    for link, title, phrases in (
        ("With patrol", "Patrol", ("$12 to hire a patrol for two risk checks", "Protection tab")),
        ("Permanent work", "Permanent works", ("named alternative you give up", "Politics or Crime")),
    ):
        matches = [command for i, command in enumerate(game.options())
                   if normal(game.lines()[game.u("row", i)]).startswith(link)]
        assert len(matches) == 1, (link, game.dump())
        game.pick(*matches[0], target="MANUAL")
        expect(game, title)
        sheets = []
        for leaf in range(game.u("leaves")):
            game.leaf(leaf)
            sheets.extend(normal(line) for line in game.lines()[4:17])
            game.capture(f"glossary-{title.lower().replace(' ', '-')}-{leaf}")
        visible = " ".join(" ".join(sheets).split())
        assert all(phrase in visible for phrase in phrases), (phrases, visible, game.dump())
        game.back("RISK")
    game.back("RISK")


def risk_hire(game, holding):
    turn, quarter, cash = balance(game)
    assert quarter == 3 and game.lease(holding, "patrol") == 0, game.dump()
    origin = risk_from_holdings(game, holding)
    assert game.find("PG_REPORT") is None and game.find("PG_UPKEEP") is None, game.dump()
    game.back("REPORT")
    assert selection(game) == origin, game.dump()
    game.key("a", "RISK")
    game.highlight(E["OP_REVIEW"] + E["ACT_GUARD"], holding)
    first = selection(game)
    before = status(game, holding)
    choice(game, HIRE, "CONFIRM")
    expect_code(game, "GUARD", holding)
    expect(game, "Patrol for two checks $12", "Covers quiet checks too.", "Signing ends this shift.")
    game.capture("holdings-risk-forecast-patrol-quote")
    game.back("RISK")
    assert selection(game) == first and status(game, holding) == before, game.dump()

    game.tab(1)
    game.leaf(1)
    assert game.find("PG_REPORT") is None and game.find("PG_UPKEEP") is None, game.dump()
    glossary(game)
    choice(game, HIRE, "CONFIRM")
    expect_code(game, "GUARD", holding)
    rows = [normal(line) for line in game.lines() if line]
    wilds = next(row for row in rows if row.startswith("Wilds "))
    before_odds, after_odds = map(int, re.findall(r"\d+", wilds))
    assert after_odds < before_odds, (wilds, game.dump())
    expect(game, "Patrol for two checks $12", "Signing ends this shift.")
    game.capture("defences-direct-patrol-quote")
    game.pick("OP_ACCEPT", 0, "NEWS")
    now = game.r("cash")
    assert balance(game) == (turn + 1, 0, now), game.dump()
    assert game.lease(holding, "patrol") == 2 and game.r("act_cost") == 12, game.dump()
    expect(game, f"House before ${cash}", "House paid $12", f"After payment ${cash - 12}",
           f"House now ${now}", "Patrols left 2")
    game.capture("boundary-patrol-receipt")
    game.nav("RISK", holding)
    game.tab(0)
    expect(game, "Patrol checks left 2")
    expect_caption(game, "Patrol checks left 2")
    assert HIRE not in choices(game), game.dump()
    game.capture("risk-with-patrol-on-duty")
    game.tab(1)
    game.leaf(1)
    expect(game, "Patrol checks left 2")
    expect_caption(game, "Patrol checks left 2")
    assert HIRE not in choices(game), game.dump()
    game.capture("defences-with-patrol-on-duty")
    return {"turn_before": turn, "turn_after": turn + 1, "wilds": wilds,
            "house_before": cash, "paid": 12, "house_after": now, "checks_left": 2}


def unaffordable(game):
    risk_from_mine(game, MINE)
    choice(game, "Permanent works and gear", "SECURITY")
    choice(game, "Pay chest vault $18", "CONFIRM")
    game.pick("OP_ACCEPT", 0, "NEWS")
    game.back("SECURITY")
    assert game.r("cash") == 9, game.dump()
    before = status(game, MINE)
    choice(game, "Shaft lamp rail $22", "CONFIRM")
    expect(game, "House cash is too low.", "House pays $22", "the Iron shaft grille here.")
    assert game.find("OP_ACCEPT") is None, game.dump()
    game.capture("unaffordable-permanent-work")
    game.back("SECURITY")
    game.back("RISK")
    choice(game, HIRE, "CONFIRM")
    expect_code(game, "GUARD", MINE)
    expect(game, "Insufficient House cash.", "Patrol for two checks $12")
    assert game.find("OP_ACCEPT") is None, game.dump()
    game.capture("unaffordable-patrol")
    game.back("RISK")
    assert status(game, MINE) == before, game.dump()

    game.here()
    game.nav("WORKS", MINE)
    game.highlight(E["OP_REVIEW"] + E["ACT_WITHDRAW"], MINE)
    transfer = selection(game)
    choice(game, "Send spare cash $14", "CONFIRM")
    expect(game, "Mine now $28", "To House $14", "Mine after $14", "Next payroll $8")
    game.capture("withdraw-spare-cash-to-fund-patrol")
    game.back("WORKS")
    assert selection(game) == transfer and status(game, MINE) == before, game.dump()
    choice(game, "Send spare cash $14", "CONFIRM")
    game.pick("OP_ACCEPT", 0, "WORKS")
    expect(game, "House $23 Mine $14")
    assert balance(game) == (before[0], before[1] + 1, 23), game.dump()
    game.capture("spare-cash-arrives-in-house")

    game.back("MINE")
    risk_from_mine(game, MINE)
    choice(game, HIRE, "CONFIRM")
    expect(game, "House $23", "Patrol for two checks $12", "Wilds 4 to 0", "Quiet 59 to 64 in 64")
    game.pick("OP_ACCEPT", 0, "NEWS")
    expect(game, "House before $23", "House paid $12", "House now $11", "Patrols left 2")
    assert balance(game) == (before[0], before[1] + 2, 11), game.dump()
    assert game.lease(MINE, "patrol") == 2, game.dump()
    game.capture("funded-patrol-after-withdrawal")
    return {"initial_house_cash": 9, "blocked_works_cost": 22, "withdrawn": 14,
            "mine_cash_after_transfer": 14, "paid_for_patrol": 12, "remaining_house_cash": 11,
            "checks_left": 2, "wilds": [4, 0], "quiet": [59, 64]}


def safer_mining(game):
    def state():
        base = game.s["_realm"] + TABLE["Realm"]["hours"][0] + TABLE["Hours"]["plan"][0]
        order = bytes(game.m[2, base:base + SIZE["HoursPlanData"]])
        return status(game, MINE), game.state(intro.CASH), order

    opening = state()
    game.nav("WORKS", MINE)
    choice(game, "Survey and work orders", "PLANS")
    for tab, arg, mode, limit, term in (
        (0, 3, "One project", "Limit $56. House keeps $12.", "Ends when the project is done."),
        (1, 11, "Standing", "Lifetime $56. House keeps $12.", "Covers repairs and new work."),
    ):
        game.tab(tab)
        game.highlight(E["OP_REVIEW"] + E["ACT_PLAN"], arg)
        origin = selection(game)
        choice(game, "Safer mining", "CONFIRM")
        expect_code(game, "PLAN", arg)
        expect(game, mode + " / Safer mining", limit, term, "Up to 1 job each shift.")
        game.capture(f"safer-mining-{tab}-quote")
        game.back("PLANS")
        assert selection(game) == origin and state() == opening, game.dump()
        game.capture(f"safer-mining-{tab}-restored")
    game.back("WORKS")
    game.back("MINE")

    game.pick("PG_UPKEEP", MINE)
    game.check_map_destination("UPKEEP")
    game.tab(0)
    expect_caption(game, SERVICE_ROUTE)
    game.capture("service-points-to-patrols-and-works")
    game.tab(1)
    expect_caption(game, "Hire patrols or build works")
    assert HIRE in choices(game) and "Permanent works and gear" in choices(game), game.dump()
    game.capture("service-offers-patrols-and-permanent-works")

    choice(game, "Permanent works and gear", "SECURITY")
    game.highlight(E["OP_REVIEW"] + E["ACT_SECURE"], 3)
    vault = selection(game)
    choice(game, "Pay chest vault $18", "CONFIRM")
    expect_code(game, "SECURE", 3)
    expect(game, "House pays $18", "Covers Crime. Odds in 64", "the Wage court here.")
    game.capture("pay-chest-vault-quote")
    game.back("SECURITY")
    assert selection(game) == vault and state() == opening, game.dump()
    choice(game, "Pay chest vault $18", "CONFIRM")
    game.pick("OP_ACCEPT", 0, "NEWS")
    expect(game, "Permanently built.", "Paid by the House $18")
    assert game.r("cash") == opening[0][2] - 18 and hours(game, "security", MINE) == 8, game.dump()
    assert state()[1:] == opening[1:], game.dump()
    game.capture("pay-chest-vault-built")

    game.back("SECURITY")
    game.back("UPKEEP")
    game.highlight(E["OP_REVIEW"] + E["ACT_GUARD"], MINE)
    origin, after_vault = selection(game), state()
    choice(game, HIRE, "CONFIRM")
    expect(game, "Patrol for two checks $12", "Covers quiet checks too.", "Insufficient House cash.")
    game.back("UPKEEP")
    assert selection(game) == origin and state() == after_vault, game.dump()
    game.capture("patrol-quote-cancel-restored-after-vault")
    game.back("MINE")
    game.nav("WORKS", MINE)
    choice(game, "Send spare cash $14", "CONFIRM")
    game.pick("OP_ACCEPT", 0, "WORKS")

    choice(game, "Service & patrols", None)
    game.check_map_destination("UPKEEP")
    game.tab(1)
    choice(game, HIRE, "CONFIRM")
    expect(game, "House $23", "Patrol for two checks $12", "Wilds 4 to 0")
    game.capture("patrol-quote-after-funding")
    game.pick("OP_ACCEPT", 0, "NEWS")
    expect(game, "House paid $12", "House now $11", "Patrols left 2")
    assert game.r("cash") == 11 and game.lease(MINE, "patrol") == 2, game.dump()
    assert hours(game, "security", MINE) == 8 and state()[1:] == (14, opening[2]), game.dump()
    game.capture("patrol-hired-with-vault")
    return {"cancel_restores_plan_selection_and_state_on_both_tabs": True,
            "paid_for_vault": 18, "paid_for_patrol": 12, "remaining_house_cash": 11}


def quiet_checks(game):
    risk_from_mine(game, ABBEY)
    expect(game, "Quiet 64 in 64", "Patrol checks left 2")
    observations = []
    for shifts, remaining in ((3, 1), (13, 0)):
        if not remaining:
            game.here()
            game.nav("WORKS", ABBEY)
            game.act("DEPOSIT", ABBEY)
            game.back("MINE")
            risk_from_mine(game, ABBEY)
        game.shifts(count=shifts)
        assert game.lease(ABBEY, "patrol") == remaining, game.dump()
        assert not game.lease(ABBEY, "fault") and hours(game, "threat", ABBEY) % 5 == 0, game.dump()
        if remaining:
            expect(game, "Patrol checks left 1")
        else:
            assert HIRE in choices(game), game.dump()
        observations.append({"turn": game.r("turn"), "quiet": True, "checks_left": remaining})
        game.capture(f"after-quiet-check-{remaining}")
    return observations


def remote_risk(game):
    game.travel(CITY)
    assert game.lease(ABBEY, "patrol") == 2, game.dump()
    risk_from_holdings(game, ABBEY)
    expect(game, "Remote odds omit patrols.", "Visit this holding to hire.")
    expect_caption(game, "Remote odds omit patrols.")
    assert not any("Patrol checks left" in line for line in game.lines()), game.dump()
    assert HIRE not in choices(game), game.dump()
    game.capture("remote-risk-forecast")
    game.tab(1)
    game.leaf(1)
    expect(game, "Visit this holding to hire.")
    expect_caption(game, "Visit this holding to hire.")
    assert HIRE not in choices(game) and game.find("PG_UPKEEP") is None, game.dump()
    assert game.lease(ABBEY, "patrol") == 2, game.dump()
    game.capture("remote-guard-comparison")
    return {"onsite_checks_left": 2, "count_disclosed": False, "can_hire": False}


def permanent(game, holding, works, hazards):
    if holding == DEPOT:
        game.travel(holding)
        game.act("BUY", holding)
        assert game.lease(holding, "owned"), game.dump()
    risk_from_holdings(game, holding)
    choice(game, "Permanent works and gear", "SECURITY")
    game.tab(0)
    observations = []
    for hazard in hazards:
        name, cost = works[hazard]
        alternative, other_cost = works[hazard ^ 1]
        label = f"{name} ${cost}"
        arg = holding << 4 | hazard
        before = status(game, holding)
        game.highlight(E["OP_REVIEW"] + E["ACT_SECURE"], arg)
        origin = selection(game)
        expect_caption(game, "Choose one more work." if observations else "Build one from each pair.")
        expect(game, "Or build " + alternative)
        game.capture(f"select-{hazard}")
        choice(game, label, "CONFIRM")
        expect_code(game, "SECURE", arg)
        expect(game, name, f"House pays ${cost}", f"Covers {HAZARDS[hazard]}. Odds in 64",
               "If you sign, you cannot build", f"the {alternative} here.")
        row = next(normal(line) for line in game.lines() if line.startswith(HAZARDS[hazard] + "  "))
        before_odds, after_odds = map(int, re.findall(r"\d+", row))
        assert after_odds <= before_odds, (row, game.dump())
        game.capture(f"quote-{hazard}")
        game.back("SECURITY")
        assert selection(game) == origin and status(game, holding) == before, game.dump()
        choice(game, label, "CONFIRM")
        game.pick("OP_ACCEPT", 0, "NEWS")
        expect(game, name, "Permanently built.", f"Paid by the House ${cost}")
        assert not (hours(game, "security", holding) & (1 << (hazard ^ 1))), game.dump()
        assert hours(game, "security", holding) == before[5] | (1 << hazard), game.dump()
        assert game.lease(holding, "spent") == before[4] + cost, game.dump()
        assert game.r("act_cost") == cost, game.dump()
        game.back("SECURITY")
        expect(game, f"{name} Built", f"{alternative} Unavailable", f"Already built {name}")
        assert f"{alternative} ${other_cost}" not in choices(game), game.dump()
        expect_caption(game, "Both works are in place." if observations else "Choose one more work.")
        # Compare the live list preview with the chosen names. The full
        # detail reader also contains the alternatives, so text alone is insufficient.
        start = game.s["_album"] + TABLE["Album"]["printed"][0]
        canvas = bytes(game.m[2, start:start + 400])
        top = 5 + 2 * len(game.options())
        for i, selected in enumerate((*observations, {"name": name, "danger": HAZARDS[hazard]})):
            source = canvas[top + 1 + i * 2]
            assert selected["danger"] in game.lines()[source], game.dump()
            source = canvas[top + 2 + i * 2]
            assert normal(game.lines()[source]) == selected["name"] + " Built", game.dump()
        game.capture(f"built-{hazard}")
        observations.append({"name": name, "paid": cost, "danger": HAZARDS[hazard],
                             "excluded": alternative, "odds": [before_odds, after_odds]})
    return observations


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    if not __debug__ or not symbols.is_file():
        parser.error("Enable Python assertions and supply the ROM's adjacent .noi file")
    args.out.mkdir(parents=True, exist_ok=True)
    report = {"kind": "native controller", "rom_sha256": digest(rom.read_bytes()),
              "symbols_sha256": digest(symbols.read_bytes()), "pyboy": version("pyboy"), "runs": {}}

    @contextmanager
    def session(name, checkpoint):
        path = LESSONS / checkpoint
        ram = path.read_bytes()
        game = Run(args.out / name, ram, rom=rom)
        run = {"checkpoint": path.relative_to(ROOT).as_posix(), "checkpoint_sha256": digest(ram)}
        report["runs"][name] = run
        try:
            game.key("a", "RESUME")
            game.pick("OP_LOAD")
            yield game, run
        except AssertionError as error:
            run["failure"] = str(error) or repr(game.dump())
            game.p.screen.image.save(game.out / "failure.png")
            raise
        finally:
            run.update(captures=game.captures, buttons=game.buttons)
            game.p.stop(save=False)

    try:
        with session("mine-protection", "checkpoints/a-spare-hand.sav") as (game, run):
            protection_cancel(game, MINE)
            run["observed"] = {"cancel_restores_selection_and_state": True}
        with session("shift-boundary", "checkpoints/the-widows-claim.sav") as (game, run):
            run["observed"] = risk_hire(game, ABBEY)
        with session("unaffordable", "checkpoints/a-spare-hand.sav") as (game, run):
            run["observed"] = unaffordable(game)
        with session("safer-mining", "checkpoints/a-spare-hand.sav") as (game, run):
            run["observed"] = safer_mining(game)
        with session("quiet-checks", "checkpoints/two-quiet-watches.sav") as (game, run):
            run["observed"] = quiet_checks(game)
        with session("remote", "checkpoints/two-quiet-watches.sav") as (game, run):
            run["observed"] = remote_risk(game)
        for checkpoint, holding, works in WORKS:
            for first in (0, 1):
                with session(f"permanent-{holding}-{first}", checkpoint) as (game, run):
                    run["observed"] = permanent(game, holding, works, (first, first + 2))
        report["passed"] = True
    except AssertionError as error:
        report.update(passed=False, failure=str(error))
        print(report["failure"], file=sys.stderr)
    finally:
        (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return int(not report["passed"])


if __name__ == "__main__":
    sys.exit(main())
