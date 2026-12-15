"""Verify the local playtest journal against the cartridge, the route archive and the acceptance records."""

import gzip
import json
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
COMPANION = HERE.parent
HOURS = COMPANION.parent
sys.path.insert(0, str(COMPANION))
from edition import CARTRIDGE, FIELD_BOOK, ROOT, archive, build
from kit import JOURNAL, PLAY, RELEASE, render_kit, verify

# These paths are also the output layout of the documented replay commands.
RUN_FILES = {
    "visits.json": "fieldbook/browser.json",
    "touch.json": "touch/report.json",
    "parents.json": "journey-books/verification.json",
    "takeover.json": "journey-altered/altered.json",
    "decisions.json": "decisions/decision-check.json",
    "sources.json": "journey-sources/sources.json",
    "changed.sav": "journey-altered/new.sav",
    "one-pane.png": "journey-altered/sale.png",
    "two-panes.png": "journey-altered/two.png",
    "reopened.png": "journey-altered/native/new-glass.png",
    "fourth-wave.png": "journey-altered/take.png",
}
SCREENS = "screens.json.gz"


def sha(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def collect(folder):
    """Package the last observation of each case, without log paths or temp files."""
    packed = {name: (folder / path).read_bytes() for name, path in RUN_FILES.items()}
    observed = {}
    for path in sorted((folder / "jump-every").glob("shard-*.jsonl")):
        seen = set()
        for raw in path.read_bytes().splitlines():
            item = json.loads(raw)
            name = item["slug"]
            if name in observed and name not in seen:
                raise ValueError(f"Overlapping shards at {name}")
            seen.add(name)
            observed[name] = item
    raw = json.dumps(observed, sort_keys=True, separators=(",", ":")).encode()
    packed[SCREENS] = gzip.compress(raw, mtime=0)
    return packed


def controls(field, touch, field_sha):
    first = read(HOURS / "fieldbook/visits.json")
    build.require(
        field == {**first, "fieldbook_sha256": field_sha},
        "First edition save or field screen changed",
    )
    build.require(
        touch["verdict"] == "pass"
        and touch["storage_untouched"]
        and touch["rom_sha256"] == CARTRIDGE
        and touch["offline"]
        and touch["before"]["sha256"] == FIELD_BOOK
        and touch["after"]["sha256"] == field_sha,
        "Wrong field book or storage side effect",
    )
    digest = field["visits"][touch["visit"]]["initial_sha256"]
    build.require(
        touch["journal_export_sha256"] == digest,
        "Touch export differs from the field book",
    )

    def modes(configs):
        return {
            (c["mobile"], c["single_process"], c["width"], c["height"]) for c in configs
        }

    cases = touch["after"]["configurations"]
    build.require(
        len(cases) == len(modes(cases)) == 12
        and modes(cases) == modes(touch["before"]["configurations"]),
        "Incomplete touch comparison",
    )
    for config in cases:
        taps = config["taps"]
        names = [test["button"] for test in taps]
        build.require(
            names
            == [
                "files",
                "export",
                "close",
                "scale",
                "scale",
                "pause",
                "paused",
                "sound",
                "sound",
            ],
            "Missing touch action",
        )
        for test in taps:
            build.require(
                test["clicks"].count(test["button"]) == 1, "Missed or duplicated tap"
            )
    pairs = [c["input_regression"] for c in cases if "input_regression" in c]
    build.require(
        pairs
        and all(t["simultaneous_touch_held_and_released"] == ["A", "B"] for t in pairs),
        "Missing chord",
    )
    print(
        f"16 guided visits, {len(cases)} touch environments, {len(pairs)} simultaneous pad checks"
    )


def screens(items, journal_sha, native, traces):
    tested = json.loads(gzip.decompress(items[SCREENS]))
    source = sha((HERE / "verify_frames.py").read_bytes())
    expected = {
        f"{route}/{key}": result
        for route, entry in native.items()
        for key, result in entry["lcd"].items()
    }
    build.require(
        len(expected) == 1017 and tested.keys() == expected.keys(),
        "Missing or extra screen",
    )
    frames = 0
    for name, match in expected.items():
        trial = tested[name]
        route, capture = name.split("/")
        shot = traces[route]["captures"][capture]
        build.require(
            trial["verdict"] == "pass"
            and not trial.get("errors")
            and trial["slug"] == name
            and trial["route"] == route
            and trial["capture"] == capture
            and trial["journal_sha256"] == journal_sha
            and trial["checker_sha256"] == source
            and trial["png_sha256"] == shot["sha256"]
            and trial["native_frame"] == match["frame"] == shot["frame"]
            and trial["frame_offset"] == match["frame_offset"]
            and trial["expected_lcd_sha256"]
            == match["rgb555_sha256"]
            == trial["actual_lcd_sha256"],
            name,
        )
        frames += trial["native_frame"] + trial["frame_offset"]
    print(
        f"{len(tested)} full RGB555 screens matched after {frames:,} independent replay frames"
    )


def history(books, decisions, native, traces):
    parents = {trace["parent"] for trace in traces.values()} - {None}
    build.require(
        books["visits"].keys() == parents and len(parents) == 66,
        "Incomplete starting visits",
    )
    for name, report in books["visits"].items():
        route = report["route"]
        build.require(
            traces[route]["parent"] == name
            and report["export_sha256"] == traces[name]["battery_sha256"]
            and report["captures"].keys() == {"ticket", "restored"},
            f"Incorrect export from {name}",
        )
        for key, observation in report["captures"].items():
            build.require(
                observation["lcd_sha256"] == native[route]["lcd"][key]["rgb555_sha256"],
                f"Wrong reloaded LCD in {route} at {key}",
            )
    choices = read(COMPANION / "journal/chronicle-choices.json")
    expected = {
        f"{c[letter]['stage']}/{c[letter]['meet']}": c["parent"]
        for c in choices
        for letter in "ab"
    }
    build.require(
        decisions["matches"].keys() == expected.keys()
        and len(expected) == 22
        and decisions["early_close"]
        and decisions["clean_reopen"]
        and decisions["mismatch_refused"],
        "One or more decision controls failed",
    )
    for name, parent in expected.items():
        route, key = name.split("/")
        match = decisions["matches"][name]
        build.require(
            parent == match["parent"] == traces[route]["parent"]
            and match["native"] == native[route]["lcd"][key]["rgb555_sha256"],
            name,
        )
    print(
        f"{len(parents)} isolated saves, {len(expected)} live choices, mismatch and cancellation checks passed"
    )


def reference_check(sources):
    build.require(
        sources["back_to_screen"]
        and sources["back_to_source"]
        and sources["anchors"]
        and len(sources["source_digests"]) == sources["documents"] == 139,
        "Document navigation",
    )
    for path, digest in sources["source_digests"].items():
        item = (ROOT / path).resolve()
        build.require(
            item.is_relative_to(ROOT) and sha(item.read_bytes()) == digest,
            f"Source changed {path}",
        )
    rows = sources["layouts"]
    build.require(
        {r["width"] for r in rows} == {320, 390, 768, 1440}
        and all(r["read"] == 139 and r["links"] > 0 and not r["errors"] for r in rows),
        "Document layouts",
    )
    print(f"139 offline source documents at {len(rows)} widths")


def outcome(items, report, originals):
    save = items["changed.sav"]
    prior = originals["market-visit/book.sav"]
    records = archive.journal_records(save, "changed")
    before = archive.journal_records(prior, "market-visit")
    state = report["state"]
    build.require(
        sha(save) == report["save"]
        and len(records) == 2
        and records != before
        and {x["sha256"] for x in before}.intersection(x["sha256"] for x in records)
        and report["keyboard"]
        and report["touch"]
        and report["reset"]
        and [state[k] for k in ("shift", "quarter", "cash", "glass", "seal_spent")]
        == [20, 1, 46, 2, False],
        "Changed sale or prior valid record was lost",
    )
    print(
        "Changed sale survived export and native reload with $46 and two panes at shift 20 and one quarter"
    )


def inspect_receipts(items, outputs):
    proof = {k: json.loads(v) for k, v in items.items() if k.endswith(".json")}
    journal_sha = sha(outputs[JOURNAL])
    controls(proof["visits.json"], proof["touch.json"], sha(outputs[PLAY]))
    for file in ["parents.json", "decisions.json", "sources.json", "takeover.json"]:
        item = proof[file]
        build.require(
            item["journal_sha256"] == journal_sha
            and not item["network"]
            and not item.get("errors")
            and not item.get("browser_errors"),
            f"Wrong version or browser errors in {file}",
        )
    files, index = archive.verify(HOURS / "journeys/journals.zip")
    native = read(HOURS / "qualification/player/parity11.json")["routes"]
    traces = {name: json.loads(files[f"{name}/trace.json"]) for name in index["stages"]}
    history(proof["parents.json"], proof["decisions.json"], native, traces)
    outcome(items, proof["takeover.json"], files)
    reference_check(proof["sources.json"])
    screens(items, journal_sha, native, traces)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--run",
        type=Path,
        help="Inspect a completed QA run instead of the stored evidence",
    )
    parser.add_argument(
        "--save", type=Path, help="Save verified receipts from --run in a new directory"
    )
    args = parser.parse_args()
    if args.save and (not args.run or args.save.exists()):
        parser.error("--save requires --run and a fresh destination")
    outputs, name, _, _ = render_kit()
    verify(RELEASE, outputs)
    with ZipFile(RELEASE / name) as bundle:
        build.require(
            bundle.testzip() is None and len(bundle.namelist()) == 24,
            "Unreadable journal kit",
        )
        for file in [
            PLAY,
            JOURNAL,
            "undertaking.gbc",
            "Undertaking.html",
            "undertaking.noi",
        ]:
            build.require(
                bundle.read(file) == (RELEASE / file).read_bytes(),
                f"Archive file differs {file}",
            )
    items = (
        collect(args.run)
        if args.run
        else {
            name: (HERE / "evidence" / name).read_bytes()
            for name in [*RUN_FILES, SCREENS]
        }
    )
    inspect_receipts(items, outputs)
    if args.save:
        args.save.mkdir()
        for name, data in items.items():
            (args.save / name).write_bytes(data)
    print(f"Verified the playable journal with {sha(outputs[JOURNAL])}")


if __name__ == "__main__":
    main()
