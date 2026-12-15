#!/usr/bin/env python3
"""Protect Red Abbey through two service checks using the cartridge pad."""

from argparse import ArgumentParser
from pathlib import Path
import re
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from play import E, Owner, ROM, c, run_stage


ABBEY = 1
CATO = 5  # Candidate identity on the 51A7 deed.
SEAT = 2  # Inez Shaw already holds the first seat.
HAZARDS = ("Darkness", "Wilds", "Politics", "Crime")
LAMP_RAIL = 1


class Protection(Owner):
    def protection(self):
        """Read live fields alongside the text presented to the owner."""
        return dict(
            shift=self.r("turn"),
            quarter=self.hh("quarter"),
            where=self.r("where"),
            cash=self.r("cash"),
            bills=self.r("expenses"),
            earned=self.r("receipts"),
            steward=self.lease(ABBEY, "officer"),
            fault=self.lease(ABBEY, "fault"),
            timer=self.lease(ABBEY, "timer"),
            patrol=self.lease(ABBEY, "patrol"),
            holding_cost=self.lease(ABBEY, "spent"),
            filed_shift=self.lease(ABBEY, "tick", "known"),
            filed_steward=self.lease(ABBEY, "officer", "known"),
            filed_incident=self.lease(ABBEY, "incident", "known"),
            filed_charge=self.lease(ABBEY, "charge", "known"),
            filed_fault=self.lease(ABBEY, "fault", "known"),
            works=self.hh("security", ABBEY),
            causes=self.hh("threat", ABBEY),
        )

    def observe(self, event, **detail):
        self.pending.append(dict(event=event, frame=self.p.frame_count, **self.protection(), **detail))

    def open_holding(self, tab=0, leaf=0):
        self.cabinet("SHEET", E["SHEET_SITE"] + ABBEY)
        self.tab(tab)
        self.leaf(leaf)
        assert self.lines()[1] == "Red Abbey"

    def forecast(self, name=None):
        self.check("RISK")
        self.tab(0)
        lines = self.lines()
        assert lines[1] == "Red Abbey"
        for row, hazard in zip(range(4, 12, 2), HAZARDS):
            assert lines[row].startswith(f"[i] {hazard} ")
        odds = tuple(int(lines[row].strip().removesuffix(" in 64")) for row in range(5, 12, 2))
        assert sum(odds) <= 64
        if self.r("where") == ABBEY:
            assert lines[3] == f"Patrol checks left  {self.lease(ABBEY, 'patrol')}"
        else:
            assert lines[2] == "Remote patrol use can vary."
            assert lines[3] == "Odds per check before repairs"
        if name:
            self.capture(name)
            self.observe(name, odds=odds)
        return odds

    def info(self, label, title, text, name=None):
        row, = [i for i, line in enumerate(self.lines()) if line.startswith(label)]
        assert self.lines()[row].startswith("[i]")
        index, = [i for i in range(self.u("choices")) if self.u("row", i) == row]
        topic = self.options()[index][1]
        for _ in range(self.u("choices")):
            if self.u("cursor") == index:
                break
            self.key("up" if self.u("cursor") > index else "down", self.page)
        assert self.options()[self.u("cursor")] == (E["PG_MANUAL"], topic)
        fields = ("ref", "tab", "leaf", "cursor", "depth", "scroll")
        page, location = self.page, tuple(self.u(field) for field in fields)
        source = self.lines()
        pixels = self.p.screen.image.crop((0, self.u("start") * 8, 160, 144)).tobytes()
        before = self.protection()
        self.key("a", "MANUAL")
        assert self.u("ref") == topic and self.lines()[1] == title, self.lines()
        assert text in " ".join(line.strip() for line in self.lines())
        assert self.protection() == before
        if name:
            self.capture(name)
        self.back(page)
        assert tuple(self.u(field) for field in fields) == location
        assert self.lines() == source and self.protection() == before
        assert self.p.screen.image.crop((0, self.u("start") * 8, 160, 144)).tobytes() == pixels
        self.observe(f"Codex return: {label}", origin=page, bookmark=dict(zip(fields, location)))

    def quote(self, action, arg):
        before = self.protection()
        self.pick(E["OP_REVIEW"] + E["ACT_" + action], arg, "CONFIRM")
        assert self.protection() == before
        assert "Sign" in self.lines(), self.dump()
        return before

    def quoted_odds(self, start, operator, suffix=""):
        pairs = []
        for hazard, line in zip(HAZARDS, self.lines()[start : start + 4]):
            match = re.fullmatch(rf"{hazard} +([0-9]+) {operator} ([0-9]+){suffix}", line)
            assert match, (hazard, line)
            pairs.append(tuple(map(int, match.groups())))
        return tuple(zip(*pairs))

    def sign(self, action, arg, receipt, target="NEWS"):
        self.pick("OP_ACCEPT", target=target)
        self.events.append([self.p.frame_count, action, arg, self.r("turn"), self.r("cash")])
        self.capture(receipt)

    def post_steward(self):
        assert self.r("where") == E["CITY"] and self.lease(ABBEY, "owned")
        self.open_holding()
        assert "Filed steward Vacant" in self.lines()
        self.info("[i] Report age", "Mail", "delivered statement", "mail-codex")
        self.ready(75)
        assert any(action == "WORK" for _, action, *_ in self.events)
        self.capture("quay-wages")
        self.cabinet("CANDIDATES")
        self.tab(1)
        self.nav("CANDIDATE", CATO)
        assert "Miss Cato" in self.lines()
        assert any(line.startswith("Rail    Fee $9") for line in self.lines())
        self.capture("cato-interview")
        before = self.quote("RECRUIT", CATO)
        self.sign("RECRUIT", CATO, "cato-retained")
        assert self.r("cash") == before["cash"] - 9
        assert self.r("expenses") == before["bills"] + 9
        assert self.agent(SEAT - 1, "hired") and self.lease(ABBEY, "officer") == 0
        self.open_holding(2)
        self.nav("RISK", ABBEY)
        vacant = self.forecast("vacant-forecast")
        self.tab(1)
        self.nav("POST", ABBEY)
        self.info("[i] Working appointments", "Post", "The post affects XP")
        before = self.quote("ASSIGN", (ABBEY << 4) | SEAT)
        before_odds, after_odds = self.quoted_odds(8, "to", " in 64")
        assert before_odds == vacant
        reductions = tuple(a - b for a, b in zip(before_odds, after_odds))
        assert reductions == (2, 4, 2, 4)
        assert "Repair authority   2" in self.lines()
        self.capture("assignment-quote")
        self.sign("ASSIGN", (ABBEY << 4) | SEAT, "assignment-filed")
        assert self.r("expenses") == before["bills"]
        assert self.lease(ABBEY, "officer") == SEAT and self.lease(ABBEY, "officer", "known") == 0
        self.open_holding()
        assert "From the last report" in self.lines()
        assert "Filed steward Vacant" in self.lines() and "Ordered Miss Cato" in self.lines()
        self.capture("ordered-and-filed")
        self.observe("appointment signed, previous report still on file", quote_before=before_odds, quote_after=after_odds)
        self.tab(2)
        self.nav("RISK", ABBEY)
        posted = self.forecast("posted-forecast")
        assert self.r("turn") == before["shift"] + 1 and self.hh("quarter") == 0
        assert posted[1:] == after_odds[1:]
        self.tab(1)
        for index, (hazard, odds, reduction) in enumerate(zip(HAZARDS, posted, reductions)):
            self.leaf(index)
            assert self.lines()[2] == hazard
            assert f"[i] With steward   {odds + reduction} to {odds}" in self.lines()
        self.save("signed-steward")

    def install_cover(self):
        assert self.r("where") == E["CITY"] and self.lease(ABBEY, "officer") == SEAT
        before = self.r("turn")
        self.travel(ABBEY, "road-to-red-abbey")
        assert self.r("turn") == before + 1
        self.open_holding()
        assert "At the site" in self.lines() and "Steward Miss Cato" in self.lines()
        assert self.lease(ABBEY, "officer", "known") == SEAT
        self.capture("on-site-steward")
        self.tab(2)
        self.nav("RISK", ABBEY)
        plain = self.forecast("red-abbey-before-cover")
        self.tab(1)
        self.leaf(1)
        self.info("[i] With patrol", "Patrol", "the draw proves quiet", "patrol-codex")
        before = self.quote("GUARD", ABBEY)
        old, new = self.quoted_odds(7, "to")
        assert old == plain and new[1:] == (0, 0, 0) and new[0] == old[0] - 2
        assert "Two checks   $12" in self.lines()
        assert "Used at checks, even quiet ones." in self.lines()
        self.capture("patrol-quote")
        self.sign("GUARD", ABBEY, "patrol-receipt")
        assert self.r("cash") == before["cash"] - 12 and self.r("expenses") == before["bills"] + 12
        assert self.hh("quarter") == before["quarter"] + 1 and self.r("turn") == before["shift"]
        assert self.lease(ABBEY, "patrol") == 2 and self.lease(ABBEY, "timer") == before["timer"]
        self.observe("patrol paid", quote_before=old, quote_after=new)
        self.nav("RISK", ABBEY)
        with_patrol = self.forecast("red-abbey-patrol-on")
        assert with_patrol == new
        self.nav("SECURITY", ABBEY)
        before = self.quote("SECURE", ABBEY << 4)
        old, new = self.quoted_odds(8, ">")
        assert old == with_patrol and old[0] > 0 and new == (0, 0, 0, 0)
        assert "House pays $22" in self.lines() and "Blocks Iron shaft grille" in self.lines()
        self.capture("lamp-rail-quote")
        self.back("SECURITY")
        assert self.protection() == before
        assert self.quote("SECURE", ABBEY << 4) == before
        self.sign("SECURE", ABBEY << 4, "lamp-rail-receipt")
        assert "Permanently built." in self.lines()
        assert self.r("cash") == before["cash"] - 22 and self.r("expenses") == before["bills"] + 22
        assert self.lease(ABBEY, "spent") == before["holding_cost"] + 22
        assert self.hh("quarter") == before["quarter"] + 1 and self.r("turn") == before["shift"]
        assert self.hh("security", ABBEY) == LAMP_RAIL and self.lease(ABBEY, "patrol") == 2
        self.observe("shaft lamp rail paid", quote_before=old, quote_after=new)
        self.open_holding(2, 1)
        assert "[i] Darkness guard 16" in self.lines() and "[i] Patrols left 2" in self.lines()
        self.info("[i] Darkness guard", "Protection", "pressure before odds are scaled", "protection-codex")
        self.capture("red-abbey-installed")
        self.nav("RISK", ABBEY)
        assert self.forecast("red-abbey-both-active") == new
        self.tab(1)
        assert self.find(E["OP_REVIEW"] + E["ACT_GUARD"], ABBEY) is None
        self.save("signed-protection")

    def keep_patrol(self):
        self.open_holding(2, 1)
        assert "[i] Patrols left 2" in self.lines() and "[i] Darkness guard 16" in self.lines()
        self.capture("cold-patrol-active")
        self.travel(E["CITY"])
        assert self.lease(ABBEY, "patrol") == 2
        self.open_holding(2, 1)
        assert "Patrol use confirmed on site." in self.lines()
        assert "[i] Darkness guard 16" in self.lines()
        self.capture("remote-permanent-guard")
        self.nav("RISK", ABBEY)
        remote = self.forecast("remote-forecast")
        assert remote == (0, 9, 1, 3)
        self.travel(ABBEY)
        self.open_holding(2)
        self.nav("RISK", ABBEY)
        first = self.forecast("first-check-forecast")
        assert first == (0, 0, 0, 0) and self.lease(ABBEY, "timer") == 1
        self.cabinet("SHIFT")
        self.service_bell(2, first)
        self.open_holding(2, 1)
        assert "[i] Patrols left 1" in self.lines()
        self.capture("one-check-left")

        # Red Abbey pays a crew even while its boiler is cold. Supply the
        # till before the second check so wage arrears cannot pause service.
        assert self.lease(ABBEY, "fault") == E["CLEAR"]
        self.here()
        self.nav("WORKS")
        before = self.quote("DEPOSIT", ABBEY)
        assert "From House to pit    $24" in self.lines()
        till = self.state(c.intro.CASH)
        self.sign("DEPOSIT", ABBEY, "crew-till-funded", target="WORKS")
        assert self.state(c.intro.CASH) == till + 24 and self.r("cash") == before["cash"] - 24
        self.observe("operating reserve transferred", till_before=till, till_after=till + 24)

        self.cabinet("SHIFT")
        shifts_to_check = self.lease(ABBEY, "timer")
        assert 1 < shifts_to_check <= 14
        for timer in range(shifts_to_check, 1, -1):
            self.act("WAIT", 1)
            assert self.lease(ABBEY, "fault") == E["CLEAR"]
            assert self.lease(ABBEY, "timer") == timer - 1 and self.lease(ABBEY, "patrol") == 1
        self.open_holding(2)
        self.nav("RISK", ABBEY)
        second = self.forecast("second-check-forecast")
        self.cabinet("SHIFT")
        self.service_bell(1, second)
        self.audit("spent")
        self.save("signed-spent-patrol")

    def service_bell(self, patrol, odds):
        before = self.protection()
        assert before["timer"] == 1 and before["fault"] == E["CLEAR"] and before["patrol"] == patrol
        self.act("WAIT", 1)
        after = self.protection()
        assert after["shift"] == before["shift"] + 1 and after["timer"] > 1
        assert after["patrol"] == before["patrol"] - 1
        assert after["works"] == before["works"] == LAMP_RAIL
        assert after["filed_shift"] == after["shift"]
        assert after["filed_incident"] == after["filed_charge"] == after["causes"] == 0
        assert after["fault"] == after["filed_fault"] == E["CLEAR"]
        self.observe("scheduled service check", before=before, predicted_odds=odds)

    def audit(self, prefix="cold"):
        assert self.r("where") == ABBEY and self.lease(ABBEY, "officer") == SEAT
        assert self.lease(ABBEY, "patrol") == 0 and self.hh("security", ABBEY) == LAMP_RAIL
        self.open_holding(2, 1)
        assert "[i] Darkness guard 16" in self.lines() and "[i] Patrols left 0" in self.lines()
        self.capture(f"{prefix}-register")
        self.nav("SECURITY", ABBEY)
        assert "Shaft lamp rail  Built" in self.lines()
        assert "Iron shaft grille  Blocked" in self.lines()
        assert self.find(E["OP_REVIEW"] + E["ACT_SECURE"], (ABBEY << 4) | 1) is None
        self.capture(f"{prefix}-works")
        self.open_holding(2)
        self.nav("RISK", ABBEY)
        odds = self.forecast(f"{prefix}-forecast")
        assert odds[1] > 0
        self.tab(1)
        first, current = map(int, re.findall(r"\d+", self.lines()[9]))
        assert self.lines()[9].startswith("[i] Lasting work")
        assert first - current == 16 and current == odds[0]
        assert self.find(E["OP_REVIEW"] + E["ACT_GUARD"], ABBEY) is not None
        self.capture(f"{prefix}-next-order")


def protection_stages():
    yield "protection-post", "leases", "post_steward", False
    yield "protection-patrol", "protection-post", "install_cover", False
    yield "protection-exhausted", "protection-patrol", "keep_patrol", False
    yield "protection-check", "protection-exhausted", "audit", True


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    stages = list(protection_stages())
    parser.add_argument("--only", choices=[stage[0] for stage in stages])
    args = parser.parse_args()
    for name, parent, method, read_only in stages:
        if not args.only or args.only == name:
            run_stage(args.output.resolve(), args.rom.resolve(), name, parent, method,
                      owner_class=Protection, read_only=read_only)


if __name__ == "__main__":
    main()
