#!/usr/bin/env python3
"""Replay a signed and revoked East permit on the trial cartridge by pad."""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
os.environ["UNDERTAKING_TRIAL"] = "1"
sys.path.insert(0, str(ROOT / "mine/campaign"))

from playtest import E, ROM, Run, digest, intro  # noqa: E402

HOME, RED = E["HOME_PIT"], E["RED_PIT"]
PRICE, HOUSE_FLOOR, WEST_TRIGGER = 23, 12, 12
MACHINE_BASE, MACHINE_BYTES, MACHINE_COUNT = 36, 11, 25
# The SDCC Claim starts with the 383-byte SimState, then 20-column terrain.
SIM_BYTES, ROW_WIDTH, GALLERY_Y = 383, 20, 8
WEST_X, EAST_X = 7, 12
REVIEW = E["OP_REVIEW"] + E["ACT_WARRANT"]


class Visit(Run):
    def capture(self, name):
        # Run.launch and Run.resume also call capture for their opening checks.
        # Keep the files named by this journey.
        if name.startswith(("01-", "02-", "03-", "04-", "05-")):
            super().capture(name)


def pit(visit, site):
    if site == visit.r("active"):
        sim = visit.sim
        terrain = visit.s["_world_terrain_cells"]

        def read(address):
            return visit.m[address]
    else:
        sim = visit.s["_dormant"]
        terrain = sim + SIM_BYTES

        def read(address):
            return visit.m[E["PIT_BANK"] + site, address]

    def word(address):
        return read(address) | read(address + 1) << 8

    count = read(sim + MACHINE_COUNT)
    assert count <= 24
    drills = []
    for index in range(count):
        address = sim + MACHINE_BASE + index * MACHINE_BYTES
        if read(address + 2) in (1, 6):  # B_DRILL and B_HEAVY_DRILL
            drills.append([read(address), read(address + 1)])
    row = terrain + (GALLERY_Y + 1) * ROW_WIDTH
    return {
        "west": read(row + WEST_X),
        "east": read(row + EAST_X),
        "till": word(sim + intro.CASH),
        "sold": word(sim + intro.SOLD),
        "arrears": read(sim + 18),
        "lift_hp": read(sim + intro.LIFT_HP),
        "drills": drills,
        "fault": visit.lease(site, "fault"),
        "report_turn": visit.lease(site, "tick", "known"),
        "dispatch_turn": visit.lease(site, "tick", "letter"),
        "dispatch_due": visit.lease(site, "due"),
    }


def snapshot(visit):
    return {
        "shift": visit.r("turn"),
        "where": visit.r("where"),
        "active": visit.r("active"),
        "house": visit.r("cash"),
        "expenses": visit.r("expenses"),
        "permit": visit.r("trial_permit", HOME),
        "home_pit": pit(visit, HOME),
        "red_pit": pit(visit, RED) if visit.lease(RED, "owned") else None,
    }


def finish(visit, trace, name, save=None):
    turn = visit.r("turn")
    result, battery = visit.stop()
    trace[name] = {key: result[key] for key in ("pad", "hold_frames", "captures", "journal_records")}
    assert len(battery) == 8192
    if save:
        assert any(record["turn"] == turn and record["version"] == 6
                   for record in result["journal_records"]), name
        (visit.out.parent / save).write_bytes(battery)
    return battery


def stated(visit, phrases):
    lines = visit.lines()
    for phrase in phrases:
        assert any(phrase in line for line in lines), (phrase, visit.dump())


def report(visit, capture):
    visit.desk()
    visit.nav("TITLES")
    visit.nav("REPORT", HOME)
    visit.capture(capture)


def prepare(folder, rom, trace):
    visit = Visit(folder / "survey", rom=rom)
    visit.launch(note=1)
    assert visit.r("trial_rules") == E["T_ALL"]
    visit.nav("WORKS", HOME)
    visit.act("WARRANT", HOME, error="NO_OFFICER")
    visit.act("WITHDRAW", HOME)
    visit.recruit(0, HOME)
    visit.here()
    visit.shifts(earn=45)
    visit.nav("WORKS", HOME)
    visit.pick(REVIEW, HOME, "CONFIRM")
    stated(visit, ["East permit    $23 once", "Survey depth 8", "Inez Shaw",
                   "Build at 12 West ore or less.", "Keep $12 House and $28 pit.",
                   "Cash only. Paid on completion."])
    visit.capture("01-survey")
    visit.back("WORKS")
    assert visit.r("trial_permit", HOME) == E["PERMIT_NONE"]
    before = snapshot(visit)
    visit.act("WARRANT", HOME)
    after = snapshot(visit)
    assert after == dict(before, permit=1)
    stated(visit, ["Revoke East permit", "Build at 12 or less"])
    visit.capture("02-signed")
    visit.desk()
    visit.nav("SHIFT")
    while pit(visit, HOME)["west"] > WEST_TRIGGER + 6:
        assert visit.r("turn") < 45, visit.dump()
        if visit.lease(HOME, "fault"):
            visit.here()
            visit.fix(HOME)
            visit.desk()
            visit.nav("SHIFT")
        visit.act("WORK")
    visit.here()
    visit.nav("WORKS", HOME)
    visit.save("03-departure-journal")
    state = snapshot(visit)
    trace["survey_signature"] = {"before": before, "after": after, "departure": state}
    return state, finish(visit, trace, "survey", "signed-before-departure.sav")


def depart(folder, rom, trace, state, battery, revoke=False):
    name = "revoked" if revoke else "signed"
    visit = Visit(folder / name, ram=battery, rom=rom)
    visit.resume(state["shift"])
    assert snapshot(visit) == state
    if revoke:
        visit.here()
        visit.nav("WORKS", HOME)
        visit.pick(REVIEW, HOME, "CONFIRM")
        stated(visit, ["Revoke East permit", "will stand down.", "No charge is due."])
        visit.capture("01-revoke")
        visit.pick("OP_ACCEPT", target="WORKS")
        assert snapshot(visit) == dict(state, permit=E["PERMIT_NONE"])
    visit.travel(RED)
    visit.commission(RED)
    assert visit.r("where") == visit.r("active") == RED
    visit.desk()
    visit.nav("SHIFT")
    while pit(visit, HOME)["west"] > WEST_TRIGGER:
        assert visit.r("turn") < state["shift"] + 8, visit.dump()
        visit.act("WAIT", 1)
    before = snapshot(visit)
    assert before["permit"] == (E["PERMIT_NONE"] if revoke else 1)
    trace[name + "_before_trigger"] = before
    visit.save("02-pre-trigger-journal")
    return finish(visit, trace, name+"-departure", name+"-before-remote-build.sav")


def run_shift(visit, expected):
    assert snapshot(visit) == expected
    visit.desk()
    visit.nav("SHIFT")
    visit.act("WAIT", 1)
    return snapshot(visit)


def exercise(folder, rom):
    trace = {"rom_sha256": digest(rom), "rules": E["T_ALL"], "seed": "51A7", "note": 1}
    ready, battery = prepare(folder, rom, trace)
    checkpoint = depart(folder, rom, trace, ready, battery)
    cancelled = depart(folder, rom, trace, ready, battery, revoke=True)
    before = trace["signed_before_trigger"]
    control_before = trace["revoked_before_trigger"]
    assert control_before == dict(before, permit=E["PERMIT_NONE"])
    assert before["home_pit"]["west"] == WEST_TRIGGER
    assert before["home_pit"]["dispatch_due"] == 1
    assert before["house"] >= PRICE + HOUSE_FLOOR
    assert before["home_pit"]["till"] == E["SHIFT_RESERVE"]

    visit = Visit(folder / "trigger", ram=checkpoint, rom=rom)
    visit.resume(before["shift"])
    visit.capture("01-restored-at-red")
    revoked = Visit(folder / "revoked", ram=cancelled, rom=rom)
    revoked.resume(control_before["shift"])
    built = run_shift(visit, before)
    control = run_shift(revoked, control_before)
    visit.capture("02-remote-charge")
    revoked.capture("02-no-build")
    trace["trigger_shift"] = {"signed": built, "revoked": control}

    assert built["where"] == built["active"] == RED
    assert built["shift"] == control["shift"] == before["shift"] + 1
    assert built["permit"] == E["PERMIT_DONE"] and not control["permit"]
    assert built["expenses"] - control["expenses"] == PRICE
    assert control["house"] - built["house"] == PRICE
    assert built["house"] >= HOUSE_FLOOR
    assert built["red_pit"] == control["red_pit"]
    home, other = built["home_pit"], control["home_pit"]
    assert home["drills"] == other["drills"] + [[EAST_X, GALLERY_Y]]
    assert home["till"] == other["till"] == before["home_pit"]["till"]
    assert home["east"] < other["east"] == before["home_pit"]["east"]
    assert home["report_turn"] == other["report_turn"] == before["home_pit"]["dispatch_turn"]
    assert home["report_turn"] < built["shift"] == home["dispatch_turn"]
    assert home["dispatch_due"] > 0
    report(visit, "03-home-report-in-transit")

    # After the paired shift, the owner in the revoked visit can still
    # travel back and order the same development with personal approval.
    revoked.travel(HOME)
    revoked.nav("WORKS", HOME)
    manual_before = snapshot(revoked)
    revoked.pick(E["OP_REVIEW"] + E["ACT_LOCAL_BUILD"], HOME, "CONFIRM")
    stated(revoked, ["East gallery    $23", "The pit till stays intact."])
    revoked.capture("03-owner-build-review")
    revoked.pick("OP_ACCEPT", target="NEWS")
    stated(revoked, ["East gallery opened.", "Paid    $23"])
    revoked.capture("04-owner-paid")
    revoked.back("WORKS")
    manual_after = snapshot(revoked)
    assert manual_after["expenses"] - manual_before["expenses"] == PRICE
    assert manual_before["house"] - manual_after["house"] == PRICE
    assert manual_after["permit"] == E["PERMIT_NONE"]
    assert manual_after["home_pit"]["till"] == manual_before["home_pit"]["till"]
    assert manual_after["home_pit"]["drills"] == manual_before["home_pit"]["drills"] + [[EAST_X, GALLERY_Y]]
    stated(revoked, ["East drill installed"])
    revoked.capture("05-owner-built")
    trace["revoked_owner_development"] = {"before": manual_before, "after": manual_after}
    finish(revoked, trace, "revoked")

    visit.desk()
    visit.nav("SHIFT")
    visit.act("WAIT", 1)
    assert visit.r("expenses") == built["expenses"]
    visit.travel(HOME)
    visit.nav("WORKS", HOME)
    stated(visit, ["East permit completed", "East drill installed"])
    assert visit.find(REVIEW, HOME) is None
    visit.capture("04-completed-works")
    visit.save("05-completed-journal")
    done = snapshot(visit)
    assert done["expenses"] == built["expenses"]
    completed = finish(visit, trace, "trigger", "completed-warrant.sav")

    restored = Visit(folder / "completed", ram=completed, rom=rom)
    restored.resume(done["shift"])
    assert snapshot(restored) == done
    after = run_shift(restored, done)
    assert after["permit"] == E["PERMIT_DONE"]
    assert after["expenses"] == done["expenses"]
    assert after["home_pit"]["drills"] == done["home_pit"]["drills"]
    trace["completion_persistence"] = {"reloaded": done, "after_one_shift": after}
    finish(restored, trace, "completed")
    (folder / "trace.json").write_text(json.dumps(trace, separators=(",", ":")) + "\n")
    print(f"PASS shift {built['shift']}: one remote ${PRICE} build, revoked control, save and reload")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="new folder for screenshots, journals and trace")
    parser.add_argument("--rom", type=Path, default=ROM, help="trial ROM with adjacent NOI symbols")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    exercise(args.output, args.rom.resolve())


if __name__ == "__main__":
    main()
