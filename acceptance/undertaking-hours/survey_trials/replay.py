#!/usr/bin/env python3
"""Read-only PyBoy evidence for the named standing plan on the LCD."""
import argparse
import json
import os
import sys
from pathlib import Path

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"

from playtest import E, ROM, Run, TABLE, digest


def filed(run, key):
    addr = run.s["_realm"] + TABLE["Realm"]["hours"][0] + TABLE["Hours"]["plan"][0]
    return run.read("HoursPlanData", addr, key)


def run_receipt(run, code, arg, name):
    run.pick(E["OP_REVIEW"] + E["ACT_" + code], arg, "CONFIRM")
    run.capture(name + "-quote")
    run.pick("OP_ACCEPT", target="NEWS")
    run.capture(name + "-receipt")


def replay(folder, rom):
    run = Run(folder, rom=rom)
    try:
        run.launch(note=1)
        for _ in range(5):
            if run.r("cash") >= 36:
                break
            run.act("WAIT", 1)
        assert run.r("cash") >= 36, run.dump()
        run.nav("UPKEEP", 0)
        run.nav("POST", 0)
        run.nav("CANDIDATES", 0)
        run.nav("CANDIDATE", 0)
        run.act("RECRUIT", 0)
        assert run.agent(0, "hired") == 1
        run.back("CANDIDATES")
        run.back("POST")
        run.act("ASSIGN", 1)
        assert run.lease(0, "officer") == 1
        run.back("UPKEEP")
        run.back("MINE")
        run.nav("WORKS", 0)
        run.nav("PLANS", 0)
        run.nav("CREWS", 0)
        run.act("CREW", 48)
        run.back("PLANS")
        expenses = run.r("expenses")
        assert not filed(run, "spent")
        run_receipt(run, "PLAN", 1, "thrift-signature")
        run.nav("ORDERS", 0)
        assert filed(run, "mode") == 1 and filed(run, "officer") == 1
        run.capture("named-order")
        run.back("PLANS")
        run.back("WORKS")
        run.back("MINE")
        run.act("WAIT", 1)
        first = {k: filed(run, k) for k in ("spent", "target_x", "target_y", "result", "work")}
        assert first["spent"] > 0 and run.r("expenses") == expenses + first["spent"]
        run.nav("WORKS", 0)
        run.nav("PLANS", 0)
        run.nav("ORDERS", 0)
        run.capture("work-under-way")
        run_receipt(run, "PLAN", 0, "revocation")
        assert filed(run, "mode") == 0 and filed(run, "result") == 4
        run.back("ORDERS")
        run.back("PLANS")
        run.back("WORKS")
        run.back("MINE")
        run.act("WAIT", 1)
        assert filed(run, "spent") == first["spent"] and filed(run, "result") == 4
        assert run.r("expenses") == expenses + first["spent"]
    finally:
        result, _ = run.stop()
    result["rom_sha256"] = digest(rom)
    result["work_before_revocation"] = first
    (folder / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Hours named plan and revocation passed in {result['frames']} frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    replay(args.folder, args.rom)
