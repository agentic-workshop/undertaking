"""Lend House cash to Eberl and read what comes back at maturity."""

from driver import E, LESSONS, TABLE, Scenario, account, selection
from playtest import SIZE

CHECKPOINT = LESSONS / "continuation/checkpoints/51A7-shift-22-first-vote.sav"
EBERL, GRAU = 0, 1
PRINCIPAL, EBERL_RETURN, GRAU_RETURN = 26, 37, 40
LEND = E["ACT_LEND"]
REVIEW_LOAN = E["OP_REVIEW"] + LEND
REVIEW_WAIT = E["OP_REVIEW"] + E["ACT_WAIT"]


def notes(game):
    return {
        "claims": [game.r("claim", ward) for ward in range(E["WARDS"])],
        "maturities": [game.r("maturity", ward) for ward in range(E["WARDS"])],
        "leverage": game.r("leverage"),
        "repaid_families": game.r("loan_terms"),
    }


def repayments(game, shift, ward):
    log = game.s["_realm"] + TABLE["Realm"]["log"][0]
    payments = []
    for slot in range(game.r("notices")):
        record = log + slot * SIZE["Chronicle"]
        key = tuple(game.read("Chronicle", record, field) for field in ("tick", "kind", "ref"))
        if key == (shift, E["EV_REPAID"], E["DISTRICT"] + ward):
            payments.append(game.read("Chronicle", record, "value"))
    return payments


def review(journey, ward, family, due):
    journey.choose(REVIEW_LOAN, ward, "CONFIRM", label="Review family note", target_subject=ward)
    game = journey.game
    journey.check("Signature ticket names the intended advance", (LEND, ward, 0),
                  (game.u("code"), game.u("arg"), game.u("tab")))
    journey.text("Family loan", f"House of {family}", "House cash $199",
                 f"Lend ${PRINCIPAL}. In 4 shifts get ${due}.", "Automatic repayment.",
                 "House after payment $173")


def run_shifts(journey, count):
    game = journey.game
    journey.choose("PG_SHIFT", 0, "SHIFT", label="Find work $9 a shift")
    label = "Run one shift" if count == 1 else "Run three shifts"
    journey.choose(REVIEW_WAIT, count, "CONFIRM", label=label)
    journey.check("The review is for the intended number of shifts", (E["ACT_WAIT"], count),
                  (game.u("code"), game.u("arg")))
    journey.text("Run the holdings", "Time " + ("1 shift" if count == 1 else "3 shifts"))
    journey.choose("OP_ACCEPT", 0, "SHIFT", label="Run the shift" if count == 1 else label)


def play(journey):
    game = journey.game
    with journey.step("find-letters-of-credit", "Resume at the Exchange and find the House's financing options"):
        game.key("a", "RESUME")
        journey.text("Last entry Shift 22")
        journey.choose("OP_LOAD", 0, "TOWN", label="Resume the House")
        journey.text("F7 Exchange", "House $199")
        journey.witness("resume-at-the-exchange", "Practice 08 opens at the Exchange with $199 in House cash.")
        start = account(game)
        unopened = notes(game)
        journey.check("Known Practice 08 balance, shift, quarter and location", (199, 22, 0, E["CITY"]),
                      tuple(start[field] for field in ("cash", "turn", "quarter", "where")))
        journey.check("All four advances are available and no family leverage is held",
                      {"claims": [0] * E["WARDS"], "maturities": [0] * E["WARDS"],
                       "leverage": 0, "repaid_families": 0}, unopened)
        game.key("select", "DESK")
        game.tab(3)
        journey.text("[Trade]")
        journey.choose("PG_FINANCE", 0, "FINANCE", label="Letters of credit")
        journey.text("LETTERS OF CREDIT", "Lend or settle")
        journey.check("There is no city loan to settle", 0, game.r("debt"))
        journey.same("Visiting the finance desk leaves the House account untouched", start, account(game))

    with journey.step("review-and-cancel-grau", "Read how much Grau would repay, then cancel the unsigned advance"):
        journey.choose("PG_LOANS", 0, "LOANS", label="Lend or settle")
        game.key("right", "LOANS")
        journey.check("Advances tab", 1, game.u("tab"))
        journey.text("Lend $26 for 4 shifts", "Eberl", "Grau")
        game.highlight("PG_NOTEBOOK", GRAU)
        grau_row = selection(game)
        journey.choose("PG_NOTEBOOK", GRAU, "HOURS_REVIEW", label="Grau")
        journey.text("QUILL'S NOTES", "$26 and wait four shifts.")
        game.back("NOTEBOOK")
        journey.page("NOTEBOOK", GRAU)
        game.highlight(REVIEW_LOAN, GRAU)
        grau_review = selection(game)
        review(journey, GRAU, "Grau", GRAU_RETURN)
        journey.witness("grau-unsigned-quote", "Grau would take $26 and repay $40 after four shifts.")
        game.back("NOTEBOOK")
        journey.same("Cancel restores Grau's review row", grau_review, selection(game))
        game.back("LOANS")
        journey.same("Back restores Grau on the Advances tab", grau_row, selection(game))
        journey.same("Cancelling uses no cash or time", start, account(game))
        journey.same("No note or leverage was issued", unopened, notes(game))

    with journey.step("compare-eberl-terms", "Compare Eberl's return with Grau's before lending to Glassworks"):
        journey.choose("PG_NOTEBOOK", EBERL, "NOTEBOOK", label="Eberl", target_subject=EBERL)
        journey.text("Seat Glassworks")
        review(journey, EBERL, "Eberl", EBERL_RETURN)
        journey.same("Reading the second quote uses no cash or time", start, account(game))
        journey.same("Reading the quote files no note", unopened, notes(game))

    with journey.step("sign-and-read-eberls-note", "Sign for the $26 advance and read the filed $37 claim"):
        journey.choose("OP_ACCEPT", 0, "NEWS", label="Sign", target_subject=LEND)
        journey.text("House $173", "Eberl owes $37", "Auto payment in 4 shifts.", "Paid $26")
        journey.witness("eberl-signature-receipt", "You lent $26. Eberl will pay $37 automatically in four shifts.")
        journey.money_time(start, quarters=1, expense=PRINCIPAL, receipt=0)
        signed = {**unopened, "claims": [EBERL_RETURN, 0, 0, 0], "maturities": [4, 0, 0, 0]}
        journey.same("One note is filed and it belongs to Eberl", signed, notes(game))
        game.back("NOTEBOOK")
        journey.page("NOTEBOOK", EBERL)
        journey.choose("OP_READ", 0, "NOTEBOOK", label="Read details", target_subject=EBERL)
        journey.text("Details", "Eberl", "Filed return $37", "Auto payment in 4 shifts")
        journey.check("No second advance can be reviewed while the note is open",
                      None, game.find(REVIEW_LOAN, EBERL))

    with journey.step("check-one-shift-left", "Run three shifts and check how long Eberl still has to pay"):
        game.back("NOTEBOOK")
        journey.page("NOTEBOOK", EBERL)
        after_signature = account(game)
        run_shifts(journey, 3)
        journey.money_time(after_signature, quarters=12, expense=12, receipt=51)
        journey.check("House cash before maturity", 212, game.r("cash"))
        game.back("NOTEBOOK")
        journey.page("NOTEBOOK", EBERL)
        journey.choose("OP_READ", 0, "NOTEBOOK", label="Read details", target_subject=EBERL)
        journey.text("Eberl", "Filed return $37", "Auto payment in 1 shift", "Leverage 0")
        pending = {**signed, "maturities": [1, 0, 0, 0]}
        journey.same("The claim remains open with one shift left", pending, notes(game))
        journey.check("There is no Eberl payment at shift 25", [], repayments(game, 25, EBERL))

    with journey.step("collect-and-read-dispatch", "Run the last shift and read Eberl's repayment in the shift report"):
        game.back("NOTEBOOK")
        journey.page("NOTEBOOK", EBERL)
        before_maturity = account(game)
        run_shifts(journey, 1)
        journey.text("House $292", "House cash change +$80", "Eberl repaid $37 Profit $11",
                     "Cash change includes repayments.", "You lent $26 to each family.")
        journey.witness("maturity-shift-cash", "The $80 rise in House cash includes $37 from Eberl. You made $11 on the loan.")
        after = journey.money_time(before_maturity, quarters=4, expense=8, receipt=88)
        journey.check("The advance matures at shift 26", 26, after["turn"])
        journey.check("Cash after the maturity shift", 292, after["cash"])
        payments = repayments(game, 26, EBERL)
        journey.check("One $37 repayment was recorded for Glassworks", [EBERL_RETURN], payments)
        journey.check("Other receipts during shift 26", 51,
                      after["receipts"] - before_maturity["receipts"] - payments[0])
        journey.check("Profit on the note after recovering the $26 principal", 11,
                      payments[0] - PRINCIPAL)
        paid = {**unopened, "leverage": 1, "repaid_families": 1 << EBERL}
        journey.same("The claim clears and the House earns one leverage", paid, notes(game))
        game.key("right", "SHIFT")
        journey.text("[Reports]")
        journey.choose("PG_LETTERS", 0, "HOURS_REVIEW", label="Read dispatches")
        game.back("LETTERS")
        journey.choose("OP_READ", 0, "LETTERS", label="Dates and delivery")
        journey.text("Details", "Shift 26 Latest first", "26 Repaid $37", "Glassworks Eberl")
        journey.same("Reading the dispatch makes no ledger changes", after, account(game))

    with journey.step("return-to-paid-notebook", "Go Back to Eberl and verify the settled note and renewed offer"):
        game.back("LETTERS")
        game.back("SHIFT")
        game.back("NOTEBOOK")
        journey.page("NOTEBOOK", EBERL)
        journey.choose("OP_READ", 0, "NOTEBOOK", label="Read details", target_subject=EBERL)
        journey.text("Details", "Eberl", "Leverage 1")
        journey.witness("settled-eberl-details", "Eberl's details show one leverage after repayment.")
        game.back("NOTEBOOK")
        journey.page("NOTEBOOK", EBERL)
        journey.check("Eberl can borrow again", True, game.find(REVIEW_LOAN, EBERL) is not None)
        journey.text("Review family note")
        journey.same("Checking the renewed offer spends nothing", after, account(game))
        journey.same("Reading leaves the note closed and leverage intact", paid, notes(game))


FAMILY_LOAN = Scenario(
    "Lend to Eberl and account for the repayment",
    "A House lender funding Glassworks from Saint Orra",
    "Practice 08 Family Loan, at the Exchange on shift 22 with $199 and no open advance",
    CHECKPOINT, play,
)
