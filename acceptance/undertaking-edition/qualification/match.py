#!/usr/bin/env python3
"""Compare the Build 001 Git contents, packaged reports and Player 01 receipt offline."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[3]
EDITION = Path(__file__).resolve().parents[1].relative_to(ROOT).as_posix()
RELEASE = EDITION + "/release/"
RECEIPT = EDITION + "/hardware/player-01.json"
EXPECTED = "7ff2f4da26597593316c11bb064f44ec0e46ab8bc1adb4a04a95c0a17f90ce8c"


def git(*args, data=None):
    return subprocess.check_output(["git", *args], cwd=ROOT, input=data)


def require(condition, item):
    if not condition:
        raise ValueError(f"Build 001 mismatch in {item}")


def archive(blob, prefix):
    with ZipFile(BytesIO(blob)) as z:
        files = {p.removeprefix(prefix): z.read(p) for p in z.namelist() if p.startswith(prefix)}
        require(len(files) == len(z.namelist()), prefix + "file count")
    sums = files.pop("SHA256SUMS")
    verify_sums(sums, files.__getitem__, set(files))
    return files


def verify_sums(sums, read, expected=None):
    seen = set()
    for line in sums.decode().splitlines():
        digest, name = line.split("  ", 1)
        require(name not in seen and sha256(read(name)).hexdigest() == digest, name)
        seen.add(name)
    if expected is not None:
        require(seen == expected, "checksum manifest")
    return seen


def check(ref):
    revision = "" if ref is None else git("rev-parse", "--verify", "--end-of-options",
                                          ref + "^{commit}").decode().strip()

    def read(name):
        return git("cat-file", "blob", revision + ":" + name)

    def payload(name):
        return read(RELEASE + name)

    def report(name):
        return json.loads(payload(name + ".json"))

    files = verify_sums(payload("SHA256SUMS"), payload)
    bundle, proof, tests, summary, browser, pdf = map(
        report, ("bundle", "build-proof", "verification", "summary", "kit-qa", "guide-check"))
    require(all(i["verdict"] == "pass" for i in (proof, tests, summary, browser, pdf)), "verdict")
    rom = payload("undertaking.gbc")
    require(sha256(rom).hexdigest() == EXPECTED == summary["cartridge"], "cartridge")
    require(all(i["rom_sha256"] == EXPECTED for i in (bundle, tests, browser, pdf)), "test ROM")
    for name, output in proof["outputs"].items():
        require(name in files and output["byte_identical_to_release"] and
                sha256(payload(name)).hexdigest() == output["sha256"], name)

    source = payload(proof["archive"]["name"])
    require(sha256(source).hexdigest() == proof["archive"]["sha256"], "rebuilt archive")
    inputs = archive(source, "")
    require(len(inputs) == proof["archive"]["input_checksums_verified"] == 380, "source count")
    # Batch reads keep all comparisons on the chosen revision, even with a dirty worktree.
    paths = [RELEASE + "source.md" if name == "README.md" else name for name in inputs]
    batch = "".join(revision + ":" + p + "\n" for p in paths).encode()
    out = BytesIO(git("cat-file", "--batch", data=batch))
    for name, expected in inputs.items():
        fields = out.readline().split()
        require(len(fields) == 3 and fields[1] == b"blob", name)
        require(out.read(int(fields[2])) == expected and out.read(1) == b"\n", name)
    require(not out.read(), "source response")

    kit = payload(bundle["build"] + ".zip")
    require(sha256(kit).hexdigest() == browser["kit_sha256"], "browser test ZIP")
    play = archive(kit, "Undertaking/")
    require(len(play) + 1 == bundle["kit_files"], "kit and manifest count")
    for name, data in play.items():
        if not name.startswith("Practice/"):
            require(data == payload(name), "kit " + name)
    require(len([p for p in play if p.endswith(".sav")]) == len(browser["signed_shifts"]) == 8,
            "practice saves")
    require(sha256(play["Undertaking-Build-001.pdf"]).hexdigest() == pdf["pdf_sha256"], "guide")
    require(play["undertaking.gbc"] == rom and
            sha256(play["Undertaking.html"]).hexdigest() == tests["html_sha256"] ==
            browser["player_sha256"], "packaged game")
    checks = archive(payload(bundle["build"] + "-checks.zip"), "Checks/")
    require(checks["verification.json"] == payload("verification.json"), "suite record")
    require(len(tests["checks"]) == summary["suites"] == 77, "suite count")
    for suite, reports in tests["checks"].items():
        require(reports, suite)
        for path, digest in reports.items():
            require(sha256(checks[path]).hexdigest() == digest, suite + "/" + path)

    receipt = json.loads(read(RECEIPT))
    before, write, after, inspect = (receipt[k] for k in
                                    ("preflight", "flash", "rediscovery", "postWriteInspection"))
    for operation in (before, write, after, inspect):
        require(operation["state"] == "succeeded" and operation["success"] and
                operation["processClosure"] and all(p["close"]["code"] == 0
                for p in operation["processClosure"]), operation["command"])
    for discovery in (before, after):
        require(discovery["count"] == 1 and not any(discovery[k] for k in
                ("diagnostics", "unmatched", "conflicts")), "USB enumeration")
    require(before["device"] == after["device"] == write["result"]["selectedDevice"] ==
            inspect["result"]["selectedDevice"] and before["device"]["player"] == 1, "Player 01")
    require(write["cartridgeWrite"] == "vendor-reported-success" and
            write["result"]["vendorResult"]["romSha256"] == write["result"]["rom"]["sha256"]
            == receipt["romInspection"]["sha256"] == EXPECTED, "write")
    h = inspect["result"]["vendorResult"]["cartridge"]["header"]
    checksum = (sum(rom[:0x14e]) + sum(rom[0x150:])) & 0xffff
    require(h["global_checksum"] == int.from_bytes(rom[0x14e:0x150], "big") == checksum, "ROM sum")
    require(h["stored_header_checksum"] == h["computed_header_checksum"] == rom[0x14d]
            == (-sum(rom[0x134:0x14d]) - 25) & 255 and h["header_checksum"] == "valid", "header")
    require(h["title"] + h["manufacturer_code"] == rom[0x134:0x143].rstrip(b"\0").decode()
            and h["rom_version"] == rom[0x14c] == 1 and h["cgb_flag"] == rom[0x143]
            and h["cartridge_type_code"] == rom[0x147] and h["rom_size"]["bytes"] == len(rom)
            and h["rom_size"]["code"] == rom[0x148] and h["ram_size"]["code"] == rom[0x149],
            "detected cartridge")
    return {"verdict": "pass", "revision": revision or "index", "rom_sha256": EXPECTED,
            "source_inputs": len(inputs), "suites": len(tests["checks"]), "kit_files_including_manifest": len(play) + 1,
            "guide_pages": pdf["rendered"], "player": 1, "stored_global_checksum": f"0x{checksum:04X}",
            "physical_check": "Vendor write and stored header only. No full cartridge readback."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--staged", action="store_true", help="Read the Git index.")
    group.add_argument("--commit", metavar="REF", help="Read this commit, for example HEAD.")
    print(json.dumps(check(parser.parse_args().commit), indent=2))
