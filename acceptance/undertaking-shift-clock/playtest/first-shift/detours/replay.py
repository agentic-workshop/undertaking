#!/usr/bin/env python3
"""Recapture the fuel recovery and Dove Relay detours from signed 51A7 journals."""

import argparse
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from driver import E, TABLE, journal_records
from route import Town


class Detour(Town):
    def mark(self, name):
        # The shared controller closes tutorial cards in the normal way.
        if not name.startswith("quill-"):
            super().mark(name)

    def resume_at_nine_bells(self, shift):
        self.key("a", "RESUME")
        self.choose("Resume the House", "MINE")
        assert self.r("seed") == 0x51A7 and self.r("turn") == shift
        assert self.r("where") == E["HOME_PIT"] and self.r("tutor", 0) == 1

    def cue(self, *phrases):
        text = " ".join(" ".join(self.lines()).split())
        assert all(phrase in text for phrase in phrases), self.dump()

    def recovery(self):
        self.resume_at_nine_bells(7)
        self.choose("Take command", "field")
        cold = self.until(lambda state: not state.mine["power"], 350)
        assert all(cold.machine(x, 8)["hp"] == 12 for x in (7, 12))
        self.key("b", "MINE")
        self.choose("Hands, rigs and coal", "CREWS")
        self.choose("Fuel locker", "SUPPLY")
        self.cue("Bunker empty. Boilers cold.")
        self.mark("bunker-empty")
        dry = self.checkpoints["bunker-empty"]
        assert dry["coal"] == dry["steam"] == 0 and dry["ore_beneath_rig"] > 0

        self.choose("Buy coal x4", "CONFIRM")
        quote = [line for line in self.lines() if line]
        bill = self.r("cash")
        self.choose("Sign", "NEWS")
        receipt = [line for line in self.lines() if line]
        assert bill - self.r("cash") == 12, self.dump()
        self.key("b", "SUPPLY")
        self.key("b", "CREWS")
        self.key("b", "MINE")
        self.choose("Take command", "field")
        self.until(lambda state: state.mine["power"] > 0, 100)
        self.mark("steam-back")
        lit = self.checkpoints["steam-back"]
        # The field archives the updated bunker count when the player leaves.
        lit["reserve_at_last_archive"] = lit.pop("coal")
        lit["coal_burned_at_last_archive"] = lit.pop("coal_burned")
        hud = self.lens.read_hud()
        assert lit["steam"] == 8 and hud[1][0].startswith("8/"), (lit, hud)
        self.key("b", "MINE")
        self.choose("Hands, rigs and coal", "CREWS")
        self.choose("Fuel locker", "SUPPLY")
        crew = self.hours_base + TABLE["Hours"]["crew"][0]
        reserve = self.read("HoursCrew", crew, "bunker")
        assert reserve == 3, self.dump()
        return {"quote": quote, "receipt": receipt, "relit_hud": hud, "reserve_after_lighting": reserve}

    def ferry(self):
        self.resume_at_nine_bells(4)
        self.choose("Regional map", "WORLD")
        self.key("left", "WORLD")
        self.key("up", "WORLD")
        assert self.r("focus") == self.r("posts", E["RELAY"])
        self.key("a", "RIDE")
        self.cue("Trip 1 shift")
        self.choose("Set out", "LAND")
        assert self.r("where") == E["RELAY"]
        self.case("The Six Coats", 0)
        self.choose("Take Corda's crossing", "CONFIRM")
        self.cue("Dove Relay", "Due $2", "Ready to sign")
        self.mark("corda-quote")
        self.choose("Sign", "NEWS")
        self.cue("First testimony")
        receipt = [line for line in self.lines() if line]
        assert (self.r("turn"), self.credit("quarter"), self.r("cash")) == (5, 1, 29)
        self.choose("Return to the file", "CASE")
        self.choose("Salt the ticket stubs", "CONFIRM")
        self.cue("Iron Depot", "Due $3", "Salt")
        self.mark("coats-next-clue")
        assert self.r("inventory", E["SALT"]) == 0
        return {"receipt": receipt}


def digest(data):
    return sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--checkpoints", type=Path, required=True, help="Primary replay's checkpoints directory")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    report = {"rom": digest(args.rom.read_bytes()), "symbols": digest(args.rom.with_suffix(".noi").read_bytes()),
              "pyboy": version("pyboy"), "detours": {}}
    for method, folder, source, shift, page in (
        ("recovery", "fourth/recovery", "back-from-town", 7, 64),
        ("ferry", "third/ferry", "four-ore-sold", 4, 46),
    ):
        battery = (args.checkpoints / (source + ".sav")).read_bytes()
        assert len(battery) == 8192 and max(r["turn"] for r in journal_records(battery)) == shift
        game = Detour(args.out / "training" / folder, args.rom, battery)
        try:
            observed = getattr(game, method)()
            report["detours"][folder] = {
                "guide_page": page, "source": source + ".sav", "source_sha256": digest(battery),
                "hold_frames": 4, "pad": game.buttons, "frames": game.checkpoints, **observed,
            }
        finally:
            game.p.stop(save=False)
    (args.out / "observed.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS both detours and all four manual frames")


if __name__ == "__main__":
    main()
