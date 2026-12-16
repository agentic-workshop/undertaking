#!/usr/bin/env python3
"""Build a reproducible play kit and compact qualification archive from passing evidence."""
import json
import stat
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path, PurePosixPath
from runpy import run_path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from source import ROOT, TARGETS, source_paths

HERE = Path(__file__).resolve().parent
GUIDE = "Undertaking-Power-Menu"


def checked(blob, expected):
    actual = sha256(blob).hexdigest()
    if actual != expected:
        raise ValueError(f"Digest mismatch: expected {expected}, got {actual}")
    return blob


def manifest(blobs):
    return "".join(f"{sha256(v).hexdigest()}  {k}\n" for k, v in sorted(blobs.items())).encode()


def dump(record):
    return (json.dumps(record, indent=2, ensure_ascii=False) + "\n").encode()


def archive(path, top, blobs):
    files = {**blobs, "SHA256SUMS": manifest(blobs)}
    with ZipFile(path, "w") as out:
        for name, data in sorted(files.items()):
            p = PurePosixPath(name)
            if p.is_absolute() or ".." in p.parts or str(p) != name or "\\" in name:
                raise ValueError(f"Unsafe archive path {name}")
            if name.endswith((".json", ".log", ".txt")) and (b"/Users/" in data or b"/private/tmp/" in data):
                raise ValueError(f"Machine-specific path in {name}")
            member = ZipInfo(f"{top}/{name}", date_time=(1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = (stat.S_IFREG | 0o644) << 16
            out.writestr(member, data, ZIP_DEFLATED, compresslevel=9)
    with ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist()) == len(files)
        for name, data in files.items():
            assert z.read(f"{top}/{name}") == data
        assert z.read(f"{top}/SHA256SUMS") == manifest(blobs)


def inspect_source(path):
    # Verify the working sources still match the inputs from the independent rebuild.
    files = {s: (ROOT / s).read_bytes() for s in source_paths(ROOT)}
    files["README.md"] = (HERE / "source.md").read_bytes()
    with ZipFile(path) as z:
        assert z.testzip() is None and sorted(z.namelist()) == sorted([*files, "SHA256SUMS"])
        assert z.read("SHA256SUMS") == manifest(files)
        for name, data in files.items():
            assert z.read(name) == data, name
    return len(files)


def summary(suites, cartridge, guide, build):
    sweep = {}
    for layout in ("quarter", "half", "full"):
        r = suites["sweep-" + layout]
        assert not r["faults"] and not r["pending"] and all(not f["faults"] for f in r["forms"])
        sweep[layout] = {k: len(r[k]) for k in ("states", "edges", "forms", "faults")}
    cases = suites["pacing"]["cases"].values()
    frames = [x["tick_interval_frames"]["max"] for x in cases if x.get("tick_interval_frames")]
    worst = max(suites["camera"]["routes"][s]["directional_response_frames"]["worst"] for s in ("1x", "3x"))
    assert max(frames) <= 24 and worst <= 6
    timed = [r for r in cases if "tick_interval_frames" in r]
    limits = dict(scenarios=len(timed), steady_or_moving=len(frames), max_tick_frames=max(frames),
                  max_directional_frames=worst, peak_oam=max(r["peak_oam"] for r in timed),
                  peak_per_line=max(r["peak_oam_per_line"] for r in timed),
                  matched_camera_ticks=suites["camera"]["comparison"]["matched_ticks"])
    assert limits["peak_oam"] <= 40 and limits["peak_per_line"] <= 10
    encounter = suites["encounter"]["cases"]
    comparisons = {key: {v: row[v] for v in ("died_at", "blocked_ticks", "drill_damage", "ore", "wages")}
                   for key, row in encounter.items() if key.endswith("-1x")}
    return dict(build="undertaking-navigation", revision=4, cartridge=cartridge, verdict="pass",
                scope="Emulator, browser, build and host tests. No physical console qualification.",
                suites=len(suites), checks=sorted(suites), navigation=sweep,
                totals={k: sum(x[k] for x in sweep.values()) for k in sweep["quarter"]},
                reader=suites["reader"]["static"], timing=limits, lcd_pairs=suites["cross"]["captures"],
                cards=len(suites["bestiary"]["native_cards"]), actor_scenes=len(suites["actors"]["scenes"]),
                live_advances=suites["actors"]["live_advances"], staged_encounters=len(encounter),
                trial_ticks_from_contact_setup=comparisons, away_cases=len(suites["away"]["cases"]),
                practice_06_hits=suites["natural"]["capture"]["hits"],
                practice_06_frames=suites["natural"]["capture"]["frames"],
                player_screens=len(suites["player"]["screens"]), practice_saves=len(suites["practice"]["manifest"]),
                guide_pages=guide["pages"], guide_lcd_images=len(guide["frames"]),
                source_inputs=build["archive"]["input_checksums_verified"],
                compiler_warnings=build["build"]["sdcc_warnings"])


def bundle(proof, pdf, out):
    out.mkdir(parents=True, exist_ok=True)
    raw = (proof / "verification.json").read_bytes()
    verified = json.loads(raw)
    required = run_path(str(HERE.parent / "verify.py"))["jobs"](proof)
    assert verified["verdict"] == "pass" and verified["checks"].keys() == required.keys()
    expected = verified["rom_sha256"]
    tag = GUIDE + "-" + expected[:8]
    source = proof / "source"
    rebuild = (source / "build-proof.json").read_bytes()
    build = json.loads(rebuild)
    assert build["verdict"] == "pass" and build["build"]["fresh_extraction"]
    src = source / build["archive"]["name"]
    assert src.name == tag + "-source.zip"
    source_data = checked(src.read_bytes(), build["archive"]["sha256"])
    assert inspect_source(src) == build["archive"]["input_checksums_verified"]
    game = {}
    for name in TARGETS:
        ref = build["outputs"][name]
        assert ref["byte_identical_to_release"]
        game[name] = checked((proof / name).read_bytes(), ref["sha256"])
    for fname, key in (("undertaking.gbc", "rom"), ("undertaking.noi", "symbols"), ("Undertaking.html", "html")):
        checked(game[fname], verified[key + "_sha256"])
    assert len(game["undertaking.gbc"]) == 2097152 and json.loads(game["link.json"])["sram_bytes"] == 8192
    metabytes = pdf.with_suffix(".json").read_bytes()
    manual = json.loads(metabytes)
    assert manual["rom_sha256"] == expected and manual["pages"] == 22
    guide = checked(pdf.read_bytes(), manual["pdf_sha256"])
    reports = {"verification.json": raw, "build-proof.json": rebuild, GUIDE + ".json": metabytes}
    suites = {}
    for name, files in verified["checks"].items():
        assert files
        for rel, hashcode in files.items():
            data = checked((proof / rel).read_bytes(), hashcode)
            reports[rel] = data
            if rel.endswith(".json"):
                row = json.loads(data)
                assert row["rom_sha256"] == expected
                suites.setdefault(name, row)
            else:
                assert rel.endswith(".log") and name.endswith("-host")
                suites[name] = None
    for rel, hashcode in manual["frames"].items():
        reports[rel] = checked((proof / rel).read_bytes(), hashcode)
    for rel in ("undertaking.noi", "link.json"):
        reports[rel] = game[rel]
    for key in ("practice", "player"):
        assert suites[key]["html_sha256"] == verified["html_sha256"] and suites[key]["verdict"] == "pass"
        assert not suites[key]["external_requests"] and not suites[key]["page_errors"]
    saves = {}
    for item in suites["practice"]["manifest"]:
        rel = item["path"]
        assert rel.startswith("Practice/") and item["offline_resume"] == "pass"
        assert item["version"] == 7 and item["resumed_shift"] == item["shift"]
        assert item["prior_storage_unchanged"]
        saves[rel] = checked((proof / "practice" / rel).read_bytes(), item["sha256"])
        assert len(saves[rel]) == 8192 and saves[rel] == (ROOT / item["source"]).read_bytes()
    assert len(saves) == 8
    check_save = saves["Practice/06-Before-the-Fungus.sav"]
    checked(check_save, suites["natural"]["source_save_sha256"])
    assert check_save == (proof / "first-intrusion/before-the-fungus.sav").read_bytes()
    movie = checked((proof / "natural/before-the-fungus.mp4").read_bytes(), suites["natural"]["movie_sha256"])
    gif = checked((proof / "film/encounter.gif").read_bytes(), suites["film"]["gif_sha256"])
    assert len(suites["natural"]["capture"]["hits"]) == 6
    kit = {"START-HERE.txt": (HERE / "START-HERE.txt").read_bytes(), GUIDE + ".pdf": guide,
           "undertaking.gbc": game["undertaking.gbc"], "Undertaking.html": game["Undertaking.html"],
           "Before-the-Fungus.mp4": movie, **saves}
    stats = summary(suites, expected, manual, build)
    reports["summary.json"] = dump(stats)
    reports["encounter/comparison.md"] = (proof / "encounter/comparison.md").read_bytes()
    archive(out / (tag + ".zip"), "Undertaking", kit)
    archive(out / (tag + "-checks.zip"), "Checks", reports)
    loose = {**game, GUIDE + ".pdf": guide, GUIDE + ".json": metabytes, "build-proof.json": rebuild,
             "summary.json": reports["summary.json"], "verification.json": raw, src.name: source_data,
             "Before-the-Fungus.mp4": movie, "Undertaking-Defence.gif": gif}
    for name, data in loose.items():
        (out / name).write_bytes(data)
    for suffix in (".zip", "-checks.zip"):
        loose[tag + suffix] = (out / (tag + suffix)).read_bytes()
    record = dict(build=tag, rom_sha256=expected, kit_files=len(kit) + 1, reports=len(reports) + 1,
                  files={n: dict(bytes=len(data), sha256=sha256(data).hexdigest())
                         for n, data in sorted(loose.items())})
    loose["bundle.json"] = dump(record)
    (out / "bundle.json").write_bytes(loose["bundle.json"])
    (out / "SHA256SUMS").write_bytes(manifest(loose))
    print(f"{tag}   {len(kit) + 1} kit files   {len(suites)} suites   {len(reports) + 1} evidence files")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--proof", type=Path, required=True)
    parser.add_argument("--guide", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    bundle(args.proof, args.guide, args.out)
