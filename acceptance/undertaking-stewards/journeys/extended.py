"""Workshop, appointments and affordability journeys."""

import re

from driver import EDITION, LESSONS, Scenario, account, hours, load_source, normalized, selection
from playtest import E

FIXTURES = LESSONS / "checkpoints"
HOUSE = load_source("journey_house", EDITION / "after/house/revisit/replay.py")
HOME = E["HOME_PIT"]
ABBEY = E["RED_PIT"]
SALT = E["SALT"]
GLASS = E["GLASS"]
CITY = E["CITY"]


def workshop(journey):
    game = journey.game
    wares = (E["CINDER"], SALT, GLASS)

    def held():
        return tuple(game.r("inventory", item) for item in wares)

    def quote_total(prefix):
        lines = [normalized(line) for line in game.lines()]
        total = [int(match[1]) for line in lines
                 if (match := re.fullmatch(re.escape(prefix) + r" \$(\d+)", line))]
        journey.check("One printed lot total", 1, len(total))
        return total[0]

    with journey.step("return-to-the-exchange", "Resume in Saint Orra and open the Exchange inventory"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.check("At Saint Orra with nine Cinder, no Salt and three Glass",
                      (CITY, (9, 0, 3)), (game.r("where"), held()))
        game.district(4)
        journey.page("MARKET")

    with journey.step("buy-a-salt-input", "Review a Salt quote, cancel to the same row, then buy one unit"):
        journey.choose("PG_GOOD", SALT, "GOOD", label="Salt", target_subject=SALT)
        buy = E["OP_ACTION"] + E["ACT_BUY_GOOD"]
        game.highlight(buy, SALT)
        row = selection(game)
        before = account(game)
        supply = game.r("supply", SALT)
        journey.choose(buy, SALT, "GOOD", label="Buy lot", target_subject=SALT)
        price = quote_total("House pays")
        journey.witness("salt-price", "The quote is for one Salt. Press B to cancel the first offer.")
        game.back("GOOD")
        journey.same("Cancel restores the Salt purchase row", row, selection(game))
        journey.same("Cancelled purchase leaves cash, time and inventory",
                     (before, (9, 0, 3), supply), (account(game), held(), game.r("supply", SALT)))
        journey.choose(buy, SALT, "GOOD", label="Buy lot", target_subject=SALT)
        game.key("a", "GOOD")
        journey.text("BOUGHT Salt", "Units traded 1")
        journey.check("Signed one unit at the promised price", price, game.r("act_cost"))
        journey.money_time(before, quarters=1, expense=price, receipt=0)
        journey.check("One Salt moved from the Exchange to the House",
                      ((9, 1, 3), supply - 1), (held(), game.r("supply", SALT)))
        game.back("GOOD")
        game.back("MARKET")

    with journey.step("make-guest-glass", "Follow Glass to the glasshouse, confirm the recipe and run one guest batch"):
        journey.choose("PG_GOOD", GLASS, "GOOD", label="Glass", target_subject=GLASS)
        game.highlight("PG_MILL", 0)
        row = selection(game)
        journey.choose("PG_MILL", 0, "MILL", label="Make Glass", target_subject=0)
        journey.text("Use 1 Cinder", "Use 1 Salt")
        review = E["OP_REVIEW"] + E["ACT_MAKE"]
        before = account(game)
        journey.choose(review, 0, "CONFIRM", label="Make one")
        journey.text("One batch", "Per batch $4")
        journey.witness("glass-quote", "One batch uses one Cinder and one Salt. The workshop charges $4.")
        journey.choose("OP_ACCEPT", 0, "MILL", target_subject=0)
        journey.text("Made 1 Glass")
        journey.money_time(before, quarters=2, expense=4, receipt=0)
        journey.check("One guest batch consumed both inputs and made one Glass", (8, 0, 4), held())
        game.back("GOOD")
        journey.same("Back from the workshop restores the highlighted Glass action", row, selection(game))

    with journey.step("sell-the-new-glass", "Sell one Glass and check the signed receipt and ledger"):
        sell = E["OP_ACTION"] + E["ACT_SELL_GOOD"]
        before = account(game)
        journey.choose(sell, GLASS, "GOOD", label="Sell lot", target_subject=GLASS)
        price = quote_total("House earns")
        game.key("a", "GOOD")
        journey.text("SOLD Glass", "Units traded 1", f"House earns ${price}")
        journey.witness("glass-receipt", "The sales receipt shows the price for one Glass. The House ledger also includes this shift’s other transactions.")
        journey.check("Only one lot left the shelf", (8, 0, 3), held())
        journey.check("A signed one-unit sale carries the quoted price",
                      (GLASS, price), (game.r("act_good"), game.r("act_value")))
        after = account(game)
        journey.check("Sale takes one quarter", 1, after["elapsed_quarters"] - before["elapsed_quarters"])
        income = after["receipts"] - before["receipts"]
        expense = after["expenses"] - before["expenses"]
        journey.check("Receipts include the Glass sale before any shift-bell settlements", True, income >= price)
        journey.check("Cash follows the receipt and shift-bell settlements",
                      income - expense, after["cash"] - before["cash"])
        game.back("GOOD")
        journey.page("GOOD", GLASS)


def officer(journey):
    game = journey.game
    prospect = 13
    candidate = "Ansel Beck"

    def authority():
        journey.page("RISK", ABBEY)
        game.tab(1)
        game.leaf(1)
        matches = [int(match[1]) for line in game.lines()
                   if (match := re.fullmatch(r"Repair authority (\d+)", normalized(line)))]
        journey.check("Red Abbey forecast prints one repair authority value", 1, len(matches))
        return matches[0]

    with journey.step("find-vacant-stewardship", "Start at Red Abbey and open the hiring hall from its vacant post"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.page("MINE", ABBEY)
        journey.check("Red Abbey has a vacancy in the local post and the House Works office",
                      (0, 0), (game.lease(ABBEY, "officer"), hours(game, "office", 0)))
        game.pick("PG_UPKEEP", ABBEY)
        game.check_map_destination("UPKEEP")
        game.nav("POST", ABBEY)
        journey.page("POST", ABBEY)
        journey.text("Current steward Vacant")
        game.highlight("PG_CANDIDATES", 0)
        vacancy = selection(game)
        journey.choose("PG_CANDIDATES", 0, "CANDIDATES", label="Visit the hiring hall")
        game.highlight("PG_CANDIDATE", prospect)
        hall = selection(game)
        journey.choose("PG_CANDIDATE", prospect, "CANDIDATE", label=candidate, target_subject=prospect)
        journey.text(candidate)

    with journey.step("cancel-and-sign-retainer", "Check Ansel’s $14 retainer, back out to Red Abbey, then hire"):
        before = account(game)
        recruit = E["OP_REVIEW"] + E["ACT_RECRUIT"]
        journey.choose(recruit, prospect, "CONFIRM", label="Hire for $14")
        journey.text(candidate, "Fee $14")
        journey.witness("beck-retainer", "Hiring Ansel costs $14. You still need to choose where he works.")
        game.back("CANDIDATE")
        game.back("CANDIDATES")
        journey.same("The hiring hall restores Ansel’s row", hall, selection(game))
        game.back("POST")
        journey.same("The hiring hall returns to the Red Abbey vacancy", vacancy, selection(game))
        journey.same("Cancelling an unsigned retainer leaves the ledger", before, account(game))
        game.nav("CANDIDATES", 0)
        game.nav("CANDIDATE", prospect)
        journey.choose(recruit, prospect, "CONFIRM")
        roster_before = {slot for slot in range(E["STAFF"]) if game.agent(slot, "hired")}
        journey.choose("OP_ACCEPT", 0, "NEWS")
        journey.text(candidate, "Retainer $14")
        hired = [slot for slot in range(E["STAFF"]) if game.agent(slot, "hired") and slot not in roster_before]
        journey.check("Exactly one new officer joined the House", 1, len(hired))
        slot, = hired
        seat = slot + 1
        journey.check("Hiring leaves the working post and Works office open",
                      (0, 0), (game.lease(ABBEY, "officer"), hours(game, "office", 0)))
        journey.money_time(before, quarters=1, expense=14)

    with journey.step("appoint-working-post", "Appoint Ansel to Red Abbey and keep Nine Bells’ steward"):
        journey.choose("PG_WATCH", slot, "WATCH", label="Choose a working post", target_subject=slot)
        before = account(game)
        kept = game.lease(HOME, "officer")
        journey.choose(E["OP_REVIEW"] + E["ACT_ASSIGN"], (ABBEY << 4) | seat, "CONFIRM", label="Red Abbey")
        journey.text(candidate, "Red Abbey")
        journey.witness("beck-post", "This appointment puts Ansel in charge of Red Abbey.")
        journey.choose("OP_ACCEPT", 0, "NEWS")
        journey.money_time(before, quarters=1, expense=0, receipt=0)
        journey.check("Ansel holds the Red Abbey post and Nine Bells keeps its own steward",
                      (seat, kept), (game.lease(ABBEY, "officer"), game.lease(HOME, "officer")))
        journey.choose("PG_RISK", ABBEY, "RISK", label="View the forecast", target_subject=ABBEY)
        local_authority = authority()
        game.desk()
        game.tab(1)
        game.nav("OFFICERS", 0)
        game.nav("OFFICER", slot)
        journey.text(candidate)

    with journey.step("appoint-house-works", "Give Ansel the House Works office and check both appointments"):
        game.highlight("PG_OFFICE", slot)
        dossier = selection(game)
        journey.choose("PG_OFFICE", slot, "OFFICE", label="Choose a House office", target_subject=slot)
        before = account(game)
        journey.choose(E["OP_REVIEW"] + E["ACT_OFFICE"], seat, "CONFIRM", label="Works")
        journey.text("Working posts stay in force.", "No fee is due.", candidate)
        journey.witness("beck-works", "Ansel can take the House office and keep his post at Red Abbey.")
        game.back("OFFICE")
        game.back("OFFICER")
        journey.same("Back restores Ansel’s personnel file", dossier, selection(game))
        journey.same("Reading a second appointment has no fee or time cost", before, account(game))
        journey.choose("PG_OFFICE", slot, "OFFICE", target_subject=slot)
        journey.choose(E["OP_REVIEW"] + E["ACT_OFFICE"], seat, "CONFIRM")
        journey.choose("OP_ACCEPT", 0, "NEWS")
        journey.money_time(before, quarters=1, expense=0, receipt=0)
        journey.check("The same hire holds both jobs", (seat, seat),
                      (game.lease(ABBEY, "officer"), hours(game, "office", 0)))
        game.here()
        journey.page("MINE", ABBEY)
        journey.text("Ansel Beck")
        game.pick("PG_UPKEEP", ABBEY)
        game.check_map_destination("UPKEEP")
        game.tab(0)
        journey.choose("PG_RISK", ABBEY, "RISK", label="Forecast and patrols", target_subject=ABBEY)
        journey.check("Works adds one point of Ansel’s repair authority at Red Abbey",
                      local_authority + 1, authority())


def lease(journey):
    game = journey.game
    lease_review = E["OP_REVIEW"] + E["ACT_BUY"]
    paid_work = E["OP_REVIEW"] + E["ACT_WORK"]

    with journey.step("seek-a-second-lease", "Resume with $51 and ride to the unleased Red Abbey"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.check("Opening House cash and ownership", (51, 1, 0),
                      (game.r("cash"), game.lease(HOME, "owned"), game.lease(ABBEY, "owned")))
        game.travel(ABBEY)
        journey.page("LAND", ABBEY)
        journey.text("Red Abbey")
        game.highlight(lease_review, ABBEY)
        deed = selection(game)

    with journey.step("inspect-the-shortfall", "Open the $53 lease, follow Find work, cancel the job and return to the same refusal"):
        before = account(game)
        journey.choose(lease_review, ABBEY, "CONFIRM", label="Take the lease")
        journey.text("House needs $2 more.", "Lease price $53")
        journey.witness("lease-shortfall", "The House is $2 short. Choose Find work to review a paying job.")
        journey.check("There is no legal sign option", None, game.find("OP_ACCEPT"))
        game.highlight("PG_SHIFT", 0)
        remedy = selection(game)
        journey.choose("PG_SHIFT", 0, "SHIFT", label="Find work")
        journey.choose(paid_work, 0, "CONFIRM", label="Work a gang")
        journey.text("Your job pays $6")
        game.back("SHIFT")
        game.back("CONFIRM")
        journey.same("The remedy returns to the exact refused Red Abbey quote", remedy, selection(game))
        journey.same("Reading and cancelling the remedy has no side effects", before, account(game))
        game.back("LAND")
        journey.same("Back restores Red Abbey’s lease row", deed, selection(game))

    with journey.step("earn-the-shortfall", "Take the $6 gang job and return to the Red Abbey lease with enough cash"):
        journey.choose(lease_review, ABBEY, "CONFIRM", label="Take the lease")
        journey.choose("PG_SHIFT", 0, "SHIFT", label="Find work")
        before = account(game)
        receipt_before = HOUSE.receipt_state(game)
        journey.choose(paid_work, 0, "CONFIRM", label="Work a gang")
        journey.choose("OP_ACCEPT", 0, "SHIFT", label="Take the job")
        delivered = receipt_before["nine_bells_cash_in_transit"]
        journey.check("The remittance and wage arrive together", 26, delivered)
        journey.money_time(before, quarters=4, expense=0, receipt=6 + delivered)
        game.back("LAND")
        journey.same("The funded return restores the same Red Abbey lease row", deed, selection(game))
        journey.check("Paid work does not sign the lease", 0, game.lease(ABBEY, "owned"))

    with journey.step("buy-the-lease", "Review the now-affordable lease and sign for Red Abbey"):
        before = account(game)
        journey.choose(lease_review, ABBEY, "CONFIRM", label="Take the lease")
        journey.text("House cash $83", "Lease price $53", "House after payment $30")
        journey.witness("funded-lease", "If you sign, you will own two mines and have $30 left in the House.")
        journey.choose("OP_ACCEPT", 0, "MINE", label="Sign", target_subject=ABBEY)
        journey.money_time(before, quarters=1, expense=53, receipt=0)
        journey.check("House owns Nine Bells and Red Abbey with $30 left", (1, 1, 30),
                      (game.lease(HOME, "owned"), game.lease(ABBEY, "owned"), game.r("cash")))


def freight(journey):
    game = journey.game
    invoice = E["OP_REVIEW"] + E["ACT_INVOICE"]
    eberl = 4
    with journey.step("find-the-eberl-invoice", "Open Trade, find Freight tenders and select Eberl’s Glass waybill"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        game.desk()
        game.tab(3)
        journey.choose("PG_TENDERS", 0, "TENDERS", label="Freight tenders")
        journey.choose("PG_WAYBILL", eberl, "WAYBILL", label="Eberl", target_subject=eberl)
        journey.check("Opening Glass inventory", 3, game.r("inventory", GLASS))

    with journey.step("cancel-glass-invoice", "Review the $34 invoice and Back out to the same Glass waybill"):
        game.highlight(invoice, 0)
        row = selection(game)
        before = account(game)
        journey.choose(invoice, 0, "CONFIRM", label="Invoice for $34")
        journey.check("Typed invoice subject and action", (E["ACT_INVOICE"], 0), (game.u("code"), game.u("arg")))
        game.back("WAYBILL")
        journey.same("Cancel restores the numbered waybill and exact invoice row", row, selection(game))
        journey.same("Cancelling leaves the House account", before, account(game))
        journey.check("Unsigned cargo remains in the House", 3, game.r("inventory", GLASS))

    with journey.step("collect-the-glass-invoice", "Sign the order, deliver one Glass and collect the freight receipt"):
        journey.choose(invoice, 0, "CONFIRM", label="Invoice for $34")
        journey.choose("OP_ACCEPT", 0, "FREIGHT", label="Sign the waybill")
        journey.check("Exactly one Glass delivered", 2, game.r("inventory", GLASS))
        journey.check("The agreed freight gross is $34", 34, game.r("act_value"))
        journey.money_time(before, quarters=4, expense=0, receipt=35)
        journey.witness("signed-freight-receipt", "Eberl paid $34 for the shipment. The railway earned the other $1.")
        game.back("WAYBILL")
        journey.page("WAYBILL", eberl)
        journey.check("The paid invoice cannot be signed twice", None, game.find(invoice, 0))


def summit(journey):
    game = journey.game
    advance = E["OP_ACTION"] + E["ACT_ADVANCE"]
    wares = ("GLASS", "COIL", "SEAL")

    def offerings():
        return tuple(game.r("inventory", E[name]) for name in wares)

    with journey.step("check-the-summit-cargo", "Resume at Mount Orra before the rite and check the three offerings"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.page("MOUNT")
        journey.check("At the summit before any rite round", (E["PEAK"], 0, 0, (1, 1, 1)),
                      (game.r("where"), game.r("round"), game.r("ending"), offerings()))

    with journey.step("choose-to-seal-the-mountain", "Choose the seal route and verify the commitment leaves the three offerings"):
        before = account(game)
        journey.choose(E["OP_ACTION"] + E["ACT_RITE"], 1, "HOURS_REVIEW", label="Seal the mountain")
        journey.text("Keep your resolve", "Giving one of the named")
        journey.witness("resolve", "An offering can reduce the amount of resolve you lose. Check the cost beside each answer.")
        game.back("CLASH")
        journey.same("The rite starts before any money or time changes", before, account(game))
        journey.check("The seal route is chosen", (1, 0, (1, 1, 1)),
                      (game.r("route"), game.r("round"), offerings()))

    for index, ware in enumerate(wares):
        label = ware.title()
        with journey.step(f"offer-{ware.lower()}", f"Give one {label} in the displayed rite round"):
            before = offerings()
            clock = account(game)
            journey.choose(advance, 0, "END" if index == 2 else "CLASH", label=f"Give 1 {label}")
            after = tuple(n - int(i == index) for i, n in enumerate(before))
            journey.check("Only the requested offering was consumed", after, offerings())
            journey.check("Round recorded exactly once", index + 1, game.r("round"))
            journey.check("Expected passage of the rite clock", clock["turn"] + int(index < 2), game.r("turn"))

    with journey.step("read-the-last-ledger", "Read the ending ledger, then return to the sealed ending"):
        end = account(game)
        journey.check("Sealed ending recorded at Mount Orra", (E["SEALED"], E["PEAK"], 3),
                      (game.r("ending"), game.r("where"), game.r("round")))
        journey.choose("PG_SCORE", 0, "SCORE", label="Read the last ledger")
        journey.witness("last-ledger", "From the ledger you can read the final testimony or your record. B shows the ending again.")
        journey.same("The last ledger is a read, with no clock or cash changes", end, account(game))
        game.back("END")
        journey.check("Back preserves the published ending", E["SEALED"], game.r("ending"))


EXTENDED = {
    "buy-make-and-sell-glass": Scenario(
        "Buy Salt, make Glass and sell the finished batch", "House trader in Saint Orra",
        "$32 and three Glass on hand, Cinder but no Salt, and access to the guest glasshouse",
        FIXTURES / "glass-for-white-stair.sav", workshop),
    "retainer-post-and-office": Scenario(
        "Hire Ansel Beck, give him Red Abbey and the House Works office", "House owner staffing Red Abbey",
        "The Widows’ Claim, with Red Abbey owned but unstaffed", FIXTURES / "the-widows-claim.sav", officer),
    "earn-the-red-abbey-lease": Scenario(
        "Recover from an unaffordable purchase and sign a second lease", "Lessee travelling from Nine Bells",
        "A Second Mine, $51 before a $53 lease with a remittance coming", FIXTURES / "a-second-mine.sav", lease),
    "deliver-an-eberl-waybill": Scenario(
        "Deliver a Glass shipment, collect the freight receipt and verify the invoice is closed",
        "House trader using the regional freight service", "Glass for White Stair with Eberl’s active $34 invoice",
        FIXTURES / "glass-for-white-stair.sav", freight),
    "seal-mount-orra": Scenario(
        "Complete the seal rite and verify the ending ledger", "House owner at Mount Orra",
        "Shift 33, at the summit with Glass, Coil and Seal available",
        LESSONS / "continuation/checkpoints/51A7-shift-33-before-the-rite.sav", summit),
}
