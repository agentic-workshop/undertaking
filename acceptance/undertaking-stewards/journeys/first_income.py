"""Use live Nine Bells sales to clear the founding debt and keep working."""

from driver import Scenario, account, choices, selection
from playtest import E, intro

HOME = E["HOME_PIT"]
SEND = E["OP_REVIEW"] + E["ACT_WITHDRAW"]
RETIRE = E["OP_REVIEW"] + E["ACT_RETIRE"]
SEND_ALL = 128 | HOME


def pit_account(game):
    return dict(
        till=game.state(intro.CASH), sold=game.state(intro.SOLD),
        gross=game.state(intro.SALES_GROSS), fuel=game.state(intro.FUEL),
        wages=game.state(intro.WAGES), orders=game.state(intro.ORDERS),
        note=game.house(intro.LOAN), balance=game.house(intro.DUE),
        paid=game.word(game.h + intro.PAID), creditor_sales=game.house(intro.SALES),
    )


def wait_for(journey, wait, cue):
    """Tie the neutral interval to the physical input that opened the view."""
    game = journey.game
    frame = game.p.frame_count
    index = len(journey.report["pad"]) - 1
    wait()
    journey.report["steps"][-1]["pause_after_input"] = dict(
        index=index, frames=game.p.frame_count - frame, cue=cue,
    )


def live_sale(journey, *, sale_number, taken, wages, ending_till):
    game = journey.game
    before = pit_account(game)
    house = account(game)
    game.highlight("OP_ENTER", HOME)
    row = choices(game)[game.u("cursor")]
    journey.check("Entry names the live mine", "Enter live mine", row["label"])
    game.key("a", "field")
    journey.check("Nine Bells is under live command", (HOME, HOME, 1),
                  (game.r("where"), game.r("active"), game.r("looking")))

    def truck_settled():
        return game.state(intro.SOLD) > before["sold"] and game.m[game.s["_mine_frame_settled"]]

    wait_for(journey, lambda: game.wait(truck_settled, 4500),
             "Wait for the six-ore truck to sell, then tap B to open the mine books.")
    journey.witness(f"live-truck-{sale_number}", "Live Nine Bells as the truck sale reaches the mine till.")
    game.key("b", "MINE")
    journey.page("MINE", HOME)
    after = pit_account(game)
    journey.check("One truck sells six ore for $30", (6, 30),
                  (after["sold"] - before["sold"], after["gross"] - before["gross"]))
    journey.check("Bank deduction and change to the founding balance", (taken, taken),
                  (after["paid"] - before["paid"], before["balance"] - after["balance"]))
    journey.check("Live wages paid before checking the till", wages, after["wages"] - before["wages"])
    journey.check("No other mine expenditure in the sale interval",
                  (before["fuel"], before["orders"]), (after["fuel"], after["orders"]))
    journey.check("Truck proceeds reconcile with the till", 30 - taken - wages, after["till"] - before["till"])
    journey.check("Mine cash when the books reopen", ending_till, after["till"])
    current = account(game)
    journey.check("A live sale stays in the mine till",
                  (house["cash"], house["receipts"], house["expenses"]),
                  (current["cash"], current["receipts"], current["expenses"]))
    journey.check("One live shift elapsed", 4, current["elapsed_quarters"] - house["elapsed_quarters"])
    journey.report["steps"][-1]["sale"] = dict(before=before, after=after)


def spare_cash(journey, *, till, payment, house):
    game = journey.game
    before = account(game)
    mine = pit_account(game)
    journey.choose(SEND, HOME, "CONFIRM", label=f"Send spare cash ${payment}")
    journey.text(f"Mine now ${till}", f"To House ${payment}", "Mine after $10", "Next payroll $4")
    journey.witness(f"spare-transfer-{payment}", "The mine keeps one field payroll and $6 for work.")
    journey.choose("OP_ACCEPT", 0, "WORKS", label="Sign", target_subject=HOME)
    journey.money_time(before, quarters=1, expense=0, receipt=payment)
    journey.text(f"House ${house} Mine $10")
    journey.same("Only the agreed cash leaves the mine", {**mine, "till": till - payment}, pit_account(game))


def first_income(journey):
    game = journey.game

    with journey.step("sign-the-nine-bells-deed", "Sign a new Nine Bells deed, seed 51A7"):
        game.key("a", "ORIGIN")
        game.pick_seed(0x51A7)
        journey.check("Blank deed carries the chosen seed and no founding loan",
                      (0x51A7, 0, 0), (game.r("seed"), game.house(intro.LOAN), game.house(intro.DUE)))

    with journey.step("price-the-repair-note", "Wait for Inez’s accident report, then read and cancel the bank’s terms"):
        game.tap("a", intro.TOWN)
        wait_for(journey, game.news, "Wait for Inez to bring the accident report, then choose Find a lender in town.")
        journey.check("Accident stopped the lift", 0, game.m[game.sim + intro.LIFT_HP])
        game.tap("a", intro.TOWN)
        game.tap("right", intro.TOWN)
        journey.check("Exchange Bank is next to Central Station", 0, game.house(intro.SITE))
        game.tap("a", intro.BANK)
        before = pit_account(game)
        game.tap("a", intro.OFFER)
        journey.check("Repair note under review", 1, game.house(intro.OFFER_ID))
        journey.witness("early-repair-terms", "The bank advances $64 and takes one quarter per sale until $76 is repaid.")
        game.tap("b", intro.BANK)
        journey.same("Back leaves the funding unsigned", before, pit_account(game))

    with journey.step("fit-the-replacement-drum", "Sign the repair note, return to Nine Bells and pay $12 to fit the drum"):
        drum = game.house(intro.DRUM)
        game.tap("a", intro.OFFER)
        game.tap("a", intro.SIGNED)
        journey.check("The note owes $76 and the $52 supplier bill leaves $54 in the till",
                      (1, 76, 52, 54), (game.house(intro.LOAN), game.house(intro.DUE),
                                       drum, game.state(intro.CASH)))
        game.tap("a", duration=68)
        game.tap("a", duration=25)
        game.tap("a")
        game.tap("a", duration=32)
        journey.check("The working lift is fitted and the mine has $42",
                      (20, 1, 42, 64), (game.m[game.sim + intro.LIFT_HP], game.r("ready"),
                                       game.state(intro.CASH), game.state(intro.ORDERS)))
        game.key("b", "INTRO")
        journey.choose("OP_HERE", HOME, "MINE", label="Open the pit books", target_subject=HOME)
        journey.check("Nine Bells is held, repaired, and at shift zero",
                      (1, HOME, 0, 0), (game.lease(HOME, "owned"), game.r("where"),
                                       game.r("turn"), game.r("cash")))

    with journey.step("sell-the-first-truck", "Enter the live mine, let the first truck sell and read the pit statement"):
        live_sale(journey, sale_number=1, taken=7, wages=4, ending_till=61)
        game.highlight("PG_REPORT", HOME)
        report_return = selection(game)
        journey.choose("PG_REPORT", HOME, "REPORT", label="Pit statement", target_subject=HOME)
        journey.text("Filed ore sold 6", "Reported sales $30", "Reported costs $7", "Mine till $61")

    with journey.step("check-reported-costs", "Check why the report shows $7 in costs after the mine paid $4 in wages"):
        before = account(game), pit_account(game)
        journey.choose("OP_READ", 0, "REPORT", label="Read the statement", target_subject=HOME)
        game.highlight("PG_MANUAL", 73)
        saved = selection(game)
        journey.choose("PG_MANUAL", 73, "MANUAL", label="Reported costs $7", target_subject=73)
        journey.text("Expenses", "Reported costs cover one", "bell can record wages before a")
        journey.witness("sale-interval", "The bell recorded wages before the truck sold. The $7 is the later bank payment.")
        game.back("REPORT")
        journey.same("Back returns to the Reported costs link", saved, selection(game))
        game.back("REPORT")
        journey.same("Reading the statement and help uses no time or money", before, (account(game), pit_account(game)))

    with journey.step("reconcile-the-banks-share", "Return to Mine works and match the bank’s take to the first truck"):
        before = account(game), pit_account(game)
        game.back("MINE")
        journey.same("Back restores the Pit statement row", report_return, selection(game))
        journey.choose("PG_WORKS", HOME, "WORKS", label="Mine works Pit till $61", target_subject=HOME)
        journey.text("House $0 Mine $61", "Next bills $4")
        game.highlight("PG_NOTE", HOME)
        note_return = selection(game)
        journey.choose("PG_NOTE", HOME, "NOTE", label="Opening agreement", target_subject=HOME)
        game.highlight("OP_READ", HOME)
        details_return = selection(game)
        journey.choose("OP_READ", HOME, "NOTE", label="Read details", target_subject=HOME)
        journey.text("Due $69", "Taken to date $7", "Bank takes 25% per sale.")
        journey.witness("first-truck-bank-deduction", "The note shows $7 taken from the first $30 sale and $69 still due.")
        game.key("down", "NOTE")
        bank_link = selection(game)
        journey.choose("PG_MANUAL", 248, "MANUAL", label="Repair note Due $69", target_subject=248)
        journey.text("Exchange Bank", "Bank takes 25% of each sale")
        game.leaf(1)
        journey.text("$30 sale pays $7")
        game.back("NOTE")
        journey.same("Back highlights the same Repair note and balance", bank_link, selection(game))
        game.back("NOTE")
        journey.same("Back restores the Read details row", details_return, selection(game))
        journey.same("Reading both accounts leaves balances and time unchanged", before, (account(game), pit_account(game)))

    with journey.step("keep-cash-for-payroll", "Cancel sending all cash and send only the $51 spare"):
        game.back("WORKS")
        journey.same("Back restores the Opening agreement row", note_return, selection(game))
        game.highlight(SEND, SEND_ALL)
        transfer_return = selection(game)
        before = account(game), pit_account(game)
        journey.choose(SEND, SEND_ALL, "CONFIRM", label="Send all to House $61")
        journey.text("Mine after $0", "Next payroll $4", "short by $4", "Cancel transfer")
        journey.check("Cancel is selected for a payroll shortfall", E["OP_BACK"], game.options()[game.u("cursor")][0])
        game.back("WORKS")
        journey.same("Cancelling restores the Send all row", transfer_return, selection(game))
        journey.same("Cancelling leaves both balances and time unchanged", before, (account(game), pit_account(game)))
        spare_cash(journey, till=61, payment=51, house=51)

    with journey.step("sell-the-second-truck", "Return underground and sell another six ore"):
        game.back("MINE")
        live_sale(journey, sale_number=2, taken=7, wages=0, ending_till=33)

    with journey.step("fund-the-payoff", "Send the second $23 surplus. Keep enough for payroll and read the remaining note"):
        journey.choose("PG_WORKS", HOME, "WORKS", label="Mine works Pit till $33", target_subject=HOME)
        spare_cash(journey, till=33, payment=23, house=74)
        journey.choose("PG_NOTE", HOME, "NOTE", label="Opening agreement", target_subject=HOME)
        journey.text("Due $62", "Taken to date $14", "House $74")

    with journey.step("clear-the-founding-debt", "Review and cancel the payoff once, then sign the $62 payment"):
        game.highlight(RETIRE, HOME)
        payoff_return = selection(game)
        before = account(game)
        mine = pit_account(game)
        journey.choose(RETIRE, HOME, "CONFIRM", label="Settle now $62")
        journey.text("Founding agreement", "Pay in full $62", "Paid from the House purse.")
        journey.witness("founding-debt-payoff", "The House can now settle the whole note. The $10 in the mine stays there.")
        game.back("NOTE")
        journey.same("Cancelling restores Settle now at Nine Bells", payoff_return, selection(game))
        journey.same("Cancelling pays nothing and moves no time", (before, mine), (account(game), pit_account(game)))
        journey.choose(RETIRE, HOME, "CONFIRM", label="Settle now $62")
        journey.choose("OP_ACCEPT", 0, "NOTE", label="Sign", target_subject=HOME)
        journey.money_time(before, quarters=1, expense=62, receipt=0)
        journey.same("Bank collects $76 including the two deductions. The pit till stays at $10.",
                     {**mine, "balance": 0, "paid": 76}, pit_account(game))
        journey.text("Due $0", "No more sale deductions.", "Paid in full", "House $12")
        journey.check("No repeat settlement after payoff", None, game.find(RETIRE, HOME))

    with journey.step("reopen-the-paid-note", "File the journal, power-cycle and check the note is still paid"):
        game.back("WORKS")
        game.back("MINE")
        saved = account(game), pit_account(game)
        game.save()
        journey.same("Filing changes neither the clock nor the accounts", saved, (account(game), pit_account(game)))
        journey.restart()
        game = journey.game
        game.resume(saved[0]["turn"])
        journey.page("MINE", HOME)
        journey.same("The House, mine and bank accounts survive the cold boot", saved, (account(game), pit_account(game)))
        journey.choose("PG_WORKS", HOME, "WORKS", label="Mine works Pit till $10", target_subject=HOME)
        journey.choose("PG_NOTE", HOME, "NOTE", label="Opening agreement", target_subject=HOME)
        journey.text("Due $0", "No more sale deductions.", "Paid in full", "House $12")

    with journey.step("keep-the-next-truck-sale", "Sell the next live truck and verify that the bank takes nothing"):
        game.back("WORKS")
        game.back("MINE")
        live_sale(journey, sale_number=3, taken=0, wages=4, ending_till=36)
        journey.choose("PG_REPORT", HOME, "REPORT", label="Pit statement", target_subject=HOME)
        journey.text("Filed ore sold 6", "Reported sales $30", "Reported costs $0", "Mine till $36")


FIRST_INCOME = Scenario(
    "Use Nine Bells’ live sales to clear the founding debt and keep the next truck’s proceeds",
    "First-time proprietor learning to operate Nine Bells",
    "Blank cartridge, seed 51A7, no existing journal",
    None, first_income,
)
