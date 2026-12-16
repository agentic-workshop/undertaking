#!/usr/bin/env python3
"""Follow the guide's first training exercise on untouched practice file 03."""
from argparse import ArgumentParser
from pathlib import Path
import json
import runpy

module = runpy.run_path(str(Path(__file__).with_name("replay.py")))
discipline, recruiting = module["DISCIPLINE"], module["RECRUITING"]
digest = module["DIGEST"]


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    source = module["SOURCE"]
    journal = source.read_bytes()
    report = dict(rom_sha256=digest(rom.read_bytes()), source=source.name,
                  source_sha256=digest(journal), inputs=[], captures={}, returns={}, purchases=[])
    game = module["DisciplineReplay"](args.out, journal, rom, report)
    try:
        game.load()
        before = game.account()
        game.science()
        game.witness("service")
        game.buy(recruiting, 1)
        mid = game.account()
        game.buy(discipline, 1)
        end = game.account()
        game.witness("new-skills")
        assert [d["cash"] for d in (before, mid, end)] == [39, 27, 10]
        assert before["journal_sha256"] == end["journal_sha256"]
        assert end["ranks"][discipline] == end["ranks"][recruiting] == 1
        assert before["turn"] == end["turn"] == 16
        assert end["quarter"] == before["quarter"] + 2
        report.update(opening=before, after_recruiting=mid, after_discipline=end)
    finally:
        game.p.stop(save=False)
    assert source.read_bytes() == journal
    report["verdict"] = "pass"
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
