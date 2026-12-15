"""Resume the prepared wet mine journals and exercise the retail LCD and pad."""
import argparse
import json
import os
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[4]
POSITION = ("page", "ref", "tab", "leaf", "cursor")


def replay(rom, fixtures, output):
    os.environ["UNDERTAKING_HOURS"] = "1"
    mine = ROOT / "mine"
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay")]
    from playtest import E, SIZE, Run, digest

    glossary = (mine / "campaign/hours/glossary.h").read_text()
    tech_topic = int(re.search(r"HI_TECH_BASE=(\d+)", glossary)[1]) + E["HX_DRAINAGE"]
    home = E["HOME_PIT"]
    cases = (
        ("shallow-ii", True, "[i] Next Drainage III saves $1", None),
        ("shallow-iv", False, "[i] Next Drainage V saves $0", 43),
        ("deep-iv", False, "[i] Next Drainage V saves $3", 75),
        ("deep-v", False, "[i] Drainage V in force  $0 more", 72),
    )
    results = {}
    for name, job, expected, total in cases:
        save = fixtures / (name + ".sav")
        run = Run(output / name, ram=save.read_bytes(), rom=rom)
        try:
            run.resume(0)
            run.check("MINE")
            run.nav("WORKS", home)
            run.nav("PLANS", home)
            code = E["ACT_LOCAL_BUILD"] if job else E["ACT_PLAN"]
            arg = home if job else (home << 4) | E["HP_YIELD"]
            run.highlight(E["OP_REVIEW"] + code, arg)
            plans = tuple(run.u(field) for field in POSITION)
            realm = run.s["_realm"]
            before = bytes(run.m[2, realm:realm + SIZE["Realm"]])
            run.key("a", "CONFIRM")
            assert expected in run.lines(), run.dump()
            if total is not None:
                assert f"Whole survey  ${total}" in run.lines(), run.dump()
            run.highlight("PG_MANUAL", tech_topic)
            quote = tuple(run.u(field) for field in POSITION)
            run.capture("quote")
            run.key("a", "MANUAL")
            assert run.u("ref") == tech_topic, run.dump()
            run.capture("drainage")
            run.back("CONFIRM")
            assert tuple(run.u(field) for field in POSITION) == quote, run.dump()
            assert run.u("code") == code and run.u("arg") == arg, run.dump()
            run.capture("quote-restored")
            assert run.captures["quote"]["sha256"] == run.captures["quote-restored"]["sha256"]
            run.back("PLANS")
            assert tuple(run.u(field) for field in POSITION) == plans, run.dump()
            assert bytes(run.m[2, realm:realm + SIZE["Realm"]]) == before
            cash = run.r("cash")
            charge = 2 if job else 0
            run.key("a", "CONFIRM")
            run.pick("OP_ACCEPT", target="NEWS")
            assert run.r("act_cost") == charge and run.r("cash") == cash - charge, run.dump()
            results[name] = dict(estimate=expected, total=total, save_sha256=digest(save),
                                 signed_charge=charge, captures=run.captures, min_sp=hex(run.min_sp))
        finally:
            run.p.stop(save=False)
    report = dict(rom_sha256=digest(rom), cases=results)
    (output / "replay.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{len(results)} native tickets, exact Manual and plan focus, pixel-identical quote returns")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rom", type=Path)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    replay(args.rom.resolve(), args.fixtures.resolve(), args.output.resolve())
