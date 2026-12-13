#!/usr/bin/env python3
"""Lend on a stale signed report and honour claims across the v4 to v5 migration."""
import hashlib
import json
from pathlib import Path

from playtest import BUILD, E, JOURNAL_VERSION, MINE, ROM, Run, digest, intro


CHECKPOINT = MINE.parent / "acceptance/undertaking-campaign/cartridge/undertaking.gbc"
CODEX = MINE.parent / "acceptance/undertaking-codex/release/49da9ceb/undertaking.gbc"
REVIEW = E["OP_REVIEW"] + E["ACT_LEND"]


def accounts(t):
    data = {k: t.r(k) for k in ("seed", "turn", "cash", "receipts", "expenses",
                               "debt", "leverage", "loan_terms")}
    for k in ("claim", "maturity"):
        data[k] = [t.r(k, w) for w in (0, 1)]
    data["actual_fault"] = t.lease(0, "fault")
    data["signed"] = {k: t.lease(0, k, "known") for k in ("tick", "fault", "units")}
    return data


def books(t):
    t.district(7)
    t.nav("LOANS")
    t.leaf(1)


def statement(t, name, fault):
    t.desk()
    t.nav("TITLES")
    t.nav("REPORT", 0)
    assert t.lines()[1].startswith(fault) and t.lines()[1].endswith(str(t.lease(0, "tick", "known")))
    t.capture(name)
    books(t)
    return accounts(t)


def issue(t, name, ward, quote, kind):
    before = accounts(t)
    t.nav("NOTEBOOK", ward)
    text = t.lines()
    assert "$26" in text[9] and text[9].endswith("$" + str(quote)), t.dump()
    assert "Four shifts" in text[10] and "leverage" in text[10]
    if kind == "patronage":
        assert "-$4" in text[11] and "No signed output" in text[12]
    elif kind == "backed":
        assert "signed output" in text[12]
    t.capture(name + "-quote")
    t.pick(REVIEW, ward, "CONFIRM")
    text = t.lines()
    assert "$26" in text[9] and text[9].endswith("$" + str(quote)), t.dump()
    if kind != "legacy":
        assert "1 leverage" in text[10] and "4 shifts" in text[10]
        hint = {"first": "First note", "backed": "Signed output", "patronage": "costs $4"}
        assert hint[kind] in text[11], t.dump()
    t.capture(name + "-terms")
    if kind == "patronage":
        assert "any pit or this ward" in text[13]
        t.pick("OP_BACK", target="NOTEBOOK")
        assert accounts(t) == before
        t.pick(REVIEW, ward, "CONFIRM")
        assert t.lines() == text
    assert accounts(t) == before
    t.pick("OP_ACCEPT", target="NEWS")
    assert t.r("cash") == before["cash"] - 26 and t.r("turn") == before["turn"]
    assert t.r("claim", ward) == quote and t.r("maturity", ward) == 4
    assert t.lines()[12].endswith("$26")
    t.back("NOTEBOOK")
    assert t.find(REVIEW, ward) is None and "$" + str(quote) in t.lines()[9]
    t.back("LOANS")


def signing(t, legacy):
    t.launch(note=2, seed=0x51A7)
    opening = dict(incident=t.word(t.h + intro.BROKE), fuel=t.state(intro.FUEL),
                   till=t.state(intro.CASH))
    t.nav("WORKS")
    t.act("WITHDRAW")
    opening["draw"] = t.r("cash")
    assert opening["draw"] == opening["till"] - 24
    assert opening["incident"] == (3 if legacy else 32), opening
    assert opening["fuel"] == (2 if legacy else 4), opening
    t.travel(E["CITY"])
    t.district(7)
    t.act("CREDIT", 1)
    t.nav("LOANS")
    t.leaf(1)
    assert t.r("turn") == 1 and not t.r("loan_terms")
    issue(t, "first", 0, 37, "legacy" if legacy else "first")
    t.shifts(4)
    assert t.r("leverage") == 1 and t.r("loan_terms") == int(not legacy)
    t.shifts(2)
    hidden = statement(t, "last-shipment", "Open")
    assert hidden["turn"] == 7 and hidden["actual_fault"] == E["RAID"]
    assert hidden["signed"] == {"tick": 4, "fault": 0, "units": 3}
    issue(t, "renewal", 0, 37, "legacy" if legacy else "backed")
    t.shifts(2)
    assert not t.lease(0, "fault", "known") and t.lease(0, "tick", "known") == 6
    t.shifts(1)
    arrived = statement(t, "breach-arrives", "Breach")
    assert arrived["turn"] == 10 and arrived["signed"] == {"tick": 8, "fault": E["RAID"], "units": 0}
    assert arrived["claim"][0] == 37 and arrived["maturity"][0] == 1
    assert "$37 in 1" in t.lines()[8]
    t.capture("locked-promise")
    t.save()
    assert accounts(t) == arrived
    return dict(opening=opening, hidden=hidden, saved=arrived)


def renew(t, saved):
    t.resume(saved["turn"])
    assert accounts(t) == saved
    books(t)
    assert "$37 in 1" in t.lines()[8]
    t.capture("promised-rate")
    t.shifts(1)
    paid = accounts(t)
    assert paid["receipts"] == saved["receipts"] + 37
    assert paid["leverage"] == 2 and paid["loan_terms"] == 1
    # The older House has no historical flags. A maturing note is proof
    # of a client, while another family's first deal stays at its own rate.
    issue(t, "patronage", 0, 22, "patronage")
    issue(t, "new-client", 1, 40, "first")
    t.capture("two-families")
    signed = accounts(t)
    assert signed["claim"] == [22, 40] and signed["maturity"] == [4, 4]
    t.save()
    assert accounts(t) == signed
    return dict(paid=paid, saved=signed)


def collect(t, saved):
    t.resume(saved["turn"])
    assert accounts(t) == saved
    books(t)
    t.shifts(3)
    assert t.r("leverage") == 2 and t.r("receipts") == saved["receipts"]
    assert "$22 in 1" in t.lines()[8] and "$40 in 1" in t.lines()[9]
    t.capture("collection-due")
    t.shifts(1)
    settled = accounts(t)
    assert settled["turn"] == 15 and settled["receipts"] == saved["receipts"] + 62
    assert settled["leverage"] == 4 and settled["loan_terms"] == 3
    assert settled["claim"] == settled["maturity"] == [0, 0]
    t.capture("collected")

    # An appointment alone cannot back a note. After one automated run,
    # only the family attached to the Glassworks regains its rate.
    works = E["DISTRICT"]
    t.district(0)
    t.commission(works)
    t.recruit(0, works)
    t.district(4)
    for good in (E["CINDER"], E["SALT"]):
        if not t.r("inventory", good):
            t.nav("GOOD", good)
            t.act("BUY_GOOD", good)
            t.back("MARKET")
    t.district(0)
    t.nav("MILL", 0)
    t.act("AUTOMATE", 0)
    books(t)
    t.nav("NOTEBOOK", 0)
    assert t.lines()[9].endswith("$22") and not t.lease(works, "units", "known")
    t.capture("steward-only")
    t.shifts(1)
    assert t.lease(works, "units", "known") == 1 and t.lines()[9].endswith("$37")
    t.capture("glass-backed")
    t.back("LOANS")
    t.nav("NOTEBOOK", 1)
    assert t.lines()[9].endswith("$22")
    t.capture("unrelated-family")
    return dict(collected=settled, glassworks_shift=t.r("turn"))


def run(folder, rom, action, arg, battery=None):
    t = Run(folder, ram=battery, rom=rom)
    try:
        result = action(t, arg)
    finally:
        replay, ram = t.stop()
    result.update(rom_sha256=digest(rom), replay=replay)
    if battery is not None:
        result["loaded_sha256"] = hashlib.sha256(battery).hexdigest()
    if "saved" in result:
        assert len(ram) == 8192
        # First save uses slot one. The restored game signs into slot two.
        at = 8176 if battery is not None else 4080
        version = JOURNAL_VERSION if rom == ROM else 4
        assert ram[at:at + 3] == b"UT" + bytes([version])
        if battery is not None:
            assert ram[:4096] == battery[:4096], "Writing v5 displaced the original record"
        result["journal_version"] = version
        assert int.from_bytes(ram[at + 7:at + 9], "little") == result["saved"]["turn"]
        path = folder / "journal.sav"
        path.write_bytes(ram)
        result["battery_sha256"] = digest(path)
    return result, ram


def qualify(folder: Path):
    """No prepared fixtures. Each branch starts at boot with its own unmodified SRAM."""
    assert digest(CHECKPOINT) == "0e8d91670c61e73651c4a0a1208bf910c46a9a03ec48a88bb8f4fcb754c7504f"
    assert CHECKPOINT.with_suffix(".noi").is_file()
    assert digest(CODEX) == "49da9cebf56148f08021d66d664a70c1d693a9517d03378ffeb1295ab7a0df7a"
    assert CODEX.with_suffix(".noi").is_file()
    result = dict(rom_sha256=digest(ROM), seed="51A7", journal_version=JOURNAL_VERSION)
    result["current"], current = run(folder / "current", ROM, signing, False)
    result["checkpoint"], original = run(folder / "checkpoint", CHECKPOINT, signing, True)
    result["codex"], previous = run(folder / "codex", CODEX, signing, False)
    # The later accident uses the first full boiler charge before fitting.
    # On these pad inputs the new pit burns a second $2 charge before B.
    old, new = result["checkpoint"]["opening"], result["current"]["opening"]
    difference = old["draw"] - new["draw"]
    assert difference == new["fuel"] - old["fuel"] == 2

    def original_balances(book):
        return dict(book, cash=book["cash"] + difference, receipts=book["receipts"] + difference)

    for key in ("hidden", "saved"):
        expected = original_balances(result["current"][key])
        assert result["checkpoint"][key] == dict(expected, loan_terms=0)
        assert result["codex"][key] == result["current"][key]
    result["cold"], _ = run(folder / "cold", ROM, renew, result["current"]["saved"], current)
    result["migrated"], renewed = run(folder / "migrated", ROM, renew, result["checkpoint"]["saved"], original)
    result["upgraded"], signed = run(folder / "upgraded", ROM, renew, result["codex"]["saved"], previous)
    for key in ("paid", "saved"):
        assert original_balances(result["cold"][key]) == result["migrated"][key]
        assert result["cold"][key] == result["upgraded"][key]
    result["settlement"], _ = run(folder / "settlement", ROM, collect, result["migrated"]["saved"], renewed)
    result["rollover"], _ = run(folder / "rollover", ROM, collect, result["upgraded"]["saved"], signed)
    assert original_balances(result["rollover"]["collected"]) == result["settlement"]["collected"]
    for source, target in (("current", "cold"), ("checkpoint", "migrated"), ("migrated", "settlement"),
                           ("codex", "upgraded"), ("upgraded", "rollover")):
        assert result[source]["battery_sha256"] == result[target]["loaded_sha256"]
    return result


if __name__ == "__main__":
    out = BUILD / "playtest/lending"
    report = qualify(out)
    (out / "lending.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS $37 honoured, $22 patronage, $40 first note and signed Glassworks output")
