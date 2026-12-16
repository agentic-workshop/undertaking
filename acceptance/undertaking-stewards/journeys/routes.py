"""Player goals and their independently checked cartridge outcomes."""

from driver import EDITION, LESSONS, Scenario, account, choices, load_source, selection
from expeditions import EXPEDITIONS
from extended import EXTENDED
from protection import VAULT
from credit import REFINANCE
from family_loan import FAMILY_LOAN
from first_income import FIRST_INCOME
from patrol_lifetime import PATROL_LIFETIME, PATROL_STRIKE
from playtest import E, intro

HOME = E["HOME_PIT"]
ABBEY = E["RED_PIT"]
CITY = E["CITY"]
RELAY = E["RELAY"]
SALT = E["SALT"]
EDGE = CITY * (CITY - 1) // 2 + RELAY

STATION = load_source("journey_station", EDITION / "station/replay.py")
WELL = load_source("journey_well", EDITION / "well/travel/replay.py")
STEWARD = load_source("journey_steward", EDITION.parent / "undertaking-stewards/trials/replay.py")
PATROL = load_source("journey_patrol", EDITION.parent / "undertaking-stewards/navigation/patrol/replay.py")
FIXTURES = LESSONS / "checkpoints"


def fresh(journey):
    game = journey.game

    def opening_account():
        return dict(loan=game.house(intro.LOAN), due=game.house(intro.DUE), till=game.word(game.h + intro.TILL),
                    mine_cash=game.state(intro.CASH), ready=game.r("ready"),
                    lift_hp=game.m[game.sim + intro.LIFT_HP], condition=game.house(intro.CONDITION))

    with journey.step("sign-deed", "Open a fresh Nine Bells deed with seed 51A7"):
        game.key("a", "ORIGIN")
        game.pick_seed(0x51A7)
        journey.check("Deed seed", 0x51A7, game.r("seed"))
        journey.check("Unfinanced deed", 0, game.house(intro.LOAN))

    with journey.step("compare-finance", "Read the accident post and cancel the bank’s repair note"):
        game.tap("a", intro.TOWN)
        game.news()
        journey.check("Accident stops the lift", 0, game.m[game.sim + intro.LIFT_HP])
        game.tap("a", intro.TOWN)
        # On deed 51A7 the bank is one step right of Central Station.
        game.tap("right", intro.TOWN)
        journey.check("The bank is next to Central Station", 0, game.house(intro.SITE))
        game.tap("a", intro.BANK)
        before = opening_account()
        game.tap("a", intro.OFFER)
        journey.check("Repair-note subject", 1, game.house(intro.OFFER_ID))
        journey.witness("unsigned-repair-note", "Here is what the bank lends, what the supplier gets and what you must repay.")
        game.tap("b", intro.BANK)
        journey.same("Cancelling leaves the deed and till untouched", before, opening_account())

    with journey.step("repair-drum", "Sign the repair note and fit the new winding drum at Nine Bells"):
        drum = game.house(intro.DRUM)
        old_till = game.word(game.h + intro.TILL)
        game.tap("a", intro.OFFER)
        game.tap("a", intro.SIGNED)
        journey.check("Repair note signed once, debt due, supplier paid and mine cash",
                      (1, 76, 52, 54), (game.house(intro.LOAN), game.house(intro.DUE), drum,
                                       game.state(intro.CASH)))
        journey.check("Mine till after the $64 note and supplier payment",
                      old_till + 64 - drum, game.state(intro.CASH))
        orders = game.state(intro.ORDERS)
        game.tap("a", duration=68)
        game.tap("a", duration=25)
        game.tap("a")
        game.tap("a", duration=32)
        journey.check("Fitting the drum costs the mine $12 and leaves $42 in the till",
                      (12, 42), (game.state(intro.ORDERS) - orders, game.state(intro.CASH)))
        journey.check("Fitted, running lift", (4, 20, 1),
                      (game.house(intro.CONDITION), game.m[game.sim + intro.LIFT_HP], game.r("ready")))
        journey.witness("repaired-drum", "The lift has its new drum. Press B to leave the mine view.")
        game.key("b", "INTRO")
        game.pick("OP_HERE", target="MINE")
        journey.check("Lease in hand, at Nine Bells on shift zero", (1, HOME, 0),
                      (game.lease(HOME, "owned"), game.r("where"), game.r("turn")))

    with journey.step("ride-into-orra", "Travel to Saint Orra and inspect Central Station"):
        game.travel(CITY)
        journey.page("TOWN")
        journey.check("Arrived physically in Saint Orra", CITY, game.r("where"))
        STATION.station(game)
        journey.check("Station title", "Central Station", STATION.read_state(game)["title"])
        journey.page(STATION.STATION)

    with journey.step("return-to-nine-bells", "Return to the same lease with the repaired lift"):
        game.travel(HOME)
        journey.page("MINE", HOME)
        journey.text("Nine Bells")
        journey.check("Lift still fitted and lease still held", (20, 1), (
            game.m[game.sim + intro.LIFT_HP], game.lease(HOME, "owned")))
        returned = opening_account()
        balance = account(game)

    with journey.step("save-and-cold-resume", "File the journal, power-cycle, and resume the repaired lease"):
        game.save()
        journey.same("Saving costs no money or time", balance, account(game))
        journey.restart()
        game = journey.game
        game.resume(balance["turn"])
        journey.page("MINE", HOME)
        journey.same("Restored balances and location", balance, account(game))
        journey.same("Restored deed, financing and installed lift", returned, opening_account())


def railway(journey):
    game = journey.game
    state = lambda: STATION.economic(game)

    with journey.step("measure-fares-control", "From the same deed, study Logistics and run two shifts without building"):
        game.key("start", "RESUME")
        game.key("a", "TOWN")
        STATION.station(game)
        game.tab(1)
        game.nav("TECHNIQUE", E["HX_LOGISTICS"])
        game.act("RESEARCH", E["HX_LOGISTICS"])
        control_start = state()
        journey.check("Research complete while the line is still absent", (1, 0, 0),
                      (control_start["logistics"], control_start["lines"], control_start["fares"]))
        game.desk()
        game.tab(2)
        game.nav("SHIFT", 0)
        game.act("WAIT", 1)
        control_first = state()
        game.act("WAIT", 1)
        control_second = state()
        journey.check("Control has no rail income at the end of both shifts", (0, 0),
                      (control_first["fares"], control_second["fares"]))
        journey.report["steps"][-1]["control"] = [control_start, control_first, control_second]

    journey.replay_checkpoint()
    game = journey.game

    with journey.step("read-railway", "Start in Saint Orra and read the fare rules at Central Station"):
        game.key("start", "RESUME")
        game.key("a", "TOWN")
        opening = state()
        journey.check("Opening balance, shift and fare", (39, 16, 0), (
            opening["cash"], opening["turn"], opening["fares"]))
        STATION.station(game)
        journey.check("Station title", "Central Station", STATION.read_state(game)["title"])
        game.pick("OP_READ", target=STATION.STATION)
        glossary = next(row for row in choices(game) if "Rail routes" in row["label"])
        game.highlight(glossary["opcode"], glossary["subject"])
        read = selection(game)
        journey.choose("PG_MANUAL", glossary["subject"], "MANUAL", label="Rail routes")
        journey.text("Routes")
        journey.witness("rail-routes-definition", "Read the route rules here. B returns to the same entry at Central Station.")
        game.back(STATION.STATION)
        journey.same("Back returns to Central Station’s reading", read, selection(game))
        game.back(STATION.STATION)
        journey.same("Reading spends no money or time", opening, state())

    with journey.step("inspect-base-price", "Price the Saint Orra to Dove Relay line before research"):
        STATION.open_plot(game, 20)
        plot = selection(game)
        STATION.quote(game, 20)
        journey.witness("before-logistics", "Before you study Logistics, the House must pay $20 for this line.")
        journey.page("LINK", EDGE)
        game.back("WORLD")
        journey.same("Cancel returns to the same plot", plot, selection(game))
        STATION.back_from_plot(game)
        journey.same("An unsigned petition costs nothing", opening, state())

    with journey.step("sign-logistics-study", "Choose Logistics over Haulage and fund a direct-link discount"):
        game.tab(1)
        game.highlight("PG_TECHNIQUE", E["HX_HAULAGE"])
        haulage = selection(game)
        journey.choose("PG_TECHNIQUE", E["HX_HAULAGE"], "TECHNIQUE",
                       target_subject=E["HX_HAULAGE"])
        journey.text("Pit cart speed +10%", "Fast cart unlocked")
        game.back(STATION.STATION)
        journey.same("Back returns to Haulage row", haulage, selection(game))
        journey.choose("PG_TECHNIQUE", E["HX_LOGISTICS"], "TECHNIQUE",
                       target_subject=E["HX_LOGISTICS"])
        journey.text("Direct Orra links -$1")
        review = E["OP_REVIEW"] + E["ACT_RESEARCH"]
        journey.choose(review, E["HX_LOGISTICS"], "CONFIRM")
        journey.check("Quoted action and study subject", (E["ACT_RESEARCH"], E["HX_LOGISTICS"]),
                      (game.u("code"), game.u("arg")))
        journey.text("House pays $14", "Direct Orra links -$1")
        journey.witness("study-logistics", "The $14 study reduces the price of each new direct line from Saint Orra by $1.")
        journey.same("Reading the study quote leaves no signed effect", opening, state())
        balance = account(game)
        journey.choose("OP_ACCEPT", 0, "NEWS")
        journey.money_time(balance, quarters=1, expense=14, receipt=0)
        studied = state()
        journey.same("Independent control started from the same studied ledger", control_start, studied)
        journey.check("Only Logistics was researched", (1, 0),
                      (studied["logistics"], studied["haulage"]))
        STEWARD.Game.back_to(game, STATION.STATION)
        game.tab(0)

    with journey.step("commission-discounted-line", "Compare the discounted quote and commission the $19 line"):
        STATION.open_plot(game, 19)
        STATION.quote(game, 19)
        journey.witness("after-logistics", "The same line now costs $19. The study itself cost $14.")
        journey.page("LINK", EDGE)
        game.tab(1)
        journey.text("Cheapest new link $19")
        game.tab(0)
        journey.same("The line remains unsigned before commission", studied, state())
        before = account(game)
        journey.choose(E["OP_ACTION"] + E["ACT_CONNECT"], EDGE, "WORLD")
        journey.check("Discounted commission price", 19, game.r("act_cost"))
        journey.money_time(before, quarters=4,
                           expense=19 + control_first["expenses"] - control_start["expenses"],
                           receipt=1 + control_first["receipts"] - control_start["receipts"])
        signed = state()
        expected_track = [0] * len(signed["rail"])
        expected_track[EDGE // 8] = 1 << (EDGE % 8)
        journey.check("Only track to Dove Relay built, bringing $1 fares per shift",
                      (expected_track, 1, 1), (signed["rail"], signed["lines"], signed["fares"]))
        STATION.back_from_plot(game)
        journey.text("Fares $1 per shift")

    with journey.step("keep-track", "Compare the $6 removal offer and keep the operating line"):
        STATION.open_plot(game, 6, lift=True)
        plot = selection(game)
        STATION.quote(game, 6, lift=True)
        journey.witness("keep-the-rail", "Keep track leaves the railway in service. Removing the line ends its fares.")
        menu = choices(game)[game.u("cursor")]
        journey.check("Default is Keep track", (E["OP_BACK"], "Keep track"),
                      (menu["opcode"], menu["label"]))
        journey.choose("OP_BACK", 0, "WORLD", label="Keep track")
        journey.same("Keep track restores the plotted route", plot, selection(game))
        journey.same("Keep track preserves the line and ledger", signed, state())
        STATION.quote(game, 6, lift=True)
        game.back("WORLD")
        journey.same("B cancels removal without changing the plot", plot, selection(game))
        journey.same("Cancelling preserves the line and ledger", signed, state())

    with journey.step("collect-fares", "Run one quiet shift and collect the $1 in passenger fares"):
        game.desk()
        game.tab(2)
        journey.choose("PG_SHIFT", 0, "SHIFT", label="Run shifts")
        before = account(game)
        game.act("WAIT", 1)
        after = journey.money_time(before, quarters=4,
                                   expense=control_second["expenses"] - control_first["expenses"],
                                   receipt=1 + control_second["receipts"] - control_first["receipts"])
        journey.check("Passenger fares above the unbuilt control", 1,
                      (after["receipts"] - before["receipts"]) - (control_second["receipts"] - control_first["receipts"]))
        journey.check("The line remains in service at the end of the collection shift",
                      (1, signed["rail"]), (state()["fares"], state()["rail"]))


def evidence(journey):
    game = journey.game
    checks = dict(witnesses={}, assertions={})
    testimony = lambda: WELL.account(game)
    with journey.step("find-six-coats", "Open the Well’s Six Coats file and read the lead for Dove Relay"):
        WELL.tap(game, "start", "RESUME")
        WELL.tap(game, "a", "MINE")
        start = testimony()
        journey.check("No Salt or Bell testimony on the checkpoint", (0, 0),
                      (start["salt"], start["case_progress"]))
        WELL.open_well_case(game)
        journey.page("CASE", 0)
        WELL.select(game, WELL.REVIEW, WELL.CASE, "CONFIRM")
        # The sweep helper advances the emulator without rendering.
        # Draw this settled page before saving the milestone LCD.
        game.advance(1)
        journey.text(WELL.FIRST, "Route to Dove Relay")
        journey.check("The away testimony cannot be signed here", None, game.find("OP_ACCEPT"))

    with journey.step("take-cordas-crossing", "Ride to Dove Relay and pay $2 for Corda’s first testimony"):
        WELL.case_route(game, checks, "01-dove", RELAY, WELL.DOVE, WELL.FIRST)
        arrived = testimony()
        WELL.tap(game, "b", "LAND")
        journey.page("LAND", RELAY)
        journey.same("Back returns to your physical arrival without an extra trip", arrived, testimony())
        WELL.open_well_case(game)
        WELL.sign_case(game, checks, "03-corda", 0, WELL.FIRST, 2, 0, "First testimony", WELL.SECOND)
        journey.check("First testimony filed once", 1, testimony()["case_progress"])

    with journey.step("find-salt-at-iron", "Ride to Iron Depot and learn why you need Salt"):
        WELL.case_route(game, checks, "05-iron-first", E["DEPOT_YARD"], WELL.IRON, WELL.SECOND)
        journey.page("CASE", 0)
        journey.text("Here Iron Depot", "Salt the ticket stubs")
        journey.check("The trip preserved the first testimony and did not supply Salt",
                      (E["DEPOT_YARD"], 1, 0), (game.r("where"), testimony()["case_progress"], testimony()["salt"]))

    with journey.step("buy-one-salt", "Follow the Salt shortcut back to town, cancel a market quote, then buy one lot"):
        WELL.salt_detour(game, checks)
        game.advance(1)
        journey.check("After the market, exactly one Salt and one testimony",
                      (CITY, 1, 1), (game.r("where"), testimony()["salt"], testimony()["case_progress"]))
        journey.report["steps"][-1]["helper_assertions"] = {
            k: v for k, v in checks["assertions"].items()
            if k in ("salt-shortcut-and-back-unchanged", "one-salt-lot-signed-once",
                     "saint-orra-no-fare-or-evidence-on-travel")
        }

    with journey.step("salt-the-stubs", "Return to Iron Depot and use the Salt to record the second testimony"):
        WELL.open_well_case(game, here=True)
        WELL.case_route(game, checks, "12-iron-return", E["DEPOT_YARD"], WELL.IRON, WELL.SECOND)
        WELL.sign_case(game, checks, "13-stubs", 1, WELL.SECOND, 3, 1, "Evidence taken", WELL.THIRD)
        after = testimony()
        journey.check("Second testimony filed, Salt consumed and current place unchanged",
                      (2, 0, E["DEPOT_YARD"]), (after["case_progress"], after["salt"], after["where"]))
        lot = checks["assertions"]["one-salt-lot-signed-once"]
        salt_price = lot["after"]["expenses"] - lot["before"]["expenses"]
        expense = 2 + salt_price + 3
        journey.check("Only the two testimony fees and one Salt lot were charged",
                      expense, after["expenses"] - start["expenses"])
        journey.check("House cash delta matches ledger", after["receipts"] - start["receipts"] - expense,
                      after["cash"] - start["cash"])

    with journey.step("verify-next-witness", "Follow the new lead to Ash Chapel and close the casebook"):
        WELL.case_route(game, checks, "15-ash", E["CHAPEL"], WELL.ASH, WELL.THIRD)
        finish = testimony()
        WELL.tap(game, "b", "CHAPEL")
        game.advance(1)
        journey.same("Returning to Ash Chapel leaves the two testimonies intact", finish, testimony())
        journey.report["helper_evidence"] = checks


def safety(journey):
    game = journey.game
    with journey.step("inspect-red-abbey-risk", "Resume Red Abbey’s risk watch from the archived lease"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        opening = account(game)
        journey.check("Patrol is off duty at quarter three", (0, 3),
                      (game.lease(ABBEY, "patrol"), opening["quarter"]))
        journey.check("Lease under review is owned", 1, game.lease(ABBEY, "owned"))

    hire = E["OP_REVIEW"] + E["ACT_GUARD"]
    with journey.step("open-abbey-forecast", "Find Red Abbey’s forecast in its holding statement"):
        game.desk()
        journey.choose("PG_TITLES", 0, "TITLES", label="Holdings")
        journey.choose("PG_REPORT", ABBEY, "REPORT", label="Red Abbey", target_subject=ABBEY)
        game.tab(1)
        journey.choose("PG_RISK", ABBEY, "HOURS_REVIEW", label="Forecast and patrols", target_subject=18)
        game.back("RISK")
        journey.page("RISK", ABBEY)
        journey.check("The forecast cannot reopen its parent", (None, None),
                      (game.find("PG_REPORT"), game.find("PG_UPKEEP")))
        journey.text("Hire patrol $12", "Quiet 24 in 64")

    with journey.step("cancel-abbey-patrol", "Read the price and the shift warning. Cancel before deciding"):
        game.highlight(hire, ABBEY)
        original = selection(game)
        journey.choose(hire, ABBEY, "CONFIRM", label="Hire patrol $12")
        journey.text("Red Abbey", "Wilds 13 to 2", "Signing ends this shift.")
        journey.witness("abbey-quote", "Signing now would end the shift. B keeps your money and your place in the forecast.")
        game.back("RISK")
        journey.same("Back restores Red Abbey and the highlighted patrol", original, selection(game))
        journey.same("No cash or time used for a quote", opening, account(game))

    with journey.step("read-abbey-protection", "Compare the patrol with permanent works against Wilds"):
        game.tab(1)
        game.leaf(1)
        PATROL.glossary(game)
        journey.text("Wilds", "With patrol 13 to 2", "Permanent work 13 to 0")
        journey.same("Reading two definitions changes no account", opening, account(game))
        journey.check("Comparing options left the post empty", 0, game.lease(ABBEY, "patrol"))

    with journey.step("cancel-then-hire-patrol", "Hire from Defences and reconcile the payment at the shift bell"):
        journey.choose(hire, ABBEY, "CONFIRM", label="Hire patrol $12")
        journey.text("Covers quiet checks too.", "Patrol for two checks $12")
        journey.choose("OP_ACCEPT", 0, "NEWS", label="Sign")
        journey.text("House before $49", "After payment $37", "Other shift cash +$26", "House now $63")
        journey.money_time(opening, quarters=1, expense=12, receipt=26)
        journey.check("Patrol on duty for two checks at Red Abbey", 2, game.lease(ABBEY, "patrol"))

    with journey.step("confirm-patrol-odds", "Return to the forecast and check the new Wilds odds"):
        journey.choose("PG_RISK", ABBEY, "RISK", label="Read the new forecast", target_subject=ABBEY)
        journey.text("Rare 2 in 64", "Patrol checks left 2")
        journey.check("The House cannot pay for the same patrol twice", None, game.find(hire, ABBEY))


def steward(journey):
    game = journey.game
    plan_order = E["OP_REVIEW"] + E["ACT_PLAN"]
    crew_order = E["OP_REVIEW"] + E["ACT_CREW"]
    mandate = (ABBEY << 4) | 8 | 2

    def drills(sample):
        # B_DRILL and B_HEAVY_DRILL from the native world building enum.
        return sorted((item["x"], item["y"], item["kind"]) for item in sample["machines"]
                      if item["kind"] in (1, 6) and item["hp"] and item["connected"])

    with journey.step("resume-two-leases", "Resume Red Abbey with Nine Bells also held and Cato posted"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.page("MINE", ABBEY)
        journey.text("Red Abbey")
        journey.check("Both leases held, Red Abbey is active",
                      (1, 1, ABBEY), (game.lease(HOME, "owned"), game.lease(ABBEY, "owned"), game.r("active")))
        original = game.measure(ABBEY)
        home_bid = game.measure(HOME)["crew"]["rule"]
        journey.check("One hand and Cato already posted, no order on file", (1, 2, 0),
                      (original["crew"]["hands"], original["steward"], original["plan"]["mode"]))

    with journey.step("recruit-a-hand", "Hire one new hand at Red Abbey for the planned additional rig"):
        game.open_page("WORKS", ABBEY)
        game.open_page("CREWS", ABBEY)
        before = account(game)
        journey.choose(crew_order, (ABBEY << 6) | 48, "CONFIRM", label="Hire a hand")
        journey.text("Hire one idle hand.")
        journey.witness("abbey-crew", "This hand will work at Red Abbey. The hire costs the House $3.")
        journey.check("Hiring quote addresses Red Abbey", (E["ACT_CREW"], (ABBEY << 6) | 48),
                      (game.u("code"), game.u("arg")))
        journey.choose("OP_ACCEPT", 0, "NEWS")
        journey.money_time(before, quarters=1, expense=3, receipt=0)
        journey.check("New hire adds one hand and leaves the other lease's crew intact", (2, 2),
                      (game.measure(ABBEY)["crew"]["hands"], game.measure(HOME)["crew"]["hands"]))

    with journey.step("fund-the-boiler", "Buy a twelve-sack delivery and file a $4 standing coal bid"):
        game.back("CREWS")
        journey.choose("PG_SUPPLY", ABBEY, "SUPPLY", label="Coal orders", target_subject=ABBEY)
        game.sign("FUEL", ABBEY | 4, "red-abbey-coal-delivery")
        journey.check("Twelve sacks were delivered", 12, game.r("act_value"))
        journey.page("SUPPLY", ABBEY)
        journey.witness("abbey-delivery", "The mine bought twelve sacks. The bunker shows how many remain after the shift.")
        game.tab(1)
        game.sign("PLEDGE", ABBEY | (4 << 2), "red-abbey-standing-bid")
        journey.check("Standing bid is $4 at Red Abbey only", (4, home_bid),
                      (game.measure(ABBEY)["crew"]["rule"], game.measure(HOME)["crew"]["rule"]))

    with journey.step("cancel-and-sign-standing-yield", "Cancel the first review, then sign Standing Yield for Cato"):
        game.back("CREWS")
        game.back("WORKS")
        journey.choose("PG_PLANS", ABBEY, "PLANS", label="Survey and work orders", target_subject=ABBEY)
        game.tab(1)
        game.highlight(plan_order, mandate)
        position = selection(game)
        unsigned = game.measure(ABBEY)
        before = account(game)
        journey.choose(plan_order, mandate, "CONFIRM", label="Yield")
        journey.text("Red Abbey", "Lifetime $100", "House keeps $12", "Next")
        journey.witness("abbey-instruction", "Cato can spend up to $100 across all jobs on this order. Check the mine name before signing.")
        game.back("PLANS")
        journey.same("Cancel restores the Standing Yield row", position, selection(game))
        journey.same("Cancel leaves the lease, order and account untouched", unsigned, game.measure(ABBEY))
        journey.choose(plan_order, mandate, "CONFIRM", label="Yield")
        journey.choose("OP_ACCEPT", 0, "NEWS")
        journey.money_time(before, quarters=1, expense=0, receipt=0)
        game.open_page("ORDERS", ABBEY)
        journey.text("Red Abbey", "Yield")
        filed = game.measure(ABBEY)["plan"]
        journey.check("Filed $100 Standing Yield order belongs to Cato",
                      (10, 2, 100, 0), (filed["mode"], filed["officer"], filed["budget"], filed["spent"]))

    with journey.step("change-lease", "Travel to Nine Bells and see Red Abbey become dormant"):
        game.travel(HOME)
        journey.page("MINE", HOME)
        before_away = game.measure(ABBEY)
        journey.check("Nine Bells is active and Red Abbey's order is still live",
                      (HOME, HOME, 10), (before_away["active"], before_away["where"], before_away["plan"]["mode"]))

    with journey.step("work-while-cato-builds", "Work paid shifts at Nine Bells until Cato installs a new drill"):
        game.enter_shifts()
        before = account(game)
        built = []
        for number in range(1, 21):
            game.act("WORK")
            away = game.measure(ABBEY)
            journey.check(f"Paid shift {number} leaves Nine Bells active and Red Abbey dormant",
                          (HOME, HOME, before["turn"] + number), (away["active"], away["where"], away["shift"]))
            built = sorted(set(drills(away)) - set(drills(before_away)))
            if built:
                break
        journey.check("A new connected drill finished while the owner worked at Nine Bells", True, bool(built))
        journey.check("Red Abbey did not exceed the mandate", True,
                      before_away["plan"]["spent"] < away["plan"]["spent"] <= 100)
        journey.check("Paid jobs earned at least $6 per shift", True,
                      game.r("receipts") - before["receipts"] >= number * 6)
        journey.report["steps"][-1]["work_witness"] = dict(before=before_away, after=away, new_drills=built)

    with journey.step("cold-resume-then-inspect-rig", "File the journal, power-cycle at Nine Bells, then inspect Red Abbey"):
        game.back_to("MINE")
        saved = account(game)
        game.save()
        journey.same("Saving does not alter cash, time or location", saved, account(game))
        journey.restart()
        game = journey.game
        game.resume(saved["turn"])
        journey.same("The restored House account is unchanged", saved, account(game))
        journey.same("The new rig, crew, plan and terrain survive the battery reload",
                     STEWARD.signature(away), STEWARD.signature(game.measure(ABBEY)))
        game.travel(ABBEY)
        journey.page("MINE", ABBEY)
        journey.check("New drill is still present when Red Abbey becomes active", True,
                      all(position in drills(game.measure(ABBEY)) for position in built))


SCENARIOS = {
    "fund-patrol-after-vault": VAULT,
    "nine-bells-first-income": FIRST_INCOME,
    "red-abbey-patrol-lifetime": PATROL_LIFETIME,
    "red-abbey-payroll-strike": PATROL_STRIKE,
    "replace-city-loan": REFINANCE,
    "lend-to-eberl-and-collect": FAMILY_LOAN,
    "deed-drum-and-return": Scenario(
        "Put Nine Bells back into service and resume the saved deed", "New lessee at Nine Bells",
        "Blank cartridge, standard seed 51A7", None, fresh),
    "logistics-and-rail-fares": Scenario(
        "Research a discount, commission the regional line and collect fares", "House owner in Saint Orra",
        "Shift 16, $39 House cash and no lines or Logistics research", FIXTURES / "a-house-patent.sav", railway),
    "six-coats-and-salt": Scenario(
        "Record two Bell testimonies and follow the new witness", "Owner working the Six Coats file",
        "Back From Town, no testimony and no Salt held", FIXTURES / "back-from-town.sav", evidence),
    "red-abbey-patrol": Scenario(
        "Reduce Red Abbey risk and verify the patrol hire", "House owner holding Red Abbey",
        "The Widows’ Claim, quarter three and no patrol on duty", FIXTURES / "the-widows-claim.sav", safety),
    "steward-builds-while-away": Scenario(
        "Hire a hand, sign a funded standing order and come back to a new rig",
        "Owner of Red Abbey and Nine Bells with Miss Cato posted at Red Abbey",
        "Two Quiet Watches, shift 16, one Red Abbey hand and no work order",
        FIXTURES / "two-quiet-watches.sav", steward, STEWARD.Game),
    **EXTENDED,
    **EXPEDITIONS,
}
