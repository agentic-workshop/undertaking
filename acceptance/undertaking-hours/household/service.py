"""A House article and a career, using only the campaign's player controls."""

import re
from playtest import E

FOUND = 65
REPEAL = 64
UNION = 4
BANK = 5


def service_stages():
    yield "lamplight", "public-office", "learn_round"
    yield "lamplight-check", "lamplight", "inspect_round"
    yield "articles", "public-office", "ratify"
    yield "vacancy", "articles", "suspend"
    yield "restoration", "vacancy", "restore"
    yield "chamber", "restoration", "regency"
    yield "veteran", "chamber", "reassign"
    yield "veteran-check", "veteran", "inspect_veteran"


class Service:
    def kit(self):
        self.cabinet("OFFICERS")
        self.nav("OFFICER", 0)
        self.nav("HOURS_DISPATCH", 0)

    def learn_round(self):
        """A skill's missing patent can itself have a missing foundation."""
        before = self.current()
        assert before["cash"] == 39 and not before["kit"]
        self.kit()
        self.capture("orders")
        self.help_on(5, "lamp-round")
        self.nav("TECHNIQUE", E["HX_VENTILATION"])
        self.capture("ventilation-blocked")
        self.nav("TECHNIQUE", E["HX_DRAINAGE"])
        self.capture("drainage")
        assert self.current() == before
        self.choose("RESEARCH", E["HX_DRAINAGE"])
        assert self.r("cash") == 24 and self.hh("quarter") == 2
        self.back("TECHNIQUE")
        assert self.u("ref") == E["HX_VENTILATION"]
        self.capture("ventilation-unlocked")
        self.choose("RESEARCH", E["HX_VENTILATION"])
        assert self.r("cash") == 0 and self.hh("quarter") == 3
        self.back("HOURS_DISPATCH")
        self.capture("round-ready")
        self.choose("POLICY", 1)
        assert self.hh("kit") == 1 and not self.hh("quarter")
        assert self.r("turn") == before["shift"] + 1
        self.capture("in-service")
        self.cabinet("RISK", 0)
        self.capture("forecast")
        self.save("night-book")

    def inspect_round(self):
        assert self.hh("kit") == 1
        assert self.hh("science", E["HX_DRAINAGE"]) == 1
        assert self.hh("science", E["HX_VENTILATION"]) == 1
        self.kit()
        self.capture("current-order")
        self.help_on(2, "order-entry")
        self.record("filed order")

    def help_on(self, row, shot):
        """Reach the actual row, even when several rows share a glossary key."""
        place = next(
            index
            for index, (op, _) in enumerate(self.options())
            if op == E["PG_MANUAL"] and self.u("row", index) == row
        )
        while self.u("cursor") != place:
            self.key("down" if place > self.u("cursor") else "up")

        def position():
            return (
                self.page,
                self.lines(),
                self.options(),
                tuple(self.u(s) for s in ("ref", "tab", "leaf", "scroll", "cursor")),
            )

        old, stats = position(), self.current()
        self.key("a", "MANUAL")
        self.capture(shot)
        self.back(old[0])
        assert position() == old and self.current() == stats

    def foundry(self, caption, label):
        self.cabinet("OFFICE", 255)
        assert caption in self.lines(), self.dump()
        self.capture(label)
        return tuple(tuple(map(int, re.findall(r"\d+", self.lines()[row])[:2])) for row in (14, 15))

    def keeper(self, seat):
        self.cabinet("OFFICERS")
        self.nav("OFFICER", 1)
        self.nav("OFFICE", 1)
        self.choose("OFFICE", 16 + seat)
        assert self.hh("office", 1) == seat

    def ratify(self):
        self.foundry("Proposed article", "first-look")
        self.leaf(1)
        self.capture("one-sponsor")
        before = self.current()
        self.pick(E["OP_REVIEW"] + E["ACT_OFFICE"], FOUND, "CONFIRM")
        assert self.find("OP_ACCEPT") is None
        self.capture("vacant")
        self.back("OFFICE")
        assert self.current() == before

        self.cabinet("CANDIDATES")
        self.nav("CANDIDATE", 1)
        self.capture("interview")
        self.choose("RECRUIT", 1)
        self.keeper(2)
        self.cabinet("OFFICERS")
        self.nav("OFFICER", 0)
        self.nav("WATCH", 0)
        self.choose("ASSIGN", 0x91)
        assert self.r("regent") == 1 and not self.lease(0, "officer")
        self.ready(60)
        old = self.current()
        assert old["office"] == [1, 2, 0, 0]
        initial = self.foundry("Proposed article", "projected")
        self.leaf(1)
        self.capture("sponsors")
        self.help_on(9, "metallurgy")
        review = E["OP_REVIEW"] + E["ACT_OFFICE"]
        self.pick(review, FOUND, "CONFIRM")
        self.help_on(8, "darkness")
        self.capture("preview")
        self.back("OFFICE")
        assert self.current() == old
        self.pick(review, FOUND, "CONFIRM")
        self.pick("OP_ACCEPT", target="NEWS")
        self.record("signature")
        self.capture("first-ratification")
        assert self.r("cash") == old["cash"] - 10
        assert self.hh("quarter") == old["quarter"] + 1
        assert self.hh("article") == self.hh("ratified") == 1
        assert self.hh("standing", UNION) == old["standing"][UNION] + 5
        assert self.hh("standing", BANK) == old["standing"][BANK] - 4
        self.back("OFFICE")
        live = self.foundry("Filed and in force", "ratified")
        # Backing may itself move Politics. Inspect same-filing counterfactuals.
        assert initial[0][0] > initial[0][1] and initial[1][0] < initial[1][1]
        assert live[0][0] < live[0][1] and live[1][0] > live[1][1]
        self.save("two-sponsors")

    def suspend(self):
        self.foundry("Filed and in force", "restored-article")
        self.keeper(0)
        terms = self.foundry("Filed, provisions suspended", "vacancy")
        assert all(a == b for a, b in terms)
        self.leaf(1)
        self.capture("missing-sponsor")
        self.record("suspended")
        self.save("vacant-book")

    def restore(self):
        self.foundry("Filed, provisions suspended", "still-suspended")
        self.keeper(2)
        terms = self.foundry("Filed and in force", "sponsors-restored")
        assert all(a != b for a, b in terms)
        old = self.current()
        self.choose("OFFICE", REPEAL)
        assert self.current() == dict(old, article=0)
        self.capture("repealed")
        self.pick(E["OP_REVIEW"] + E["ACT_OFFICE"], FOUND, "CONFIRM")
        self.capture("second-quote")
        self.pick("OP_ACCEPT", target="NEWS")
        self.capture("second-ratification")
        self.record("signed again")
        assert self.r("act_cost") == 10 and not self.r("act_value")
        assert self.hh("ratified") == self.hh("article") == 1
        assert self.current()["standing"] == old["standing"]
        self.back("OFFICE")
        self.save("second-book")

    def work_sheet(self, label):
        self.cabinet("OFFICERS")
        self.nav("OFFICER", 0)
        self.nav("SHEET", 0)
        self.tab(1)
        self.capture(label)

    def regency(self):
        self.ready(60)
        self.study(17)
        self.work_sheet("prior-work")
        self.cabinet("SHIFT")
        for _ in range(30):
            before = self.current()["leader"]
            if before["xp"] >= 48:
                break
            assert not before["talent"] >> 4
            self.choose("WAIT", 1)
            after = self.current()["leader"]
            assert after["xp"] == before["xp"] + 2
        assert before["talent"] == 0x67
        self.work_sheet("veteran")
        assert "Chamber hand" in self.lines()[9]
        self.help_on(9, "veteran-entry")
        self.capture("veteran-return")
        self.save("service-record")

    def reassign(self):
        self.work_sheet("filed-work")
        self.ready(40)
        self.cabinet("OFFICERS")
        self.nav("OFFICER", 0)
        self.choose("RANK", 0)
        self.nav("WATCH", 0)
        self.choose("ASSIGN", 1)
        assert not self.r("regent") and self.lease(0, "officer") == 1
        self.work_sheet("veteran-in-pit")
        self.foundry("Filed and in force", "still-effective")
        self.save("veteran-book")

    def inspect_veteran(self):
        leader = self.current()["leader"]
        assert leader["rank"] == 2 and leader["talent"] == 0x67
        assert self.hh("article") == self.hh("ratified") == 1
        self.work_sheet("cold-veteran")
        self.help_on(9, "cold-entry")
        self.foundry("Filed and in force", "cold-article")
        self.record("home again")
