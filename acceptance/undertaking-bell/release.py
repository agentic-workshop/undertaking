"""Freeze a Sixth Bell playtest from a qualified build and a second local link."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from shutil import copyfile, copytree
import subprocess
import sys
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from art import locate, verify_plate

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ROM = "f942cd2e2f8b9bc1ce57214b8310af5ad5784f2843dc9be716b3b7777797801e"
TAG = ROM[:8]
RELEASE = HERE / "release" / TAG
PRIOR = HERE.parent / "undertaking-exchange"
PRODUCTS = ("undertaking.gbc", "undertaking-volatile.gbc", "undertaking.noi",
            "Undertaking.html", "ink.json", "atlas.json", "codex.json")
VISITS = ("freight", "lamps", "junction", "rents", "pit", "surplus", "election")


def sha(data):
    return sha256(data).hexdigest()


def digest(path):
    return sha(path.read_bytes())


def read(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    path.write_text(json.dumps(obj, sort_keys=True, indent=2) + "\n")


def sums(dest):
    paths = sorted((p.relative_to(dest).as_posix(), digest(p)) for p in dest.rglob("*")
                   if p.is_file() and p != dest / "SHA256SUMS")
    return "".join(f"{value}  {name}\n" for name, value in paths)


def sources():
    # Include compiled code, artwork and the offline emulator. Tests are
    # also individually identified in their qualification indexes.
    paths = ("mine/Makefile", "mine/campaign", "mine/src", "mine/house", "mine/assets",
             "SignalLostResearchStation/build/web/js/binjgb.js",
             "SignalLostResearchStation/build/web/js/binjgb.wasm")
    files = subprocess.check_output(["git", "ls-files", "-z", "--", *paths], cwd=ROOT)
    return {name: digest(ROOT / name) for name in files.decode().split("\0")
            if name and not name.endswith(".md")}


def archive(args, rom_hash=ROM, extras=()):
    tag = rom_hash[:8]
    if not __debug__:
        raise RuntimeError("Enable assertions for release checks")
    dest, build, independent = args.out, args.build.resolve(), args.compare.resolve()
    if not dest.name == tag or dest.exists():
        raise ValueError(f"Use an unused output directory named {tag}")
    assert build != independent
    assert digest(build / "undertaking.gbc") == rom_hash
    products = {name: digest(build / name) for name in PRODUCTS}
    assert products == {name: digest(independent / name) for name in PRODUCTS}
    play = build / "playtest"
    codex = build / "codex-proof"
    run, guide = read(play / "qualification.json"), read(codex / "qualification.json")
    assert run["rom_sha256"] == guide["build"]["undertaking.gbc"] == rom_hash
    assert len(run["suites"]) == 36 + len(extras) and len(guide["checks"]) == 19
    for entry in (*run["suites"].values(), *guide["checks"].values()):
        assert digest(ROOT / entry["source"]) == entry["source_sha256"], entry["source"]

    checks = dest / "checks"
    checks.mkdir(parents=True)
    for f in PRODUCTS[:3]:
        copyfile(build / f, dest / f)
    write(checks / "rebuild.json", dict(products=products, inputs=sources()))
    packer = HERE.parent / "undertaking-codex/package.py"
    kit = json.loads(subprocess.check_output([sys.executable, "-B", packer,
        "--build", build, "--out", args.kit], cwd=ROOT))
    assert kit["release"] == tag
    write(checks / "kit.json", kit)
    copyfile(args.kit / kit["archive"], dest / kit["archive"])

    # Keep the full native and guide reports compact. Place every
    # shipment, the controller record and a few tour frames beside them.
    report_files = [play / entry["report"] for entry in run["suites"].values()]
    report_files += [codex / f for f in guide["reports"] if not f.endswith(".html")]
    report_files += [build / f for f in ("ink.json", "compiler.json", "atlas.json",
                     "opening.json", "balance.json", "lending.json", "trail.json")]
    with ZipFile(checks / "reports.zip", "x") as z:
        for path in sorted(report_files):
            item = ZipInfo(path.relative_to(build).as_posix(), (2026, 12, 13, 0, 0, 0))
            item.external_attr = 0o100644 << 16
            z.writestr(item, path.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    for f in ("qualification.json", "album-qa.json", "offline.json"):
        copyfile(play / f, checks / f)
    copyfile(codex / "qualification.json", checks / "guide.json")
    for trial in ("tenders", *extras):
        copytree(play / trial, checks / trial)
    copytree(args.continuity, checks / "continuity")
    offsets = locate((dest / "undertaking.gbc").read_bytes(), (build / "folio17.c").read_text())
    frames = read(checks / "tenders/tenders.json")["setup"]["night_mail"]
    art = verify_plate((dest / "undertaking.gbc").read_bytes(), offsets, frames)
    write(checks / "mail.json", dict(offsets=offsets, **art))

    screens = [
        "maps/zoom/world-detail", "maps/zoom/world-overview", "maps/zoom/town-detail",
        "maps/zoom/town-overview", "streets/privilege/earned-street",
        "streets/privilege/earned-plan", "rail/first/branch-detail", "sprites/busy-3x",
        "deep/gem-crane", "tutorial/pit/note-drill"
    ]
    for key in screens:
        shot = checks / "screens" / (key + ".png")
        shot.parent.mkdir(exist_ok=True, parents=True)
        copyfile(play / (key + ".png"), shot)
    lines = args.log.read_text().splitlines()
    host = [s for s in lines[:lines.index(next(s for s in lines if "campaign/qualify.py --jobs" in s))]
            if s.startswith(("PASS ", "Atlas:"))]
    assert any("atomic refusals" in s and "shipments" in s for s in host)
    (checks / "host.txt").write_text("\n".join(host) + "\n")

    visits = dest / "visits"
    for folder in ("journals", "checks"):
        copytree(args.visits / folder, visits / folder)
    bundle = "Undertaking-Saved-Shifts-" + tag + ".zip"
    subprocess.run([sys.executable, "-B", PRIOR / "visits/package.py", "--freight",
                    "--release", dest.resolve(), "--visits", visits / "journals",
                    "--proof", visits / "checks/browser.json", "--player", args.visits / "Saved-shifts.html",
                    "--out", dest / bundle], check=True)
    copyfile(dest / bundle, args.kit / bundle)
    copyfile(args.visits / "Saved-shifts.html", args.kit / ("Saved-shifts-" + tag + ".html"))
    (dest / "SHA256SUMS").write_text(sums(dest))
    print("Ready", dest, kit["sha256"])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for key in ("build", "compare", "log", "kit", "continuity", "visits"):
        parser.add_argument("--" + key, type=Path, required=True)
    parser.add_argument("--out", type=Path, default=RELEASE)
    archive(parser.parse_args())
