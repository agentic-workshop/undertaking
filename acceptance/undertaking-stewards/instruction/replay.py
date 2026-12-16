"""Check steward quotes and signatures using only cartridge pad input."""

import argparse
import json
from pathlib import Path
from zipfile import ZipFile

import deep_test
from playtest import E, Run, SIZE, TABLE, digest, journal_records


ROOT = Path(__file__).resolve().parents[3]
KIT = ROOT / "acceptance/undertaking-edition/release/Undertaking-Build-001-7ff2f4da.zip"
LEGACY_ROM = KIT.parent / "undertaking.gbc"
PLAN = E["OP_REVIEW"] + E["ACT_PLAN"]
CREW = E["OP_REVIEW"] + E["ACT_CREW"]
BID = E["OP_REVIEW"] + E["ACT_PLEDGE"]
LOCAL_BUILD = E["OP_REVIEW"] + E["ACT_LOCAL_BUILD"]
MODES = (("Thrift", 1), ("Yield", 2), ("Safer mining", 3), ("Fuel", 4))
PIT = 0
RED_ABBEY = 1


def battery(label):
    with ZipFile(KIT) as kit:
        match, = (name for name in kit.namelist() if f"/Practice/{label}-" in name)
        return kit.read(match)


def record_start(run, record, name, index=0):
    return (run.s["_realm"] + TABLE["Realm"]["hours"][0] +
            TABLE["Hours"][name][0] + SIZE[record] * index)


def fields(run, record, name, index=0):
    start = record_start(run, record, name, index)
    return {key: run.read(record, start, key) for key in TABLE[record] if key != "assigned"}


def plan(run):
    return fields(run, "HoursPlanData", "plan", PIT)


def money_and_time(run):
    hours = run.s["_realm"] + TABLE["Realm"]["hours"][0]
    return (run.r("cash"), run.r("turn"), run.read("Hours", hours, "quarter"))


def text_matches(run, *parts):
    text = "\n".join(run.lines()).replace("\ufffd", "")
    for part in parts:
        assert part in text, (part, run.dump())


def plans(run):
    run.desk()
    run.tab(2)
    run.nav("PLANS", PIT)


def quote(run, mode):
    run.pick(PLAN, mode, "CONFIRM")


def result(run, name, out):
    tape, saved = run.stop()
    (out / name / "pad.json").write_text(json.dumps(tape, indent=2) + "\n")
    return saved


def missing_steward(rom, out):
    """Put the same officer back at the mine without signing a work order."""
    run = Run(out / "appoint", rom=rom, ram=battery("01"))
    run.resume(journal_records(battery("01"))[-1]["turn"])
    steward = run.lease(PIT, "officer")
    run.nav("REPORT", PIT)
    run.tab(1)
    run.nav("POST", PIT)
    run.act("ASSIGN", 0)
    plans(run)
    opening = money_and_time(run)
    assert not run.lease(PIT, "officer") and run.find("PG_POST", PIT) is not None
    run.tab(1)
    quote(run, 10)
    text_matches(run, "No steward appointed")
    assert run.find("OP_ACCEPT") is None
    run.capture("no-steward-quote")
    run.nav("POST", PIT)
    run.capture("appoint-from-quote")
    run.key("b", "CONFIRM")
    assert run.u("code") == E["ACT_PLAN"] and run.u("arg") == 10
    run.key("b", "PLANS")
    assert run.u("tab") == 1 and money_and_time(run) == opening
    quote(run, 10)
    run.nav("POST", PIT)
    run.act("ASSIGN", steward)
    assert run.lease(PIT, "officer") == steward and plan(run)["mode"] == 0
    run.capture("officer-appointed-without-plan")
    result(run, "appoint", out)


def check_unsigned_terms(run):
    """Read the cost warning before signing, one visible keyword at a time."""
    before = money_and_time(run), plan(run), fields(run, "HoursCrew", "crew", PIT)
    run.tab(1)
    text_matches(run, "Lifetime House limit $100", "The House keeps $12",
                 "Mine pays per away shift $3", "Coal costs extra.", "Only you can take a loan.")
    assert not any("More below" in row for row in run.lines()), run.dump()
    run.capture("standing-terms")
    controls = run.options()
    assert controls and all(op == E["PG_MANUAL"] for op, _ in controls), run.dump()
    # Equal labels and different keywords on the same line must still move the
    # visible brass cursor. The dial and the tab strip lie outside this crop.
    def reading():
        return run.p.screen.image.crop((0, 24, 155, 136)).tobytes()
    foci = set()
    for i, (_, ref) in enumerate(controls):
        if i:
            run.key("down", "CONFIRM")
        original = reading()
        assert run.u("cursor") == i and original not in foci, (i, run.dump())
        foci.add(original)
        run.capture(f"terms-focus-{i}")
        run.key("a", "MANUAL")
        assert run.u("ref") == ref, (ref, run.dump())
        run.key("b", "CONFIRM")
        assert (run.u("tab"), run.u("cursor"), run.u("code"), run.u("arg")) == (1, i, E["ACT_PLAN"], 10)
        assert controls == run.options() and original == reading(), (i, run.dump())
        assert before == (money_and_time(run), plan(run), fields(run, "HoursCrew", "crew", PIT))


def standing_order(rom, out):
    """Enable a Nine Bells expansion, leave for paid work and verify the new rig."""
    run = Run(out / "standing", rom=rom, ram=battery("07"))
    run.resume(9)
    original_machines = deep_test.Lens(run).snapshot().machines
    run.desk()
    run.tab(2)
    run.nav("SUPPLY", PIT)
    run.tab(1)
    run.act("PLEDGE", 0)
    run.key("b", "DESK")
    plans(run)
    opening = money_and_time(run)
    opening_plan = plan(run)
    assert run.lease(PIT, "officer") and run.find(LOCAL_BUILD, PIT) is not None
    for tab, flag, label in ((0, 0, "one-project"), (1, 8, "standing")):
        run.tab(tab)
        run.capture(label + "-modes")
        assert all(run.find(PLAN, flag | n) is not None for _, n in MODES), run.dump()
        for priority, n in MODES:
            run.highlight(PLAN, flag | n)
            position = run.u("ref"), run.u("tab"), run.u("leaf"), run.u("cursor")
            quote(run, flag | n)
            text_matches(run, priority)
            assert run.find("OP_ACCEPT") is not None, run.dump()
            if priority == "Safer mining":
                text_matches(run, ("Lifetime" if flag else "Limit") + " $56",
                             "House keeps $12")
                run.capture(label + "-safer-mining-quote")
            run.key("b", "PLANS")
            assert position == (run.u("ref"), run.u("tab"), run.u("leaf"), run.u("cursor")), run.dump()
            assert money_and_time(run) == opening and plan(run) == opening_plan, run.dump()
    quote(run, 10)
    blocked = run.u("cursor")
    text_matches(run, "No hand free")
    run.capture("missing-hand-quote")
    run.nav("CREWS", PIT)
    run.capture("crew-book-from-quote")
    run.key("b", "CONFIRM")
    assert run.u("cursor") == blocked and run.u("arg") == 10
    run.nav("SUPPLY", PIT | 128)
    assert run.u("ref") == PIT and run.u("tab") == 1
    run.capture("coal-bid-from-quote")
    run.key("b", "CONFIRM")
    assert run.u("tab") == 0 and run.u("arg") == 10
    check_unsigned_terms(run)
    run.key("b", "PLANS")
    assert run.u("tab") == 1 and money_and_time(run) == opening and plan(run) == opening_plan

    # Sign only the separate hire. It returns to the Standing tab so the
    # new project quote uses the new crew instead of the earlier preview.
    quote(run, 10)
    run.nav("CREWS", PIT)
    before_hire = fields(run, "HoursCrew", "crew", PIT)
    run.pick(CREW, 48, "CONFIRM")
    run.pick("OP_ACCEPT", target="NEWS")
    run.key("b", "CREWS")
    run.key("b", "PLANS")
    assert run.u("tab") == 1 and plan(run) == opening_plan
    hired = fields(run, "HoursCrew", "crew", PIT)
    assert hired["hands"] == before_hire["hands"] + 1
    assert hired["rule"] == before_hire["rule"]

    run.tab(0)
    run.pick(LOCAL_BUILD, PIT, "CONFIRM")
    text_matches(run, "Order one job yourself", "At column", "depth")
    assert run.find("OP_ACCEPT") is not None and plan(run) == opening_plan
    run.capture("owner-job-alternative")
    run.key("b", "PLANS")
    run.tab(1)
    quote(run, 10)
    run.nav("SUPPLY", PIT | 128)
    run.pick(BID, 4 << 2, "CONFIRM")
    run.capture("separate-coal-bid-quote")
    run.pick("OP_ACCEPT", target="NEWS")
    run.key("b", "SUPPLY")
    run.key("b", "PLANS")
    assert run.u("tab") == 1 and plan(run) == opening_plan
    bid = fields(run, "HoursCrew", "crew", PIT)["rule"]
    assert bid == 4

    quote(run, 10)
    text_matches(run, "Lifetime $100", "House keeps $12", "Next", "column", "depth", "Project estimate")
    run.capture("funded-standing-quote")
    run.pick("OP_ACCEPT", target="NEWS")
    assert plan(run)["mode"] == 10
    assert fields(run, "HoursCrew", "crew", PIT)["rule"] == bid
    run.capture("standing-receipt")
    run.nav("ORDERS", PIT)
    run.capture("filed-standing")
    run.pick("OP_READ", target="ORDERS")
    run.capture("filed-standing-details")
    run.key("b", "ORDERS")
    run.save("standing-saved")
    turn = run.r("turn")
    saved = result(run, "standing", out)

    run = Run(out / "cold-resume", rom=rom, ram=saved)
    run.resume(turn)
    assert plan(run)["mode"] == 10
    run.travel(RED_ABBEY, "leave-for-red-abbey")
    run.desk()
    run.tab(2)
    run.nav("SHIFT")
    for _ in range(3):
        run.act("WORK")
    completed = plan(run)
    assert completed["mode"] == 10 and completed["spent"] and completed["work"]
    run.desk()
    run.tab(0)
    run.nav("TITLES")
    run.nav("REPORT", PIT)
    run.tab(1)
    run.nav("ORDERS", PIT)
    run.pick("OP_READ", target="ORDERS")
    text_matches(run, "Done", "Fit drill", "House spent")
    run.capture("completed-work-read-from-red-abbey")

    run.travel(PIT, "return-to-nine-bells")
    current_machines = deep_test.Lens(run).snapshot().machines
    new_machines = [m for m in current_machines if (m["x"], m["y"]) ==
                    (completed["target_x"], completed["target_y"])]
    assert len(current_machines) == len(original_machines) + 1
    new_machine, = new_machines
    assert new_machine["hp"] and new_machine["connected"]
    index = current_machines.index(new_machine)
    roster = record_start(run, "HoursCrew", "crew", PIT)
    assert run.read("HoursCrew", roster, "assigned", index // 8) & (1 << (index % 8))
    assert (run.r("where"), run.r("active")) == (PIT, PIT)
    plans(run)
    run.nav("ORDERS", PIT)
    run.pick("OP_READ", target="ORDERS")
    text_matches(run, "Done", "House spent", "column", "depth")
    run.capture("finished-job-after-resume")
    run.key("b", "ORDERS")
    run.pick(PLAN, 0, "CONFIRM")
    text_matches(run, "Further jobs stop", "No charge to withdraw", "Wages and coal bids continue.")
    run.capture("withdrawal-quote")
    opening = money_and_time(run)
    run.pick("OP_ACCEPT", target="NEWS")
    text_matches(run, "Work order withdrawn", "Wages and coal bids continue.")
    assert plan(run)["mode"] == 0 and money_and_time(run) == opening
    for field in ("spent", "work", "target_x", "target_y"):
        assert plan(run)[field] == completed[field]
    run.capture("withdrawal-receipt")
    run.key("b", "ORDERS")
    stopped = plan(run)
    run.shifts(count=1)
    assert plan(run) == stopped
    result(run, "cold-resume", out)
    return {
        "house_paid": completed["spent"],
        "column": new_machine["x"],
        "depth": new_machine["y"],
        "machines_before": len(original_machines),
        "machines_after": len(current_machines),
    }


def legacy_project(rom, out):
    run = Run(out / "legacy-build-001", rom=LEGACY_ROM, ram=battery("07"))
    run.resume(9)
    plans(run)
    quote(run, 2)
    run.pick("OP_ACCEPT", target="NEWS")
    expected = plan(run)
    assert expected["mode"] == 2
    run.save("existing-one-project")
    saved = result(run, "legacy-build-001", out)
    assert journal_records(saved)[-1]["version"] == 7

    run = Run(out / "legacy-on-candidate", rom=rom, ram=saved)
    run.resume(9)
    opening = money_and_time(run)
    assert plan(run) == expected
    plans(run)
    run.tab(1)
    quote(run, 10)
    text_matches(run, "A work order is still active")
    assert run.find("OP_ACCEPT") is None
    run.capture("existing-project-protected")
    run.key("b", "PLANS")
    assert run.u("tab") == 1 and money_and_time(run) == opening and plan(run) == expected
    result(run, "legacy-on-candidate", out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    assert args.rom.with_suffix(".noi").is_file()
    deep_test.ROM = args.rom
    missing_steward(args.rom, args.out)
    field_outcome = standing_order(args.rom, args.out)
    legacy_project(args.rom, args.out)
    (args.out / "verdict.json").write_text(json.dumps({
        "rom_sha256": digest(args.rom),
        "noi_sha256": digest(args.rom.with_suffix(".noi")),
        "passed": ["appoint", "standing", "cold-resume", "legacy-on-candidate"],
        "nine_bells_expansion": field_outcome,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
