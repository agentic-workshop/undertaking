#!/usr/bin/env python3
"""Build the illustrated Undertaking field guide from the verification run."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json
import re

from PIL import Image
import reportlab
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph


W, H, M = 540, 738, 36
SPAN = W - M * 2
PAPER, INK, BRASS = "#fbf4e5", "#20172d", "#af6a2e"
SUB, TEAL, RUST, EDGE, NOTE = "#574659", "#175856", "#893c2a", "#cba879", "#e8ebdc"
NAMES = [
    "Contents", "Start a game", "Find a lender", "Fix the lift", "Find your way",
    "Investigate at the Well", "Plan a railway", "Put a hand to work", "Appoint an officer",
    "Read a price", "Watch the clock", "Move money", "Risk a shortfall",
    "Inspect a creature", "Identify mine creatures", "Check equipment", "Watch a defence",
    "Study a patent", "Train the crew", "Make a sale", "Lease a mine", "Lend to a family", "Win a vote",
    "Save and return", "Practice files", "Quick answers"
]
PRACTICE_PAGE = NAMES.index("Practice files") + 1
PDF_NAME = "Undertaking-Build-001.pdf"
FONTS = Path(reportlab.__file__).parent / "fonts"
for name, file in (("Vera", "Vera.ttf"), ("VeraBold", "VeraBd.ttf")):
    pdfmetrics.registerFont(TTFont(name, FONTS / file))
pdfmetrics.registerFontFamily("Vera", normal="Vera", bold="VeraBold")


class FieldGuide:
    def __init__(self, folder, out, draft=False):
        self.folder = folder
        self.out = out
        self.files = {}
        if draft:
            self.rom = "DRAFT"
        else:
            self.build = json.loads((folder / "verification.json").read_text())
            assert self.build["verdict"] == "pass"
            self.rom = self.build["rom_sha256"]
            assert self.rom == sha256((folder / "undertaking.gbc").read_bytes()).hexdigest()
        self.c = Canvas(str(out), pagesize=(W, H), invariant=1, pageCompression=1)
        self.c.setTitle("Undertaking Build 001 | Controller & Field Guide")
        self.c.setAuthor("Undertaking")
        self.c.setSubject("Controller guide for cartridge " + self.rom[:8])
        self.number = 0
        self.logs = []

    def label(self, x, top, text, size=9, ink=TEAL, face="VeraBold", align="left", limit=None):
        c = self.c
        w = pdfmetrics.stringWidth(text, face, size)
        if limit and w > limit:
            raise ValueError((text, w, limit))
        left = x - (w if align == "right" else w / 2 if align == "center" else 0)
        assert left >= 0 and left + w <= W, (text, left, w)
        c.setFont(face, size)
        c.setFillColor(colors.HexColor(ink))
        c.drawString(left, H - top, text)

    def paragraph(self, x, top, width, text, size=11.45, line=16.1, ink=INK, face="Vera"):
        style = ParagraphStyle("body", fontName=face, leading=line, fontSize=size,
                               textColor=colors.HexColor(ink), spaceBefore=0, spaceAfter=0,
                               splitLongWords=False, allowWidows=0, spaceShrinkage=0)
        markup = re.sub(r"\*([^*]+)\*", r"<b>\1</b>", text.replace("&", "&amp;"))
        para = Paragraph(markup, style)
        _, height = para.wrap(width, H)
        if any(extra < -0.1 for extra, words in para.blPara.lines) if para.blPara.kind == 0 else any(
                l.extraSpace < -0.1 for l in para.blPara.lines):
            raise ValueError(("text too wide", self.number, text))
        para.drawOn(self.c, x, H - top - height)
        return top + height

    def box(self, x, top, w, h, fill):
        self.c.setFillColor(colors.HexColor(fill))
        self.c.rect(x, H - top - h, w, h, fill=1, stroke=0)

    def rule(self, top, x=M, width=SPAN):
        self.box(x, top, width, .65, EDGE)

    def diamond(self, x, top, r=2.5, ink=BRASS):
        self.c.saveState()
        self.c.translate(x, H - top)
        self.c.rotate(45)
        self.c.setFillColor(colors.HexColor(ink))
        self.c.rect(-r, -r, 2*r, 2*r, stroke=0, fill=1)
        self.c.restoreState()

    def image(self, src, left, top, width, clip=None, framed=True):
        path = self.folder / (src + ".png")
        im = Image.open(path).convert("RGB")
        self.files[str(path.relative_to(self.folder))] = sha256(path.read_bytes()).hexdigest()
        if clip:
            im = im.crop(clip)
        height = width * im.height / im.width
        if framed:
            self.box(left - 2, top - 2, width + 4, height + 4, INK)
            self.box(left - 1, top - 1, width + 2, height + 2, EDGE)
        # Square source pixels. A PDF reader can downsample without blurring
        # the individual letters when it draws a full page on a large display.
        im = im.resize((im.width * 4, im.height * 4), Image.Resampling.NEAREST)
        self.c.drawImage(ImageReader(im), left, H - top - height, width, height)
        return height

    def link(self, target, x, y, w, h):
        self.c.linkRect("", f"pg{target}", Rect=(x, H - y - h, x+w, H-y),
                        relative=0, thickness=0)

    def start(self):
        self.number += 1
        c = self.c
        c.bookmarkPage(f"pg{self.number}")
        c.addOutlineEntry(f"{self.number:02d}   {NAMES[self.number-1]}", f"pg{self.number}")
        self.box(0, 0, W, H, PAPER)
        self.box(0, 0, W, 5, INK)

    def foot(self):
        n = self.number
        self.rule(694)
        self.label(M, 717, f"{n:02d}", 15, TEAL, "Times-Bold")
        self.diamond(M+32, 713, 1.95)
        self.label(M+48, 716, "CONTENTS", 8.3)
        self.link(1, M+40, 697, 75, 33)
        if n != PRACTICE_PAGE:
            self.label(M+138, 716, "PRACTICE FILES", 8.3)
            self.link(PRACTICE_PAGE, M+128, 697, 106, 33)
        if n > 1:
            self.label(349, 716, "PREVIOUS", 8.3, SUB, align="right")
            self.link(n-1, 293, 697, 61, 33)
        if n < len(NAMES):
            self.label(W-M, 716, NAMES[n].upper()+"  >", 8.0, align="right", limit=138)
            self.link(n+1, 373, 697, 145, 33)
        else:
            self.label(W-M, 716, "FIRST PAGE  >", 8.3, align="right")
            self.link(1, 378, 697, 140, 33)
        self.c.showPage()

    def cover(self):
        self.start()
        self.box(0, 0, W, 331, INK)
        self.image("title/title", 0, 0, W, (0, 0, 160, 97), False)
        self.box(0, 328, W, 3, BRASS)
        self.label(M, 356, "HOUSE OF HOURS    /    BUILD 001", 9.5, TEAL)
        self.label(W-M, 356, self.rom[:8].upper(), 9.5, SUB, align="right")
        self.label(M, 400, "Controller & Field Guide", 38, INK, "Times-Bold", limit=SPAN)
        self.paragraph(M, 416, SPAN, "Start a new deed and fit your first lift on pages 2 to 4. Use the practice files on page 25 to try later shifts from a saved game.", 12, 17)
        self.rule(471)
        for col, (heading, first, last) in enumerate((
            ("GETTING STARTED", 2, 9), ("AT THE MINE", 10, 17), ("BUILD YOUR HOUSE", 18, 26),
        )):
            x = M + col * 160
            self.label(x, 493, heading, 8.7, TEAL)
            for row, page in enumerate(range(first, last + 1)):
                y = 516 + row * 18.2
                self.label(x, y, f"{page:02d}", 8.8, RUST)
                self.label(x+22, y, NAMES[page-1], 9.7, INK, "Vera", limit=126)
                self.link(page, x-3, y-13, 152, 18)
        self.foot()

    def begin(self, section, title, intro):
        self.start()
        self.label(M, 31, "UNDERTAKING", 10.2, INK)
        self.diamond(M+107, 27, 1.7)
        self.label(M+122, 31, "BUILD 001", 9, TEAL)
        self.label(W-M, 31, section.upper(), 8.7, RUST, align="right", limit=236)
        self.rule(42)
        self.label(M, 82, title, 29, INK, "Times-Bold", limit=SPAN)
        lin = self.paragraph(M, 96, SPAN, intro, 12, 17, SUB)
        if lin > 150:
            raise ValueError((title, intro))
        self.y = lin + 20

    def plates(self, shots):
        gutter = 18 if len(shots) == 2 else 13
        width = (SPAN - gutter*(len(shots)-1))/len(shots)
        bottom = self.y
        for i, (src, caption) in enumerate(shots):
            x = M + i*(width+gutter)
            h = self.image(src, x, self.y, width)
            assert h == width * 144 / 160, src
            tx, tw = x, width
            if src.startswith("plant/detail/"):
                self.image(src, x, self.y+h+10, 39, (24,56,48,80))
                tx, tw = x+46, width-46
                bottom = max(bottom, self.y+h+49)
            elif src.startswith("meter/detail-"):
                self.image(src, x, self.y+h+10, 10, (152,48,160,80))
                tx, tw = x+17, width-17
                bottom = max(bottom, self.y+h+50)
            below = self.paragraph(tx, self.y+h+9, tw, caption, 9.6, 13.4, TEAL)
            bottom = max(bottom, below)
        self.y = bottom + 13
        self.rule(self.y)
        self.y += 15

    def step(self, n, text):
        x, t = M+9, self.y+8.3
        self.c.setFillColor(colors.HexColor(INK))
        self.c.circle(x, H-t, 8.7, stroke=0, fill=1)
        self.label(x, t+3.15, str(n), 9.3, PAPER, align="center")
        self.y = self.paragraph(M+27, self.y, SPAN-27, text) + 10.4

    def sub(self, name):
        self.label(M, self.y+11, name, 10, TEAL)
        self.y += 21

    def close(self, title, tip):
        box_y = max(584, self.y+5)
        self.box(M, box_y, SPAN, 90, NOTE)
        self.box(M, box_y, 3, 90, TEAL)
        self.label(M+14, box_y+20, title.upper(), 9.0, TEAL, limit=SPAN-26)
        end = self.paragraph(M+14, box_y+29, SPAN-29, tip, 11.1, 15.4)
        self.logs.append(dict(page=self.number, body_bottom=self.y, note_bottom=end))
        if end > box_y + 88 or box_y+90 > 685:
            raise ValueError((self.number, "vertical overflow", self.y, end, tip))
        self.foot()

    def page(self, section, title, intro, shots, steps, tip):
        self.begin(section, title, intro)
        self.plates(shots)
        for i, text in enumerate(steps, 1):
            self.step(i, text)
        self.close(*tip)

    def finish(self):
        assert self.number == len(NAMES)
        self.c.save()
        report = dict(rom_sha256=self.rom, pdf_sha256=sha256(self.out.read_bytes()).hexdigest(),
                      pages=self.number, frames=self.files, layout=self.logs)
        self.out.with_suffix(".json").write_text(json.dumps(report, indent=2) + "\n")
        print(f"{self.number} pages, {len(self.files)} native images, cartridge {self.rom[:8]}")


def write(g):
    g.cover()
    g.page("First game", "Sign the Nine Bells deed",
           "Use the + pad on the handheld. In *Undertaking.html*, use the arrow keys. *Z* is A, *X* is B, *Shift* is Select and *Enter* is Start.",
           [("arrival/51A7/deed", "*A New Deed.* The seed picks a version of the world."),
            ("story/ride-for-credit/inez-ride-row", "*Inez Shaw* runs your pit. She asks you to wait in town for her report.")],
           ["On the title screen, press *A* on *Enter*. If *Read Codex* is selected, press *Up* first.",
            "On *A New Deed*, press *Select* for seed *51A7*. Leave Tutorial *Off*. If it says *On*, press *B* once. Press *A* to sign.",
            "Choose *Ride to Saint Orra* on Inez’s screen. If you stayed to try the mine, tap *B* to return to Inez. In town, look for Central Station (page 3)."],
           ("If you already have a House", "Choose *Resume the House* to continue your saved game. To start a fresh deed, save and export a copy first (page 24)."))

    g.page("First game", "Read the news and find a lender",
           "Central Station, Exchange Bank, Cinder Club and Saint’s Well are the four stops on your first visit.",
           [("arrival/51A7/first-arrival", "*Central Station.* The highlighted building is the place A opens."),
            ("story/ride-for-credit/dispatch", "*News from the pit.* Inez brings the price of a replacement drum and fitting.")],
           ["Wait on the city map for Inez. Choose *Find a lender in town* when her report opens.",
            "Press *B* on the opening map to select Central Station. Use the + pad to highlight *Bank* and press *A*. Choose *Replace a broken lift*.",
            "This opens the *Repair note*. Read the advance, total due and share of sales. Tap *B* if you want to compare another offer first."],
           ("Compare the offers", "The Bank takes a quarter of each sale. Cinder Club takes half per sale. Saint’s Well asks for your first three loads. The route on page 4 uses the Bank."))

    g.page("First game", "Pay for the new lift drum",
           "Your company is called the House. Fix the lift so ore can reach the surface for sale.",
           [("story/ride-for-credit/repair-note-quote", "*Repair note.* Borrow $64. The bank takes a quarter of each sale until you repay $76."),
            ("story/ride-for-credit/fitting-quote", "*At the lift.* Fitting costs $12. The mine will have $42 left.")],
           ["In the review, choose *Sign the note*. The supplier gets $52 and the other $12 goes into the mine till.",
            "Choose *Return to the mine* on the receipt. If you stayed in town, go back to *Central Station* and choose *Return to the mine* there.",
            "The cursor starts on the lift at X 10, depth 4. Press *A* to open its actions. Choose *Repair*. Read the $12 quote, then press *A* to confirm."],
           ("Once the lift is moving", "Press *Start* to save (page 24). Back in the mine, tap *B* to meet Inez. Choose *Open the pit books*. On later visits, *B* opens the books directly."))

    g.page("The controller", "Find a screen and get back",
           "Press *Select* for Core. Press *Start* for the Journal. Core gives you orders and destinations. The Journal holds your goal, help and save.",
           [("core/mine/mine-command-core-go", "*Go.* Check House cash and the mine till at the top."),
            ("core/mine/mine-command-core-work", "*Work.* Find jobs, patents and mine orders."),
            ("places/city-visit/city-council-actions", "*City.* Here, A on the Council lot offers ward votes and access to Court.")],
           ["In Core, press *Left* or *Right* to change tabs. Use *Go* to find your places, *Staff* to hire and appoint, *Work* to run shifts, *Trade* for goods, and *Guide* for help.",
            "Use *Up* or *Down* to pick a row. Press *A* to open it. In a reading, *Down* moves from link to link. Press it after the last link to turn the page.",
            "Tap *B* to go back one screen. Hold *B* for about half a second to close the menus and go back to the last map or live mine. Finish a required story choice first."],
           ("Run time when you choose", "Reading pauses the mine. Open *Work*, then *Run shifts and paid jobs*. Review *Run one shift* to let the crew work without you. Paid jobs add House cash and advance time."))

    g.page("Saint Orra", "Follow a lead from Saint’s Well",
           "After repair, open *Core*, *Go*, *City*. Move *Up* from Exchange F7 to *Saint’s Well E7*. Press *A*. If away, choose *Review journey to Orra*, then *Set out*. Press *A* at E7 on arrival.",
           [("keeper/01-keeper", "*Saint's Well.* Pick a patron to see the first case and all six files."),
            ("keeper/05-bell-travel-quote", "*Journey.* Check the time and fare before you set out."),
            ("case-travel/07-iron-salt-required", "*Salt the ticket stubs.* If you arrive without Salt, the file links to its Exchange counter.")],
           ["Choose *Bell*, *Stag* or *Moth*. Read *Ask the keeper* to learn what the patron wants. Tap *B* and open the named case or *All six cases*.",
            "For the Bell, open *The Six Coats*. Choose *Route to Dove Relay* and *Set out*. On arrival, review *Take Corda’s crossing*. Sign for $2 to file the first testimony.",
            "Tap *B*. Open *Trade*, *Exchange and prices*, *Salt*. Ride to Orra to buy one Salt. Hold *B*. Go to the Well and reopen *The Six Coats*. Travel to Iron Depot. Sign for $3 and one Salt."],
           ("How a case ends", "Follow each new lead until two verdicts appear. Read both before you sign. Your choice changes which factions trust you. A closed case gives you an heirloom. Find it in the *Heirloom treasury*."))

    g.page("Saint Orra", "Plan a line from Central Station",
           "Load *03 Patents* (page 25). You are in town at Exchange F7. Move *Down* once to Central Station G7 and press *A*. If you lose the station, use *Core*, *Go*, *Street directory*.",
           [("station/04-research", "*Research.* Logistics helps city rail and freight. Pit haulage improves mine carts."),
            ("station/06-logistics", "*Logistics I.* Pay $14 once. Get $2 more for port freight and $1 off each direct Orra link."),
            ("station/09-discounted-petition", "*Rail petition.* Track costs $19. Fares rise from $0 to $1 per shift in this example.")],
           ["Check *Timetable* and tap *B*. Choose *Plot a rail line*. Move *Left* twice from Saint Orra G09 to Dove Relay G07. Press *A* to review the price and fares.",
            "Tap *B* three times to return to the station. Press *Right* for *Research*. Open *Logistics*, then *Review purchase*. Sign for *$14 and a quarter shift*.",
            "Tap *B* twice, then *Left* for *Railway*. Plot the line again. The price falls from *$20 to $19*. Choose *Commission this line* to build in one shift. *B* cancels."],
           ("Keep a line in service", "After you build, return to the station and plot the same route. *Keep track* is selected. Press *A* to keep the line. *Lift track* removes it and refunds a third of the current price, rounded down. Here you get $6 back."))

    g.page("Underground", "Put a hand to work",
           "At a pit, press *Select*, open *Go*, then *Mine books*. Choose *Enter live mine*. Move to a drill, boiler, rail or turret and press *A* for actions on that square.",
           [("machine/3x/locked-cart", "*Fast cart.* The first patent costs $18 and fitting costs $10. Check the $28 total."),
            ("machine/3x/tower-needs-hand", "*Example tower at 12,4.* If no hand is free, hire one for $3."),
            ("machine/3x/tower-posted", "*Staffed.* The new hand is now assigned to this tower.")],
           ["Choose *Inspect* to check the machine. At a drill or tower, choose *Staff this post* for a vacancy or *Relieve this post* for an assigned hand.",
            "If no hand is free, review *Hire an idle hand* and sign. Tap *B* to close the receipt. Choose *Post a hand here* and sign.",
            "For the pit’s full list, open *Core*, *Work*, *Crew and stations*. Press *Right* for *Stations*. Choose the machine and review its order."],
           ("Plan for the next payday", "A drill needs a hand, steam, reachable ore and a path to the lift. A hired hand adds $4 to the next field payroll. Before you fit an upgrade, check the price of any patent it needs."))

    g.page("Staff and research", "Appoint an officer",
           "Press *Select* and open *Staff*. Use *Hiring hall* to bring in an officer. Check the candidate’s Mine, Rail and Ward scores and fee before signing.",
           [("core/appointment/vacant-works-office", "*Works.* Here Inez is available for the office."),
            ("core/appointment/works-appointment-review", "*Review.* Appointing Inez costs $0 and a quarter shift."),
            ("core/appointment/works-appointment-receipt", "*Signed.* Inez holds Works and stays steward at Nine Bells.")],
           ["In *Staff*, choose the role you want to fill. For example, open *Works* and choose *Appoint Inez Shaw* if she is available.",
            "Check who would enter or leave office. Choose *Sign*. Tap *B* to close the receipt and *B* again to check the new name in *Staff*.",
            "The *Master of Works* adds 1 Mine and 1 Rail authority. The *Keeper of the Purse* cuts holding upgrade costs by $1. The *Envoy* strengthens ward support. *Lanterns* adds 2 to darkness protection."],
           ("Right after you hire", "*Choose a House office* opens the company roles. *Choose a working post* lists jobs such as mine steward. An officer can hold a House office and manage a mine at the same time."))

    g.page("Reading a screen", "Check the cost of a tunnel",
           "Load *01 Nine Bells* (page 25). Find *Mine status and costs* in the pit books. From a live mine, tap *B* to open the books.",
           [("status/status", "*The selected word.* The underline shows which definition A will open."),
            ("status/worked-price", "*The worked price.* Two separate $1 charges take a $2 cut to $4.")],
           ["Use *Up* and *Down* to move between the words marked *[i]*. Select *Field order costs* and press *A*. Highlight *Depth* and press *A*. It is the row counted from the top.",
            "Tap *B* to return to Depth. Keep pressing *Down* to read the next page. Highlight *Shaft distance* and press *A*. Count columns left or right from X10.",
            "The tunnel starts at $2. At X12 on row 8 you pay $2. At X13 on row 16, depth and distance add $1 each. You pay $4. Tap *B* to return to the word."],
           ("What is stored and what is still in the ground", "You have *2 Ichor* in the warehouse. The last mine report counted *55 ore* underground. Drills use up that rock. A later report can show less ore even if you still own both Ichor."))

    g.begin("Time and money", "Read the clock and the till",
            "Press *A and B together* for a close view. Find the cash bar at the right edge. The number under the dial is the shift. Each quarter takes 16 mine ticks.")
    g.plates([("meter/detail-short", "*$23 in red.* You are $1 short of the $24 line."),
              ("meter/detail-five-over", "*$29 in orange.* The mine has $5 above the line."),
              ("meter/detail-six-over", "*$30 in yellow.* The mine has $6 above the line.")])
    g.sub("ONE LIVE SHIFT")
    for i, (tick, name) in enumerate(((1,"Start"),(16,"First quarter"),(32,"Halfway"),(48,"Last quarter"),(64,"Next bell"))):
        x = M + (i+.5) * SPAN / 5
        g.image(f"clock/lens-3-tick-{tick:02d}", x-20, g.y, 40, framed=False)
        g.label(x, g.y+54, name, 9.2, TEAL, align="center")
    g.y += 65
    g.step(1, "The bar fills from below. Its line marks *unpaid bills plus one field payroll*. Below it, cash is red. At $0 to $5 above it, cash is orange. At $6 or more above, it is yellow.")
    g.step(2, "A bell rings every 64 ticks. Each hand costs *$4 every 96 ticks* while you are in command. When a crew works without you, pay $1 per hand plus $1 per shift. Two hands cost $3.")
    g.close("Why the dial can change when you open Core", "The mine clock pauses while you read. It resumes where you left it. In the books, the dial shows time spent signing orders. Four order quarters ring a bell.")

    g.page("Time and money", "Move money to the House",
           "The House pays for hires, fuel deliveries and leases. The mine pays for local work and its crew. At the mine, open *Core*, choose *Work*, then *Mine works*.",
           [("economy/spare/spare-review", "*Send spare cash.* $42 goes to the House. $10 stays at the mine."),
            ("economy/send-all/send-all-default", "*Send all to House.* The mine would be $4 short. Cancel is selected.")],
           ["Choose *Send spare cash*. Here the mine has $52, one hand and no bills. It keeps $4 for wages and $6 for work. A transfer of $42 to the House takes a quarter.",
            "On the review, tap *B* before you sign. Now check *Send all to House*. It would leave $0. Tap *B* to cancel. Unpaid bills block both transfers.",
            "To put money back, choose *House to mine*. Each transfer sends $24 from the House to the mine. Check both balances before you sign."],
           ("When the mine works without you", "After an away sale, the mine keeps up to one field payroll plus $6 after costs and posts the rest. In a live sale, cash left after loan payments and mine debts stays in the till."))

    g.page("Time and money", "Decide whether to risk wages",
           "Use this example when a repair puts wages at risk. At a broken drill, press *A* and choose *Repair*. The mine warns you before it pays.",
           [("combined/3x/payroll-warning", "*Cancel purchase* is selected. Press A here to spend nothing."),
            ("combined/3x/spend-anyway", "*Spend anyway* is selected. Press A here to pay for the repair.")],
           ["Read *Cash after*. The mine has $12. An $8 repair would leave $4. You need $4 for wages and $1 for a bill. The line is $5. You would be $1 short.",
            "To keep the cash, press *B*. You can earn more or transfer cash from the House. To accept the risk, press *Down* to select *Spend anyway*, then press *A*.",
            "The repaired drill can work again. Without a sale, this payday uses the full $4. You still owe the $1 bill. If you miss a later payday, the crew can stop work."],
           ("If the crew stops work", "At the mine, open *Core*, *Work*, *Service and patrols*. Choose *Review repair bill* to pay only the debt. Or choose *Settle and add $24*. With a $1 debt, the House pays $25 and the mine gets $24."))

    g.page("Underground", "Identify a creature",
           "Load *02 Cavern Watch* and choose *Enter live mine*. Go to X 10, depth 24. When a red cap appears in shift 67, aim at it and press *A*.",
           [("after-mine/the-cavern-watch/c22-creature-order", "*Shaft tip.* Sink would extend the shaft. Press Down to reach Info Giant fungus."),
            ("after-mine/the-cavern-watch/c24-giant-fungus", "*A wounded giant.* Health 4/13 means it has 4 health left. Hit strength is 3.")],
           ["Choose *Info* and press *A*. If several things share the square, *Inspect target* appears. Compare health (HP). Select a name for its card or *Ground and plant* for the site.",
            "This giant dips before it pushes. If there is room, it can move a smaller creature or a moving cart one square. A shoved cart stops briefly. A turret hit can interrupt the shove.",
            "Press *Up* or *Down* to highlight Health or Hit strength. Press *A* to read about it. Keep pressing *Down* for the next page."],
           ("The mine waits while you read", "Tap *B* to return to the same word. Tap *B* again to reach Info at the same square and zoom level. If the giant escapes, reload practice file *02* and try again."))

    g.begin("Underground", "Know what has come up the shaft",
            "The same creature can look different in two mines. In each row both forms behave alike. Hit strength is the health a machine can lose in one blow.")
    for name, hp, hit, warning in [
        ("Fungus", 6, 2, "Heads for a deep drill or turret. A burning boiler on its level can draw it away."),
        ("Vine", 5, 1, "Moves and strikes faster than a fungus. Check the crew before it reaches a drill."),
        ("Ooze", 12, 4, "Moves slowly. Three blows can break a drill that started with 12 health."),
        ("Bell mite", 4, 1, "Can chase a cart and stop it briefly. The cart starts again on its own."),
        ("Flintback", 9, 3, "Seeks the nearest intact turret. Even a tower without power can draw it in."),
        ("Giant fungus", 13, 3, "Watch for the cap to dip. A shove can move a cart in motion or a smaller creature one square."),
        ("Giant ooze", 19, 5, "Can shove a moving cart or smaller creature up to two clear squares. A turret hit can stop it."),
    ]:
        top = g.y
        g.rule(top)
        stem = name.lower().replace(" ", "-")
        for index, form in enumerate(("reliquary", "chasm")):
            g.image(f"bestiary/3x-{form}-{stem}", M+1+index*62, top+6, 53,
                    (8, 8, 56, 56), False)
        g.label(M+130, top+20, name, 12.6, INK, "VeraBold")
        g.label(W-M, top+20, f"MAX HEALTH {hp}     HIT {hit}", 9, RUST, align="right")
        bottom = g.paragraph(M+130, top+27, SPAN-130, warning, 10.6, 13.8)
        assert bottom <= top+65, (name, bottom-top)
        g.y += 66
    g.rule(g.y)
    g.paragraph(M, g.y+11, SPAN, "Use *Info* to check how much health a creature has left. A drill hand can hurt a giant. A turret can also interrupt a shove.", 11.1, 15.4, TEAL)
    g.foot()

    g.page("Underground", "Find out why a machine stopped",
           "When a drill stops, move the cursor to it and press *A*. Choose *Inspect* to find the cause.",
           [("plant/detail/drill-impact", "*Flash and sparks.* A creature hit this drill."),
            ("plant/detail/drill-offline", "*Cross.* The drill has no health left."),
            ("plant/detail/drill-dry", "*Two bars.* Work has stopped. Inspect the drill.")],
           ["A cross means the machine needs a repair. Tap *B* to return to its orders and choose *Repair*. Read the price before you confirm.",
            "Two bars can mean no hand, steam, lift or cart. Here the seam is empty. Inspect rock below a gallery to find ore before you place the next drill.",
            "If the machine has no hand, choose *Staff this post* from its actions. Check whether you have an idle hand. Hire one if needed, then review the order to post the hand (page 8)."],
           ("When several machines stop", "Check boiler fuel, the lift and unpaid wages. For a checklist, open *Mine status and costs*, then *Equipment offline?* The bars clear when the cause clears. A tower waiting for a target is still working."))

    g.page("Underground", "Watch a hand defend the drill",
           "Load *06 Before the Fungus* from page 25. This is a shift 5 save at Nine Bells. One hand works the drill. There is no turret on this level.",
           [("first-intrusion/3x/speech-fungus", "*“A walking cap.”* A fungus approaches from the right."),
            ("first-intrusion/3x/hand-strikes", "*“Down in the mud!”* A spark marks a shot. The fungus flashes blue."),
            ("first-intrusion/3x/drill-info", "*After the fight.* The drill is cutting again. It has 4 of 12 health left.")],
           ["Choose *Enter live mine*. From the lift, press *Left* three times and *Down* four times. The cursor is now at X 7, depth 8. Press *A and B together* to see the hand up close.",
            "Stop pressing buttons and watch for about 30 seconds. The hand leaves the drill and fires six times without an order. The machine takes damage. You keep paying wages while drilling stops.",
            "Wait for the hand to return. Press *A* on the drill and choose *Inspect*. Check *HP*, *Staffed* and *Cutting*. The drill now has 4/12 health. Check its repair price before the next fight."],
           ("What starts a fight", "A paid hand at an intact drill fights within 3 squares along the same open gallery. Hands can also warn you of unpaid bills or stalled machines. To see the fight again, reload file *06*."))

    g.page("Staff and research", "Check a requirement first",
           "Use practice file *03*. In Core, choose *Work*, then *Patents and research*. On *Eng* (Engineering), choose *Armour*.",
           [("tech/prerequisite-first-folio-selected", "*Armour.* Check the requirement for Haulage rank I."),
            ("tech/purchase-quote-opened", "*Haulage I.* The House would pay $18 and keep $21. The study takes a quarter.")],
           ["Choose *Ranks and requirements*, then *Study notes*. Highlight *Rank* and press *A* to read *Patent level*. Tap *B* to return to the notes.",
            "Find *Haulage* on the Requires line. Press *A* to learn how it affects carts. Tap *B* to return to the same word. Tap *B* twice more to get back to the Armour menu.",
            "Choose *Study Haulage*, then *Review purchase*. *B* cancels. *A* on *Sign* buys Haulage I. Armour I is now unlocked. It costs $28. You have $21 and need $7 more."],
           ("Whose skill is it?", "A patent affects the House. An officer’s skills belong to that person. The Hiring hall shows each officer’s own scores. The personnel sheet adds bonuses. A Master of Works gets +1 to Mine and Rail."))

    g.page("Staff and research", "Train your drill hands",
           "Reload *03 Patents* to start with $39. In Core, choose *Work* and *Patents and research*. Press *Right* four times to reach *Svc* (Service).",
           [("discipline/untrained-link", "*Crew, pay and defence.* The drill hand starts at rank 0."),
            ("first-training/rank-1-quote", "*Rank I.* After Recruiting I you have $27. Discipline I leaves $10."),
            ("away/wilds-away-guard", "*Wilds.* A rank II crew can reduce an incident of severity 1, 2 or 3.")],
           ["Choose *Recruiting*, then *Review purchase*. Sign for $12. Tap *B* twice to return to Service. Repeat for *Discipline* at $17. The two studies take half a shift and apply to every mine.",
            "A hand deals 1 damage per shot. The wait between shots is 12 mine ticks at first. Each rank cuts one tick. Rank V takes 7 ticks. A powered, staffed turret can still protect the drill better.",
            "On an away shift the Wilds can raid a mine. If no turret can fire, a hand can reduce harm by 1. You need an intact, staffed drill, no debt and enough cash for wages."],
           ("Read the severity limit", "Severity rates the harm when trouble occurs. An untrained crew can stop a severity 1 incident. Rank II can reduce severity 3 to 2. At rank V the crew can help even at severity 6."))

    g.page("Saint Orra", "Read the price of a sale",
           "Load *04 Workshop*. At F7 press *A*, then choose *Enter the Exchange*. Open *Core*, *Trade*, *Workshop recipes*. Move right from Glass to Coil and press *A*.",
           [("after-trade/coil_and_quay/14-coil-quote", "*Make one Coil.* One Glass, one Cinder, $4 and two quarters."),
            ("after-trade/coil_and_quay/21-coil-sell-quote", "*Sell one Coil.* A $31 sale would leave $39 in the House before the bell.")],
           ["Choose *Metallurgy I required*, then *Review purchase*. Sign for $20 and a quarter. You have $12 left. Tap *B* twice to return to *Make one*.",
            "Choose *Make one*. Sign with *A*. Check for one Coil and $8. Tap *B* three times to reach the Exchange. Choose *Coil*, then *Sell lot*.",
            "Left and Right change quantity by one, Up and Down by ten. This sale costs a quarter and rings the bell. *B* cancels. *A* sells."],
           ("Why the balance can change again", "Cancel the sale. Press *Down* twice for *Review quay work*. Press *A* to review and *A* on *Take the job*. The job pays the House $9. Its railway earns $1 in fares. The House goes from $8 to $18."))

    g.page("On the road", "Lease a second mine",
           "Load *07 Red Abbey*. You have $51. Red Abbey costs $53. You can still get there and earn the rest when you arrive.",
           [("second-mine/direct/first-journey", "*On the map.* Your coach takes one shift. There is no fare."),
            ("lease/lease-review", "*At Red Abbey.* The House needs $2 more. Find work is selected."),
            ("second-mine/direct/work-paid", "*After Work a gang.* Look for House cash change +$32. Your job paid $6.")],
           ["In *Core*, open *Go*, *House*, then *Campaign objective*. Choose *Find Red Abbey*. Press *A* on the map. Choose *Review journey* and then *Set out*.",
            "Tap *B* to close the arrival note. Choose *Take the lease*. Press *A* on *Find work*. Move down twice to *Work a gang*. Press *A* to review the job and *A* to take it.",
            "The job pays $6. At the same bell, a payment of $26 arrives from Nine Bells. That gives you $51 + $6 + $26 = *$83*. Other shifts can bring different payments."],
           ("Sign at the new balance", "Tap *B* once to return to *Take the lease* at Red Abbey. Press *A* to review and *A* to sign. The House pays $53 and keeps $30. A quarter passes. On Red Abbey’s menu, check that the mine has $28 in its own till."))

    g.page("Saint Orra", "Lend to a family",
           "Load *08 Family Loan*. In *Core*, go to *Trade*. Choose *Letters of credit*, then *Lend or settle*. You are lending money from the House to another family.",
           [("lending/practice-maturity/advances", "*Advances.* Choose Eberl. Each family offers its own terms."),
            ("lending/practice-maturity/review", "*Before signing.* The House has $199. Lending $26 leaves $173."),
            ("lending/practice-maturity/filed-note", "*The note.* Eberl owes you $37. You will collect in four shifts.")],
           ["Press *Right* for *Advances*. Choose *Eberl*. Tap *B* to close Quill’s notes. Choose *Review family note*. Check the cash and repayment. Press *A* to sign for a quarter of a shift.",
            "Tap *B* on the receipt. Press *Down* three times and choose *Read details*. The $37 includes your $26, so you earn *$11*. Tap *B* to return to Eberl.",
            "Press *Up* three times to *Find work* and press *A*. Move down to *Run three shifts*. Press *A* twice. The cursor moves to *Run one shift*. Press *A* twice more."],
           ("How much did you earn?", "At shift 26, look for *House cash change +$80*. You received $37 from Eberl and $51 from other sources and paid $8 in bills. Tap *B*. Eberl can borrow again. You gained 1 point of leverage to ask for support."))

    g.page("Saint Orra", "Check a vote before you pay",
           "Load *05 Council*. In Core, choose *Go*, then *House*. Press *Right* twice for *Politics*. Open *Ward votes*, then *Manage Glassworks* and *Canvass*.",
           [("after-civic/live/canvass-offer", "*Review.* A $14 canvass could raise Glassworks support from 2/5 to 3/5."),
            ("after-civic/live/three-live-votes", "*Ward votes.* This House now has the three votes it needs.")],
           ["You have two votes and need three. A ward gives one vote if you hold its lease, it works and support reaches 3 out of 5.",
            "Press *Right* for *Terms*. Read *Election votes* with *A*. Tap *B*, then *Left* for Review. A warning means the Sleeper may wake. Once it wakes you have 28 shifts to save the House.",
            "Sign for $14 and one shift. The Sleeper wakes. Close the notice with *B*. Check for *3/3* votes. You also need a Seal and two mine leases. Two working pits mean no bond."],
           ("Check the election requirements", "Press *Start* and open *Campaign objective* to check the current bond. *Binding I* unlocks the Seal recipe. Use *Trade*, *Workshop recipes*, *Seal* to see which materials you need."))

    g.page("Your journal", "Save and return",
           "Press *Start* to open the Journal on a map, in the books or in a live mine. Fit the first lift drum to unlock saving.",
           [("player/journal", "*Journal.* Choose Save to cartridge to keep your progress."),
            ("player/signed", "*Signed and sealed.* Check the shift number before you close the game.")],
           ["In the Journal’s *Guide* tab, highlight *Save to cartridge*. Press *A* and wait for *Signed and sealed*. Check the shift. Tap *B* to return to the Journal and *B* again to leave it.",
            "In the offline player, use the book button to open *Guide & journal*. Choose *Export .sav* to keep your last in-game save. Keep that file somewhere you can find it.",
            "To continue later, select the title menu item *Enter* with *A* (keyboard *Z*). Choose *Resume the House*. If you have no saved game, start on page 2."],
           ("Before you import another journal", "A restart discards unsaved play. Save and export first. *Open copy & restart* opens a temporary copy. If you save in the game after that, the copy replaces your previous House in this browser."))

    g.begin("Offline player", "Try a later shift",
            "Open *Undertaking.html* in your browser. Pick one of the eight practice saves below. You can try each lesson on its own.")
    g.step(1, "If you have a House, save and export it first (page 24). Open *Guide & journal*. Choose *Import .sav* and pick a file in the kit’s *Practice* folder.")
    g.step(2, "Check the shift. Choose *Open copy & restart*. Select the menu item *Enter* with *A* (keyboard *Z*), then *Resume the House*.")
    g.y += 2
    for number, label, shift, action, dest in [
        ("01", "Nine Bells", "2", "Compare the mine till with the warehouse. Check the price of a tunnel.", 10),
        ("02", "Cavern Watch", "66", "Enter live mine. Look near the bottom of the shaft for a giant fungus.", 14),
        ("03", "Patents", "16", "Start at the Exchange. Open Core to find out why Armour needs Haulage.", 18),
        ("04", "Workshop", "20", "Use Workshop recipes to make a Coil and check its sale price.", 20),
        ("05", "Council", "49", "Open House politics. Try to win the third vote by raising ward support.", 23),
        ("06", "Before the Fungus", "5", "Enter live mine and watch a hand defend the starter drill.", 17),
        ("07", "Red Abbey", "9", "Ride to Red Abbey and earn the cash to lease a second mine.", 21),
        ("08", "Family Loan", "22", "Lend to Eberl and check what the family pays after four shifts.", 22),
    ]:
        y = g.y
        g.rule(y)
        g.label(M, y+16, number, 10, RUST)
        g.label(M+31, y+16, label, 10 if number == '06' else 11, INK, limit=116)
        g.label(M+31, y+30, "SHIFT " + shift, 8, TEAL)
        assert g.paragraph(M+155, y+5, 237, action, 10.4, 14.2) <= y+35
        g.label(W-M, y+22, f"PAGE {dest}  >", 8.6, TEAL, align="right")
        g.link(dest, M, y+1, SPAN, 38)
        g.y += 39
    g.close("Return to your own House", "Import the file you exported before practice. Check the shift and choose *Open copy & restart*. Pick *Enter*, then *Resume the House*. Check the company before you save again.")
    g.begin("Quick answers", "What do you want to do?",
            "Pick a row to open the matching lesson. In the game, *Select* opens Core and *Start* opens the Journal.")
    for title, text, dest in [
        ("Return to play", "Hold B for half a second to return to the last map or live mine.", 5),
        ("Find the Well", "Core, Go, Street directory. Locate Saint’s Well E7.", 6),
        ("Plan a railway", "Visit Central Station G7. Choose Plot a rail line.", 7),
        ("Staff a machine", "Press A on the machine. Choose Staff this post.", 8),
        ("Fill a House office", "Core, Staff, choose the role, then Appoint.", 9),
        ("Find a definition", "Move to an [i] word. Press A. Tap B to return to it.", 10),
        ("Check a red till", "The mine is short of one field payroll plus unpaid bills.", 11),
        ("Identify an intruder", "Press A on the creature, choose Info and press A again.", 14),
        ("See a hand fight", "Open practice file 06. Enter live mine and watch the left drill.", 17),
        ("Save your House", "Press Start for the Journal, then choose Save to cartridge.", 24),
    ]:
        y = g.y
        g.rule(y)
        g.label(M, y+18, title, 11.4, INK)
        g.label(W-M, y+18, f"PAGE {dest}   >", 8.4, RUST, align="right")
        finish = g.paragraph(M, y+24, SPAN, text, 10.65, 13.6, TEAL)
        assert finish < y+42
        g.link(dest, M, y+1, SPAN, 42)
        g.y += 43
    g.close("At a desk or on the handheld", "Arrows move the cursor. *Z* is A. *X* is B. *Shift* is Select. *Enter* is Start. In the offline player you can also press the buttons below the screen.")
    g.finish()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions to check the guide's cartridge evidence.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--draft", action="store_true", help="Mark an unverified preview as a draft")
    args = parser.parse_args()
    args.out.parent.mkdir(exist_ok=True, parents=True)
    write(FieldGuide(args.evidence, args.out, args.draft))
