#!/usr/bin/env python3
"""Replay the Greyfriar rescue and its unattended control with the native pad."""
import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
os.environ["UNDERTAKING_TRIAL"] = "1"
sys.path.insert(0, str(ROOT / "mine/campaign"))

from playtest import E, ROM, Run, digest  # noqa: E402

HOME, CITY = E["HOME_PIT"], E["CITY"]
SEED, NOTE, SHAW = 0x66D5, 2, 1
PARTING, WARNING, DEATH, DEATH_POST, END = 6, 30, 32, 34, 48
SIGNED = "East permit signed   $23"
WARRANT = E["OP_REVIEW"] + E["ACT_WARRANT"]


class Visit(Run):
    def capture(self, name):
        # Only keep the proof frames requested below.
        pass

    def witness(self, name):
        super().capture(name)

    def shows(self, *phrases):
        for phrase in phrases:
            assert any(phrase in line for line in self.lines()), (phrase, self.dump())

    def snapshot(self):
        return {
            **{key: self.r(key) for key in ("turn", "where", "cash", "expenses", "extracted")},
            "permit": self.r("trial_permit", HOME),
            "vital": self.agent(SHAW - 1, "dead"),
            "posted_officer": self.lease(HOME, "officer"),
            "fault": self.lease(HOME, "fault"),
            "fault_age": self.lease(HOME, "since"),
            "mail_in": self.lease(HOME, "due"),
            "known": {key: self.lease(HOME, key, "known")
                      for key in ("tick", "fault", "strength", "incident", "officer")},
        }

    def wait_until(self, end):
        self.desk()
        self.nav("SHIFT")
        while self.r("turn") < end:
            self.act("WAIT", 1)
        assert self.r("turn") == end

    def home_report(self):
        self.desk()
        self.nav("TITLES")
        self.nav("REPORT", HOME)
        self.leaf(1)


def finish(visit, traces, save_path=None):
    state = visit.snapshot()
    replay, battery = visit.stop()
    assert len(battery) == 8192
    if save_path:
        assert any(record["version"] == 6 and record["turn"] == state["turn"]
                   for record in replay["journal_records"])
        save_path.write_bytes(battery)
    traces[visit.out.name] = {
        key: replay[key] for key in ("pad", "hold_frames", "captures", "journal_records")
    }
    return battery


def prepare(out, rom, traces, states):
    visit = Visit(out / "departure", rom=rom, rules=E["T_ALL"])
    visit.launch(note=NOTE, seed=SEED)
    visit.nav("WORKS", HOME)
    visit.act("WITHDRAW", HOME)
    visit.wait_until(PARTING)
    assert visit.r("cash") >= visit.agent(0, "cost") + 12 + 23 + 12
    visit.recruit(0, HOME)
    visit.here()
    visit.nav("WORKS", HOME)
    visit.nav("UPKEEP", HOME)
    visit.act("GUARD", HOME)
    visit.back("WORKS")
    visit.pick(WARRANT, HOME, "CONFIRM")
    visit.witness("01-survey")
    visit.pick("OP_ACCEPT", target="WORKS")
    assert visit.r("trial_permit", HOME) == SHAW
    visit.travel(CITY)
    assert visit.r("turn") == 7

    visit.wait_until(27)
    states["fault_begins"] = visit.snapshot()
    assert visit.lease(HOME, "fault") == E["BELT"]
    visit.wait_until(WARNING - 1)
    assert visit.find("PG_REPORT", HOME) is None
    visit.desk()
    assert all("Steward at risk" not in line for line in visit.lines())
    states["fault_in_transit"] = visit.snapshot()
    assert states["fault_in_transit"]["known"]["fault"] == E["CLEAR"]
    visit.witness("02-fault-in-transit")

    visit.wait_until(WARNING)
    visit.desk()
    visit.shows("Steward at risk")
    visit.witness("03-warning")
    visit.nav("SHIFT")
    visit.shows("At risk   Greyfriar")
    visit.witness("04-direct-report")
    visit.nav("REPORT", HOME)
    visit.shows("Report   28", "Severity   5")
    visit.witness("05-dated-report")
    visit.leaf(1)
    visit.shows(SIGNED, "Steward at risk. Ride now.", "On file    Inez Shaw")
    states["warning"] = visit.snapshot()
    assert states["warning"]["vital"] == E["ALIVE"]
    visit.save()
    assert visit.snapshot() == states["warning"]
    return finish(visit, traces, out / "warning.sav")


def restore(out, name, rom, battery, expected):
    visit = Visit(out / name, rom=rom, ram=battery, rules=E["T_ALL"])
    visit.resume(WARNING)
    assert visit.r("trial_rules") == E["T_ALL"] and visit.r("seed") == SEED
    assert visit.snapshot() == expected
    return visit


def rescue(visit, states):
    visit.desk()
    visit.nav("SHIFT")
    visit.nav("REPORT", HOME)
    visit.leaf(1)
    visit.shows("Steward at risk. Ride now.")
    visit.witness("01-ride-now")
    visit.pick("OP_ATLAS", HOME, "WORLD")
    assert visit.r("focus") == visit.r("posts", HOME)
    visit.key("a", "RIDE")
    visit.shows("Trip   1 shift", "Arrive 31")
    visit.witness("02-one-shift-ride")
    visit.act("TRAVEL", visit.r("posts", HOME))
    assert visit.r("turn") == 31 and visit.r("where") == HOME
    visit.nav("WORKS", HOME)
    visit.nav("UPKEEP", HOME)
    visit.shows("Severity   5", "Restore service    $13")
    visit.witness("03-local-service")

    before = visit.snapshot()
    assert before["fault_age"] == 4 and before["vital"] == E["ALIVE"]
    visit.act("REPAIR", HOME)
    repaired = visit.snapshot()
    assert repaired["expenses"] - before["expenses"] == 13
    assert before["cash"] - repaired["cash"] == 13
    assert repaired["turn"] == 31 and repaired["fault"] == E["CLEAR"]
    assert repaired["vital"] == E["ALIVE"] and repaired["posted_officer"] == repaired["permit"] == SHAW
    visit.shows("Open")
    assert visit.find(E["OP_ACTION"] + E["ACT_REPAIR"], HOME) is None
    visit.witness("04-service-restored")
    states["before_service"], states["after_service"] = before, repaired

    visit.wait_until(DEATH)
    states["rescue_shift_32"] = visit.snapshot()
    assert states["rescue_shift_32"]["vital"] == E["ALIVE"]
    visit.wait_until(DEATH_POST)
    visit.home_report()
    visit.shows("East permit paid   $23", "On file    Inez Shaw")
    visit.witness("05-permit-executed")
    states["rescue_shift_34"] = visit.snapshot()
    assert states["rescue_shift_34"]["permit"] == E["PERMIT_DONE"]
    assert states["rescue_shift_34"]["expenses"] - repaired["expenses"] == 23
    visit.wait_until(END)
    visit.home_report()
    visit.shows("On file    Inez Shaw")
    states["rescue_shift_48"] = visit.snapshot()
    assert states["rescue_shift_48"]["vital"] == E["ALIVE"]
    visit.witness("06-steward-survives")


def unattended(visit, states):
    visit.wait_until(DEATH - 1)
    assert visit.agent(0, "dead") == E["ALIVE"]
    for turn in (DEATH, DEATH + 1):
        visit.wait_until(turn)
        visit.shows("At risk   Greyfriar")
        assert visit.agent(0, "dead") == E["UNREPORTED"]
        assert visit.r("trial_permit", HOME) == SHAW
        assert visit.lease(HOME, "officer", "known") == SHAW
        assert visit.lease(HOME, "incident", "known") != E["EV_KILLED"]
        visit.nav("REPORT", HOME)
        visit.leaf(1)
        visit.shows(SIGNED, "On file    Inez Shaw", "Steward at risk. Ride now.")
        states[f"control_shift_{turn}"] = visit.snapshot()
        if turn == DEATH:
            visit.witness("01-loss-in-transit")

    visit.wait_until(DEATH_POST)
    assert visit.find("PG_REPORT", HOME) is None
    visit.home_report()
    visit.shows("East permit needs review.")
    assert all("Steward at risk" not in line for line in visit.lines())
    visit.witness("02-permit-needs-review")
    states["control_shift_34"] = visit.snapshot()
    assert states["control_shift_34"]["vital"] == E["DEAD"]
    assert states["control_shift_34"]["known"]["incident"] == E["EV_KILLED"]
    assert states["control_shift_34"]["permit"] == E["PERMIT_REVIEW"]
    visit.nav("LETTERS")
    visit.shows("Killed", "Greyfriar   Inez Shaw")
    visit.witness("03-delivered-loss")
    visit.wait_until(END)
    states["control_shift_48"] = visit.snapshot()
    assert states["control_shift_48"]["vital"] == E["DEAD"]
    assert states["control_shift_48"]["permit"] == E["PERMIT_REVIEW"]


def exercise(out, rom, witness):
    states, traces = {}, {}
    tracked = witness.read_bytes() if witness else None
    battery = prepare(out, rom, traces, states)
    if tracked is not None:
        assert tracked == battery, "Warning save disagrees with the native opening"
        battery = tracked
    for name, continuation in (("rescue", rescue), ("control", unattended)):
        visit = restore(out, name, rom, battery, states["warning"])
        continuation(visit, states)
        finish(visit, traces)
    assert states["rescue_shift_48"]["extracted"] > states["control_shift_48"]["extracted"]
    proof = {"rom_sha256": digest(rom), "seed": f"{SEED:04X}", "rules": E["T_ALL"],
             "warning_save_sha256": digest(out / "warning.sav"), "states": states,
             "replays": traces}
    (out / "proof.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("Greyfriar rescue and unattended control passed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--witness", type=Path,
                        help="Compare the new cartridge save with a previously captured save")
    args = parser.parse_args()
    exercise(args.output, args.rom, args.witness)


if __name__ == "__main__":
    main()
