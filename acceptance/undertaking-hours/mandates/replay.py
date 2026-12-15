#!/usr/bin/env python3
"""Sign one legal work order on the native LCD through the game controls."""
import argparse
import json
import os
import sys
from pathlib import Path

MINE = Path(__file__).resolve().parents[3] / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"

from playtest import E, ROM, Run, digest


def replay(folder):
    run = Run(folder)
    try:
        run.launch(note=1)
        for _ in range(3):
            if run.r("cash") >= 20:
                break
            run.act("WAIT", 1)
        run.nav("WORKS", 0)
        run.nav("PLANS", 0)
        run.capture("plans")
        run.nav("CREWS", 0)
        run.act("CREW", 48)
        run.back("PLANS")
        code = E["OP_REVIEW"] + E["ACT_LOCAL_BUILD"]
        run.pick(code, 0, "CONFIRM")
        run.capture("direct-survey")
        before = run.r("cash")
        expenses = run.r("expenses")
        run.back("PLANS")
        assert run.r("cash") == before
        run.pick(code, 0, "CONFIRM")
        run.pick("OP_ACCEPT", target="NEWS")
        run.capture("paid-instruction")
        run.nav("ORDERS", 0)
        run.capture("work-orders")
        paid = run.r("act_cost")
        assert paid > 0 and run.r("cash") == before - paid
        assert run.r("expenses") == expenses + paid
        assert run.r("active") == 0
    finally:
        result, _ = run.stop()
    result["rom_sha256"] = digest(ROM)
    (folder / "results.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"Hours native work order replay passed in {result['frames']} frames")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    replay(parser.parse_args().folder)
