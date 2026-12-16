#!/usr/bin/env python3
"""Bind the playable Build 002 kit to its source rebuild, native tests and browser replays."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from runpy import run_path
import stat
import sys
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parent
sys.path.insert(0, str(PROJECT.parent / "undertaking-edition/release"))
import bundle as legacy

NATIVE_SUMMARIES = {
    "sweep-early", "sweep-staff", "sweep-civic", "pacing", "camera", "encounter",
    "reader", "cross", "bestiary", "actors", "away", "natural", "player", "practice",
}


def read(path):
    return json.loads(path.read_bytes())


def checked(path, expected):
    if sha256(path.read_bytes()).hexdigest() != expected:
        raise ValueError(f"Checksum mismatch for {path}")
    return path


def under(root, rel):
    path = (root / rel).resolve()
    if not path.is_relative_to(root.resolve()) or not path.is_file():
        raise ValueError(f"Expected a file below {root}: {rel}")
    return path


def raw_evidence(path, files):
    """Write and recheck one member at a time. The uncompressed models exceed 400 MB."""
    checks = {}
    with ZipFile(path, "w") as out:
        for name in [*sorted(files), "SHA256SUMS"]:
            key = PurePosixPath(name)
            if key.is_absolute() or ".." in key.parts or str(key) != name or "\\" in name:
                raise ValueError(f"Invalid evidence path {name}")
            if name != "SHA256SUMS":
                data = files[name].read_bytes()
                checks[name] = sha256(data).hexdigest()
                if key.suffix in (".json", ".log", ".md", ".txt", ".html", ".tsv"):
                    if any(prefix in data for prefix in (b"/Users/", b"/private/tmp/", b"/var/folders/")):
                        raise ValueError(f"Machine-specific path in {name}")
            else:
                data = "".join(f"{digest}  {label}\n" for label, digest in checks.items()).encode()
            info = ZipInfo("Checks/" + name)
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            out.writestr(info, data, ZIP_DEFLATED, compresslevel=6)
    with ZipFile(path) as z:
        assert len(z.namelist()) == len(checks) + 1 and z.read("Checks/SHA256SUMS") == data
        for name, expected in checks.items():
            assert sha256(z.read("Checks/" + name)).hexdigest() == expected, name
    return len(checks) + 1


def attach_traces(files, trials, verified):
    index = PROJECT / "trials/NATIVE-EVIDENCE.json"
    evidence = read(index)
    files["trials/NATIVE-EVIDENCE.json"] = index
    model = evidence["model"]
    files["trials/" + model["file"]] = checked(under(trials, model["file"]), model["sha256"])
    counts = {}
    for group in ("native", "extended", "baseline"):
        series = evidence[group]
        if group != "baseline":
            for key in ("rom_sha256", "symbols_sha256"):
                assert series[key] == verified[key]
        assert sum(row["shifts"] for row in series["traces"]) == series["shifts"]
        counts[group] = dict(routes=len(series["traces"]), shifts=series["shifts"],
                             rom_sha256=series["rom_sha256"])
        for row in series["traces"]:
            path = checked(under(trials, row["file"]), row["sha256"])
            folder = path.parent
            trace = read(path)
            assert all(trace[k] == series[k] for k in ("rom_sha256", "symbols_sha256"))
            files["trials/" + row["file"]] = path
            # The lifecycle trial powers off, then records its remaining screens at the second boot.
            for png in folder.glob("*/*.png"):
                files["trials/" + str(png.relative_to(trials.resolve()))] = png
            for name, capture in trace["captures"].items():
                boot = "after-reload" if (folder / "after-reload" / (name + ".png")).is_file() else "session"
                checked(under(folder, boot + "/" + name + ".png"), capture["sha256"])
            for save in folder.glob("*.sav"):
                files["trials/" + str(save.relative_to(trials.resolve()))] = save
    assert len(evidence["native"]["traces"]) == 30 and counts["extended"]["shifts"] == 130
    return dict(cases=model["cases"], simulated_shifts=model["shifts"], **counts)


def verify_flows(qa, signed, verified, files):
    proof = qa / "proof"
    browser = proof / "browser"
    manifest = read(proof / "manifest.json")
    online = read(browser / "verification.json")
    assert manifest["scope"] == "six sweeps and journeys" and manifest["observed_reports"] == 19
    assert online["verdict"] == "pass" and online["html_sha256"] == verified["html_sha256"]
    assert manifest["rom_sha256"] == online["rom_sha256"] == verified["rom_sha256"]
    assert manifest["symbols_sha256"] == verified["symbols_sha256"]
    checked(proof / "manifest.json", online["proof_sha256"])
    files["proof/signed.json"] = checked(signed, manifest["comparison_sha256"])
    files["proof/manifest.json"] = proof / "manifest.json"
    for name, value in manifest["files"].items():
        files["proof/" + name] = checked(under(proof, name), value)
    for name, value in online["reports"].items():
        checked(under(browser, name), value)
    for subdir in ("journeys", "repayments", "paths", "patrol", "repairs", "blind", "instruction",
                   "proof/projections", "proof/negative", "proof/browser"):
        for path in (qa / subdir).rglob("*"):
            if path.is_file() and path.suffix in (".png", ".json", ".sav"):
                files[str(path.relative_to(qa))] = path
    # Bind all starting saves and native observation files to the signed-off table.
    import evidence
    goals = evidence.inspect(qa / "journeys")
    plan = PROJECT / "journeys/itineraries.tsv"
    files["itineraries.tsv"] = checked(plan, goals["itineraries_sha256"])
    files["PLAYTEST.md"] = PROJECT / "journeys/PLAYTEST.md"
    conform = read(proof / "conformance.json")
    assert conform["passed"] and conform["rom_sha256"] == verified["rom_sha256"]
    checked(qa / "journeys/summary.json", conform["journey_summary_sha256"])
    assert set(conform["negative_fixtures"]) == {"shifted-subject", "unintended-back"}
    assert all(v["passed"] for v in conform["negative_fixtures"].values())
    rows = goals["journeys"]
    player = read(browser / "player/report.json")
    extra = read(browser / "receipts/report.json")
    assert extra["verdict"] == "pass" and extra["html_sha256"] == verified["html_sha256"]
    assert extra["rom_sha256"] == verified["rom_sha256"] and extra["symbols_sha256"] == verified["symbols_sha256"]
    assert extra["inputs"] == {key: manifest[key + "_sha256"] for key in ("patrol", "repayments")}
    assert all(row["passed"] for row in extra["replays"].values())
    assert not any(extra[k] for k in ("lcd_mismatches", "external_requests", "page_errors", "console_errors"))
    book = read(browser / "book.json")
    atlas = read(browser / "atlas.json")
    assert goals["itineraries_sha256"] == conform["itineraries_sha256"] == player["itineraries_sha256"]
    assert set(rows) == set(conform["reports_sha256"]) == set(player["replays"])
    assert book["goal_count"] == book["blind_cases"] == len(rows) == atlas["player_goal_evidence"]["goals"]
    assert book["offline_case_notes"] and book["script_free_reading"] and book["verdict"] == "pass"
    checked(qa / "blind/report.json", manifest["alternatives_sha256"])
    checked(qa / "patrol/report.json", manifest["patrol_sha256"])
    checked(qa / "repayments/report.json", manifest["repayments_sha256"])
    payments = read(qa / "repayments/report.json")["runs"]
    assert set(extra["replays"]) == {*payments, "safer-mining"}
    assert extra["pixel_exact"] == sum(run["milestones"] + run["decision_screens"]
                                       for run in extra["replays"].values())
    payment_checks = sum(len(step["assertions"]) for run in payments.values()
                         for step in read(under(qa / "repayments", run["report"]))["steps"])
    direct = read(qa / "blind/report.json")["routes"]
    assert book["comparison_panels"] == 2 and atlas["projection_replays"] == 12
    assert book["book_sha256"] == manifest["files"]["Player-Journeys.html"]
    assert atlas["html_sha256"] == manifest["files"]["index.html"]
    assert not (book["http_requests"] or book["page_errors"] or atlas["http_requests"] or atlas["javascript_errors"])
    assert player["verdict"] == "pass" and player["html_sha256"] == verified["html_sha256"]
    assert not any(player[k] for k in ("lcd_mismatches", "external_requests", "page_errors", "console_errors"))
    assert all(start["passed"] for start in player["starts"])
    for name, row in rows.items():
        report = read(checked(under(qa / "journeys", row["report"]), conform["reports_sha256"][name]))
        replay = player["replays"][name]
        assert replay["passed"] and replay["controller_events"] == row["pad_events"]
        assert replay["milestones"] == row["steps"] and len(replay["boots"]) == len(report["sessions"])
        if report["checkpoint"]:
            files["starts/" + Path(report["checkpoint"]).name] = checked(
                under(legacy.ROOT, report["checkpoint"]), report["checkpoint_sha256"])
    assert book["milestones"] == sum(x["steps"] for x in rows.values())
    assert book["events"] == sum(x["pad_events"] for x in rows.values())
    assert manifest["objective_sessions"] == sum(len(x["boots"]) for x in player["replays"].values())
    pixels = Counter(r["comparison"] for r in player["screens"].values() if "comparison" in r)
    assert sum(pixels.values()) == book["milestones"] + book["decision_screens"]
    comparison = read(proof / "comparison.json")["builds"]
    previous, current = comparison["signed"], comparison["candidate"]
    assert current["rom_sha256"] == [verified["rom_sha256"]]
    assert not any(item["severity"] == "error" for item in current["findings"])
    assert current["coverage"]["undeclared_endpoint_gaps"] == 0
    projections = read(proof / "projections/report.json")
    assert projections["passed"] and projections["model_sha256"] == manifest["files"]["candidate.json"]
    assert len(projections["runs"]) == atlas["projection_replays"]
    assert all(r["outcome"] == "reverse-link-absent" and r["back_restored"] and r["campaign_unchanged"]
               for r in projections["runs"])
    return dict(objectives=len(rows), boots=manifest["objective_sessions"], starts=len(player["starts"]),
                repayment_routes=len(payments), repayment_checks=payment_checks,
                extra_browser_lcds=extra["pixel_exact"],
                extra_browser_inputs=sum(row["controller_events"] for row in extra["replays"].values()),
                independent_routes=len(direct), independent_checks=sum(len(r["checks"]) for r in direct.values()),
                milestones=book["milestones"], decisions=book["decision_screens"], checks=book["checks"],
                inputs=book["events"], browser_pixel_comparisons=dict(pixels),
                observed_states=atlas["models"]["candidate"]["states"],
                coverage=current["coverage"]["pages_by_status"], boundaries=current["pages_without_evidence"],
                contracts=current["coverage"]["contract_checks"], findings=current["findings"],
                signed_errors=[f for f in previous["findings"] if f["severity"] == "error"],
                replayed_directions=len(projections["runs"]),
                arrival_tabs=sum(len(r["tabs"]) for r in projections["runs"]))


def package(qa, source, guide, trials, signed, out):
    if legacy.TAG != "Undertaking-Build-002":
        raise ValueError("Check out the Build 002 source before packaging these results.")
    out.mkdir(parents=True, exist_ok=True)
    verified = read(qa / "verification.json")
    verifier = run_path(str(PROJECT / "verify.py"))
    needed = verifier["jobs"](qa)
    assert verified["verdict"] == "pass" and verified["checks"].keys() == needed.keys()
    expected = verified["rom_sha256"]
    tag = legacy.TAG + "-" + expected[:8]
    build = read(source / "build-proof.json")
    assert build["verdict"] == "pass" and build["build"]["fresh_extraction"]
    assert len(build["incremental"]) == 6
    assert all(change["restored_outputs"] == build["outputs"] for change in build["incremental"])
    src = checked(under(source, tag + "-source.zip"), build["archive"]["sha256"])
    assert legacy.inspect_source(src) == build["archive"]["input_checksums_verified"]

    game = {}
    for leaf in legacy.TARGETS:
        item = build["outputs"][leaf]
        assert item["byte_identical_to_release"]
        game[leaf] = checked(qa / leaf, item["sha256"]).read_bytes()
    for leaf, name in (("undertaking.gbc", "rom"), ("undertaking.noi", "symbols"), ("Undertaking.html", "html")):
        legacy.checked(game[leaf], verified[name + "_sha256"])
    link = json.loads(game["link.json"])
    assert len(game["undertaking.gbc"]) == 2097152 and link["sram_bytes"] == 8192 and link["verdict"] == "pass"
    files = {k: qa / k for k in ("undertaking.noi", "link.json", "verification.json")}
    files["build-proof.json"] = source / "build-proof.json"
    for name in (legacy.TAG + ".json", "guide-check.json"):
        files[name] = guide / name
    manual = read(guide / (legacy.TAG + ".json"))
    audit = read(guide / "guide-check.json")
    assert audit["verdict"] == "pass" and manual["rom_sha256"] == audit["rom_sha256"] == expected
    assert manual["pages"] == audit["rendered"] == 37 and len(manual["frames"]) == 98
    assert manual["pdf_sha256"] == audit["pdf_sha256"]
    pdf = checked(guide / (legacy.TAG + ".pdf"), audit["pdf_sha256"])
    for name, value in manual["frames"].items():
        files[name] = checked(under(qa, name), value)

    suites = {}
    for label, paths in verified["checks"].items():
        _, reports = needed[label]
        wanted = {str(path.relative_to(qa)) for path in reports} or {"logs/" + label + ".log"}
        assert paths.keys() == wanted, label
        for name, value in paths.items():
            path = files[name] = checked(under(qa, name), value)
            if path.suffix == ".json":
                verifier["inspect"](label, path, expected)
        suites[label] = read(reports[0]) if label in NATIVE_SUMMARIES else None
    stats = legacy.summary(suites, expected, manual, build)
    stats.update(build="undertaking-002", revision=4, scope="Build 002. Cartridge, source rebuild and browser tests. No handheld test.",
                 flows=verify_flows(qa, signed, verified, files), trials=attach_traces(files, trials, verified),
                 fixed_ram_free=link["fixed_ram_free"], incremental_rebuilds=len(build["incremental"]))
    assert stats["trials"]["baseline"]["rom_sha256"] == read(qa / "proof/comparison.json")["builds"]["signed"]["rom_sha256"][0]
    for name in ("player", "practice"):
        result = suites[name]
        assert result["verdict"] == "pass" and result["html_sha256"] == verified["html_sha256"]
        assert not result["external_requests"] and not result["page_errors"]
    saves = {}
    for item in suites["practice"]["manifest"]:
        name = item["path"]
        assert name.startswith("Practice/") and item["offline_resume"] == "pass" and item["prior_storage_unchanged"]
        assert item["resumed_shift"] == item["shift"] and item["version"] == 7
        saves[name] = checked(under(qa / "practice", name), item["sha256"]).read_bytes()
        assert len(saves[name]) == 8192 and saves[name] == under(legacy.ROOT, item["source"]).read_bytes()
    assert len(saves) == 8
    movie = checked(qa / "natural/before-the-fungus.mp4", suites["natural"]["movie_sha256"])
    assert saves["Practice/06-Before-the-Fungus.sav"] == (qa / "first-intrusion/before-the-fungus.sav").read_bytes()
    legacy.checked(saves["Practice/06-Before-the-Fungus.sav"], suites["natural"]["source_save_sha256"])

    kit = {"START-HERE.txt": (HERE / "START-HERE.txt").read_bytes(), "undertaking.gbc": game["undertaking.gbc"],
           "Undertaking.html": game["Undertaking.html"], "Before-the-Fungus.mp4": movie.read_bytes(),
           "Player-Journeys.html": (qa / "proof/Player-Journeys.html").read_bytes(),
           "Menu-Atlas.html": (qa / "proof/index.html").read_bytes(), pdf.name: pdf.read_bytes()}
    legacy.archive(out / (tag + ".zip"), "Undertaking", {**kit, **saves})
    loose = {**kit, **game, legacy.TAG + ".json": legacy.dump(manual), src.name: src.read_bytes(),
             "guide-check.json": (guide / "guide-check.json").read_bytes(), "summary.json": legacy.dump(stats),
             "build-proof.json": (source / "build-proof.json").read_bytes(),
             "verification.json": (qa / "verification.json").read_bytes()}
    for name, data in loose.items():
        if (out / name).resolve() != (HERE / "START-HERE.txt").resolve():
            (out / name).write_bytes(data)
    developer = out / (tag + "-developer-tests.zip")
    run_path(str(HERE / "portable/package.py"))["assemble"](qa, developer)
    developer.chmod(0o644)
    loose[developer.name] = developer.read_bytes()
    files["summary.json"] = out / "summary.json"
    count = raw_evidence(out / (tag + "-checks.zip"), files)
    for suffix in (".zip", "-checks.zip"):
        loose[tag + suffix] = (out / (tag + suffix)).read_bytes()
    record = dict(build=tag, rom_sha256=expected, kit_files=len(kit) + len(saves) + 1, reports=count,
                  files={name: dict(bytes=len(data), sha256=sha256(data).hexdigest())
                         for name, data in sorted(loose.items())})
    loose["bundle.json"] = legacy.dump(record)
    (out / "bundle.json").write_bytes(loose["bundle.json"])
    (out / "SHA256SUMS").write_bytes(legacy.manifest(loose))
    print(f"{tag}   {record['kit_files']} kit files   {len(suites)} suites   {count} evidence files")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run the packager with Python assertions enabled.")
    cli = argparse.ArgumentParser(description=__doc__)
    for label in ("qa", "source", "guide", "trials", "signed", "out"):
        cli.add_argument("--" + label, type=Path, required=True)
    args = cli.parse_args()
    package(**{k: v.resolve() for k, v in vars(args).items()})
