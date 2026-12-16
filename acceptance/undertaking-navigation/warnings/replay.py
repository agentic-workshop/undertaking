#!/usr/bin/env python3
"""Exercise expense warnings with controller input and named CGB fixtures."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
P_FUNDS = 12
sys.path.insert(0, str(HERE.parents[1] / "undertaking-shift-clock/dial/sequence"))
sys.path.insert(0, str(HERE.parent / "clock"))
from verify import ClockRun
from playtest import TABLE
from cold_bootstrap import seed_nine_bells
from native import (
    BUILD, BYTE_FIELDS, CART_COUNT, CART_FIELDS, CONFIRM_BUILD, CONFIRM_REPAIR, CONFIRM_SITE,
    CONTEXT, FIELD, LIFT_FIELDS, MACHINE_FIELDS, MAX_MACHINES, WORD_FIELDS,
)


class Replay(ClockRun):
    def cold_opening(self):
        seed_nine_bells(self)

    @property
    def warning(self):
        return self.m[self.s["_ui_cash_warning"]]

    @property
    def accounts(self):
        state = self.lens.snapshot().mine
        return {key: state[key] for key in ("cash", "debt", "spent", "machine_count")}

    def finance_fixture(self, cash, debt=0, payroll=8):
        self.m[self.sim:self.sim+2] = list(cash.to_bytes(2, "little"))
        self.m[self.sim+2*len(WORD_FIELDS)+BYTE_FIELDS.index("debt")] = debt
        self.m[self.s["_repairs_owed"]] = debt
        self.m[self.s["_hours_field_pay"]] = payroll

    def damage_lift(self, missing):
        address = (self.sim+2*len(WORD_FIELDS)+len(BYTE_FIELDS)
                   +MAX_MACHINES*len(MACHINE_FIELDS)+CART_COUNT*len(CART_FIELDS))
        max_hp = self.m[address+LIFT_FIELDS.index("max_hp")]
        self.m[address+LIFT_FIELDS.index("hp")] = max_hp-missing

    def damage_turret(self, missing):
        address = self.sim+2*len(WORD_FIELDS)+len(BYTE_FIELDS)
        machines = self.lens.snapshot().machines
        index, = (i for i, machine in enumerate(machines) if machine["kind"] == 4)
        hp = machines[index]["max_hp"]-missing
        self.m[address+index*len(MACHINE_FIELDS)+MACHINE_FIELDS.index("hp")] = hp

    def record(self, name):
        self.advance(2)
        self.wait(self.settled_mine, 180)
        image = self.p.screen.image
        image.save(self.out / f"{name}.png")
        fonts = self.lens.menu_text() if self.lens.view()["panel"] else []
        return dict(frame=self.p.frame_count, scale=self.lens.view()["scale"], reason=self.m[self.ui+7],
                    mode=self.m[self.ui+4], interaction=self.m[self.ui+5],
                    risk_choice=self.warning, focus=self.lens.focused_menu_rows() if fonts else [],
                    rows=fonts, **self.accounts, lcd_hash=sha256(image.tobytes()).hexdigest())

    def show_warning(self, name, price, after, expense, risk):
        reading = self.record(name)
        assert reading["risk_choice"] == 1 and reading["focus"] == [3], reading
        integrated = "_menu_state" in self.s
        assert reading["rows"][0] == ("UNPAID CREWS CAN STOP WORK" if integrated else risk), reading
        assert reading["rows"][3] == ("CANCEL PURCHASE" if integrated else "CANCEL / SAVE CASH"), reading
        assert reading["rows"][1] == f"PRICE ${price}  CASH AFTER ${after}", reading
        assert reading["rows"][2] == f"EXPENSE ${expense}  SHORT ${expense-after}", reading
        return reading

    def chord(self, first, second):
        start = self.p.frame_count
        self.buttons.append((start, f"{first}+{second}"))
        self.p.button(first, delay=10)
        self.p.button(second, delay=10)
        self.advance(12)
        self.wait(self.settled_mine, 180)

    def held(self, key, frames):
        self.buttons.append((self.p.frame_count, f"hold {key} {frames}"))
        self.p.button(key, delay=frames)
        self.advance(frames+2)
        self.wait(self.settled_mine, 180)

    def turret_quote(self, cash):
        self.goto(9, 4)
        self.finance_fixture(cash)
        assert self.pad("a") == CONTEXT
        self.focus("TURRET", try_build=True)
        assert self.m[self.ui+5] == BUILD
        assert self.pad("a") == CONFIRM_BUILD

    def repair_quote(self, target, cash, debt=0, expected=CONFIRM_REPAIR):
        self.goto(9 if target == "turret" else 10, 4)
        self.finance_fixture(cash,debt)
        if target == "turret":
            self.damage_turret(10)
        else:
            self.damage_lift(12)
        assert self.pad("a") == CONTEXT
        self.focus("REPAIR")
        assert self.pad("a") == expected, self.lens.menu_text()


def run(rom, out):
    game = Replay(out, rom)
    evidence = {}
    try:
        game.cold_opening()
        game.pick("OP_ENTER", 0, target="field")
        game.turret_quote(24)
        evidence["equality"] = game.record("equality")
        assert not game.warning and evidence["equality"]["rows"][2] == "CASH $24  AFTER $8"
        assert game.pad("b") == BUILD
        assert game.pad("b") == CONTEXT
        assert game.pad("b") == FIELD

        game.turret_quote(20)
        before = game.accounts
        evidence["build-cancel-default"] = game.show_warning("build-cancel-default",16,4,8,"PAYROLL AT RISK")
        assert game.pad("a") == BUILD and game.accounts == before
        game.focus("TURRET")

        # Hold a direction used by the warning before entering it. The
        # direction is inert on the underlying build list.
        game.buttons.append((game.p.frame_count, "hold right across review"))
        game.p.button_press("right")
        game.advance(5)
        game.p.button("a", delay=4)
        game.advance(28)
        assert game.warning == 1 and game.accounts == before
        game.p.button("a", delay=4)
        game.advance(8)
        assert game.warning == 1 and game.accounts == before
        game.p.button_release("right")
        game.advance(6)
        game.wait(game.settled_mine,180)
        game.pad("down")
        assert game.warning == 2 and game.accounts == before
        game.chord("a","b")
        assert game.warning == 1 and game.accounts == before
        evidence["build-lens-chord"] = game.show_warning("build-lens-chord",16,4,8,"PAYROLL AT RISK")
        assert evidence["build-lens-chord"]["scale"] == 3
        if "_menu_state" in game.s:
            crew = game.hours_base + TABLE["Hours"]["crew"][0]
            game.m[2, crew + TABLE["HoursCrew"]["hands"][0]] = 2
            game.pad("down")
            assert game.warning == 2
            game.key("select", "DESK")
            game.key("b", "field")
            assert game.warning == 1 and game.accounts == before
            evidence["build-core-return"] = game.show_warning(
                "build-core-return",16,4,8,"PAYROLL AT RISK")

        game.pad("down")
        game.finance_fixture(15)
        game.pad("a")
        evidence["refused-after-revalidation"] = game.record("refused-after-revalidation")
        assert not game.warning and game.accounts["spent"] == before["spent"]
        assert evidence["refused-after-revalidation"]["reason"] == P_FUNDS
        assert "CASH $15  NEED $1" in evidence["refused-after-revalidation"]["rows"]
        assert game.pad("b") == BUILD
        game.finance_fixture(20)
        game.pad("a")
        assert game.warning == 1
        game.pad("down")
        assert game.warning == 2
        evidence["build-spend-choice"] = game.record("build-spend-choice")
        assert evidence["build-spend-choice"]["focus"] == [4]
        game.held("a",35)
        assert not game.warning and game.m[game.ui+5] == FIELD
        assert game.accounts["spent"] == before["spent"]+16
        assert game.accounts["machine_count"] == before["machine_count"]+1
        evidence["build-committed-once"] = game.record("build-committed-once")

        game.repair_quote("turret",6,expected=CONTEXT)
        evidence["repair-insufficient"] = game.record("repair-insufficient")
        assert not game.warning and "CASH $6  NEED $1" in evidence["repair-insufficient"]["rows"]
        assert evidence["repair-insufficient"]["reason"] == P_FUNDS
        assert game.pad("b") == FIELD

        game.repair_quote("turret",8)
        before = game.accounts
        evidence["repair-cash-warning"] = game.show_warning("repair-cash-warning",7,1,8,"PAYROLL AT RISK")
        assert game.pad("b") == CONTEXT and game.accounts == before
        game.focus("REPAIR")
        game.pad("a")
        game.pad("down")
        game.damage_turret(12)
        game.pad("a")
        evidence["repair-changed-price"] = game.show_warning("repair-changed-price",8,0,8,"PAYROLL AT RISK")
        assert game.accounts == before
        game.pad("down")
        game.pad("a")
        assert game.accounts["spent"] == before["spent"]+8
        assert game.accounts["debt"] == 0
        evidence["repair-paid-once"] = game.record("repair-paid-once")

        depth = game.depth()
        game.goto(10,depth)
        funded_arrears = 4 if "_menu_state" in game.s else 0
        game.finance_fixture(8, funded_arrears)
        game.pad("a")
        game.focus("SINK")
        assert game.pad("a") == CONFIRM_SITE
        evidence["site-order-empty-cash"] = game.show_warning(
            "site-order-empty-cash",8,0,8+funded_arrears,"PAYROLL AT RISK")
        assert game.pad("a") == CONTEXT and game.depth() == depth
        if funded_arrears:
            before = game.accounts
            assert game.pad("a") == CONFIRM_SITE
            game.pad("down")
            assert game.pad("a") == FIELD and game.depth() == depth+4
            assert game.accounts == dict(before, cash=0, spent=before["spent"]+8)
            evidence["site-order-funded-with-arrears"] = game.record("site-order-funded-with-arrears")
        else:
            assert game.pad("b") == FIELD

        game.repair_quote("lift",0,debt=47,expected=CONTEXT)
        evidence["repair-credit-limit"] = game.record("repair-credit-limit")
        assert not game.warning and "CREDIT LEFT $1  NEED $7" in evidence["repair-credit-limit"]["rows"]
        assert evidence["repair-credit-limit"]["reason"] == P_FUNDS
        assert game.pad("b") == FIELD

        game.repair_quote("lift",3,debt=4)
        before = game.accounts
        evidence["repair-credit-warning"] = game.show_warning(
            "repair-credit-warning",8,0,17,"BILLS AND PAYROLL AT RISK")
        assert evidence["repair-credit-warning"]["rows"][4] == "SPEND / BORROW $5"
        game.pad("down")
        assert game.warning == 2
        game.held("b",35)
        assert not game.warning and game.accounts == before
        if game.m[game.ui+5] == FIELD:
            game.pad("a")
        game.focus("REPAIR")
        game.pad("a")
        game.pad("down")
        game.pad("a")
        assert game.accounts["cash"] == 0 and game.accounts["debt"] == before["debt"]+5
        assert game.accounts["spent"] == before["spent"]+3
        assert game.lens.snapshot().lift["hp"] == game.lens.snapshot().lift["max_hp"]
        evidence["repair-credit-once"] = game.record("repair-credit-once")

        return dict(verdict="pass", rom_sha256=sha256(rom.read_bytes()).hexdigest(),
                    evidence=evidence, pad=game.buttons)
    finally:
        game.p.stop(save=False)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = run(args.rom.resolve(),args.out)
    (args.out / "report.json").write_text(json.dumps(result,indent=2)+"\n")


if __name__ == "__main__":
    main()
