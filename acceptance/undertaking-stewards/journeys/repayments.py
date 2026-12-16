#!/usr/bin/env python3
"""Follow concurrent family notes and a loss-making renewal using the controller."""

from argparse import ArgumentParser
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]
sys.dont_write_bytecode = True
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from driver import E, TABLE, Journey, Mismatch, account, digest, normalized, selection
from family_loan import CHECKPOINT, EBERL, EBERL_RETURN, GRAU, GRAU_RETURN, LEND, PRINCIPAL
from family_loan import REVIEW_LOAN, REVIEW_WAIT, notes, repayments
from playtest import SIZE

REVIEW_WORK = E["OP_REVIEW"] + E["ACT_WORK"]
FALK, LUTZ = 2, 3
FALK_RETURN, LUTZ_RETURN = 35, 38
FAMILIES = {EBERL: "Eberl", GRAU: "Grau", FALK: "Falk", LUTZ: "Lutz"}
PRACTICE_08_SHA256 = "359e68eac34858546900e491ad1168b27905c4553f57010aba55534cc93f93d1"


def open_advances(journey):
    game = journey.game
    with journey.step("open-practice-eight", "Resume Practice 08 and open the Advances tab at the Exchange"):
        game.key("a", "RESUME")
        journey.choose("OP_LOAD", 0, "TOWN", label="Resume the House")
        journey.check("Practice 08 House at the Exchange", (22, 0, 199, E["CITY"]),
                      (game.r("turn"), account(game)["quarter"], game.r("cash"), game.r("where")))
        journey.check("No outstanding notes or existing leverage",
                      {"claims": [0] * E["WARDS"], "maturities": [0] * E["WARDS"],
                       "leverage": 0, "repaid_families": 0}, notes(game))
        game.key("select", "DESK")
        game.tab(3)
        journey.choose("PG_FINANCE", 0, "FINANCE", label="Letters of credit")
        journey.choose("PG_LOANS", 0, "LOANS", label="Lend or settle")
        game.tab(1)
        journey.text("Eberl", "Grau")


def open_notebook(journey, ward):
    game = journey.game
    if game.page == "NOTEBOOK":
        game.back("LOANS")
    game.pick("PG_NOTEBOOK", ward)
    if game.page == "HOURS_REVIEW":
        journey.text("QUILL'S NOTES")
        game.back("NOTEBOOK")
    journey.page("NOTEBOOK", ward)


def sign_note(journey, ward, amount, *, cancel=False, shift_receipt=0, shift_expense=0):
    game = journey.game
    opening = account(game)
    initial = notes(game)
    family = FAMILIES[ward]
    label = "Review a $4 favour" if amount < PRINCIPAL else "Review family note"
    game.highlight(REVIEW_LOAN, ward)
    selected = selection(game)

    def quote():
        journey.choose(REVIEW_LOAN, ward, "CONFIRM", label=label, target_subject=ward)
        journey.check("Advance names the intended borrower", (LEND, ward),
                      (game.u("code"), game.u("arg")))
        journey.text(f"House of {family}", f"Lend ${PRINCIPAL}. In 4 shifts get ${amount}.",
                     "Automatic repayment.")
        if amount < PRINCIPAL:
            journey.text(f"Net loss ${PRINCIPAL - amount}")

    quote()
    if cancel:
        game.back("NOTEBOOK")
        journey.same("Cancel restores the borrower's selected review row", selected, selection(game))
        journey.same("Cancel preserves the House account and note terms",
                     (opening, initial), (account(game), notes(game)))
        quote()

    journey.choose("OP_ACCEPT", 0, "NEWS", label="Sign", target_subject=LEND)
    after = journey.money_time(opening, quarters=1, expense=PRINCIPAL + shift_expense, receipt=shift_receipt)
    claims = initial["claims"].copy()
    maturities = initial["maturities"].copy()
    claims[ward] = amount
    maturities[ward] = 4
    closed_shift = after["turn"] - opening["turn"]
    signed = {**initial, "claims": claims,
              "maturities": [max(0, remaining - closed_shift) for remaining in maturities]}
    journey.same("Signature files the promised amount and applies any shift boundary", signed, notes(game))
    game.back("NOTEBOOK")


def payment_lines(game):
    return [line for line in map(normalized, game.lines())
            if any(word in line.lower() for word in ("repaid", "profit", "loss", "family payments", "you lent"))]


def check_payment_rows(journey, paid):
    expected = []
    for _, ward, amount in paid:
        result = amount - PRINCIPAL
        family = FAMILIES[ward]
        expected.append(f"{family} repaid ${amount} {'Profit' if result >= 0 else 'Loss'} ${abs(result)}")
    journey.check("Exactly one named repayment and note result for each settled note",
                  expected, [line for line in payment_lines(journey.game) if " repaid " in line])


def read_payments(journey, paid, net, witness):
    game = journey.game
    if not paid:
        journey.check("No payment or profit appears in a shift without a repayment", [], payment_lines(game))
        if witness is None:
            return

    game.highlight("OP_READ", 0)
    selected = selection(game)
    state = account(game), notes(game)
    journey.choose("OP_READ", 0, "SHIFT", label="Shift report")
    journey.text(f"House cash change {cash_change(net)}")
    if paid:
        journey.text(f"You lent ${PRINCIPAL} to each family.")
        check_payment_rows(journey, paid)
        caption = "The repayment entries name each family and show the note result."
    else:
        journey.check("After another order, the full report omits the prior payments", [], payment_lines(game))
        caption = "The new shift report shows the House cash change after the notes have cleared."
    journey.witness(witness, caption)
    game.back("SHIFT")
    journey.same("Back restores the selected report row", selected, selection(game))
    journey.same("Reading the report and going Back preserve the account and notes",
                 state, (account(game), notes(game)))
    if paid:
        check_payment_rows(journey, paid)
        journey.text(f"House cash change {cash_change(net)}")


def cash_change(delta):
    return f"{'+' if delta >= 0 else '-'}${abs(delta)}"


def check_dispatches(journey, first, last, paid, allow_evicted):
    game = journey.game
    expected = {(shift, ward): [amount] for shift, ward, amount in paid}
    oldest = None
    if allow_evicted and game.r("notices") == E["LOG_SIZE"]:
        oldest_record = game.s["_realm"] + TABLE["Realm"]["log"][0] + game.r("index") * SIZE["Chronicle"]
        oldest = game.read("Chronicle", oldest_record, "tick")
    for shift in range(first, last + 1):
        for ward in range(E["WARDS"]):
            label = f"Shift {shift}, ward {ward} repayment dispatch"
            due = expected.get((shift, ward), [])
            seen = repayments(game, shift, ward)
            if due and not seen and allow_evicted:
                journey.check(f"{label} may have rolled out of the full chronicle",
                              True, oldest is not None and oldest >= shift)
            else:
                journey.check(label, due, seen)


def run_order(journey, count, receipt, expense, *, work=False, paid=(), cancel=False, witness=None,
              allow_evicted=False):
    game = journey.game
    if game.page != "SHIFT":
        journey.choose("PG_SHIFT", 0, "SHIFT", label="Find work")
    before = account(game)
    opening_notes = notes(game)
    action, arg = (E["ACT_WORK"], 0) if work else (E["ACT_WAIT"], count)
    review = REVIEW_WORK if work else REVIEW_WAIT
    label = "Work the quay" if work else ("Run one shift" if count == 1 else "Run three shifts")
    accept = "Take the job" if work else ("Run the shift" if count == 1 else label)
    game.highlight(review, arg)
    selected = selection(game)

    def confirm():
        journey.choose(review, arg, "CONFIRM", label=label)
        journey.check("Confirmation names the intended order", (action, arg),
                      (game.u("code"), game.u("arg")))
        journey.text(f"Time {count} {'shift' if count == 1 else 'shifts'}")
        if work:
            journey.text("Your job pays $9")

    confirm()
    if cancel:
        game.back("SHIFT")
        journey.same("Cancel restores the selected shift order", selected, selection(game))
        journey.same("The canceled order makes no payment and uses no time",
                     (before, opening_notes), (account(game), notes(game)))
        confirm()

    journey.choose("OP_ACCEPT", 0, "SHIFT", label=accept)
    after = journey.money_time(before, quarters=4 * count, expense=expense, receipt=receipt)
    check_dispatches(journey, before["turn"] + 1, after["turn"], paid, allow_evicted)

    ending_notes = {**opening_notes}
    ending_notes["maturities"] = [max(0, remaining - count) for remaining in opening_notes["maturities"]]
    ending_notes["claims"] = [claim if remaining else 0 for claim, remaining in
                              zip(opening_notes["claims"], ending_notes["maturities"])]
    for _, ward, _ in paid:
        ending_notes["leverage"] += 1
        ending_notes["repaid_families"] |= 1 << ward
    journey.same("Due claims clear and each cleared claim earns one leverage", ending_notes, notes(game))

    net = after["cash"] - before["cash"]
    journey.text(f"House cash change {cash_change(net)}")
    read_payments(journey, paid, net, witness)
    family_receipts = sum(amount for _, _, amount in paid)
    journey.report.setdefault("orders", []).append(dict(
        from_shift=before["turn"], to_shift=after["turn"], order="work" if work else "wait",
        family_payments=[dict(family=FAMILIES[ward], shift=shift, returned=amount, principal=PRINCIPAL,
                              profit=amount - PRINCIPAL) for shift, ward, amount in paid],
        family_receipts=family_receipts, other_receipts=receipt - family_receipts,
        house_expenses=expense, house_cash_change=net,
    ))


def simultaneous_wait(journey):
    game = journey.game
    open_advances(journey)
    with journey.step("file-both-notes-in-one-shift", "Lend to Eberl and Grau in the same shift"):
        open_notebook(journey, EBERL)
        sign_note(journey, EBERL, EBERL_RETURN)
        open_notebook(journey, GRAU)
        sign_note(journey, GRAU, GRAU_RETURN, cancel=True)
        journey.check("Both families will repay in four shifts", (22, [4, 4, 0, 0]),
                      (game.r("turn"), notes(game)["maturities"]))

    with journey.step("run-up-to-both-payments", "Advance to the shift before both notes mature"):
        run_order(journey, 3, 51, 12)
        journey.check("Both notes remain unpaid with one shift left", [1, 1, 0, 0], notes(game)["maturities"])

    with journey.step("read-two-payments-from-first-shift", "Run three shifts and find both early repayments in the result"):
        run_order(journey, 3, 168, 16, paid=((26, EBERL, EBERL_RETURN), (26, GRAU, GRAU_RETURN)),
                  cancel=True, witness="simultaneous-repayments")

    with journey.step("run-without-a-new-payment", "Run another ordinary shift after both notes are closed"):
        run_order(journey, 1, 3, 0, witness="ordinary-shift-without-payments")


def staggered_wait(journey):
    game = journey.game
    open_advances(journey)
    with journey.step("file-notes-one-shift-apart", "Lend to Grau one shift after lending to Eberl"):
        open_notebook(journey, EBERL)
        sign_note(journey, EBERL, EBERL_RETURN)
        run_order(journey, 1, 11, 0)
        game.back("NOTEBOOK")
        open_notebook(journey, GRAU)
        sign_note(journey, GRAU, GRAU_RETURN)
        run_order(journey, 1, 37, 12)
        journey.check("Both notes are open with different due shifts", (24, [2, 3, 0, 0]),
                      (game.r("turn"), notes(game)["maturities"]))

    with journey.step("read-payments-from-two-shifts", "Run three shifts and find the payments from both due shifts"):
        run_order(journey, 3, 134, 8, paid=((26, EBERL, EBERL_RETURN), (27, GRAU, GRAU_RETURN)),
                  witness="staggered-repayments")

    with journey.step("work-after-the-notes-close", "Work the quay after the last note clears"):
        run_order(journey, 1, 46, 8, work=True, witness="quay-job-without-payments")


def four_family_wait(journey):
    game = journey.game
    paid = ((26, EBERL, EBERL_RETURN), (26, GRAU, GRAU_RETURN),
            (26, FALK, FALK_RETURN), (27, LUTZ, LUTZ_RETURN))
    open_advances(journey)
    with journey.step("file-the-four-family-notes", "Lend to every family and carry Lutz's signature into the next shift"):
        for _, ward, amount in paid[:3]:
            open_notebook(journey, ward)
            sign_note(journey, ward, amount)
        run_order(journey, 1, 11, 0)
        game.back("NOTEBOOK")
        open_notebook(journey, LUTZ)
        sign_note(journey, LUTZ, LUTZ_RETURN, shift_receipt=37, shift_expense=12)
        journey.check("Lutz's signature ends the shift and all four notes remain open", (24, 0, [2, 2, 2, 3]),
                      (game.r("turn"), account(game)["quarter"], notes(game)["maturities"]))
        run_order(journey, 1, 3, 0)

    with journey.step("receive-all-four-payments", "Run three shifts to collect the first three notes and then Lutz's note"):
        run_order(journey, 3, 241, 16, paid=paid, allow_evicted=True, witness="four-family-repayments")

    with journey.step("restore-the-four-payment-report", "Switch to Reports, inspect Holdings, then go Back and reopen the result"):
        state = account(game), notes(game)
        game.key("right", "SHIFT")
        journey.text("[Reports]")
        game.highlight("PG_TITLES", 0)
        reports_row = selection(game)
        journey.choose("PG_TITLES", 0, "TITLES", label="Inspect the books")
        game.back("SHIFT")
        journey.same("Back restores the Reports tab and its Holdings row", reports_row, selection(game))
        game.key("left", "SHIFT")
        journey.text("[Orders]")
        check_payment_rows(journey, paid)
        read_payments(journey, paid, 225, "four-family-repayments-restored")
        # Back repaints the Orders tab. Include its pulse in the recorded
        # wait so both emulators compare the settled border pixel for pixel.
        game.advance(24)
        journey.page("SHIFT")
        journey.check("Orders is still selected after the tab animation", 0, game.u("tab"))
        journey.same("Switching tabs and going Back preserve the account and notes", state, (account(game), notes(game)))

    with journey.step("run-after-four-payments", "Run a further shift and check that none of the four payments carries forward"):
        run_order(journey, 1, 3, 0, witness="shift-after-four-payments")


def work_and_repeat_loss(journey):
    game = journey.game
    open_advances(journey)
    with journey.step("file-eberls-first-note", "File Eberl's first note and run up to its due shift"):
        open_notebook(journey, EBERL)
        sign_note(journey, EBERL, EBERL_RETURN)
        run_order(journey, 3, 51, 12)

    with journey.step("read-the-quay-job-payment", "Work the quay on the due shift and reconcile the payment"):
        run_order(journey, 1, 97, 8, work=True, paid=((26, EBERL, EBERL_RETURN),),
                  witness="quay-job-repayment")

    with journey.step("reach-a-renewal-without-output", "Run the holdings until the signed reports no longer back a renewal"):
        for receipt, expense in ((43, 8), (72, 16), (23, 8), (32, 8), (9, 0)):
            run_order(journey, 3, receipt, expense)
        journey.check("Repeat quote reached on shift 41", 41, game.r("turn"))
        game.back("NOTEBOOK")
        journey.page("NOTEBOOK", EBERL)
        sign_note(journey, EBERL, 22, cancel=True)

    with journey.step("read-the-renewal-loss", "Collect $22 from Eberl after advancing $26 on the repeat note"):
        run_order(journey, 3, 9, 0)
        journey.check("The renewal has one shift left", [1, 0, 0, 0], notes(game)["maturities"])
        run_order(journey, 1, 25, 0, paid=((45, EBERL, 22),), witness="renewal-loss-repayment")

    with journey.step("leave-the-repeat-payment-behind", "Run one more shift and verify that the renewal no longer appears"):
        run_order(journey, 1, 3, 0, witness="shift-after-the-renewal")


RUNS = {
    "simultaneous-wait": simultaneous_wait,
    "staggered-wait": staggered_wait,
    "work-and-repeat-loss": work_and_repeat_loss,
    "four-family-wait": four_family_wait,
}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    if not (__debug__ and rom.is_file() and symbols.is_file()):
        parser.error("Enable Python assertions and supply the ROM's adjacent .noi file")

    provenance = dict(kind="native controller", rom_sha256=digest(rom.read_bytes()),
                      symbols_sha256=digest(symbols.read_bytes()), pyboy=version("pyboy"))
    results = {}
    for name, play in RUNS.items():
        journey = Journey(args.out / name, rom, CHECKPOINT)
        journey.report.update(provenance, journey=name)
        error = None
        try:
            seen = journey.report["checkpoint_sha256"]
            if seen != PRACTICE_08_SHA256:
                raise Mismatch("Practice 08 checkpoint hash", PRACTICE_08_SHA256, seen)
            journey.boot(journey.battery)
            play(journey)
        except (AssertionError, RuntimeError, ValueError, KeyError, IndexError) as caught:
            error = caught
        passed = journey.finish(error)
        controller_reports = journey.report["controller_reports"]
        controller_sha256 = digest((journey.out / controller_reports[0]).read_bytes()) if controller_reports else None
        results[name] = dict(passed=passed, checkpoint_sha256=journey.report["checkpoint_sha256"],
                             report=f"{name}/report.json", report_sha256=digest((journey.out / "report.json").read_bytes()),
                             controller_sha256=controller_sha256, orders=journey.report.get("orders", []))
        print(f'{"PASS" if passed else "FAIL"} {name}', flush=True)
        if not passed:
            print(str(error), file=sys.stderr)

    passed = all(run["passed"] for run in results.values())
    report = dict(provenance, passed=passed, runs=results)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    return int(not passed)


if __name__ == "__main__":
    sys.exit(main())
