"""Recover from a refused city loan, with no extra signature or stale refusal."""

from driver import LESSONS, Scenario, account, selection
from playtest import E

CREDIT = E["OP_REVIEW"] + E["ACT_CREDIT"]
SETTLE = E["OP_REVIEW"] + E["ACT_SETTLE"]


def refinance(journey):
    game = journey.game

    def debt():
        return tuple(game.r(field) for field in ("creditor", "debt", "deadline", "borrowed", "heat"))

    def position():
        return account(game), debt(), game.r("inventory", E["GLASS"])

    with journey.step("read-city-financing", "Find out how much the House owes the Exchange Bank"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.page("TOWN")
        before = position()
        journey.check("In Saint Orra with $39 and one city loan", (E["CITY"], 39, (1, 28, 14, 48, 0)),
                      (before[0]["where"], before[0]["cash"], debt()))
        game.desk()
        game.tab(3)
        journey.choose("PG_FINANCE", 0, "FINANCE", label="Letters of credit")
        journey.text("House cash $39", "Exchange Bank due $28")

    with journey.step("check-the-glass-commission", "Could a delivery raise enough money without a loan?"):
        game.highlight("PG_DEMAND", 0)
        offer = selection(game)
        journey.choose("PG_DEMAND", 0, "DEMAND", label="Trade commission")
        journey.text("Deliver 1 Glass", "Held 0 Glass", "Payment $13")
        journey.check("No Glass to deliver", 0, before[2])
        journey.witness("commission-glass-needed", "The Club pays $13, but you have no Glass to deliver.")
        game.back("FINANCE")
        journey.same("Back returns to Trade commission", offer, selection(game))
        journey.same("No delivery or debt change", before, position())

    for page, who, choice, term, amount, warning, caption in (
        ("PATRON", 3, "The Marquis", "Review the Marquis's note", "Receive $70. Repay $84.",
         "One payment in 12 shifts.", "The Marquis wants $84 in one payment. If you miss it, you lose all support in one ward."),
        ("CLUB", 2, "Cinder Club", "Review Club note", "Receive $90. Repay $126.",
         "Heat rises by 2 on signing.", "The Club offers the most cash. You would owe $126 and gain two Heat."),
    ):
        with journey.step("compare-" + page.lower(), f"Read {choice} terms and return without borrowing"):
            game.highlight("PG_" + page, 0)
            lender = selection(game)
            journey.choose("PG_" + page, 0, page, label=choice)
            original = selection(game)
            journey.choose(CREDIT, who, "CONFIRM", label=term, target_subject=who)
            journey.text(amount, warning)
            journey.witness(f"offer-{who}", caption)
            game.back(page)
            journey.same("Cancel restores the loan review", original, selection(game))
            game.back("FINANCE")
            journey.same("Back returns to this lender", lender, selection(game))
            journey.same("Reading an alternative changes no debt, heat or time", before, position())

    with journey.step("refused-second-note", "Try to take a bank loan while the old note is still open"):
        journey.choose("PG_BANK", 0, "BANK", label="Exchange Bank")
        journey.choose(CREDIT, 1, "CONFIRM", label="Review bank note", target_subject=1)
        journey.text("Receive $48. Repay $56.", "$4 per shift. Term 16.")
        journey.witness("second-note-terms", "The offer shows the bank’s terms. The old $28 balance prevents a second loan.")
        journey.choose("OP_ACCEPT", 0, "BAD", label="Sign", target_subject=E["WAIT_DUE"])
        journey.text("A note is already open.", "See loans and advances")
        journey.same("Refusal changes no balance, obligation, clock or stock", before, position())

    with journey.step("check-city-payoff", "Follow the refusal to the existing loan and cancel one settlement"):
        journey.choose("PG_LOANS", 0, "LOANS", label="See loans and advances")
        journey.text("Owed $28", "Term left 14 shifts")
        row = selection(game)
        journey.choose(SETTLE, 0, "CONFIRM", label="Review city settlement")
        journey.text("Pay in full $28", "Paid from the House purse.")
        journey.witness("settlement-price", "The House can pay $28 now. Press B to check the balance again first.")
        game.back("LOANS")
        journey.same("Back restores the city settlement", row, selection(game))
        journey.same("Reading the remedy does not pay the bank", before, position())

    with journey.step("settle-the-old-city-loan", "Clear the old debt and return to the lender"):
        journey.choose(SETTLE, 0, "CONFIRM", label="Review city settlement")
        journey.choose("OP_ACCEPT", 0, "NEWS", label="Sign")
        journey.text("Debt cleared.", "Paid $28")
        journey.money_time(before[0], quarters=1, expense=28, receipt=0)
        journey.check("Balance, lender and deadline cleared exactly once", (0, 0, 0, 48, 0), debt())
        journey.witness("debt-cleared", "With $11 remaining, the House can now apply for a new loan.")
        game.back("LOANS")
        journey.text("No city loan")
        journey.check("No second payoff offered", None, game.find(SETTLE, 0))
        game.back("BANK")
        journey.text("Review bank note")
        journey.page("BANK")

    with journey.step("take-one-new-bank-note", "Accept the new bank note and verify the next instalments"):
        after_payoff = account(game)
        journey.choose(CREDIT, 1, "CONFIRM", label="Review bank note", target_subject=1)
        journey.choose("OP_ACCEPT", 0, "NEWS", label="Sign")
        journey.text("House debt $56", "Received $48")
        journey.witness("new-loan-receipt", "The House receives $48. That is borrowed cash, with $56 due.")
        journey.money_time(after_payoff, quarters=1, expense=0, receipt=48)
        game.back("BANK")
        journey.choose("PG_LOANS", 0, "LOANS", label="My loans & advances")
        journey.text("House cash $59", "Owed $56", "Term left 16 shifts")
        journey.check("One new bank loan with no Cinder Club heat", (1, 56, 16, 96, 0), debt())
        journey.check("Only settlement and the funded loan cost time", 2,
                      account(game)["elapsed_quarters"] - before[0]["elapsed_quarters"])


REFINANCE = Scenario(
    "Replace the House’s current city loan after the bank refuses a second note",
    "Proprietor comparing three offers in Saint Orra",
    "A House Patent at Shift 16, with $39 cash, $28 due to the bank and no Glass",
    LESSONS / "checkpoints/a-house-patent.sav", refinance,
)
