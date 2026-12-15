#!/usr/bin/env python3
"""Exercise signed settlement on the Hours cartridge through pad input."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
os.environ["UNDERTAKING_HOURS"] = "1"
sys.path.insert(0, str(ROOT / "mine/campaign"))
from playtest import E, ROM, Run, SIZE, TABLE, digest

SAVES = ROOT / "acceptance/undertaking-exchange/visits/1d7fb4c5/journals"
BUY = E["ACT_BUY_GOOD"]
SELL = E["ACT_SELL_GOOD"]
SALT = E["SALT"]
ICHOR = E["ICHOR"]
UNION = 4
BANK = 5
GASLIGHTS = 42


def hours(run, field, index=0):
    address = run.s["_realm"] + TABLE["Realm"]["hours"][0]
    return run.read("Hours", address, field, index)


def observe(run):
    fields = ("turn", "cash", "receipts", "expenses", "rng", "debt", "deadline",
              "creditor", "clock", "ending", "leverage")
    result = {field: run.r(field) for field in fields}
    result["quarter"] = hours(run, "quarter")
    for field in ("inventory", "supply"):
        result[field] = [run.r(field, i) for i in range(E["GOODS"])]
    for field in ("standing", "audience"):
        result[field] = [hours(run, field, i) for i in range(8)]
    result["mail"] = [(run.lease(i, "due"), run.lease(i, "bag")) for i in range(E["TITLES"])]
    return result


def entries(run, event, ref):
    start = run.s["_realm"] + TABLE["Realm"]["log"][0]
    matches = []
    for i in range(E["LOG_SIZE"]):
        address = start + i * SIZE["Chronicle"]
        if (run.read("Chronicle", address, "kind") == event
                and run.read("Chronicle", address, "ref") == ref):
            matches.append((run.read("Chronicle", address, "tick"),
                            run.read("Chronicle", address, "value")))
    return matches


def words(run):
    return " ".join(" ".join(run.lines()).split())


def bank_delta(before, after):
    assert after["cash"] - before["cash"] == (
        after["receipts"] - before["receipts"] - after["expenses"] + before["expenses"]
    ), (before, after)


def lot_review(run, code, ware, quantity):
    before = observe(run)
    run.pick(E["OP_ACTION"] + code, ware, "GOOD")
    assert run.u("mark") == 1
    if quantity >= 11:
        run.key("up", "GOOD")
    for _ in range(quantity - run.u("mark")):
        run.key("right", "GOOD")
    assert run.u("mark") == quantity and observe(run) == before, run.dump()
    text = words(run)
    time = "1/4 ends the last shift!" if before["clock"] == 1 else "1/4 closes this shift."
    if before["quarter"] < 3:
        time = "Time 1/4 Used " + str(before["quarter"]) + "/4"
    price = re.search(r"House (?:pays|earns) \$(\d+)", text)
    assert time in text and price, run.dump()
    return int(price[1])


def lot_sign(run, price, quantity, code, ware, capture=None):
    before = observe(run)
    run.key("a", "GOOD")
    after = observe(run)
    assert run.u("mark") == 128 + quantity and run.u("draft") == price
    assert run.u("open_cash") == before["cash"] and run.u("arg") == before["inventory"][ware]
    assert after["quarter"] == (before["quarter"] + 1) % 4
    assert after["turn"] - before["turn"] == (before["quarter"] == 3)
    assert "Purse at signature." in words(run)
    if before["quarter"] < 3:
        sign = 1 if code == BUY else -1
        assert after["cash"] == before["cash"] - sign * price
        assert after["inventory"][ware] == before["inventory"][ware] + sign * quantity
        assert after["supply"][ware] == before["supply"][ware] - sign * quantity
        assert after["rng"] == before["rng"]
    bank_delta(before, after)
    if capture:
        run.capture(capture)
    run.key("a", "GOOD")
    assert observe(run) == after and run.u("mark") == 128 + quantity
    return after


def prepare(run):
    run.resume(22)
    run.district(4)
    run.nav("GOOD", SALT)
    initial = observe(run)
    paid = lot_review(run, BUY, SALT, 3)
    lot_sign(run, paid, 3, BUY, SALT)
    run.back("GOOD")
    sold = lot_review(run, SELL, SALT, 3)
    reversal = lot_sign(run, sold, 3, SELL, SALT)
    assert paid > sold and reversal["inventory"] == initial["inventory"]
    assert reversal["supply"] == initial["supply"] and reversal["quarter"] == 2
    run.back("GOOD")
    run.back("MARKET")
    run.nav("GOOD", ICHOR)
    large = lot_review(run, SELL, ICHOR, 11)
    run.capture("large-lot-review")
    run.back("GOOD")
    assert observe(run) == reversal and not run.u("mark")
    assert lot_review(run, SELL, ICHOR, 11) == large
    ready = lot_sign(run, large, 11, SELL, ICHOR, "large-lot-signed")
    assert ready["quarter"] == 3 and ready["turn"] == 22 and ready["debt"] == 4
    run.back("GOOD")
    return {"initial": initial, "ready": ready, "reversal_cost": paid - sold, "lot_credit": large}


def audience_review(run):
    run.desk()
    run.nav("FACTIONS")
    run.tab(1)
    run.nav("FACTION", UNION)
    run.pick(E["OP_REVIEW"] + E["ACT_FAVOUR"], UNION, "CONFIRM")


def audience(run):
    audience_review(run)
    before = observe(run)
    assert "Due $8" in words(run) and "Closes this shift." in words(run)
    run.capture("audience-review")
    run.back("FACTION")
    assert observe(run) == before
    run.pick(E["OP_REVIEW"] + E["ACT_FAVOUR"], UNION, "CONFIRM")
    run.pick("OP_ACCEPT", target="NEWS")
    after = observe(run)
    assert after["turn"] == before["turn"] + 1 and after["quarter"] == 0
    assert after["standing"][UNION] == before["standing"][UNION] + 14
    assert after["standing"][BANK] == before["standing"][BANK] + 2
    assert after["audience"][UNION] & 3 == 2
    assert after["expenses"] == before["expenses"] + 12
    assert after["debt"] == 0 and after["creditor"] == 0
    assert after["receipts"] >= before["receipts"] + before["mail"][0][1]
    assert "Paid $8" in words(run)
    bank_delta(before, after)
    run.capture("audience-signed")
    run.back("FACTION")
    run.pick(E["OP_REVIEW"] + E["ACT_FAVOUR"], UNION, "CONFIRM")
    assert "Reopens in 2 bells." in words(run)
    run.pick("OP_ACCEPT", target="BAD", allow_error=True)
    assert run.u("result") == E["NOT_READY"] and observe(run) == after
    return after


def ordinary_shift(run):
    run.desk()
    run.nav("SHIFT")
    before = observe(run)
    run.act("WAIT", 1)
    after = observe(run)
    assert after["turn"] == before["turn"] + 1 and after["quarter"] == 3
    assert after["expenses"] == before["expenses"] + 4 and not after["debt"]
    bank_delta(before, after)
    return after


def issue_note(run):
    run.district(0)
    run.nav("NOTEBOOK", 0)
    before = observe(run)
    run.pick(E["OP_REVIEW"] + E["ACT_LEND"], 0, "CONFIRM")
    promised = re.search(r"Advance \$26\. Collect \$(\d+)", words(run))
    assert promised and "Shift ends" in words(run), run.dump()
    face = int(promised[1])
    run.capture("note-review")
    run.back("NOTEBOOK")
    assert observe(run) == before and not run.r("maturity", 0)
    run.pick(E["OP_REVIEW"] + E["ACT_LEND"], 0, "CONFIRM")
    run.pick("OP_ACCEPT", target="NEWS")
    signed = observe(run)
    assert signed["turn"] == 23 and signed["quarter"] == 0
    assert signed["expenses"] - before["expenses"] == 26 + 4
    assert signed["receipts"] - before["receipts"] == 6
    assert run.r("maturity", 0) == 3 and run.r("claim", 0) == face
    receipt = words(run)
    assert "Paid $26" in receipt, run.dump()
    run.capture("note-signed")
    run.back("NOTEBOOK")
    assert f"[i] Filed return ${face}" in words(run), run.dump()
    assert "[i] Collect in 3 shifts" in words(run), run.dump()
    run.desk()
    run.nav("SHIFT")
    run.act("WAIT", 1)
    assert run.r("maturity", 0) == 2
    run.act("WAIT", 1)
    assert run.r("maturity", 0) == 1
    pre_collection = observe(run)
    run.act("WAIT", 1)
    collected = observe(run)
    assert not run.r("claim", 0) and not run.r("maturity", 0)
    assert collected["turn"] == 26 and collected["quarter"] == 0
    assert collected["leverage"] == before["leverage"] + 1
    assert collected["receipts"] >= pre_collection["receipts"] + face
    bank_delta(pre_collection, collected)
    assert entries(run, E["EV_REPAID"], E["DISTRICT"]) == [(26, face)]
    run.act("WAIT", 1)
    assert run.r("leverage") == collected["leverage"] and not run.r("claim", 0)
    assert all(tick == 26 for tick, _ in entries(run, E["EV_REPAID"], E["DISTRICT"]))
    return dict(before=before, signed=signed, face=face, receipt=receipt, collected=collected)


def block(run):
    run.here()
    run.point(GASLIGHTS, town=True)
    run.key("a", "BLOCK")


def move_service(run):
    run.resume(22)
    block(run)
    prior = observe(run)
    run.act("BLOCK", GASLIGHTS)
    acquired = observe(run)
    assert acquired["turn"] == prior["turn"] + 1 and acquired["quarter"] == 0
    assert run.r("city_data", 0) == 3 and run.r("city_data", 4) == 17
    assert acquired["expenses"] - prior["expenses"] == 11 + 4
    run.district(4)
    run.nav("GOOD", SALT)
    for code in (BUY, SELL, BUY):
        price = lot_review(run, code, SALT, 1)
        lot_sign(run, price, 1, code, SALT)
        run.back("GOOD")
    block(run)
    before = observe(run)
    run.pick(E["OP_REVIEW"] + E["ACT_IMPROVE"], GASLIGHTS, "CONFIRM")
    text = words(run)
    assert "$6 + 1" in text and "Ends the service at B4" in text and "Shift ends" in text
    run.capture("service-review")
    run.back("BLOCK")
    assert observe(run) == before and run.r("city_data", 4) == 17
    run.pick(E["OP_REVIEW"] + E["ACT_IMPROVE"], GASLIGHTS, "CONFIRM")
    run.pick("OP_ACCEPT", target="BLOCK")
    after = observe(run)
    assert after["turn"] == 24 and after["quarter"] == 0
    assert run.r("city_data", 4) == GASLIGHTS + 1 and run.r("act_cost") == 6
    assert after["standing"][0] == before["standing"][0] + 5
    assert after["standing"][UNION] == before["standing"][UNION] + 2
    assert after["expenses"] == before["expenses"] + 6
    assert after["inventory"][E["CINDER"]] == before["inventory"][E["CINDER"]] - 1
    assert "Gas lamps Funded" in words(run)
    bank_delta(before, after)
    run.capture("service-funded")
    return dict(acquired=acquired, before=before, after=after)


def approach_last_shift(run):
    run.resume(42)
    run.district(5)
    run.pick(E["OP_REVIEW"] + E["ACT_STAND"], 0, "CONFIRM")
    run.pick("OP_ACCEPT", target="WOKE")
    assert run.r("clock") == 28 and hours(run, "quarter") == 1
    run.desk()
    run.nav("SHIFT")
    for _ in range(9):
        run.act("WAIT", 3)
    assert run.r("clock") == 1 and hours(run, "quarter") == 1
    run.district(4)
    run.nav("GOOD", SALT)
    for code in (BUY, SELL):
        price = lot_review(run, code, SALT, 1)
        lot_sign(run, price, 1, code, SALT)
        run.back("GOOD")


def last_lot(run):
    approach_last_shift(run)
    before = observe(run)
    price = lot_review(run, SELL, SALT, 11)
    run.capture("last-lot-review")
    run.back("GOOD")
    assert observe(run) == before
    assert lot_review(run, SELL, SALT, 11) == price
    final = lot_sign(run, price, 11, SELL, SALT, "last-lot-signed")
    assert not final["clock"] and final["ending"] == E["DEVOURED"]
    assert final["receipts"] >= before["receipts"] + price
    assert entries(run, E["EV_DARK"], run.r("sleeper")) == [(70, 0)]
    run.back("END")
    run.capture("final-account")
    assert observe(run) == final
    return dict(before=before, final=final, credit=price)


def last_audience(run, dismiss="b"):
    approach_last_shift(run)
    audience_review(run)
    before = observe(run)
    assert before["turn"] == 69 and before["quarter"] == 3 and before["clock"] == 1
    assert "The last shift will end." in words(run)
    run.capture("last-audience-review")
    run.pick("OP_ACCEPT")
    after = observe(run)
    arrived = run.page
    assert arrived in ("NEWS", "END"), run.dump()
    assert after["turn"] == 70 and not after["quarter"] and not after["clock"]
    assert after["ending"] == E["DEVOURED"] and after["expenses"] == before["expenses"] + 8
    assert after["standing"][UNION] == before["standing"][UNION] + 14
    bank_delta(before, after)
    run.capture("last-audience-result")
    receipt = words(run)
    if arrived == "NEWS":
        assert "$8" in receipt
        run.key("start", "NEWS")
        run.key("select", "NEWS")
        assert observe(run) == after
        run.key(dismiss, "END")
        assert observe(run) == after
    return dict(before=before, after=after, first_page=arrived, receipt=receipt, dismiss=dismiss)


def replay(folder, rom, slug, journey):
    source = SAVES / f"{slug}.sav"
    run = Run(folder, ram=source.read_bytes(), rom=rom)
    try:
        results = journey(run)
    finally:
        trace, _ = run.stop()
    return dict(results=results, rom_sha256=digest(rom), source_sha256=digest(source), trace=trace)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--require-corrected-receipts", action="store_true",
                        help="Require the real note countdown and a terminal audience receipt")
    args = parser.parse_args()
    signed = replay(args.output / "signed", args.rom, "lamps",
                    lambda run: {"prepare": prepare(run), "after": audience(run)})
    control = replay(args.output / "control", args.rom, "lamps",
                     lambda run: {"prepare": prepare(run), "after": ordinary_shift(run)})
    assert signed["results"]["prepare"] == control["results"]["prepare"]
    acted, waited = signed["results"]["after"], control["results"]["after"]
    for key in ("turn", "receipts", "inventory", "supply", "mail", "rng", "debt", "deadline"):
        assert acted[key] == waited[key], key
    assert acted["cash"] == waited["cash"] - 8 and acted["expenses"] == waited["expenses"] + 8
    note = replay(args.output / "note", args.rom, "lamps",
                  lambda run: {"prepare": prepare(run), "after": issue_note(run)})
    assert note["results"]["prepare"] == signed["results"]["prepare"]
    service = replay(args.output / "service", args.rom, "lamps", move_service)
    crisis = replay(args.output / "crisis", args.rom, "election", last_lot)
    crisis_audience = replay(args.output / "crisis-audience", args.rom, "election", last_audience)
    assert crisis["results"]["before"] == crisis_audience["results"]["before"]
    records = dict(signed=signed, control=control, note=note, service=service,
                   crisis=crisis, crisis_audience=crisis_audience)
    if args.require_corrected_receipts:
        receipt = note["results"]["after"]["receipt"]
        assert re.search(r"(?:\b3\b|\bThree\b) shifts", receipt), receipt
        assert crisis_audience["results"]["first_page"] == "NEWS"
        alternate = replay(args.output / "crisis-audience-a", args.rom, "election",
                           lambda run: last_audience(run, dismiss="a"))
        assert alternate["results"]["after"] == crisis_audience["results"]["after"]
        records["crisis_audience_a"] = alternate
    (args.output / "trace.json").write_text(json.dumps(records, indent=2) + "\n")
    print(f"PASS native 11-unit lots, paid service, cancelled orders and the last crisis shift. "
          f"Matched bell income ${acted['receipts'] - signed['results']['prepare']['ready']['receipts']}, "
          f"matched debt payment $4, audience costs $8.")


if __name__ == "__main__":
    main()
