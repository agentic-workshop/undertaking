"""Replay both answers to a customs writ from one unmodified battery save."""
import hashlib
import json
from pathlib import Path

from playtest import BUILD, E, ROM, Run, digest, intro


FIELDS = ("turn", "cash", "receipts", "expenses", "strikes", "heat",
          "hearing", "fine", "leverage", "creditor", "debt")


def state(t):
    return {field: t.r(field) for field in FIELDS}


def log(t, label, picture=False):
    row = state(t)
    if picture:
        t.capture(label)
    t.trace_log.write(f"{t.out.name}/{label} {t.page} " +
                      " ".join(f"{k}={v}" for k, v in row.items()) + "\n")
    t.trace_log.flush()
    return row


def steal(t, name):
    before = state(t)
    t.pick(E["OP_REVIEW"] + E["ACT_TRADE"], 0, "CONFIRM")
    log(t, name + "-terms", True)
    t.pick("OP_ACCEPT", target="NEWS")
    after = log(t, name, True)
    assert after["turn"] == before["turn"] + 1 and t.r("act_value") == 34
    assert after["strikes"] == before["strikes"] + 1
    assert after["heat"] == before["heat"] + 4 - int(after["turn"] % 7 == 0)
    assert after["receipts"] - before["receipts"] >= 34
    assert "$34" in t.lines()[11]


def open_book(t):
    t.desk()
    t.nav("BOOK")
    t.nav("LOANS")


def setup(t):
    t.launch(note=2, seed=0x51A7)
    t.nav("WORKS")
    pit, house = t.state(intro.CASH), t.r("cash")
    t.act("WITHDRAW")
    drawn = pit - t.state(intro.CASH)
    assert drawn > 0 and drawn == t.r("cash") - house
    log(t, "withdrawal", True)
    t.act("LOCAL_BUILD")
    t.shifts(earn=52)
    t.travel(E["CITY"])
    # Avoid the one cooling boundary that would put the second theft at
    # seven heat. No purchases or debt service can mask the later fines.
    t.shifts(earn=52)
    if (t.r("turn") + 1) % 7 == 0:
        t.shifts(1)
    t.district(7)
    t.nav("LOANS")
    for i in (0, 1):
        t.nav("NOTEBOOK", i)
        t.act("LEND", i)
        assert t.r("maturity", i) == 4
        t.back("LOANS")
    log(t, "outstanding-notes", True)
    t.district(8)
    steal(t, "first-theft")
    assert not t.r("hearing") and not t.r("fine")
    t.back("CLUB")
    steal(t, "second-theft")
    assert t.r("hearing") == 4 and not t.r("leverage")
    t.nav("LOANS")
    rows = [t.u("row", i) for i in range(t.u("choices"))]
    assert rows == sorted(rows) and "4 shifts" in t.lines()[6]
    pending = log(t, "pending", True)
    t.pick(E["OP_REVIEW"] + E["ACT_QUASH"], 0, "CONFIRM")
    t.pick("OP_ACCEPT", target="BAD", allow_error=True)
    assert t.u("result") == E["NEED_BOOKS"] and state(t) == pending
    log(t, "too-soon", True)
    t.nav("DEMAND")
    log(t, "commission", True)
    assert state(t) == pending
    t.back("LOANS")
    t.save("pending-journal")
    assert state(t) == pending
    return dict(withdrawal=drawn, saved=pending)


def resume(t, saved):
    t.resume(saved["turn"])
    assert state(t) == saved
    open_book(t)
    log(t, "reopened", True)


def quash(t):
    before = state(t)
    assert before["leverage"] == 2 and before["hearing"]
    review = E["OP_REVIEW"] + E["ACT_QUASH"]
    t.pick(review, 0, "CONFIRM")
    log(t, "quash-terms", True)
    if before["fine"]:
        assert "Prior fines" in t.lines()[11]
    t.pick("OP_BACK", target="LOANS")
    assert state(t) == before
    t.pick(review, 0, "CONFIRM")
    t.pick("OP_ACCEPT", target="NEWS")
    assert state(t) == dict(before, leverage=0, hearing=0)
    assert "dismissed" in t.lines()[9]
    log(t, "dismissed", True)
    t.back("LOANS")
    assert t.find(review) is None


def judgment(t, saved, dismiss):
    resume(t, saved)
    days = []
    for remaining in (3, 2, 1):
        t.shifts(1)
        assert t.r("hearing") == remaining and not t.r("fine")
        assert t.r("leverage") == (0 if remaining == 3 else 2)
        days.append(log(t, f"hearing-{remaining}", remaining != 3))
    assert t.lines()[6].strip().endswith("1 shift")
    bill = 3 * t.r("heat") + 20 * (t.r("strikes") - 1)
    if dismiss:
        quash(t)
    before = state(t)
    t.shifts(1)
    assessed = 0 if dismiss else bill
    assert not t.r("hearing") and t.r("fine") == max(0, assessed - 5)
    assert t.r("expenses") - before["expenses"] == min(5, assessed)
    assert t.r("turn") == saved["turn"] + 4
    after = log(t, "decision", True)
    t.desk()
    t.nav("LETTERS")
    words = "Case dismissed" if dismiss else f"Fine   ${bill}"
    assert any(words in line for line in t.lines()), t.dump()
    log(t, "customs-letter", True)
    t.nav("LOANS")
    t.save("decision-journal")
    assert state(t) == after
    return dict(days=days, bill=bill, assessment=assessed, saved=after)


def collect(t, judgment):
    saved = judgment["saved"]
    resume(t, saved)
    timeline = [saved]
    t.desk()
    t.nav("SHIFT")
    # The court collects on the hearing day. Continue for the same number
    # of shifts on both branches, through one full shift after settlement.
    for day in range(1, (judgment["bill"] + 4) // 5 + 1):
        before = timeline[-1]
        t.act("WAIT", 1)
        fee = min(before["fine"], 5)
        after = log(t, f"day-{day}", day == 1 or 0 < fee < 5)
        assert after["fine"] == before["fine"] - fee
        assert after["expenses"] - before["expenses"] == fee
        change = after["cash"] - before["cash"]
        assert change == after["receipts"] - before["receipts"] - fee
        sign = "+" if change >= 0 else "-"
        assert t.lines()[10].endswith(f"{sign}${abs(change)}"), t.dump()
        timeline.append(after)
    assert not timeline[-2]["fine"] and not timeline[-1]["fine"]
    open_book(t)
    log(t, "clear", True)
    assert not t.lines()[6]
    return dict(timeline=timeline)


def overlap(t, saved):
    resume(t, saved)
    assert saved["fine"] > 10 and not saved["hearing"]
    t.district(8)
    steal(t, "third-theft")
    t.nav("LOANS")
    assert t.r("fine") == saved["fine"] - 5 and t.r("hearing") == 4
    assert f"${t.r('fine')}" in t.lines()[6] and "4 shifts" in t.lines()[6]
    log(t, "both", True)
    quash(t)
    prior = log(t, "prior-fine", True)
    t.shifts(1)
    assert t.r("fine") == prior["fine"] - 5 and not t.r("hearing")
    assert t.r("expenses") == prior["expenses"] + 5
    after = log(t, "prior-collected", True)
    t.district(8)
    assert "guarded" in t.lines()[14]
    assert E["OP_REVIEW"] + E["ACT_TRADE"] not in [
        t.u("opcode", n) for n in range(t.u("choices"))]
    log(t, "warehouse-closed", True)
    assert state(t) == after
    return dict(after=after)


def shortfall(t, saved):
    resume(t, saved)
    t.district(4)
    # Buy from the listed stock, leaving a positive till below the fee.
    # Each item can be used at most as many times as it appears for sale.
    orders = {saved["cash"]: []}
    for i in reversed(range(E["GOODS"])):
        price = t.r("price", i)
        for _ in range(min(t.r("supply", i), 99 - t.r("inventory", i))):
            for cash, items in list(orders.items()):
                if cash > price:
                    orders.setdefault(cash - price, items + [i])
    short = min(orders)
    assert 0 < short < 5
    for i in sorted(set(orders[short])):
        t.nav("GOOD", i)
        for _ in range(orders[short].count(i)):
            t.act("BUY_GOOD", i)
        t.back("MARKET")
    assert t.r("cash") == short and t.r("turn") == saved["turn"]
    t.desk()
    t.nav("SHIFT")
    before = log(t, "short", True)
    t.act("WAIT", 1)
    low = log(t, "partial", True)
    assert low["cash"] == 0 and low["fine"] == before["fine"] - short
    assert low["expenses"] == before["expenses"] + short
    t.act("WAIT", 1)
    empty = log(t, "empty", True)
    assert empty["cash"] == 0 and empty["fine"] == low["fine"]
    assert empty["expenses"] == low["expenses"]
    t.act("WORK")
    wages = log(t, "wages", True)
    assert wages["cash"] == 9 - 5 and wages["fine"] == empty["fine"] - 5
    assert wages["expenses"] == empty["expenses"] + 5
    return dict(basket=orders[short], timeline=[before, low, empty, wages])


def run(folder, handle, name, action, ram=None, *args):
    t = Run(folder / name, ram=ram)
    t.trace_log = handle
    try:
        result = action(t, *args)
    except Exception:
        handle.write(f"{name} failed   {t.dump()}\n")
        raise
    finally:
        replay, battery = t.stop()
    result["replay"] = replay
    if ram is not None:
        result["loaded_sha256"] = hashlib.sha256(ram).hexdigest()
    if "saved" in result:
        result["battery_sha256"] = hashlib.sha256(battery).hexdigest()
    return result, battery


def qualify(folder: Path):
    folder.mkdir(parents=True, exist_ok=True)
    report = {"rom_sha256": digest(ROM), "diagnostic": "risk.log"}
    with (folder / "risk.log").open("w") as handle:
        handle.write("ROM " + report["rom_sha256"] + "\n")
        report["pending"], common = run(folder, handle, "pending", setup)
        for key, dismiss in (("quashed", True), ("charged", False)):
            result, ram = run(folder, handle, key, judgment, common,
                              report["pending"]["saved"], dismiss)
            report[key] = result
            assert result["loaded_sha256"] == report["pending"]["battery_sha256"]
            result["collection"], _ = run(folder, handle, key + "-collection", collect, ram, result)
            if not dismiss:
                report["overlap"], _ = run(folder, handle, "overlap", overlap, ram, result["saved"])
                report["shortfall"], _ = run(folder, handle, "shortfall", shortfall, ram, result["saved"])
        q, c = report["quashed"], report["charged"]
        assert q["days"] == c["days"] and q["bill"] == c["bill"]
        for left, right in zip(q["collection"]["timeline"], c["collection"]["timeline"], strict=True):
            paid = c["bill"] - right["fine"]
            assert left["turn"] == right["turn"] and left["receipts"] == right["receipts"]
            assert left["cash"] - right["cash"] == right["expenses"] - left["expenses"] == paid
            assert left["leverage"] == 0 and right["leverage"] == 2
        handle.write(f"PASS   ${c['bill']} collected or two leverage spent\n")
    return report


if __name__ == "__main__":
    out = BUILD / "playtest" / "risk"
    result = qualify(out)
    (out / "risk.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS customs writ, two leverage or", result["charged"]["bill"], "dollars")
