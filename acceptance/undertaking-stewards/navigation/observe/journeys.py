#!/usr/bin/env python3
"""Replay bounded canonical journeys against either Hours cartridge."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path

from sweep import E, ROOT, Observer, boot, campaign, context, native
from playtest import ATLAS


class Journey:
    def __init__(self, game, out, name):
        self.observer = Observer(game, out, None, 0)
        self.game = game
        self.route = []
        self.name = name
        self.checks = []

    def step(self, button, *, permit=False):
        edge = self.observer.record(self.route, button, permit=permit, enqueue=False)
        if edge is not None:
            self.route = edge["route"]
        return edge

    def note(self, label, passed, **detail):
        self.checks.append(dict(label=label, passed=bool(passed), route=self.route, **detail))
        return passed

    def page(self, page):
        return self.note(f"Reach {page}", native.name(self.game) == page,
                         observed=native.name(self.game))

    def choose(self, op, arg=None, *, optional=False, permit=False):
        game = self.game
        index = game.find(op, arg)
        if index is None:
            if not optional:
                self.note(f"Find {op}", False, argument=arg, page=native.name(game), options=game.options())
            return None
        for _ in range(12):
            focus = game.u("cursor")
            if focus == index:
                return self.step("a", permit=permit)
            edge = self.step("down" if index > focus else "up")
            if edge is None or edge["kind"] != "focus":
                break
        self.note(f"Focus {op}", False, argument=arg, index=index)
        return None

    def map_focus(self, target):
        game = self.game
        city = native.name(game) == "TOWN"
        focus = game.u("city") if city else game.r("focus")
        def xy(cell):
            return (cell % E["TOWN_COLS"], cell // E["TOWN_COLS"]) if city else ATLAS[cell]
        x, y = xy(focus)
        tx, ty = xy(target)
        for delta, negative, positive in ((tx - x, "left", "right"), (ty - y, "up", "down")):
            for _ in range(abs(delta)):
                self.step(negative if delta < 0 else positive)
        return self.note(f"Focus map cell {target}", (game.u("city") if city else game.r("focus")) == target)

    def shot(self, label):
        native.render(self.game, self.observer.out / f"{label}.png")

    def explore_terms(self, tab_count):
        game = self.game
        if not self.note("Unsigned form is painted", native.mn(game, "paint") == native.FORM):
            return
        before = campaign(game)
        for _ in range(tab_count - 1):
            self.step("right")
        if not self.note("Terms is reading", native.mn(game, "paint") == native.READING):
            return
        self.shot(f"{self.name}-terms")
        link_found = False
        for _ in range(20):
            options = game.options()
            link = next((arg for op, arg in options if op == E["PG_MANUAL"]), None)
            if link is not None:
                edge = self.choose("PG_MANUAL", link)
                link_found = edge is not None and self.page("MANUAL")
                if link_found:
                    self.step("b")
                    self.note("Definition returns to Terms", native.mn(game, "paint") == native.READING,
                              restored=context(game))
                break
            if not native.canvas(game, "entries") and game.u("leaf") + 1 >= game.u("leaves"):
                break
            self.step("down")
        self.note("Terms definition linked", link_found)
        for _ in range(tab_count - 1):
            self.step("left")
        self.note("Return to unsigned form", native.mn(game, "paint") == native.FORM)
        self.note("Form review left the campaign unchanged", campaign(game) == before)


def risk(journey):
    game = journey.game
    if not journey.choose("PG_UPKEEP") or not journey.page("UPKEEP"):
        return
    if not journey.choose("PG_RISK", game.r("where")) or not journey.page("RISK"):
        return
    before = campaign(game)
    journey.shot("risk-overview")
    checkpoint = native.snapshot(game), journey.route.copy()
    statement = journey.choose("PG_REPORT", game.r("where"), optional=True)
    journey.note("Examined forecast-to-statement link", True, exposed=statement is not None)
    if statement is None:
        journey.step("b")
        if native.name(game) == "UPKEEP":
            statement = journey.choose("PG_REPORT", game.r("where"), optional=True)
    if statement and journey.page("REPORT"):
        journey.step("right")
        # A native attempt detects when the candidate has removed the forward loop.
        report_risk = journey.choose("PG_RISK", game.r("where"), optional=True)
        journey.note("Examined statement-to-forecast inverse", True, exposed=report_risk is not None)
    native.restore(game, checkpoint[0])
    journey.route = checkpoint[1]
    journey.step("right")
    journey.shot("risk-protection")
    patrol = journey.choose(E["OP_REVIEW"] + E["ACT_GUARD"], game.r("where"), optional=True)
    if patrol is not None:
        if journey.page("CONFIRM"):
            journey.shot("patrol-quote")
            journey.explore_terms(2)
            journey.step("b")
            journey.page("RISK")
    else:
        if journey.choose("PG_UPKEEP", game.r("where"), optional=True):
            journey.page("UPKEEP")
            journey.step("right")
            reverse = journey.choose("PG_RISK", game.r("where"), optional=True)
            journey.note("Examined upkeep-to-forecast inverse", True, exposed=reverse is not None)
        else:
            journey.note("Protection exposes an inspected patrol route", False, options=game.options())
    journey.note("Risk journey left the campaign unchanged", campaign(game) == before)


def rail(journey):
    journey.step("select")
    journey.step("right")
    journey.step("right")
    if journey.choose("PG_LINES", 255) is None:
        return
    journey.step("right")
    if journey.choose("PG_LINK") and journey.page("LINK"):
        journey.shot("rail-petition")
        journey.explore_terms(3)
        journey.step("b")
        journey.page("LINES")
        journey.step("left")
        planner = journey.choose("OP_PLAN")
        if planner and journey.page("WORLD"):
            first = journey.step("b")
            journey.note("First B clears the rail origin in place",
                         first["kind"] == "anchor-cancel", source=first["source_context"],
                         target=first["target_context"])
            journey.step("b")
            journey.page("LINES")


def city(journey):
    game = journey.game
    if not journey.page("TOWN"):
        return
    before = campaign(game)
    for cell, page in ((native.WELL_CELL, "WELL"), (native.STATION_CELL, "STATION")):
        journey.map_focus(cell)
        journey.step("a+b")
        source = context(game)
        journey.step("a")
        if journey.page(page):
            journey.shot(f"city-{page.lower()}")
            journey.step("b")
            target = context(game)
            journey.note(f"Restore cell {cell} and lens", (target["page"], target["map_focus"], target["lens"])
                         == (source["page"], source["map_focus"], source["lens"]))
    journey.step("select")
    if journey.choose("PG_HELP", E["PG_MINE"]):
        journey.page("PICK_PIT")
        journey.step("hold-b")
        journey.page("TOWN")
    journey.note("City journey left the campaign unchanged", campaign(game) == before)


def codex(journey):
    game = journey.game
    before = campaign(game)
    journey.step("start")
    if not journey.page("GUIDE"):
        return
    if journey.choose("OP_CODEX") and journey.page("CODEX"):
        index = context(game)
        entered = journey.step("a")
        if entered and journey.page("CODEX"):
            selected = entered["selection"]
            journey.note("Library icon opens the selected Codex record",
                         selected["encoding"] == "codex-icon" and game.u("ref") == selected["arg"],
                         selected=selected)
            journey.shot("codex-index-destination")
            journey.step("b")
            after = context(game)
            journey.note("B restores the exact Codex index entry",
                         all(after[key] == index[key] for key in ("page", "ref", "tab", "leaf", "cursor", "choice_row")))
        journey.step("b")
        journey.page("GUIDE")
    journey.note("Codex reading left the campaign unchanged", campaign(game) == before)


def system(journey):
    game = journey.game
    journey.step("start")
    if not journey.page("RESUME"):
        return
    journey.step("b")
    if not journey.page("ORIGIN"):
        return
    journey.shot("origin-unsigned")
    for button in ("right", "up", "select", "a", "b"):
        journey.step(button)
    if not journey.page("RESUME"):
        return
    journey.step("a", permit=True)
    if native.name(game) == "LESSON":
        journey.step("b")
    journey.step("start")
    if not journey.page("GUIDE"):
        return
    journey.choose("PG_MANUAL", optional=True)
    if native.name(game) == "MANUAL":
        journey.shot("journal-help")
        journey.step("b")
    journey.choose("OP_SAVE", permit=True)
    if journey.page("FILE"):
        journey.shot("private-save-receipt")
        journey.step("b")
    journey.step("right")
    if journey.choose("PG_RESTORE", 0):
        journey.page("RESTORE")
        journey.shot("restore-prompt")
        journey.step("b")
    if journey.choose("PG_RESTART", 0):
        journey.page("RESTART")
        journey.shot("restart-prompt")
        journey.choose("PG_ORIGIN", 0)
        journey.step("a")
        journey.step("b")
        journey.step("b")
        journey.page("GUIDE")


def ride(journey):
    game = journey.game
    before = campaign(game)
    journey.step("select")
    if not journey.choose("PG_TOWN") or not journey.page("TOWN"):
        return
    journey.map_focus(native.WELL_CELL)
    journey.step("a+b")
    journey.step("a")
    if journey.page("OVERVIEW") and journey.choose("OP_TOWN") and journey.page("RIDE"):
        journey.shot("remote-journey")
        journey.explore_terms(2)
        journey.step("b")
        journey.page("OVERVIEW")
        journey.step("b")
        journey.page("TOWN")
    journey.note("Unsigned travel left the campaign unchanged", campaign(game) == before)


def exchange(journey):
    game = journey.game
    before = campaign(game)
    journey.step("select")
    for _ in range(3):
        journey.step("right")
    if not journey.choose("PG_MARKET") or not journey.page("MARKET"):
        return
    if not journey.choose("PG_GOOD", 0) or not journey.page("GOOD"):
        return
    start = context(game)
    if not journey.choose(E["OP_ACTION"] + E["ACT_BUY_GOOD"], 0):
        return
    opening = next(edge for edge in reversed(journey.observer.edges)
                   if edge["kind"] == "quote-open")
    buy_focus = opening["source_context"]
    if not journey.note("Purchase shows an unsigned quantity", 0 < game.u("mark") < 128):
        return
    journey.shot("exchange-unsigned")
    journey.step("right")
    quantity = game.u("mark")
    journey.step("start")
    if journey.page("GUIDE"):
        journey.step("b")
        journey.note("Journal returns to unsigned quantity",
                     native.name(game) == "GOOD" and game.u("mark") == quantity)
    journey.step("b")
    active = context(game)
    journey.note("Cancel returns to the offer",
                 active["page"] == start["page"] and active["ref"] == start["ref"]
                 and active["cursor"] == buy_focus["cursor"] and not active["mark"])
    journey.note("Unsigned Exchange left the campaign unchanged", campaign(game) == before)


def chapel(journey):
    before = campaign(journey.game)
    if journey.page("CHAPEL") and journey.choose("PG_OATH") and journey.page("OATH"):
        journey.shot("chapel-oath")
        journey.step("b")
        journey.page("CHAPEL")
    journey.note("Chapel reading left the campaign unchanged", campaign(journey.game) == before)


def patrol_receipt(journey):
    game = journey.game
    pit = game.r("where")
    if not journey.choose("PG_UPKEEP") or not journey.page("UPKEEP"):
        return
    journey.step("right")
    before = campaign(game)
    if not journey.choose(E["OP_REVIEW"] + E["ACT_GUARD"], pit) or not journey.page("CONFIRM"):
        return
    if journey.choose("OP_ACCEPT", permit=True) and journey.page("NEWS"):
        after = campaign(game)
        journey.note("Patrol receipt shows the $12 expense", after["expenses"] - before["expenses"] == 12,
                     before=before, after=after)
        journey.shot("patrol-receipt")
        journey.step("b")
        journey.page("UPKEEP")


def freight(journey):
    game = journey.game
    journey.step("select")
    for _ in range(3):
        journey.step("right")
    if not journey.choose("PG_TENDERS") or not journey.page("TENDERS"):
        return
    waybills = [arg for op, arg in game.options() if op == E["PG_WAYBILL"]]
    entry = native.snapshot(game), journey.route.copy()
    invoice = E["OP_REVIEW"] + E["ACT_INVOICE"]
    for arg in waybills:
        native.restore(game, entry[0])
        journey.route = entry[1]
        if not journey.choose("PG_WAYBILL", arg) or native.name(game) != "WAYBILL":
            continue
        if not journey.choose(invoice, optional=True):
            continue
        if journey.page("CONFIRM") and journey.choose("OP_ACCEPT", permit=True):
            journey.page("FREIGHT")
            journey.shot("freight-receipt")
            journey.step("b")
            journey.page("WAYBILL")
        return
    journey.note("Find an invoice supported by the saved cargo", False, waybills=waybills)


def awakening(journey):
    game = journey.game
    if not journey.page("TOWN") or not journey.map_focus(game.address(5)):
        return
    journey.step("a")
    if not journey.page("OVERVIEW") or not journey.choose("PG_COUNCIL") or not journey.page("COUNCIL"):
        return
    if not journey.choose(E["OP_REVIEW"] + E["ACT_STAND"], 0) or not journey.page("CONFIRM"):
        return
    if journey.choose("OP_ACCEPT", permit=True) and journey.page("WOKE"):
        journey.note("Council victory wakes the sleeper", game.r("victory") and game.r("crisis"))
        journey.shot("council-awakening")
        if journey.choose("PG_PATHS"):
            journey.page("PATHS")
            journey.step("b")
            journey.page("WOKE")


def terminal(journey):
    game = journey.game
    if not journey.page("MOUNT"):
        return
    if not journey.choose(E["OP_ACTION"] + E["ACT_RITE"], 1, permit=True):
        return
    for stage in range(3):
        if not journey.page("CLASH"):
            return
        journey.note(f"Rite round {stage + 1}", game.r("round") == stage)
        journey.shot(f"terminal-round-{stage + 1}")
        if not journey.choose(E["OP_ACTION"] + E["ACT_ADVANCE"], 0, permit=True):
            return
    if not journey.page("END"):
        return
    journey.note("Recorded sealed ending", game.r("ending") == E["SEALED"])
    journey.shot("terminal-ending")
    if journey.choose("PG_SCORE", 0):
        journey.page("SCORE")
        journey.shot("terminal-score")


CHECKPOINTS = {
    **native.CHECKPOINTS,
    "market": "undertaking-hours/release/journals/undertaking-market-visit.sav",
    "election": "undertaking-exchange/visits/1d7fb4c5/journals/election.sav",
    "invoice": "undertaking-first-shift/lessons/checkpoints/glass-for-white-stair.sav",
}
JOURNEYS = {
    "risk": ("early", risk),
    "rail": ("staff", rail),
    "ride": ("early", ride),
    "exchange": ("market", exchange),
    "city": ("civic", city),
    "chapel": ("chapel", chapel),
    "codex": ("early", codex),
    "system": ("early", system),
    "patrol-receipt": ("early", patrol_receipt),
    "awakening": ("election", awakening),
    "freight": ("invoice", freight),
    "terminal": ("summit", terminal),
}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--journey", choices=JOURNEYS, action="append")
    args = parser.parse_args()
    if not args.rom.is_file() or not args.rom.with_suffix(".noi").is_file():
        parser.error("--rom requires the linked cartridge and its adjacent .noi file")
    failed = False
    for label in args.journey or JOURNEYS:
        checkpoint, run = JOURNEYS[label]
        ram = ROOT / "acceptance" / CHECKPOINTS[checkpoint]
        out = args.output / label
        game = native.Run(out, ram.read_bytes(), trace=False, rom=args.rom)
        journey = Journey(game, out, label)
        try:
            if label != "system":
                journey.route = boot(game)
            setup = journey.route.copy()
            initial = [dict(route=setup, signature=native.signature(game), context=context(game),
                            **native.read_state(game))] if game.settled() else []
            run(journey)
            result = dict(
                format="undertaking-native-menu-2", journey=label, checkpoint=checkpoint, setup=setup,
                rom_sha256=native.digest(args.rom), symbols_sha256=native.digest(args.rom.with_suffix(".noi")),
                journal=CHECKPOINTS[checkpoint], journal_sha256=native.digest(ram),
                states=initial, edges=journey.observer.edges, boundaries=journey.observer.boundaries,
                faults=journey.observer.faults, checks=journey.checks,
                coverage=Counter(edge[endpoint]["page"] for edge in journey.observer.edges
                                 for endpoint in ("source_context", "target_context")),
                pending=0, stack_low=hex(game.min_sp),
            )
            with (out / "report.json").open("w") as stream:
                json.dump(result, stream, ensure_ascii=False, separators=(",", ":"))
                stream.write("\n")
            failed_checks = sum(not check["passed"] for check in journey.checks)
            failed = failed or bool(failed_checks or result["faults"])
            print(f"{label}: {len(result['edges'])} edges, {len(result['boundaries'])} withheld, "
                  f"{failed_checks} failed journey checks, {len(result['faults'])} audit findings", flush=True)
        finally:
            game.p.stop(save=False)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
