#!/usr/bin/env python3
"""Rebuild the illustrated controller guide on the current cartridge."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
COMMON = HERE.parents[1] / "undertaking-edition/player/guide.py"
spec = spec_from_file_location("previous_guide", COMMON)
guide = module_from_spec(spec)
spec.loader.exec_module(guide)
W, M, SPAN = guide.W, guide.M, guide.SPAN
INK, TEAL, BRASS, SUB, RUST = guide.INK, guide.TEAL, guide.BRASS, guide.SUB, guide.RUST
PDF_NAME = "Undertaking-Build-002.pdf"
guide.NAMES.extend([
    "Follow a truck sale", "Pay off the bank", "Find a patrol", "Court or vault?",
    "Fund a patrol", "Count the checks", "Restart after a strike", "Set a work limit",
    "Hire and buy coal", "Watch Inez build", "Stop a work order",
])
NAMES = guide.NAMES
ENTRY = "journeys/nine-bells-first-income/"
RISK = "journeys/fund-patrol-after-vault/"
WATCH = "journeys/red-abbey-patrol-lifetime/"
STRIKE = "journeys/red-abbey-payroll-strike/"
ORDER = "instruction/standing/"
AWAY = "blind/steward/"
LOAN = "lending/practice-maturity/"


class Guide(guide.FieldGuide):
    def __init__(self, folder, out, draft=False):
        super().__init__(folder, out, draft)
        self.c.setTitle("Undertaking Build 002 | Controller & Field Guide")
        if not draft:
            cases = json.loads((folder / "journeys/summary.json").read_text())
            assert cases["passed"] and cases["rom_sha256"] == self.rom
            assert cases["symbols_sha256"] == self.build["symbols_sha256"]
            for key in ("blind", "instruction", "journeys", "lending", "patrol", "repayments", "practice", "player"):
                for relative, checksum in self.build["checks"][key].items():
                    assert sha256((folder / relative).read_bytes()).hexdigest() == checksum

    def label(self, x, top, text, *args, **kwargs):
        super().label(x, top, text.replace("BUILD 001", "BUILD 002"), *args, **kwargs)

    def page(self, section, title, intro, shots, steps, tip):
        if title == "Lend to a family":
            shots = [
                (LOAN+"review", "*Before signing.* Lend $26. Eberl pays back $37 automatically after four shifts."),
                (LOAN+"signed", "*Signed.* Signing takes a quarter shift and leaves $173 in the House."),
                (LOAN+"after-collection", "*Shift 26.* The report shows Eberl repaid $37 and Profit $11."),
            ]
            steps = [
                "Press *Right* for *Advances*. Choose *Eberl*. Tap *B* to close any lesson, then choose *Review family note*. Read the offer and sign.",
                "Close the receipt with *B*. Choose *Find work*, then *Run three shifts* and confirm. Next choose *Run one shift* and confirm.",
                "Read *Eberl repaid $37* and *Profit $11* in the shift report. The $37 includes the $26 you lent. The extra $11 is what you earned.",
            ]
            tip = ("Why did House cash rise by $80?",
                   "At Shift 26, the House got $37 from Eberl and $51 from other sources. It paid $8 in bills. Together they raised House cash by $80.")
        super().page(section, title, intro, shots, steps, tip)

    def cover(self):
        self.start()
        self.box(0, 0, W, 312, INK)
        self.image("title/title", 0, 0, W, (0, 5, 160, 97), False)
        self.box(0, 310, W, 3, BRASS)
        self.label(M, 335, "HOUSE OF HOURS    /    BUILD 002", 9.5, TEAL)
        self.label(W-M, 335, self.rom[:8].upper(), 9.5, SUB, align="right")
        self.label(M, 376, "Controller & Field Guide", 36, INK, "Times-Bold", limit=SPAN)
        self.paragraph(M, 389, SPAN, "New to Nine Bells? Start on page 2. Once the lift runs, follow your first sale on page 27. Choose a lesson below to jump to it.", 11.6, 16)
        self.rule(433)
        for col, (heading, first, last) in enumerate((
            ("FIRST SHIFT", 2, 13), ("CREW & CITY", 14, 25), ("PLAYER GOALS", 26, 37),
        )):
            x = M + col*160
            self.label(x, 454, heading, 8.9, TEAL)
            for row, n in enumerate(range(first, last + 1)):
                y = 475 + row*18.6
                self.label(x, y, f"{n:02d}", 8.9, RUST)
                self.label(x+21, y, NAMES[n-1], 9.6, INK, "Vera", limit=129)
                self.link(n, x-3, y-13, 153, 18)
        self.foot()

    def finish(self):
        # The first 26 lessons retain their old page numbers and links.
        # All images, including those lessons, come from this cartridge run.
        more_lessons(self)
        super().finish()


def more_lessons(g):
    g.page("Your first sale", "Where did the $30 go?",
           "Continue from page 4 on deed *51A7*. You chose the bank. The mine has $42. Your House has $0. You still owe the bank $76.",
           [(ENTRY+"live-truck-1", "*Live mine.* After the first truck sells, the till shows $61."),
            (ENTRY+"sell-the-first-truck", "*Pit statement.* The mine sold six ore for $30. The report shows $7 in costs.")],
           ["Choose *Enter live mine*. Wait for the first truck to sell its load, then tap *B*. Choose *Pit statement*.",
            "The mine paid $4 in wages before the sale. The bank took $7 from the $30. The mine kept $19. Add that to $42 and the till has *$61*.",
            "Choose *Read the statement*. Move to *Reported costs* and press *A*. The bell recorded wages earlier. This report covers the later sale. Tap *B* to return to the same line."],
           ("Check what you owe", "Go back to the pit books. Open *Mine works*, *Opening agreement*, then *Read details*. You owe $69. Choose *Repair note* to see why the bank rounds 25% of $30 down to $7."))

    g.page("Your first sale", "Pay off the bank",
           "Continue from page 27. The bank can collect directly from each sale. You can also move money to the House and pay the whole balance.",
           [(ENTRY+"spare-transfer-51", "*First transfer.* Send $51. Keep $4 for wages and another $6 for work."),
            (ENTRY+"reopen-the-paid-note", "*After saving and restarting.* The bank has taken $76. No more sales go towards this debt.")],
           ["Back in *Mine works*, review *Send all to House*. That leaves nothing for wages. Tap *B*. Choose *Send spare cash* and sign for $51.",
            "Run the live mine for one more truck sale. Return to the books and send $23 in spare cash. The House now has $74. The mine keeps $10.",
            "Open *Opening agreement* and choose *Settle now $62*. Check the amount, then sign. The House keeps $12. The $10 stays in the pit."],
           ("Try a third truck", "Save, reload and read the note again. Look for *Paid in full*. The next truck earns $30. The bank takes $0. After $4 in wages, the mine has $36."))

    g.page("Mine protection", "Where do I hire a patrol?",
           "Visit the mine first. Load *01 Nine Bells* from page 25. You have $27 in the House. Just read the offers for now.",
           [("patrol/mine-protection/service-forecast-and-patrols", "*Service & patrols.* From Service, press Right for Protection."),
            ("patrol/safer-mining/service-offers-patrols-and-permanent-works", "*Protection.* Choose a patrol for two checks or build a permanent improvement.")],
           ["At the mine, choose *Service & patrols*. Close any lesson with *B*. Press *Right* from *Service* to open *Protection*.",
            "Choose *Hire patrol $12*. The review shows which risks will fall. The House pays when you choose *Sign*. Tap *B* now to keep your $27.",
            "Press *Left* to return to *Service*. Choose *Forecast and patrols* to see the full odds. The mine's *Steward* tab in *Holdings* also opens the forecast."],
           ("When the hire button is missing", "From town you see the risks without patrol protection. Visit the holding to hire. If the mine already has a patrol, read *Risk forecast and odds* to check how many uses remain."))

    g.page("Mine protection", "Should I build a court or a vault?",
           "Stay at Nine Bells. Open *Permanent works and gear* from the forecast on page 29. You can also reach it from the *Protection* tab.",
           [(RISK+"price-wage-court", "*Wage court.* It reduces Politics risk. At this mine Politics is already zero."),
            (RISK+"compare-pay-chest", "*Pay chest vault.* It cuts Crime from four chances in 64 to zero.")],
           ["Choose *Wage court $16*. The number before the arrow is the current risk. The second number shows the risk after the work. Tap *B*.",
            "Choose *Pay chest vault $18*. Here Crime is the bigger problem. Choose *Sign* to build the vault. The House has $9 left.",
            "Close the receipt. The vault stays at Nine Bells. You cannot build a Wage court here now. You can still choose a court at another holding."],
           ("What does 4 in 64 mean?", "Imagine 64 tickets in a bag. Four mean Crime. The game draws one ticket per check. A quiet ticket means no incident. The forecast changes as you change your defences."))

    g.page("Mine protection", "Find the missing $3",
           "After building the vault, the House has $9. The mine still has $28. You need *House cash* to hire the patrol.",
           [(RISK+"check-patrol-shortfall", "*Refused.* With $9 in the House, you cannot sign the $12 order."),
            (RISK+"protect-next-payroll", "*Mine works.* Send $14 to the House. The mine retains $14 against an $8 payroll.")],
           ["Tap *B* until you see *Hire patrol $12*. Choose it and read the quote. Tap *B* to cancel. Return to the pit books. Open *Mine works*.",
            "Choose *Send spare cash $14* and sign. The House has $23. The mine has $14. A review of *Send all* shows what would happen if you emptied the mine till.",
            "From *Mine works*, open *Service & patrols*, then *Forecast and patrols*. Hire the patrol and sign. The House keeps $11. The mine still has $14."],
           ("Check your result", "The receipt shows two checks. Press *B*. With this vault and patrol, Nine Bells now shows *Quiet 64 in 64*. The three signatures together took three quarters of a shift."))

    g.page("Mine protection", "How long does a patrol last?",
           "Open *Player-Journeys.html*. Choose *Keep Red Abbey open and renew its patrol*. Download the starting save, then import it as on page 25.",
           [(WATCH+"inspect-the-paid-watch", "*At Red Abbey.* Two checks remain. The next one is due in three shifts."),
            (WATCH+"inspect-one-check-left", "*Back at Red Abbey.* One quiet check used one of the two you bought.")],
           ["At Red Abbey, open *Risk forecast and odds*. Read *Next check*. Ride to Saint Orra. In *Core*, open *Work*, then *Run shifts and paid jobs*. Run one shift twice.",
            "Return to Red Abbey. At Shift 20, read the forecast. The check at Shift 19 used one patrol. Go to *Core*, *Go*, *Mine books*, then *Mine works*.",
            "Sign *House to mine $24*. Ride to town. Confirm *Run three shifts* three times, then *Run one shift* twice. At Shift 32 the patrol expires."],
           ("When you visit again", "At Red Abbey, *Hire patrol $12* is back. Review the new odds before signing. The chances have changed since Shift 16. On this visit the House has $93 and keeps $81 after the hire."))

    g.page("Mine protection", "Why is the last check still there?",
           "Reload the same save. Follow page 32 to Shift 20. This time leave the $20 in the mine and skip the $24 transfer.",
           [(STRIKE+"see-the-suspended-watch", "*Work stops.* The forecast says the check must wait until service resumes."),
            (STRIKE+"abbey-arrears-quote", "*Restart.* The House pays $2 in overdue wages and puts $24 in the mine.")],
           ["Ride to town. Run three shifts three times, then two single shifts. At Shift 32, return to Red Abbey. Open *Risk forecast and odds*. One check remains.",
            "Press *B* twice to return to Service. Choose *Settle and add $24*. This order costs $26 in total. Sign it to restart work.",
            "Close the receipt and open the forecast again. One patrol check remains. The next check is now thirteen shifts away."],
           ("Try both outcomes", "Both runs started at the same mine with the same patrol. The transfer kept the crew working. Without it, the mine stopped and the patrol countdown paused."))

    g.page("Managing a mine", "Give your steward a job",
           "Load *07 Red Abbey* from page 25. You start at Nine Bells with Inez Shaw. Press *Select*. In *Work*, open *Plans and budget*.",
           [(ORDER+"one-project-modes", "*One project.* Inez finishes one surveyed job or set of connected jobs, then stops."),
            (ORDER+"standing-modes", "*Standing.* As long as she has authority and funds, Inez can start the next project.")],
           ["Choose *Thrift* for a low-cost route, *Yield* for ore or *Fuel* for coal. *Safer mining* favours shallow, well-lit routes. Review a job, then press *B*.",
            "Press *Right* for *Standing*. Choose *Yield*. Check the mine, the steward and the limit. Inez can do at most one job per shift while you are away.",
            "The $100 limit covers all work on this order, including repairs. Inez must leave at least $12 in the House. She cannot borrow for you."],
           ("Looking for a patrol or a vault?", "Leave *Plans and budget* and visit the mine. Open *Service & patrols*, then press *Right* for *Protection*. See pages 29 and 30."))

    g.page("Managing a mine", "Give Inez a crew and coal",
           "With the same save, read the Standing Yield quote. Both hands have jobs. Inez needs a free hand before she can staff another drill.",
           [(ORDER+"crew-book-from-quote", "*Crew.* Two hands, none idle. Hire one more hand for the new drill."),
            (AWAY+"standing-yield-review", "*Ready.* The first job costs $4. The whole project is estimated at $19.")],
           ["Choose *Hire or free a hand*. Open *Hire a hand $3* with *A* and sign. Leave the hand free. Tap *B* twice to return to *Standing*. Choose *Yield* again.",
            "Review the standing coal bid. This save already allows $3 per sack. Leave it in place for the trip on page 36. Use *B* to return.",
            "Check the $19 estimate. Press *Down* for *Sign standing order*, then *A*. Choose *Read the work order*. Look for $0 spent."],
           ("Three different bills", "The House pays for work and coal. The mine pays the crew. The $3 hire, future wages and coal purchases are separate from the $100 work limit."))

    g.page("Managing a mine", "Watch Inez build a drill",
           "Take the one-shift road to Saint Orra. Use *Core*, *Go*, *Holdings*, *Nine Bells*, then *Steward* and *Read work order* to check progress.",
           [(AWAY+"laid-rails", "*Shift 10.* Inez spends $4 on rail at column 12, depth 8."),
            (AWAY+"cut-gallery", "*Shift 11.* She spends $3 to dig at column 13. Total spent is $7."),
            (AWAY+"fit-drill", "*Shift 12.* She spends $12 on a drill there. Total spent is $19.")],
           ["Choose *Order and progress*. Read the *Done* line. Inez laid rail during your journey. Tap *B* to return to the order.",
            "From *Core*, open *Work*, then *Run shifts and paid jobs*. Run one shift in town. Reopen *Order and progress* and look for *Cut gallery*.",
            "Run one more shift. Read *Done* again. Look for *Fit drill* at column 13, depth 8. The new hand takes the post. Three hands now cost the mine $4 per away shift."],
           ("How much did the House pay?", "Here the hire was $3, construction was $19 and the bid bought four sacks of coal for $12. Together those cost the House $34. Other holdings can send money in at the same time."))

    g.page("Managing a mine", "Stop work without losing the drill",
           "Check the work order from town or at the mine. You can stop further building and keep the work that the steward has already finished.",
           [("instruction/cold-resume/withdrawal-quote", "*Withdrawal review.* The $19 spent stays on record. No fee to stop."),
            (AWAY+"three-posted-drills", "*Stations.* The mine has drills at 7,8 and 12,8. The new drill is at 13,8.")],
           ["Close *Order and progress* with *B*. Choose *Withdraw work order*. Check the amount spent. Press *A* on *Withdraw order*.",
            "Read the receipt. Wages and any standing coal bid continue. To stop buying coal, open *Coal orders*, then *Standing bid*. Choose *Withdraw standing bid*.",
            "Inspect the mine. If you see *No hand free*, check which posts are occupied. Inez will need another free hand to staff a fourth machine."],
           ("More ways to practise", "Open *Player-Journeys.html*. Choose a goal for the exact buttons and screens. Try sending a steward to another mine, supplying Glass to a family or investigating The Six Coats."))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--evidence", required=True, type=Path)
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    guide.write(Guide(args.evidence, args.out, args.draft))
