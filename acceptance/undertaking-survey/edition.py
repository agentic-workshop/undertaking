"""Assemble or check the Surveyors release. Verification is offline."""
from argparse import ArgumentParser
from pathlib import Path
from shutil import copyfile, copytree
from struct import unpack
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "undertaking-bell"))
from release import (RELEASE as BELL, ROOT, VISITS, archive, digest, read, sums)
from verify import verify

ROM = "ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68"
RELEASE = HERE / "release" / ROM[:8]
SUITES = ("route", "approach")


def pictures(folder, branch):
    tape = branch["replay"]
    assert tape["pad"] and tape["sampled_stack_margin"] > 0
    assert tape["sampled_sprites"] <= 40 and tape["sampled_sprites_per_line"] <= 10
    for key, entry in tape["captures"].items():
        path = folder / (key + ".png")
        assert digest(path) == entry["sha256"]
        assert unpack(">II", path.read_bytes()[16:24]) == (160, 144)
    return len(tape["captures"])


def surveys(dest):
    checks = dest / "checks"
    run = read(checks / "qualification.json")
    album = read(checks / "album-qa.json")
    for slug in VISITS:
        name = "visits/journals/" + slug + ".sav"
        assert digest(BELL / name) == digest(dest / name)
    captures = 0
    for suite, first, second in [("route", "bridge", "loop"), ("approach", "route", "reload")]:
        base = checks / suite
        record = base / (suite + ".json")
        assert digest(record) == run["suites"][suite]["sha256"]
        trial = read(record)
        assert trial["rom_sha256"] == ROM and trial["symbols_sha256"] == run["symbols_sha256"]
        assert trial[first]["loaded_sha256"] == digest(ROOT / trial["source"])
        assert trial[second]["loaded_sha256"] == trial[first]["saved_sha256"] == digest(base / first / "journal.sav")
        assert album["reach"][suite] == 16
        for branch in (first, second):
            captures += pictures(base / branch, trial[branch])
        if suite == "route":
            assert trial["route"] == [5, 4, 10, 8]
            assert trial[first]["opened"]["edges"] == [49, 53]
            assert trial[first]["saved"]["edges"] == trial[second]["after"]["edges"] == [14, 49, 53]
            assert trial[first]["saved"]["cash"] == 22
            assert trial[second]["after"]["cash"] == 21
            assert len(trial[first]["replay"]["captures"]["proposed-first"]["lantern"]) == 32
        else:
            assert [item["cost"] for item in trial[first]["purchases"]] == [11, 9, 11]
            assert trial[first]["saved"]["lots"] == [16, 26, 27, 28, 30]
            assert trial[first]["saved"]["support"][0] == 3
    short = checks / "quick"
    paths = read(short / "directions.json")
    assert paths["rom_sha256"] == ROM
    for name, screen, count in (("junction", "comparison", 12), ("lamps", "approach", 14)):
        assert paths[name]["loaded_sha256"] == digest(dest / "visits/journals" / (name + ".sav"))
        pictures(short / name, paths[name])
        tape = paths[name]["replay"]
        frame = tape["captures"][screen]["frame"]
        assert sum(f < frame for f, key in tape["pad"]) == count
    sweeps = (checks / "exhaustive.txt").read_text()
    assert "29130176 goals" in sweeps and "1342730 route checks" in sweeps
    print("PASS", captures, "survey captures, both shortcuts and all seven previous journals")


def field_checks(dest):
    worker = read(HERE / "worker/browser.json")
    site = read(HERE / "site.json")
    assert worker["rom_sha256"] == site["rom_sha256"] == ROM
    assert worker["html_sha256"] == site["html_sha256"] == read(dest / "checks/kit.json")["files"]["Undertaking.html"]
    assert not any(worker[k] for k in ("blocked", "errors", "external_requests"))
    for branch, n in (("junction", 6), ("lamps", 5)):
        assert worker[branch]["journal"] == digest(dest / "visits/journals" / (branch+".sav"))
        assert len(worker[branch]["rgb555"]) == n
    folder = HERE / "stress" / ROM[:8]
    test = read(folder / "stress.json")
    assert test["rom_sha256"] == ROM and test["symbols_sha256"] == digest(dest / "undertaking.noi")
    assert pictures(folder, {"replay": test["run"]}) == 18
    lot = test["auction"]
    assert (lot["candidates"], lot["minimum"], lot["next_price"], lot["direct"]) == (100, 13, 16, 73)
    assert sorted(test["route"]) == list(range(20))
    assert sum(t["button"] == "a+b" for t in test["timings"]) == 76
    film = HERE / "film" / ROM[:8]
    proof = read(film / "colour-check.json")
    manifest = film / "the-surveyors.json"
    assert digest(manifest) == proof["manifest_sha256"]
    assert proof["rom_sha256"] == read(manifest)["rom_sha256"] == ROM
    assert proof["mp4_sha256"] == read(manifest)["mp4_sha256"] == digest(film / "the-surveyors.mp4")
    assert proof["frames"] == 1428 and proof["max_frame_mae"] < 2
    print("PASS local worker, 100 quotes, 76 changes of scale and walkthrough")


def main():
    p = ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=RELEASE)
    p.add_argument("--sources", action="store_true")
    p.add_argument("--site", type=Path)
    p.add_argument("--freeze", action="store_true")
    inputs = ("build", "compare", "log", "kit", "continuity", "visits", "quick", "exhaustive")
    for key in inputs:
        p.add_argument("--" + key, type=Path)
    args = p.parse_args()
    if args.freeze:
        if not all(getattr(args, k) for k in inputs):
            p.error("Freezing needs " + ", ".join("--"+k for k in inputs))
        archive(args, ROM, SUITES)
        checks = args.out / "checks"
        copyfile(args.exhaustive, checks / "exhaustive.txt")
        copytree(args.quick, checks / "quick")
        (args.out / "SHA256SUMS").write_text(sums(args.out))
    verify(args.out, args.sources, args.site, ROM, SUITES)
    surveys(args.out)
    field_checks(args.out)


if __name__ == "__main__":
    main()
