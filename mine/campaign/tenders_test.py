#!/usr/bin/env python3
"""ONO-128. Follow two pieces of Glass from a signed R6 House through the bell.

All branches cold-boot the cartridge. The only inputs are ordinary buttons
and unmodified battery images written by the game.
"""
import hashlib
import json
import sys
from importlib.metadata import version
from pathlib import Path

if __package__:
    from .pages_test import lettering
    from .playtest import BUILD, E, MINE, ROM, Run, digest
else:
    from pages_test import lettering
    from playtest import BUILD, E, MINE, ROM, Run, digest


LAMPS = MINE.parent / "acceptance/undertaking-exchange/visits/1d7fb4c5/journals/lamps.sav"
GLASS = E["GLASS"]
INVOICE = E["OP_REVIEW"] + E["ACT_INVOICE"]
SPONSOR = E["OP_REVIEW"] + E["ACT_SPONSOR"]
STAIR, ABBEY = 9, 10


def accounts(t):
    fields = ("seed", "turn", "cash", "receipts", "expenses", "debt", "rng", "loan_terms",
              "leverage", "deal", "crafted", "where")
    return dict({k: t.r(k) for k in fields},
                inventory=[t.r("inventory", i) for i in range(E["GOODS"])],
                votes=[t.r("votes", i) for i in range(E["WARDS"])],
                price=t.r("price", GLASS), lines=t.r("rail_data", 10))


def sample(t, name, *words):
    """Check the actual LCD against the unshifted face, excluding the moving pointer."""
    t.check()
    lines = t.lines()
    visible = " ".join(" ".join(lines).split())
    assert all(word in visible for word in words), (words, t.dump())
    lcd = t.p.screen.image.convert("RGB")
    for i in range(t.u("start"), 18):
        a, b, _, ink = lettering(lines[i], t.u("style", i), i == 17)
        assert lcd.crop((a, i*8, b, i*8+8)).tobytes() == ink, (name, i, lines[i])
    t.capture(name)
    t.captures[name].update(lines=lines, choices=t.options())


def ref(station, ward=0):
    return (station - E["PLACES"]) * E["WARDS"] + ward


def roster(t, ahead=False):
    t.check("TENDERS")
    assert t.u("leaves") == 2 and t.u("leaf") == int(ahead)
    seed, book = t.r("seed"), t.r("turn") // 6 + ahead
    expected = []
    for w in range(E["WARDS"]):
        corridor = (w + (seed >> 8) + 3) % 4
        station = E["PLACES"] + 3*corridor + (seed + w + book + 2) % 3
        expected.append((E["PG_WAYBILL"], ref(station, w)))
    assert t.options() == expected, (expected, t.dump())
    return expected


def blocked(t):
    t.check("WAYBILL")
    for op in (INVOICE, SPONSOR, E["OP_ACTION"] + E["ACT_INVOICE"], E["OP_ACTION"] + E["ACT_SPONSOR"]):
        assert t.find(op) is None, t.dump()


def station_clock(t):
    """Read eight distinct native animation states off the actual LCD."""
    assert t.u("art") == E["I_MAIL"] and t.u("start") == 5
    frames = []
    for mask in range(8):
        t.wait(lambda: t.u("mask") == mask and t.u("frame") % 8 in (4, 5, 6), 115)
        t.check("TENDERS")
        t.capture(f"night-mail-{mask}")
        strip = t.p.screen.image.convert("RGB").crop((0, 0, 160, 40))
        frames.append(hashlib.sha256(strip.tobytes()).hexdigest())
    assert len(set(frames)) == 8
    return frames


def prepare(t):
    t.resume(22)
    opened = accounts(t)
    assert opened["seed"] == 0x51A7 and opened["price"] == 18
    assert opened["inventory"][GLASS] == 0 and opened["votes"][0] == 2
    t.district(4)
    t.nav("DEMAND")
    sample(t, "commission", "Glass", "House tenders")
    t.nav("TENDERS")
    roster(t)
    sample(t, "now", "Closes in 2 shifts", "Eberl Glass", "K14 White Stair")
    clock = station_clock(t)
    t.nav("WAYBILL", ref(STAIR))
    blocked(t)
    sample(t, "empty", "Glass Held 0", "K14 White Stair", "Buy or make the goods")
    t.back("TENDERS")
    t.key("right", "TENDERS")
    roster(t, ahead=True)
    sample(t, "next", "Opens in 2 shifts", "Glass", "F03 Vein Abbey")
    t.nav("WAYBILL", ref(ABBEY))
    blocked(t)
    sample(t, "preview", "F03 Vein Abbey", "Direct pays $34", "Future bill", "Quote direct line $36")
    t.key("right", "WAYBILL")
    sample(t, "terms", "THE SIXTH BELL", "Live ward service +$4", "Or canvass $10")
    t.nav("WARD", 0)
    t.back("WAYBILL")
    assert t.u("leaf") == 1
    t.key("left", "WAYBILL")
    t.pick("OP_STATION", ABBEY, "WORLD")
    assert t.r("focus") == t.station(ABBEY)
    t.capture("atlas")
    t.back("WAYBILL")
    t.back("TENDERS")
    roster(t, ahead=True)
    t.back("DEMAND")
    assert accounts(t) == opened
    # Leave a spare piece so lack of stock cannot explain the spent order.
    t.nav("MILL", 0)
    t.act("MAKE", 0)
    t.act("MAKE", 0)
    ready = accounts(t)
    assert ready["turn"] == 22 and ready["cash"] == opened["cash"]
    assert ready["inventory"][GLASS] == 2
    sample(t, "stock", "Glass", "Held 2")
    t.save()
    assert accounts(t) == ready
    return dict(opened=opened, saved=ready, night_mail=clock)


def sign(t, op, station, pay):
    before = accounts(t)
    assert t.options()[:2] == [(INVOICE, 0), (SPONSOR, 0)], t.dump()
    t.pick(op, 0, "CONFIRM")
    choice = "SPONSOR" if op == SPONSOR else "INVOICE"
    sample(t, "confirm", choice, "Load 1 Glass", f"Paid on loading +${pay}", "One shift")
    assert accounts(t) == before
    t.pick("OP_ACCEPT", target="FREIGHT")
    assert t.u("ref") == (E["WARDS"] if op == SPONSOR else 0)
    assert (t.r("act_good"), t.r("act_cost"), t.r("act_value")) == (GLASS, station, pay)
    after = accounts(t)
    assert after["turn"] == before["turn"] + 1
    assert after["inventory"][GLASS] == before["inventory"][GLASS] - 1
    assert after["loan_terms"] == before["loan_terms"] | 0x10
    assert after["votes"][0] == before["votes"][0] + (op == SPONSOR)
    t.events.append([t.p.frame_count, choice, 0, after["turn"], after["cash"]])
    destination = "White Stair" if station == STAIR else "Vein Abbey"
    outcome = "Glassworks 2 to 3" if op == SPONSOR else "Invoice settled in full"
    sample(t, "receipt", f"One Glass to {destination}", f"Eberl paid +${pay}", outcome)
    assert not t.options()
    for _ in range(3):
        t.key("a", "FREIGHT")
    assert accounts(t) == after
    t.back("WAYBILL")
    blocked(t)
    sample(t, "spent", "Glass", "Signed. Wait for the bell")
    assert accounts(t) == after
    return after


def compare(t, saved, op):
    t.resume(saved["turn"])
    assert accounts(t) == saved
    t.desk()
    t.nav("LINES")
    t.nav("TENDERS")
    roster(t)
    t.nav("WAYBILL", ref(STAIR))
    # The direct service, active street and local charter are all in this deed.
    price = saved["price"]
    invoice, support = price + 12 + 4 + 2, price - 6
    sample(t, "offer", "K14 White Stair", "Direct +$12", "Ward service +$4", "Charter +$2",
           f"Invoice +${invoice}", f"Sponsor +${support}", "+1 support")
    if op is None:
        # A real idle shift isolates unrelated rents, interest and railway fares.
        t.shifts(1)
        assert t.r("turn") == 23 and t.r("inventory", GLASS) == 2
        sample(t, "idle", "Closes in 1 shift", "Invoice", "Sponsor")
        idle = accounts(t)
        # Return to a bookmarked offer after the bell. It must still concern
        # White Stair, never an unsigned order for a different destination.
        t.shifts(1)
        blocked(t)
        sample(t, "expired", "That offer has expired", "Last stop White Stair")
        assert t.r("turn") == 24 and t.r("inventory", GLASS) == 2
        return dict(after=idle, expired=accounts(t))
    pay = invoice if op == INVOICE else support
    t.pick(op, 0, "CONFIRM")
    if op == SPONSOR:
        sample(t, "unsigned", "Support 2 to 3", "A rival may oppose it", "You give up $24")
        t.pick("OP_BACK", target="WAYBILL")
    else:
        sample(t, "unsigned", "No support or favour", "Leave unsigned")
        t.back("WAYBILL")
    assert t.options()[t.u("cursor")] == (op, 0)
    assert accounts(t) == saved
    paid = sign(t, op, STAIR, pay)
    t.save()
    assert accounts(t) == paid
    return dict(quoted=pay, after=paid, saved=paid)


def renew(t, saved):
    t.resume(saved["turn"])
    assert accounts(t) == saved and saved["inventory"][GLASS] == 1
    t.district(4)
    t.nav("DEMAND")
    t.nav("TENDERS")
    roster(t)
    t.nav("WAYBILL", ref(STAIR))
    blocked(t)
    sample(t, "still-spent", "White Stair", "Glass Held 1", "Support 3/5", "Signed")
    t.back("TENDERS")
    t.key("right", "TENDERS")
    upcoming = roster(t, ahead=True)
    t.nav("WAYBILL", ref(ABBEY))
    blocked(t)
    # Build the previewed line on the final shift of the old book.
    pair = ABBEY * (ABBEY - 1) // 2 + E["CITY"]
    t.nav("LINK", pair)
    sample(t, "petition", "Vein Abbey", "F03", "$36")
    assert accounts(t) == saved
    t.act("CONNECT", pair)
    t.check("WAYBILL")
    renewed = accounts(t)
    assert renewed["turn"] == 24 and renewed["lines"] == saved["lines"] + 1
    assert renewed["loan_terms"] == saved["loan_terms"] & 15
    assert renewed["inventory"][GLASS] == 1
    sample(t, "connected", "F03 Vein Abbey", "Closes in 6 shifts", "Direct +$12")
    t.back("TENDERS")
    t.leaf(0)
    assert roster(t) == upcoming
    sample(t, "bell", "Glass", "Vein Abbey")
    t.nav("WAYBILL", ref(ABBEY))
    invoice = renewed["price"] + 12 + 4
    sample(t, "new-offer", "Vein Abbey", "F03", "Invoice", f"${invoice}")
    paid = sign(t, INVOICE, ABBEY, invoice)
    assert paid["inventory"][GLASS] == 0
    return dict(restored=saved, renewed=renewed, quoted=invoice, after=paid)


def boot(folder, battery, action, *args):
    ram = battery.read_bytes()
    assert len(ram) == 8192
    t = Run(folder, ram=ram)
    try:
        result = action(t, *args)
    finally:
        replay, written = t.stop()
    result.update(loaded_sha256=hashlib.sha256(ram).hexdigest(), replay=replay)
    if "saved" in result:
        assert len(written) == 8192 and written != ram
        assert any(r["turn"] == result["saved"]["turn"] for r in replay["journal_records"])
        output = folder / "journal.sav"
        output.write_bytes(written)
        result.update(saved_sha256=digest(output))
    return result


def qualify(folder):
    hashes = digest(ROM), digest(ROM.with_suffix(".noi"))
    source = json.loads(LAMPS.with_suffix(".json").read_text())
    assert digest(LAMPS) == source["save_sha256"]
    setup = boot(folder / "setup", LAMPS, prepare)
    branches = {}
    for name, op in (("idle", None), ("invoice", INVOICE), ("sponsor", SPONSOR)):
        branches[name] = boot(folder / name, folder / "setup/journal.sav", compare, setup["saved"], op)
        assert branches[name]["loaded_sha256"] == setup["saved_sha256"]
    idle = branches["idle"]["after"]
    for name in ("invoice", "sponsor"):
        result = branches[name]
        after = result["after"]
        assert after["expenses"] == idle["expenses"] and after["rng"] == idle["rng"]
        assert after["receipts"] - idle["receipts"] == after["cash"] - idle["cash"] == result["quoted"]
        assert after["votes"][0] - idle["votes"][0] == int(name == "sponsor")
    sponsor = branches["sponsor"]
    reload = boot(folder / "reload", folder / "sponsor/journal.sav", renew, sponsor["saved"])
    assert reload["loaded_sha256"] == sponsor["saved_sha256"]
    assert hashes == (digest(ROM), digest(ROM.with_suffix(".noi")))
    return dict(rom_sha256=hashes[0], symbols_sha256=hashes[1], pyboy=version("pyboy"),
                source=str(LAMPS.relative_to(MINE.parent)), setup=setup, **branches, reload=reload)


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Run without -O to enable cartridge assertions")
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else BUILD / "tenders-run"
    trial = qualify(out)
    (out / "tenders.json").write_text(json.dumps(trial, indent=2) + "\n")
    print("PASS", trial["rom_sha256"], "White Stair $36 invoice, $12 sponsorship, Vein Abbey renewal")
