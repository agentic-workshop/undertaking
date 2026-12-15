#!/usr/bin/env python3
"""Take the same cargo to the Exchange or Consignment Office with the native pad."""

from argparse import ArgumentParser
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from play import E, Owner, ROM, run_stage
from playtest import SIZE


GLASS = E["GLASS"]
EBERL = E["HF_GLASS"]  # Glassworks family on deed 51A7.
WHITE_STAIR = E["PLACES"] + 1
CITY_LINK = WHITE_STAIR * (WHITE_STAIR - 1) // 2 + E["CITY"]
EXPRESS = (WHITE_STAIR - E["PLACES"]) * 8 + EBERL


class Merchant(Owner):
    def realm_bytes(self):
        start = self.s["_realm"]
        return bytes(self.m[2, start:start + SIZE["Realm"]])

    def market_state(self):
        return dict(
            shift=self.r("turn"),
            quarter=self.hh("quarter"),
            cash=self.r("cash"),
            revenue=self.r("receipts"),
            costs=self.r("expenses"),
            glass=self.r("inventory", GLASS),
            shelf=self.r("supply", GLASS),
            ask=self.r("price", GLASS),
            demand=self.hh("regional", GLASS),
            standing=self.hh("standing", EBERL),
            seal_spent=bool(self.r("loan_terms") & (0x10 << EBERL)),
            link=bool(self.r("rail", CITY_LINK // 8) & (1 << (CITY_LINK % 8))),
        )

    def observe(self, event):
        self.pending.append(dict(event=event, frame=self.p.frame_count, page=self.page, **self.market_state()))

    def expect_lines(self, *lines):
        visible = [line.replace("\ufffd", "") for line in self.lines()]
        assert all(line in visible for line in lines), self.dump()

    def counter(self, ware=GLASS):
        self.cabinet("MARKET")
        self.nav("GOOD", ware)

    def lot(self, side, quantity, ware=GLASS):
        assert self.page == "GOOD" and self.u("ref") == ware and not self.u("mark")
        self.pick(E["OP_ACTION"] + E[f"ACT_{side}_GOOD"], ware, "GOOD")
        assert self.u("mark") == 1, self.dump()
        for _ in range(quantity - 1):
            self.key("right", "GOOD")
        assert self.u("mark") == quantity, self.dump()

    def sign_lot(self, quantity):
        self.key("a", "GOOD")
        assert self.u("mark") == 128 + quantity, self.dump()

    def office(self):
        self.cabinet("PORT", E["NONE"])
        self.nav("PORT", EBERL)
        self.expect_lines("Eberl", "For the Signal Office", "To  White Stair")

    def express_quote(self):
        self.pick(E["OP_REVIEW"] + E["ACT_PORT"], EXPRESS, "CONFIRM")
        self.expect_lines(
            "Send by express", "To  White Stair", "Load 2 Glass   Held 3",
            "Gross $38   Fee $3", "Paid to House +$35", "Standing  50 to 51",
            "Freight demand +$2", "Time  1 shift    Used  0/4", "Sign",
        )

    def forecast(self, name, ask, bid, shelf, demand):
        self.counter()
        self.nav("HOURS_MARKET", GLASS)
        lines = self.lines()
        assert lines[3].startswith(f"[i] Ask now ${ask}   Next "), self.dump()
        assert lines[4].startswith(f"[i] Shelf {shelf} now, "), self.dump()
        assert lines[5].startswith(f"Bid now ${bid}   Next "), self.dump()
        assert lines[11] == f"[i] Freight adds ${demand}", self.dump()
        assert (self.r("price", GLASS), self.r("supply", GLASS), self.hh("regional", GLASS)) == (ask, shelf, demand)
        self.capture(name)
        self.observe(name)

    def warehouse(self, name, quantity):
        self.cabinet("BAG")
        self.tab(1)
        self.expect_lines(f"Glass    Held {quantity}")
        self.capture(name)

    def prepare(self):
        assert self.r("seed") == 0x51A7 and self.r("where") == E["CITY"]
        self.ready(112)
        self.shifts(2)
        self.office()
        self.expect_lines("Closes in 6 shifts", "Express   Rail $47")
        self.nav("LINK", CITY_LINK)
        self.expect_lines("New track   $47    1 shift")
        self.capture("white-stair-track")
        self.choose("CONNECT", CITY_LINK)
        state = self.market_state()
        assert (state["shift"], state["quarter"], state["cash"], state["link"]) == (19, 2, 105, True)
        self.observe("White Stair line opened")

        # Fill the third quarter with a small stock order, so the Glass
        # receipt must preserve its signed terms through the next shift.
        self.counter(E["CINDER"])
        self.lot("BUY", 1, E["CINDER"])
        self.expect_lines("House pays    $12")
        self.sign_lot(1)
        assert (self.hh("quarter"), self.r("cash")) == (3, 93)
        self.back("GOOD")

        self.counter()
        opening = self.realm_bytes()
        self.lot("BUY", 3)
        self.expect_lines("First   $21   Last   $22", "House pays    $64", "1/4 closes this shift.")
        self.capture("glass-purchase-quote")
        self.key("left", "GOOD")
        assert self.u("mark") == 2
        self.expect_lines("House pays    $42")
        self.back("GOOD")
        assert self.u("mark") == 0 and self.realm_bytes() == opening
        self.observe("edited Glass purchase cancelled without charge")

        self.lot("BUY", 3)
        self.sign_lot(3)
        self.expect_lines(
            "BOUGHT   Glass", "First   $21   Last   $22", "Units traded    3",
            "House pays    $64", "Held     0   >   3", "Cash    $93   >   $29", "Purse at signature.",
        )
        state = self.market_state()
        assert (state["shift"], state["quarter"], state["cash"], state["costs"], state["glass"]) == (20, 0, 32, 218, 3)
        self.capture("glass-purchase-receipt")
        self.observe("Glass purchase settled and shift closed")
        self.back("GOOD")

        self.forecast("opening-forecast", ask=22, bid=14, shelf=2, demand=0)
        self.warehouse("opening-stock", 3)
        self.office()
        opening = self.realm_bytes()
        self.express_quote()
        self.capture("express-offer")
        self.back("PORT")
        assert self.realm_bytes() == opening
        self.observe("express quote cancelled without charge")
        self.save("choice-journal")

    def sell(self):
        self.counter()
        opening = self.realm_bytes()
        self.lot("SELL", 2)
        self.expect_lines("First   $14   Last   $14", "House earns    $28", "Time   1/4     Used   0/4")
        self.capture("local-offer")
        assert self.realm_bytes() == opening
        self.sign_lot(2)
        self.expect_lines("SOLD   Glass", "Units traded    2", "House earns    $28", "Cash    $32   >   $60")
        self.capture("local-receipt")
        state = self.market_state()
        assert (state["shift"], state["quarter"], state["cash"], state["revenue"], state["costs"]) == (20, 1, 60, 278, 218)
        assert (state["glass"], state["shelf"], state["standing"], state["seal_spent"]) == (1, 4, 50, False)
        self.observe("local lot settled")

        signed = self.realm_bytes()
        self.key("a", "GOOD")
        assert self.u("mark") == 130 and self.realm_bytes() == signed
        self.back("GOOD")
        self.shifts(1)
        assert (self.r("turn"), self.hh("quarter"), self.r("cash")) == (21, 1, 61)
        self.forecast("local-forecast", ask=21, bid=13, shelf=4, demand=0)
        self.save("local-journal")

    def ship(self):
        self.office()
        opening = self.realm_bytes()
        self.express_quote()
        assert self.realm_bytes() == opening
        self.capture("freight-quote")
        self.pick("OP_ACCEPT", target="NEWS")
        self.expect_lines(
            "LOADED BY EXPRESS", "Sent 2 Glass", "Gross $38   Fee $3", "Paid to House +$35",
            "Standing   51/100", "Freight demand +$2", "Family seal spent for this book.",
        )
        self.capture("freight-receipt")
        state = self.market_state()
        assert (state["shift"], state["quarter"], state["cash"], state["revenue"], state["costs"]) == (21, 0, 68, 289, 221)
        assert (state["glass"], state["shelf"], state["standing"], state["seal_spent"]) == (1, 2, 51, True)
        self.observe("express consignment settled")
        self.back("PORT")
        self.expect_lines("The family seal is spent.")
        assert self.find(E["OP_REVIEW"] + E["ACT_PORT"], EXPRESS) is None
        self.capture("family-seal-spent")
        self.forecast("freight-forecast", ask=24, bid=16, shelf=2, demand=2)
        self.save("freight-journal")

    def check_sale(self):
        state = self.market_state()
        assert (state["shift"], state["quarter"], state["cash"], state["glass"], state["seal_spent"]) == (21, 1, 61, 1, False)
        self.warehouse("local-stock-restored", 1)
        self.forecast("local-forecast-restored", ask=21, bid=13, shelf=4, demand=0)

    def check_shipment(self):
        state = self.market_state()
        assert (state["shift"], state["quarter"], state["cash"], state["glass"], state["seal_spent"]) == (21, 0, 68, 1, True)
        self.warehouse("freight-stock-restored", 1)
        self.forecast("freight-forecast-restored", ask=24, bid=16, shelf=2, demand=2)
        self.expect_lines("[i] Ask now $24   Next $22", "Bid now $16   Next $15")
        self.shifts(1)
        self.forecast("freight-demand-fades", ask=22, bid=15, shelf=3, demand=1)
        self.shifts(1)
        self.forecast("freight-demand-clears", ask=21, bid=14, shelf=3, demand=0)
        assert self.r("turn") == 23 and self.market_state()["seal_spent"]
        assert self.r("inventory", GLASS) == 1
        self.save("demand-journal")


STAGES = (
    ("market-visit", "leases", "prepare"),
    ("market-exchange", "market-visit", "sell"),
    ("market-express", "market-visit", "ship"),
    ("market-exchange-check", "market-exchange", "check_sale"),
    ("market-express-check", "market-express", "check_shipment"),
)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--only", action="append", choices=[stage[0] for stage in STAGES])
    args = parser.parse_args()
    for stage in STAGES:
        if not args.only or stage[0] in args.only:
            run_stage(args.output.resolve(), args.rom.resolve(), *stage, owner_class=Merchant,
                      read_only=stage[2] == "check_sale")


if __name__ == "__main__":
    main()
