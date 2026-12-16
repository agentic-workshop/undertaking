"""Follow Red Abbey's paid patrol through expiry and a payroll stoppage."""

from driver import LESSONS, ROOT, Scenario, account, hours, load_source, normalized
from playtest import E

HOME, ABBEY, CITY = (E[key] for key in ("HOME_PIT", "RED_PIT", "CITY"))
HIRE = E["OP_REVIEW"] + E["ACT_GUARD"]
DEPOSIT = E["OP_REVIEW"] + E["ACT_DEPOSIT"]
RELIEVE = E["OP_REVIEW"] + E["ACT_RELIEVE"]
WAIT = E["OP_REVIEW"] + E["ACT_WAIT"]
PATROL = load_source("journey_patrol_lifetime_routes",
                     ROOT / "acceptance/undertaking-stewards/navigation/patrol/replay.py")


def watch(game):
    return (game.lease(HOME, "patrol"), game.lease(ABBEY, "patrol"),
            game.lease(ABBEY, "timer"), game.lease(ABBEY, "fault"))


def read_forecast(journey):
    journey.choose("OP_READ", 0, "RISK", label="Risk forecast and odds", target_subject=ABBEY)
    journey.text("Details", "Red Abbey")


def local_forecast(journey, remaining, countdown, quiet):
    game = journey.game
    journey.page("RISK", ABBEY)
    if remaining:
        journey.check("An active watch cannot be bought again", None, game.find(HIRE, ABBEY))
    read_forecast(journey)
    journey.text(f"Next check in {countdown} office shifts", f"Quiet {quiet} in 64")
    if remaining:
        journey.text(f"Patrol checks left {remaining}")


def remote_forecast(journey, wilds):
    game = journey.game
    before = account(game), watch(game)
    PATROL.risk_from_holdings(game, ABBEY)
    journey.page("RISK", ABBEY)
    journey.check("No remote sale for Red Abbey", None, game.find(HIRE, ABBEY))
    read_forecast(journey)
    journey.text("Remote odds omit patrols.", "Visit this holding to hire.")
    lines = [normalized(line) for line in game.lines()]
    journey.check("The remote Wilds odds omit the patrol", [f"{wilds} in 64"],
                  [lines[index + 1] for index, line in enumerate(lines[:-1]) if line.startswith("Wilds ")])
    journey.check("No live watch count, countdown or Quiet odds are printed from town", [],
                  [line for line in lines if line.startswith(("Patrol checks left", "Next check in", "Quiet "))])
    journey.same("Reading the distant forecast preserves the accounts and watch", before,
                 (account(game), watch(game)))


def open_shift_orders(game):
    game.desk()
    game.tab(2)
    game.nav("SHIFT")


def run_shifts(journey, count):
    game = journey.game
    before = account(game)
    label = "Run three shifts" if count == 3 else "Run one shift"
    journey.choose(WAIT, count, "CONFIRM", label=label)
    journey.choose("OP_ACCEPT", 0, "SHIFT", label=label if count == 3 else "Run the shift")
    journey.money_time(before, quarters=4 * count, expense=0)
    journey.check("The House is still in Saint Orra", CITY, game.r("where"))


def quiet_check(journey):
    journey.check("No danger was recorded for the Abbey check", 0, hours(journey.game, "threat", ABBEY) % 5)


def follow_the_first_check(journey):
    game = journey.game
    with journey.step("inspect-the-paid-watch", "Check the paid watch and its next due shift at Red Abbey"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.page("MINE", ABBEY)
        journey.check("Red Abbey and Nine Bells are both held", (1, 1),
                      tuple(game.lease(holding, "owned") for holding in (HOME, ABBEY)))
        before = account(game)
        journey.check("The archived watch is on duty at Red Abbey only", (0, 2, 3, 0), watch(game))
        PATROL.risk_from_mine(game, ABBEY)
        local_forecast(journey, 2, 3, 64)
        journey.same("Opening the forecast leaves House cash and time alone", before, account(game))

    with journey.step("read-from-saint-orra", "Ride to Saint Orra and see what the House can read from town"):
        game.back("RISK")
        before = account(game)
        game.travel(CITY)
        journey.page("TOWN")
        journey.money_time(before, quarters=4, expense=0, receipt=0)
        journey.check("The ride runs down the timer without spending a patrol check", (0, 2, 2, 0), watch(game))
        remote_forecast(journey, 9)

    with journey.step("cross-the-first-quiet-check", "Run two office shifts from Saint Orra to reach Red Abbey’s first check"):
        game.back("RISK")
        open_shift_orders(game)
        run_shifts(journey, 1)
        journey.check("Nine Bells checks first and the Abbey still has both patrol checks", (0, 2, 1, 0), watch(game))
        journey.check("Nine Bells starts a new check interval", 11, game.lease(HOME, "timer"))
        run_shifts(journey, 1)
        journey.check("The first Abbey check is at shift 19", 19, game.r("turn"))
        journey.check("Only Red Abbey loses one patrol check and its timer resets", (0, 1, 13, 0), watch(game))
        quiet_check(journey)

    with journey.step("inspect-one-check-left", "Ride back and read Red Abbey’s live forecast after the first quiet check"):
        before = account(game)
        game.travel(ABBEY)
        journey.page("MINE", ABBEY)
        journey.money_time(before, quarters=4, expense=0, receipt=16)
        PATROL.risk_from_mine(game, ABBEY)
        local_forecast(journey, 1, 12, 64)
        journey.check("Red Abbey still has its last check", (0, 1, 12, 0), watch(game))


def renew_patrol(journey):
    game = journey.game
    follow_the_first_check(journey)

    with journey.step("fund-the-abbey-payroll", "Leave $24 in Red Abbey’s till to keep the service running"):
        before = account(game)
        game.back("RISK")
        game.here()
        journey.choose("PG_WORKS", ABBEY, "WORKS", label="Mine works Pit till $20", target_subject=ABBEY)
        journey.text("House $106 Mine $20", "Unpaid bills $0", "Next bills $4")
        journey.choose(DEPOSIT, ABBEY, "CONFIRM", label="House to mine $24")
        journey.text("Red Abbey", "From House to pit $24")
        journey.choose("OP_ACCEPT", 0, "WORKS", label="Sign", target_subject=ABBEY)
        journey.text("House $82 Mine $44")
        journey.money_time(before, quarters=1, expense=24, receipt=0)
        journey.check("The payroll transfer uses no patrol check", (0, 1, 12, 0), watch(game))

    with journey.step("bring-the-last-check-due", "Ride to town and run shifts until the last Abbey check is due next"):
        before = account(game)
        game.travel(CITY)
        journey.page("TOWN")
        journey.money_time(before, quarters=4, expense=0, receipt=0)
        journey.check("The paid watch still has eleven shifts until its last check", (0, 1, 11, 0), watch(game))
        open_shift_orders(game)
        for count in (3, 3, 3, 1):
            run_shifts(journey, count)
        journey.check("The final patrol check survives until its due shift", (0, 1, 1, 0), watch(game))

    with journey.step("cross-the-last-quiet-check", "Run one last shift and check whether the watch can be renewed from town"):
        run_shifts(journey, 1)
        journey.check("The second Abbey check is at shift 32", 32, game.r("turn"))
        journey.check("The second check uses the last patrol while the House is away", (0, 0, 13, 0), watch(game))
        quiet_check(journey)
        remote_forecast(journey, 7)

    with journey.step("review-the-renewal-in-person", "Return to Red Abbey and compare the expired forecast with a fresh quote"):
        before = account(game)
        game.back("RISK")
        game.travel(ABBEY)
        journey.page("MINE", ABBEY)
        arrived = journey.money_time(before, quarters=4, expense=0, receipt=0)
        PATROL.risk_from_mine(game, ABBEY)
        local_forecast(journey, 0, 12, 51)
        game.back("RISK")
        journey.witness("abbey-patrol-expired",
                        "The last check is used. At Red Abbey the Forecast shows Quiet 51 in 64 and offers Hire patrol again.")
        journey.choose(HIRE, ABBEY, "CONFIRM", label="Hire patrol $12")
        journey.text("Red Abbey", "Patrol for two checks $12", "Covers quiet checks too.",
                     "Wilds 7 to 0", "Quiet 51 to 61 in 64", "Signing ends this shift.")
        journey.check("The renewal form names Red Abbey", (E["ACT_GUARD"], ABBEY),
                      (game.u("code"), game.u("arg")))
        journey.same("Reading the new quote takes no cash or time", arrived, account(game))
        journey.check("No patrol restarts before signature", (0, 0, 12, 0), watch(game))

    with journey.step("renew-the-abbey-watch", "Pay $12 for two new checks and read the receipt and protected forecast"):
        before = account(game)
        journey.choose("OP_ACCEPT", 0, "NEWS", label="Sign")
        journey.text("Red Abbey", "House before $93", "House paid $12", "House now $81", "Patrols left 2")
        journey.witness("abbey-patrol-renewed",
                        "The House paid $12 for two new checks at Red Abbey and has $81 left.")
        journey.money_time(before, quarters=1, expense=12, receipt=0)
        journey.check("The new watch belongs to Red Abbey", (0, 2, 11, 0), watch(game))
        journey.choose("PG_RISK", ABBEY, "RISK", label="Read the new forecast", target_subject=ABBEY)
        local_forecast(journey, 2, 11, 61)


def restart_service(journey):
    game = journey.game
    follow_the_first_check(journey)

    with journey.step("reach-the-payroll-stoppage", "Run the works from town without adding cash to the Abbey till"):
        game.back("RISK")
        before = account(game)
        game.travel(CITY)
        journey.page("TOWN")
        journey.money_time(before, quarters=4, expense=0, receipt=0)
        open_shift_orders(game)
        for count in (3, 3, 3, 1):
            run_shifts(journey, count)
        journey.check("Red Abbey goes into arrears at shift 31 with one patrol check left",
                      (31, (0, 1, 1, E["STRIKE"])), (game.r("turn"), watch(game)))

    with journey.step("cross-the-missed-check", "Run the next shift from town and see what the remote account can tell you"):
        run_shifts(journey, 1)
        journey.check("A stopped mine holds its last check past the due shift",
                      (32, (0, 1, 1, E["STRIKE"])), (game.r("turn"), watch(game)))
        remote_forecast(journey, 9)

    with journey.step("see-the-suspended-watch", "Return to Red Abbey and read why its last patrol check is still waiting"):
        game.back("RISK")
        before = account(game)
        game.travel(ABBEY)
        journey.page("MINE", ABBEY)
        journey.money_time(before, quarters=4, expense=0, receipt=0)
        PATROL.risk_from_mine(game, ABBEY)
        journey.page("RISK", ABBEY)
        journey.check("The paused watch cannot be bought again", None, game.find(HIRE, ABBEY))
        read_forecast(journey)
        journey.text("Patrol checks left 1", "Check after service resumes.")
        journey.check("The countdown is still frozen after the return trip", (0, 1, 1, E["STRIKE"]), watch(game))

    with journey.step("settle-and-restart-service", "Pay the $2 wage arrears and add $24 to the Red Abbey till"):
        before = account(game)
        game.back("RISK")
        game.back("UPKEEP")
        journey.text("Condition Arrears", "Service bill $2")
        journey.choose(RELIEVE, ABBEY, "CONFIRM", label="Settle and add $24")
        journey.text("Red Abbey", "Restore service $2", "Add $24 to the pit till.", "House pays $26")
        journey.witness("abbey-arrears-quote",
                        "The $26 charge clears $2 in wage arrears and puts $24 into Red Abbey’s till.")
        journey.choose("OP_ACCEPT", 0, "NEWS", label="Sign")
        journey.text("Red Abbey", "Settled arrears $2", "Sent $24 to the pit.", "Pit till now $24")
        journey.money_time(before, quarters=1, expense=26, receipt=0)
        journey.check("Restoring service keeps the last patrol check and starts a fresh countdown",
                      (0, 1, 13, 0), watch(game))

    with journey.step("check-the-resumed-watch", "Read the restored forecast and see when the saved patrol check will run"):
        before = account(game)
        game.back("UPKEEP")
        journey.choose("PG_RISK", ABBEY, "RISK", label="Forecast and patrols", target_subject=ABBEY)
        local_forecast(journey, 1, 13, 60)
        journey.same("Reading the restored forecast spends nothing", before, account(game))


CHECKPOINT = LESSONS / "checkpoints/two-quiet-watches.sav"
PATROL_LIFETIME = Scenario(
    "Follow two paid Red Abbey patrol checks through expiry, then hire a fresh watch",
    "House owner of Red Abbey and Nine Bells",
    "Two Quiet Watches, Red Abbey at shift 16 with two patrol checks already paid",
    CHECKPOINT,
    renew_patrol,
)
PATROL_STRIKE = Scenario(
    "Find why the Abbey patrol stopped counting down and restore service",
    "House owner of Red Abbey and Nine Bells",
    "Two Quiet Watches, Red Abbey at shift 16 with two patrol checks already paid",
    CHECKPOINT,
    restart_service,
)
