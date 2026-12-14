#!/usr/bin/env python3
"""Cold-boot each journal twice and take the advertised cartridge decision."""
import argparse
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from play_city import CHAPEL, CITY, E, ROM, TONIC, City, Run, digest


def verify_visits(folder, rom, tmp):
    proof = json.loads((folder / "proof.json").read_text())
    assert proof["rom_sha256"] == digest(rom)
    want = proof["rules"]
    for name, visit in proof["saved_visits"].items():
        path = folder / f"{name}.sav"
        assert visit["sha256"] == digest(path)
        for attempt in range(2):
            # Supply the opposite preferred terms. Native v6 must skip signing.
            game = Run(tmp / name / str(attempt), ram=path.read_bytes(),
                       rom=rom, rules=want ^ 31)
            game.key("a", "RESUME")
            game.pick("OP_LOAD")
            assert game.page != "TERMS" and game.r("trial_rules") == want, game.dump()
            for key in ("cash", "clock", "shift", "where"):
                field = "turn" if key == "shift" else key
                assert game.r(field) == visit[key], (name, key, game.dump())
            assert len(City.held(game)) == visit["deeds"]
            if name == "fourth-block":
                assert game.r("where") == CITY
                game.here()
                game.point(visit["cell"], True)
                game.key("a", "BLOCK")
                game.pick(E["OP_REVIEW"] + E["ACT_BLOCK"], visit["cell"], "CONFIRM")
                assert f'${visit["price"]}' in game.lines()[8], game.dump()
                if attempt:
                    game.pick("OP_ACCEPT")
                    assert len(City.held(game)) == visit["deeds"] + 1
                else:
                    game.back("BLOCK")
                    assert len(City.held(game)) == visit["deeds"]
            elif name == "repeat-chapel":
                assert game.r("where") == CHAPEL
                game.here()
                game.check("CHAPEL")
                if attempt:
                    game.act("WARD")
                    assert game.r("inventory", TONIC) == visit["tonics"] - visit["price"]
                    assert game.r("clock") == visit["clock"] + 5
                else:
                    assert game.r("inventory", TONIC) == visit["tonics"]
            elif name == "before-ascent":
                assert game.r("victory")
                game.finale(E["SEALED"], lose=not attempt)
                assert game.r("ending") == (E["SEALED"] if attempt else E["DEVOURED"])
            game.p.stop(save=False)
        print(folder, name, visit["shift"], "cold-loaded twice through cartridge controls")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("evidence", type=Path)
    parser.add_argument("--rom", type=Path, default=ROM)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="undertaking-city-visits-") as directory:
        verify_visits(args.evidence, args.rom.resolve(), Path(directory))
