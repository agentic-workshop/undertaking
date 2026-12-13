#!/usr/bin/env python3
"""ONO-119. Reopen the signed Reach deed and trade on the native LCD by pad."""
import json
import sys
from argparse import ArgumentParser
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
REACH = ROOT / "acceptance/undertaking-reach"
sys.path[:0] = [str(ROOT / "mine/campaign"), str(REACH / "balance")]
from playtest import E, ROM, Run, digest, journal_records
from pages_test import Pages
from sales import FPS, books, state, tap
from sales import surplus as single_sales

R5 = REACH / "release/69e50c3b"
DEED = R5 / "checks/economy/deed.sav"
SALES = DEED.with_name("sales.json")
DEED_HASH = "4a8dcaab5749a4976016a66fe0484528531d83a48e6dedf166c92bf235193a04"
BASE = json.loads(SALES.read_text())
GOODS = ("Cinder", "Salt", "Ichor", "Glass", "Tonic", "Coil", "Seal")


def lcd(t):
    # Reconstruct the rows from the unpacked typeface. This catches stale
    # tiles, overlong prices and visible pointers on closed orders.
    if not hasattr(t, "rows_checked"):
        t.rows_checked = t.max_width = 0
    return [" ".join(row.split()) for row in Pages.proof(t)]


def stamp(t, label):
    t.capture(label)
    t.captures[label].update(mark=t.u("mark"), ref=t.u("ref"), cursor=t.u("cursor"),
                             choices=t.u("choices"), rows=t.lines()[5:])


def price(before, good, buy):
    # On this deed the Exchange has no House bonus or heat penalty.
    return before["price"][good] - (0 if buy else 2)


def maximum(before, good, buy):
    held, offered = before["inventory"][good], before["supply"][good]
    if buy:
        return min(offered, 99 - held, before["cash"] // price(before, good, True))
    return min(held, 99 - offered, (65535 - before["cash"]) // price(before, good, False))


def traded(before, good, buy, count):
    """Independent debit, credit and stock conservation, including every other good."""
    assert 1 <= count <= maximum(before, good, buy)
    result = {**before, "inventory": before["inventory"][:], "supply": before["supply"][:]}
    debit = count if buy else -count
    result["inventory"][good] += debit
    result["supply"][good] -= debit
    unit = price(before, good, buy)
    result["cash"] -= debit * unit
    result["expenses" if buy else "receipts"] += count * unit
    return result


def verify(t, before, good, buy, mark=0):
    assert state(t) == before, t.dump()
    assert t.r("heat") < 6 and t.r("where") == E["CITY"]
    assert t.u("ref") == good and t.u("mark") == mark, t.dump()
    rows = lcd(t)
    if not mark:
        cursor = int(not buy)
        assert t.u("cursor") == cursor and t.u("row", cursor) == 10 + cursor
        assert t.options()[cursor] == (E["OP_ACTION"] + E["ACT_BUY_GOOD" if buy else "ACT_SELL_GOOD"], good)
        assert rows[5] == GOODS[good]
        assert rows[6] == f'Shift 64 House ${before["cash"]}'
        assert rows[8] == f'For sale {before["supply"][good]} Held {before["inventory"][good]}'
        assert rows[9] == "Lots Left max Right pick", rows
        assert rows[10] == f"Buy one ${price(before, good, True)}"
        assert rows[11] == f"Sell one ${price(before, good, False)}"
        if good == t.r("shock"):
            assert "Shortage" in rows[16] and "high" in rows[16]
        elif good == t.r("industry"):
            assert "speciality" in rows[16]
        return rows
    assert not t.options() and not t.u("cursor"), t.dump()
    assert t.u("code") == E["ACT_BUY_GOOD" if buy else "ACT_SELL_GOOD"]
    if mark == 128:
        action = "Buy" if buy else "Sell"
        assert rows[5] == "ORDER RETURNED" and rows[8] == f"{action} {GOODS[good]}"
        reason = {E["NO_STOCK"]: "The Exchange has none.", E["NEED_GOODS"]: "None left to sell.",
                  E["SHORT_CASH"]: "The House is short."}
        assert rows[10] == reason[t.u("result")]
        assert rows[14] == f'For sale {before["supply"][good]} Held {before["inventory"][good]}'
        assert rows[17] == "B Back to the counter"
    return rows


def counter(t, good, buy):
    t.nav("GOOD", good)
    if not buy:
        t.key("down", "GOOD")
    before = state(t)
    verify(t, before, good, buy)
    return before


def ticket(rows, before, good, buy, count, signed):
    final = traded(before, good, buy, count)
    unit = price(before, good, buy)
    verb = ("BOUGHT" if buy else "SOLD") if signed else ("BUY" if buy else "SELL")
    assert rows[5] == f"{verb} {GOODS[good]}"
    assert rows[6] == f"Each ${unit}"
    action = "pays" if buy else "earns"
    assert rows[10] == f"House {action} ${count * unit}"
    assert rows[11] == f'Held {before["inventory"][good]} > {final["inventory"][good]}'
    assert rows[12] == f'Cash ${before["cash"]} > ${final["cash"]}'
    if signed:
        assert rows[8] == f"Units traded {count}"
        assert rows[14] == "Entered in the ledger." and rows[17] == "B Back to the counter"
    else:
        assert rows[8] == f"Quantity < {count} > of {maximum(before, good, buy)}"
        assert rows[14:16] == ["Left / Right by 1", "Up / Down by 10"]
        assert rows[17] == "A Sign lot B Cancel"


def quote(t, before, good, buy, keys):
    # Predict each edit, including both wrap points and both ten-unit clamps.
    limit = maximum(before, good, buy)
    assert limit and keys[0] in ("left", "right")
    n = 0
    for key in keys:
        if not n:
            n = limit if key == "left" else 1
        elif key == "left":
            n = n - 1 if n > 1 else limit
        elif key == "right":
            n = n + 1 if n < limit else 1
        elif key == "up":
            n = min(limit, n + 10)
        else:
            assert key == "down"
            n = max(1, n - 10)
        t.key(key, "GOOD")
        rows = verify(t, before, good, buy, n)
        ticket(rows, before, good, buy, n, False)
    return n


def close(t, expected, good, buy):
    t.key("b", "GOOD")
    verify(t, expected, good, buy)


def sign(t, before, good, buy, count, hold=False):
    expected = traded(before, good, buy, count)
    if hold:
        tap(t, 150, 120)
    else:
        t.key("a", "GOOD")
    rows = verify(t, expected, good, buy, 128 + count)
    ticket(rows, before, good, buy, count, True)
    return expected


def surplus(t):
    """Match the R5 test interval from the first market key to the final B."""
    t.check("MARKET")
    start, presses = t.p.frame_count, len(t.buttons)
    amounts = []
    routes = (("right", "up", "up", "right", "right"), ("left",) * 5, ("left",) * 2)
    for i, keys in enumerate(routes):
        before = counter(t, i, False)
        t.advance(24)  # Same offer-reading time as the single-unit benchmark.
        stamp(t, f"counter-{i}")
        n = quote(t, before, i, False, keys)
        assert n == (23, 16, 11)[i]
        stamp(t, f"quote-{i}")
        final = sign(t, before, i, False, n)
        stamp(t, f"receipt-{i}")
        close(t, final, i, False)
        amounts.append(n)
        t.back("MARKET")
    frames, controls = t.p.frame_count - start, len(t.buttons) - presses
    stamp(t, "after-sales")
    assert state(t) == BASE["tests"]["surplus-10"]["final"] and t.r("cash") == 439
    return dict(sold=amounts, controls=controls, frames=frames, seconds=round(frames/FPS, 2))


def refusal(t, before, good, buy, key="a"):
    assert not maximum(before, good, buy)
    code = "NO_STOCK" if buy and not before["supply"][good] else "SHORT_CASH" if buy else "NEED_GOODS"
    t.key(key, "GOOD")
    rows = verify(t, before, good, buy, 128)
    assert t.u("result") == E[code] and "B" in rows[17], rows
    return code


def overshoot(t, buy=False):
    """Repeat the six extra A presses that previously crossed into a different order."""
    good = 0 if buy else 2
    opening = counter(t, good, buy)
    limit = maximum(opening, good, buy)
    for n in range(1, limit + 1):
        tap(t, 30)
        verify(t, traded(opening, good, buy, n), good, buy)
    empty = state(t)
    name = "overbuy" if buy else "overshoot"
    assert empty == BASE["tests"][name]["empty"]
    stamp(t, "empty")
    steps = []
    for extra in range(1, 7):
        tap(t, 30)
        rows = verify(t, empty, good, buy, 128)
        error = E["NO_STOCK" if buy else "NEED_GOODS"]
        assert t.u("result") == error and "B" in rows[17]
        if extra == 1:
            stamp(t, "refusal")
            original = rows
        assert rows == original
        steps.append(dict(extra=extra, frame=t.p.frame_count, page=t.page, mark=t.u("mark"),
                          choices=t.u("choices"), cash=t.r("cash"), turn=t.r("turn")))
    stamp(t, "after-repeats")
    close(t, empty, good, buy)
    stamp(t, "restored-counter")
    return dict(units=limit, empty=empty, steps=steps, changed=empty != state(t))


def controls(t):
    checked = []
    for good in range(E["GOODS"]):
        before = counter(t, good, True)
        if good in (t.r("industry"), t.r("shock")):
            stamp(t, "warning-" + GOODS[good].lower())
        for buy in (True, False):
            if not buy:
                t.key("down", "GOOD")
                verify(t, before, good, buy)
            limit = maximum(before, good, buy)
            if limit:
                # Start at 1. Wrap both ways, clamp at both ends and
                # return to the original row without signing anything.
                keys = ("right", "left", "right", "down", "up", "up", "up",
                        "down", "down", "down", "down")
                assert quote(t, before, good, buy, keys) == 1
                close(t, before, good, buy)
                assert quote(t, before, good, buy, ("left",)) == limit
                if good == 0:
                    stamp(t, "maximum-buy" if buy else "maximum-sell")
                close(t, before, good, buy)
            else:
                for key in ("left", "right", "a"):
                    refusal(t, before, good, buy, key)
                    close(t, before, good, buy)
            checked.append(dict(good=GOODS[good], buy=buy, maximum=limit))
        t.back("MARKET")
        assert state(t) == before
    return dict(rows=checked)


def hold(t):
    before = counter(t, 0, True)
    for buy in (True, False):
        if not buy:
            t.key("down", "GOOD")
        tap(t, 150, 120)
        before = traded(before, 0, buy, 1)
        verify(t, before, 0, buy)
        stamp(t, "single-buy" if buy else "single-sell")
    n = quote(t, before, 0, False, ("left",))
    after = sign(t, before, 0, False, n, hold=True)
    stamp(t, "held-receipt")
    for key in ("a", "a", "a", "left", "right", "up", "down", "start", "select"):
        t.key(key, "GOOD")
        verify(t, after, 0, False, 128 + n)
    close(t, after, 0, False)
    refusal(t, after, 0, False)
    tap(t, 150, 120)
    verify(t, after, 0, False, 128)
    close(t, after, 0, False)
    return dict(held_frames=120, bought=1, sold=1, lot=n, ignored_after_receipt=9)


def repeat(t):
    before = counter(t, 0, False)
    quote(t, before, 0, False, ("right",))
    for key, qty in (("up", 28), ("down", 1)):
        # Hold through the keyboard repeat delay and several redraws.
        t.buttons.append((t.p.frame_count, key, 120))
        t.p.button(key, delay=120)
        t.advance(150)
        rows = verify(t, before, 0, False, qty)
        ticket(rows, before, 0, False, qty, False)
        stamp(t, "held-" + key)
        t.advance(30)
        assert verify(t, before, 0, False, qty) == rows
    for key in ("start", "select"):
        t.key(key, "GOOD")
        verify(t, before, 0, False, 1)
    close(t, before, 0, False)
    t.back("MARKET")
    # A one-unit sheet must still issue a receipt, even on a shortage.
    good = E["TONIC"]
    assert t.r("shock") == good
    for buy in (True, False):
        current = counter(t, good, buy)
        n = quote(t, current, good, buy, ("right",))
        assert n == 1
        after = sign(t, current, good, buy, n)
        stamp(t, "one-bought" if buy else "one-sold")
        close(t, after, good, buy)
        t.back("MARKET")
    assert after["inventory"] == before["inventory"] and after["supply"] == before["supply"]
    assert after["cash"] == before["cash"] - 2
    return dict(held_frames=120, clamps=[28, 1], shortage=GOODS[good])


def purchase(t):
    # Buy every offered Cinder, then as much Salt as the remaining $52
    # permits. Three Salt remain on offer but no further unit is affordable.
    bought = []
    for good in (0, 1):
        before = counter(t, good, True)
        n = quote(t, before, good, True, ("left",))
        assert n == 8
        stamp(t, f"quote-{good}")
        after = sign(t, before, good, True, n)
        stamp(t, f"receipt-{good}")
        close(t, after, good, True)
        reason = refusal(t, after, good, True)
        assert reason == ("NO_STOCK", "SHORT_CASH")[good]
        stamp(t, f"refusal-{good}")
        for _ in range(3):
            t.key("a", "GOOD")
            verify(t, after, good, True, 128)
        close(t, after, good, True)
        t.back("MARKET")
        bought.append(n)
    assert t.r("cash") == 4 and t.r("supply", 1) == 3
    stamp(t, "after-buys")
    return dict(bought=bought)


def run(out, rom):
    if not __debug__:
        raise RuntimeError("Enable Python assertions to run the Exchange checks")
    if out == R5 or R5 in out.parents:
        raise ValueError("Choose an output directory outside the R5 release")
    assert digest(DEED) == DEED_HASH
    ram = DEED.read_bytes()
    assert len(ram) == 8192 and journal_records(ram)[0]["turn"] == 64
    results = dict(rom_sha256=digest(rom), symbols_sha256=digest(rom.with_suffix(".noi")),
                   pyboy=version("pyboy"), seed="51A7", fps=FPS, deed_sha256=DEED_HASH,
                   baseline_rom=BASE["rom"], opening=BASE["opening"], tests={})
    traces = {}

    def trial(name, probe, initial=ram, opening=BASE["opening"], save=False):
        t = Run(out / name, ram=initial, rom=rom)
        try:
            t.resume(64)
            t.check("TOWN")
            assert t.r("seed") == 0x51a7 and state(t) == opening
            if probe:
                t.district(4)
                assert state(t) == opening
                data = probe(t)
            else:
                books(t)
                lcd(t)
                data = dict(restored=True)
            final = state(t)
            if save:
                t.save("signed")
                books(t)
                lcd(t)
                assert state(t) == final
        except Exception:
            t.p.screen.image.save(t.out / "failure.png")
            print(name, t.dump(), file=sys.stderr)
            raise
        finally:
            trace, battery = t.stop()
        assert len(battery) == 8192 and battery[:4096] == initial[:4096]
        if save:
            assert [s["turn"] for s in journal_records(battery)] == [64, 64]
            (t.out / "signed.sav").write_bytes(battery)
        else:
            assert battery == initial
        traces[name] = trace
        results["tests"][name] = dict(**data, final=final, rows_checked=getattr(t, "rows_checked", 0),
                                      widest_text=getattr(t, "max_width", 0),
                                      journal_records=trace["journal_records"])
        print("PASS", name, trace["frames"], "frames,", len(trace["pad"]), "presses", flush=True)
        return battery, final

    for name, probe in (("surplus", surplus), ("purchase", purchase)):
        battery, final = trial(name, probe, save=True)
        trial(name + "-resume", None, battery, final)
    trial("controls", controls)
    trial("hold", hold)
    trial("repeat", repeat)
    trial("overshoot", overshoot)
    trial("overbuy", lambda t: overshoot(t, True))
    trial("singles", lambda t: single_sales(t, 10))
    single = results["tests"]["singles"]
    lots = results["tests"]["surplus"]
    baseline = BASE["tests"]["surplus-10"]
    assert lots["final"] == single["final"] == baseline["final"]
    assert lots["controls"] < single["controls"] == baseline["controls"]
    assert lots["frames"] < min(baseline["frames"], single["frames"])
    results["comparison"] = {
        name: {key: record[key] for key in ("controls", "frames", "seconds", "sold")}
        for name, record in (("r5", baseline), ("singles", single), ("lots", lots))
    }
    assert digest(DEED) == DEED_HASH and digest(rom) == results["rom_sha256"]
    assert digest(rom.with_suffix(".noi")) == results["symbols_sha256"]
    for name, report in (("counter", results), ("pad", traces)):
        (out / (name + ".json")).write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", results["comparison"])
    return results


def qualify(folder, rom=ROM):
    return run(Path(folder).resolve(), Path(rom).resolve())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    qualify(args.out, args.rom)
