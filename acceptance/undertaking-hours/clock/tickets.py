#!/usr/bin/env python3
"""Read and sign real Hours Exchange tickets using the handheld controls."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[3]
os.environ["UNDERTAKING_HOURS"] = "1"
sys.path.insert(0, str(root / "mine/campaign"))
from playtest import E, ROM, Run, TABLE, digest


START = root / "acceptance/undertaking-exchange/visits/1d7fb4c5/journals/lamps.sav"
BUY = E["ACT_BUY_GOOD"]
SELL = E["ACT_SELL_GOOD"]
GOOD = E["CINDER"]


def books(run):
    realm = run.s["_realm"]
    hours = realm + TABLE["Realm"]["hours"][0]
    return dict(turn=run.r("turn"), quarter=run.read("Hours", hours, "quarter"),
                funds=run.r("cash"), stock=run.r("inventory", GOOD),
                supply=run.r("supply", GOOD), rng=run.r("rng"))


def quote(run, code):
    run.highlight(E["OP_ACTION"] + code, GOOD)
    run.key("a", "GOOD")
    assert run.u("mark") == 1 and run.u("code") == code, run.dump()
    lines = " ".join(" ".join(run.lines()).split())
    quarter = books(run)["quarter"]
    expected = "1/4 closes this shift." if quarter == 3 else f"Time 1/4 Used {quarter}/4"
    assert expected in lines, run.dump()
    price = re.search(r"House (?:pays|earns) \$([0-9]+)", lines)
    assert price, run.dump()
    return int(price[1])


def play(run):
    run.resume(22)
    run.district(4)
    run.nav("GOOD", GOOD)
    ready = books(run)
    assert ready["quarter"] == 0
    for code in (BUY, SELL, BUY):
        before = books(run)
        price = quote(run, code)
        assert books(run) == before
        run.key("a", "GOOD")
        after = books(run)
        assert run.u("mark") == 129 and after["quarter"] == before["quarter"] + 1
        assert after["turn"] == before["turn"] and after["rng"] == before["rng"]
        assert after["funds"] == before["funds"] + (price if code == SELL else -price)
        run.key("b", "GOOD")

    before = books(run)
    price = quote(run, SELL)
    run.capture("unsigned-three-quarters")
    run.key("b", "GOOD")
    assert run.u("mark") == 0 and before == books(run), run.dump()
    quote(run, SELL)
    run.key("a", "GOOD")
    signed = books(run)
    assert run.u("mark") == 129 and signed["quarter"] == 0 and signed["turn"] == before["turn"] + 1
    assert run.u("open_cash") == before["funds"] and run.u("draft") == price, run.dump()
    run.capture("signed-fourth-quarter")
    run.key("a", "GOOD")
    assert books(run) == signed and run.u("mark") == 129
    return dict(initial=ready, cancelled=before, signed=signed, credit=price)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run = Run(args.output, ram=START.read_bytes())
    try:
        result = play(run)
    finally:
        replay, _ = run.stop()
    result.update(rom_sha256=digest(ROM), source_sha256=digest(START), replay=replay)
    (args.output / "tickets.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({key: value for key, value in result.items() if key != "replay"}, indent=2))
