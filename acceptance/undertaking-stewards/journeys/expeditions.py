"""Goals from the signed early, staff and civic journals."""

import deep_test

from driver import ROOT, LESSONS, Scenario, account, choices, selection
from playtest import E, Run, TABLE, distance, intro

CITY = E["CITY"]
UNNAMED = E["NONE"]
RITE = E["OP_REVIEW"] + E["ACT_STAND"]


def vote(journey):
    game = journey.game

    def election_state():
        return dict(account=account(game), votes=tuple(game.r("votes", i) for i in range(E["WARDS"])),
                    victory=game.r("victory"), clock=game.r("clock"),
                    seal=game.r("inventory", E["SEAL"]))

    with journey.step("read-council-conditions", "Resume in Saint Orra and read the requirements for Lord Provost"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.page("TOWN")
        before = election_state()
        journey.check("Three supporting wards, one Seal and 28 shifts left", ((3, 3, 3, 0), 1, 28),
                      (before["votes"], before["seal"], before["clock"]))
        journey.check("The House still needs to stand for office", 0, before["victory"])
        game.district(5)
        journey.page("COUNCIL")
        journey.text("Ward votes 3/3", "Mine leases 2 Need 2", "Surety by post $36")

    with journey.step("inspect-the-vote-record", "Check the supporting wards and open the Guard tab"):
        game.highlight("PG_VOTES", 0)
        row = selection(game)
        journey.choose("PG_VOTES", 0, "VOTES", label="Ward votes 3/3", target_subject=0)
        journey.text("Glassworks", "Physic Row", "Engine Hall")
        game.tab(1)
        wards = (("Glassworks", "Eberl"), ("Physic Row", "Grau"), ("Engine Hall", "Falk"))
        journey.check("Equal guard scores still have three distinct ward buttons",
                      [f"{ward} House {family}" for ward, family in wards],
                      [r["label"] for r in choices(game) if r["opcode"] == E["PG_FACTION"]])
        journey.same("The Guard tab leaves the vote unchanged", before, election_state())

    with journey.step("inspect-ward-guard", "Check who guards each vote and return to the same ward"):
        for number, (ward, family) in enumerate(wards):
            game.highlight("PG_FACTION", number)
            selected = selection(game)
            journey.choose("PG_FACTION", number, "FACTION", label=f"{ward} House {family}",
                           target_subject=number)
            journey.text(f"House {family}", ward)
            game.back("VOTES")
            journey.same(f"Back restores {ward} on the Guard tab", selected, selection(game))
        journey.same("All three family visits leave the election untouched", before, election_state())

    with journey.step("read-vote-guard", "Read how the vote guard works before calling the election"):
        game.pick("OP_READ", target="VOTES")
        terms = [r for r in choices(game) if r["label"].startswith("Vote guard ")]
        journey.check("Each supporting ward shows guard 4 including the Union bonus",
                      ["Vote guard 4 Union +1"] * 3, [r["label"] for r in terms])
        game.highlight("PG_MANUAL", terms[0]["subject"])
        original = selection(game)
        game.key("a", "MANUAL")
        journey.text("Vote guard", "Every six shifts")
        journey.witness("vote-definition", "This entry explains when the game checks whether you keep a ward’s vote.")
        game.back("VOTES")
        journey.same("Back highlights the same guard definition", original, selection(game))
        game.back("VOTES")
        game.tab(0)
        game.back("COUNCIL")
        journey.same("Back keeps the Council's ward-vote row", row, selection(game))
        journey.same("Reading the vote record has no effect on the election", before, election_state())

    with journey.step("cancel-election-review", "Read the surety and quarter-shift terms, then cancel the election"):
        game.highlight(RITE, 0)
        row = selection(game)
        journey.choose(RITE, 0, "CONFIRM", label="Review election")
        journey.check("Review is for the Lord Provost election", (E["ACT_STAND"], 0),
                      (game.u("code"), game.u("arg")))
        journey.text("$36")
        journey.witness("election-price", "The House pays $36 when you sign. Press B to leave without standing for office.")
        game.back("COUNCIL")
        journey.same("Back restores the election row", row, selection(game))
        journey.same("Cancelling preserves votes, Seal, money and clock", before, election_state())

    with journey.step("stand-for-lord-provost", "Sign the election, pay the $36 surety and verify the title"):
        journey.choose(RITE, 0, "CONFIRM", label="Review election")
        journey.choose("OP_ACCEPT", 0, "WOKE")
        journey.money_time(before["account"], quarters=1, expense=36, receipt=0)
        after = election_state()
        journey.check("Election succeeded without spending the Seal or crossing the crisis bell",
                      (1, before["votes"], before["seal"], before["clock"]),
                      (after["victory"], after["votes"], after["seal"], after["clock"]))

    with journey.step("confirm-the-council-title", "Return to the city Council and verify the public title"):
        game.district(5)
        journey.page("COUNCIL")
        journey.text("You are Lord Provost.", "Show Mount Orra on map")
        journey.check("The signed election cannot be repeated", None, game.find(RITE, 0))
        journey.same("Reading public office changes no election state", after, election_state())


def survey(journey):
    game = journey.game
    local_site = 16
    country_order = E["OP_REVIEW"] + E["ACT_SURVEY"]
    scout = E["OP_ACTION"] + E["ACT_EXPLORE"]
    charter = E["OP_REVIEW"] + E["ACT_CHARTER"]
    station = E["PLACES"]

    def open_route(cell):
        game.desk()
        game.tab(0)
        game.pick("PG_WORLD")
        game.check_map_destination("WORLD")
        game.point(cell)
        game.key("a", "TERMS")
        journey.page("TERMS", cell)
        journey.choose("PG_RIDE", cell, "RIDE", target_subject=cell)
        journey.text("Set out", "No fare")

    def outer_seen(cell):
        offset = cell - E["HEXES"]
        return bool(game.r("outer", offset // 8) & (1 << (offset % 8)))

    with journey.step("preview-the-country-road", "Resume in Saint Orra and cancel a road quote for an unnamed local hex"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.page("TOWN")
        journey.check("The survey party begins at Saint Orra", CITY, game.r("where"))
        before = account(game)
        journey.check("Near stop is unnamed, with a later station beyond the local chart",
                      (True, True), (local_site not in {game.station(i) for i in range(E["STATIONS"])},
                                     game.station(station) >= E["HEXES"]))
        open_route(local_site)
        game.back("TERMS")
        journey.page("TERMS", local_site)
        journey.check("The intended road remains highlighted", (E["PG_RIDE"], local_site),
                      game.options()[game.u("cursor")])
        journey.same("Cancelling the journey leaves position and ledger", before, account(game))

    with journey.step("visit-and-file-local-country", "Travel to the unnamed local stop and file the public inquiry"):
        journey.choose("PG_RIDE", local_site, "RIDE", target_subject=local_site)
        game.act("TRAVEL", local_site)
        game.check_map_destination("WILD")
        journey.page("WILD", local_site)
        journey.check("Travel ended at the local hex off the named roads", (local_site, UNNAMED),
                      (game.r("home"), game.r("where")))
        prior = bool(game.r("found", local_site // 8) & (1 << (local_site % 8)))
        journey.check("No public report filed at the local stop yet", False, prior)
        before_filing = account(game)
        journey.choose(country_order, 0, "CONFIRM", label="File")
        journey.check("Public inquiry is the active review", (E["ACT_SURVEY"], 0),
                      (game.u("code"), game.u("arg")))
        journey.choose("OP_ACCEPT", 0, "NEWS")
        journey.check("The public report is now recorded", True,
                      bool(game.r("found", local_site // 8) & (1 << (local_site % 8))))
        journey.check("Filing advances one shift at the same site", (before_filing["turn"] + 1, local_site),
                      (game.r("turn"), game.r("home")))

    with journey.step("reach-the-outlying-station", "Cross the regional chart to Coal Hospice"):
        hospice = game.station(station)
        origin = game.r("home")
        departure = account(game)
        open_route(hospice)
        journey.text("Coal Hospice")
        game.act("TRAVEL", hospice)
        game.check_map_destination("RANGE")
        journey.page("RANGE", hospice)
        journey.check("Coal Hospice reached with no survey filed", (hospice, UNNAMED, False),
                      (game.r("home"), game.r("where"), outer_seen(hospice)))
        elapsed = game.r("turn") - departure["turn"]
        journey.check("Road journey took the chart's expected number of shifts",
                      (distance(origin, hospice) + 1) // 2, elapsed)

    with journey.step("file-the-outlying-survey", "File the Coal Hospice survey and use the receipt to review its charter"):
        before = account(game)
        cargo = game.r("inventory", E["CINDER"])
        till = game.r("cash")
        wage = min(9 + ((game.r("seed") ^ (game.r("seed") >> 7) ^ hospice) & 3), 65535 - till)
        journey.choose(scout, hospice, "NEWS", label="File report")
        journey.text("SURVEY FILED", f"Fee +${wage}", "A charter is available.")
        journey.witness("survey-payment", "The fee is yours. Buying a charter is optional.")
        journey.check("Coal Hospice records its report and one Cinder sample",
                      (True, cargo + 1, wage), (outer_seen(hospice), game.r("inventory", E["CINDER"]),
                                               game.r("act_value")))
        after = account(game)
        journey.check("Survey takes one shift and the total gain includes its fee",
                      (4, True), (after["elapsed_quarters"] - before["elapsed_quarters"],
                                  after["receipts"] - before["receipts"] >= wage))
        journey.choose("PG_SERVICE", station, "SERVICE", label="Review the terms", target_subject=station)
        game.highlight(charter, station)
        row = selection(game)
        journey.choose(charter, station, "CONFIRM")
        game.back("SERVICE")
        journey.same("Cancelling the charter retains the Coal Hospice terms row", row, selection(game))
        journey.same("Charter review leaves the survey fee and time intact", after, account(game))
        journey.check("Coal Hospice has a report but no purchased charter",
                      (True, False), (outer_seen(hospice), bool(game.r("contracts", 0) & 1)))

    with journey.step("return-to-saint-orra", "Go back to Saint Orra with both surveys still on file"):
        game.travel(CITY)
        journey.page("TOWN")
        journey.check("The filed reports survive the return trip", (CITY, True, True),
                      (game.r("where"), bool(game.r("found", local_site // 8) & (1 << (local_site % 8))),
                       outer_seen(hospice)))


class LiveRun(Run):
    def __init__(self, folder, rom, battery):
        super().__init__(folder, ram=battery, rom=rom)
        deep_test.ROM = rom
        self.lens = deep_test.Lens(self)


def relieve_live_drill(journey):
    game = journey.game
    pit, machine_slot = 0, 2
    crew_order = E["OP_REVIEW"] + E["ACT_CREW"]
    relieve = machine_slot + 24  # HOURS_CREW_RELIEVE in hours/workers.h.
    target = (7, 8, 0)

    def reticle():
        return tuple(game.m[game.ui:game.ui + 3])

    def field_posts():
        start = game.s["_hours_field_posts"]
        return tuple(game.m[start:start + 3])

    def book_posts():
        crew = game.s["_realm"] + TABLE["Realm"]["hours"][0] + TABLE["Hours"]["crew"][0]
        return tuple(game.read("HoursCrew", crew, "assigned", i) for i in range(3))

    def field_pad(button, mode):
        game.tap(button, duration=24)
        game.wait(lambda: game.m[game.s["_mine_frame_settled"]], 90)
        journey.check("Live interaction mode", mode, game.m[game.ui + 5])

    with journey.step("find-west-drill", "Enter Nine Bells and move the live reticle to the staffed west drill"):
        game.key("a", "RESUME")
        game.pick("OP_LOAD")
        journey.page("MINE", pit)
        journey.check("The two drill posts initially have hands", (12, 0, 0), book_posts())
        game.pick("OP_ENTER", target="field")
        journey.check("Live reticle starts at the Nine Bells shaft", (10, 4, 0), reticle())
        for button in ("down",) * 4 + ("left",) * 3:
            field_pad(button, 0)
        journey.check("Reticle is on the west drill without changing zoom", target, reticle())
        machine = game.lens.snapshot().machines[machine_slot]
        journey.check("Physical machine at the cursor is a connected drill", (7, 8, 1, 1),
                      (machine["x"], machine["y"], machine["kind"], machine["connected"]))

    with journey.step("open-the-specific-crew-post", "Open the west drill’s machine menu and follow Relieve this post"):
        field_pad("a", 1)
        menu = game.lens.menu_text()
        journey.check("The field menu identifies the west drill", "DRILL X 7 DEPTH 8", " ".join(menu[0].split()))
        journey.check("The focused machine action is Relieve this post",
                      "RELIEVE THIS POST", menu[game.m[game.ui + 3] + 1])
        journey.witness("west-live-crew", "The west drill is at column 7, depth 8. Choose Relieve this post.")
        game.key("a", "CREWS")
        journey.page("CREWS", pit)
        journey.text("Drill 7,8", "Posted Idle hands 0")

    with journey.step("review-and-cancel-relief", "Check the zero-fee crew review, then return to the same rig and crew action"):
        game.highlight(crew_order, relieve)
        row = selection(game)
        before = account(game)
        journey.choose(crew_order, relieve, "CONFIRM", label="Relieve this hand")
        journey.text("Drill 7,8", "House fee $0")
        journey.witness("relief-quote", "The House pays no fee. Check that the order names drill 7,8.")
        game.back("CREWS")
        journey.same("Cancel restores the selected crew action on the west drill", row, selection(game))
        journey.same("Unsigned relief changes no account balance or time", before, account(game))
        journey.check("Both drill posts remain staffed", (12, 0, 0), book_posts())

    with journey.step("relieve-and-return-to-live-drill", "Relieve the west hand, keep the east post staffed and return to the same live reticle"):
        journey.choose(crew_order, relieve, "CONFIRM", label="Relieve this hand")
        journey.choose("OP_ACCEPT", 0, "NEWS")
        journey.money_time(before, quarters=1, expense=0, receipt=0)
        journey.check("Only the west drill lost its posted hand", (8, 0, 0), book_posts())
        game.back("CREWS")
        journey.text("Drill 7,8", "Vacant Idle hands 1", "Post a hand here")
        game.back("field")
        journey.check("Physical context reopens at the same column, depth and zoom",
                      (target, 1), (reticle(), game.m[game.ui + 5]))
        menu = game.lens.menu_text()
        journey.check("Native menu now offers to staff the same post", "STAFF THIS POST",
                      menu[game.m[game.ui + 3] + 1])
        journey.witness("west-live-vacancy", "The same drill now offers Staff this post. The eastern drill still has its hand.")
        field_pad("b", 0)
        journey.check("Closing context preserves the reticle and updated live crew bits",
                      (target, (8, 0, 0)), (reticle(), field_posts()))


JOURNALS = ROOT / "acceptance/undertaking-hours/release/journals"
EXPEDITIONS = {
    "file-country-and-range-surveys": Scenario(
        "Publish a local inquiry and survey Coal Hospice without buying a charter",
        "House proprietor with a vacant post and time to visit the outlying country",
        "The signed Vacancy journal in Saint Orra, Shift 20", JOURNALS / "undertaking-vacancy.sav", survey),
    "stand-for-lord-provost": Scenario(
        "Verify the three wards, pay the surety and earn the Lord Provost title",
        "Candidate at Saint Orra’s Council",
        "The signed Public Council journal, with the crisis clock running and support already filed",
        JOURNALS / "undertaking-public-council.sav", vote),
    "relieve-the-live-west-drill": Scenario(
        "Relieve the west drill’s hand from its own live context and return to the same reticle",
        "Nine Bells shift supervisor", "Four Ore Sold, two staffed drills and no idle hands",
        LESSONS / "checkpoints/four-ore-sold.sav", relieve_live_drill, LiveRun),
}
