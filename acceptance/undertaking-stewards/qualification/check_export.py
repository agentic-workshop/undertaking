#!/usr/bin/env python3
"""Check the shipped archives and compare a fresh portable run with the full qualification."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path, PurePosixPath
from zipfile import ZipFile


def digest(data):
    return sha256(data).hexdigest()


def check_manifest(data, get):
    entries = {}
    for line in data.decode().splitlines():
        code, label = line.split("  ", maxsplit=1)
        key = PurePosixPath(label)
        assert not key.is_absolute() and ".." not in key.parts and str(key) == label and "\\" not in label
        assert label not in entries and digest(get(label)) == code, label
        entries[label] = code
    return entries


def inspect_zip(path, prefix):
    with ZipFile(path) as archive:
        children = check_manifest(archive.read(prefix + "SHA256SUMS"), lambda name: archive.read(prefix + name))
        assert sorted(archive.namelist()) == sorted(prefix + k for k in [*children, "SHA256SUMS"])
    return children


def inspect(release, portable_results=None):
    loose = check_manifest((release / "SHA256SUMS").read_bytes(), lambda name: (release / name).read_bytes())
    metadata = json.loads((release / "bundle.json").read_bytes())
    name = metadata["build"]
    assert loose["undertaking.gbc"] == metadata["rom_sha256"]
    assert {key: item["sha256"] for key, item in metadata["files"].items()} == {
        key: sha for key, sha in loose.items() if key != "bundle.json"}
    plays = inspect_zip(release / (name + ".zip"), "Undertaking/")
    source = inspect_zip(release / (name + "-source.zip"), "")
    checks_path = release / (name + "-checks.zip")
    evidence = inspect_zip(checks_path, "Checks/")
    developer = inspect_zip(release / (name + "-developer-tests.zip"), "Undertaking-Developer-Tests/")
    assert metadata["kit_files"] == 1 + len(plays) and metadata["reports"] == 1 + len(evidence)
    assert len([f for f in plays if f.startswith("Practice/")]) == 8
    for key, code in plays.items():
        if not key.startswith("Practice/"):
            assert loose[key] == code, key
    for key in ("undertaking.gbc", "undertaking.noi", "Undertaking.html", "link.json"):
        assert loose[key] == developer["mine/build/campaign-hours/" + key]
    assert developer["acceptance/undertaking-stewards/journeys/itineraries.tsv"] == evidence["itineraries.tsv"]
    assert evidence["proof/index.html"] == loose["Menu-Atlas.html"]
    assert evidence["proof/Player-Journeys.html"] == loose["Player-Journeys.html"]
    for key in ("verification.json", "summary.json", "build-proof.json", "guide-check.json",
                "undertaking.noi", "link.json"):
        assert evidence[key] == loose[key]
    with ZipFile(checks_path) as archive:
        def read(key):
            return json.loads(archive.read("Checks/" + key))

        proof = read("proof/manifest.json")
        suites = read("verification.json")
        for batch in suites["checks"].values():
            for filename, code in batch.items():
                assert evidence[filename] == code, filename
        assert all(evidence["proof/" + name] == code for name, code in proof["files"].items())
        assert proof["alternatives_sha256"] == evidence["blind/report.json"]
        assert proof["comparison_sha256"] == evidence["proof/signed.json"]
        assert set(proof["rejected_receipts"]) == {
            "patrol-charge", "missing-patrol-pixels", "house-change-as-profit",
            "altered-input", "damaged-report-image",
        }
        for family in ("repayments", "patrol"):
            assert proof[family + "_sha256"] == evidence[f"{family}/report.json"]
        for trial, run in read("repayments/report.json")["runs"].items():
            assert run["passed"] and run["report"] == f"{trial}/report.json"
            assert evidence[f"repayments/{run['report']}"] == run["report_sha256"]
            assert evidence[f"repayments/{trial}/controller-session-1.json"] == run["controller_sha256"]
        reviews = read("proof/browser/verification.json")
        assert reviews["proof_sha256"] == evidence["proof/manifest.json"]
        assert all(evidence["proof/browser/" + f] == v for f, v in reviews["reports"].items())
        assert read("guide-check.json")["pdf_sha256"] == loose["Undertaking-Build-002.pdf"]
        assert read("build-proof.json")["archive"]["sha256"] == loose[name + "-source.zip"]
        cases = read("journeys/summary.json")
        assert cases["itineraries_sha256"] == evidence["itineraries.tsv"]
        for goal, result in cases["journeys"].items():
            report = read("journeys/" + result["report"])
            assert report["passed"] and report["journey"] == goal
            if report["checkpoint"]:
                assert developer[report["checkpoint"]] == report["checkpoint_sha256"]
                assert evidence["starts/" + Path(report["checkpoint"]).name] == report["checkpoint_sha256"]
    summary = dict(verified=True, cartridge=metadata["rom_sha256"], build=name,
                   payloads={s: c for s, c in loose.items() if s.endswith(".zip")},
                   verified_archive_members=dict(play=len(plays), checks=len(evidence),
                                                 developers=len(developer), source=len(source)),
                   checked_suites=len(suites["checks"]), objectives=len(cases["journeys"]))
    if portable_results:
        same = ("journeys/summary.json", "blind/report.json", "repayments/report.json",
                "patrol/report.json", "proof/Player-Journeys.html",
                "proof/browser/player/report.json", "proof/browser/receipts/report.json",
                "proof/browser/book.json", "proof/goal-model.json")
        for file in same:
            portable_path = portable_results / file.replace("proof/", "flow-proof/", 1)
            assert digest(portable_path.read_bytes()) == evidence[file], file
        summary["portable_run_matches"] = list(same)
    return summary


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--release", type=Path, default=Path(__file__).resolve().parents[1] / "release")
    p.add_argument("--portable-results", type=Path)
    options = p.parse_args()
    if not __debug__:
        p.error("Keep assertions enabled.")
    print(json.dumps(inspect(options.release, options.portable_results), indent=2))
