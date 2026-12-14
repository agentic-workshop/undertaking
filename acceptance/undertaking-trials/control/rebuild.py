#!/usr/bin/env python3
"""Compare a signed checkout, default build and opt-in build without switching Git branches."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import io
import json
import os
import shutil
import subprocess
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PARENT = "3306184f992f38a0ff367ba1a8791cecce66e9d3"
RELEASE = ROOT / "acceptance/undertaking-pit-books/release"
PATHS = ("mine", "references", "SignalLostResearchStation/build/web/js")
PUBLISHED = {k: v["clean"] for k, v in json.loads(
    (RELEASE / "checks/clean-rebuild.json").read_text())["products"].items()}


def git(*args):
    return subprocess.check_output(["git", *args], cwd=ROOT)


def info(path):
    data = path.read_bytes()
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def build(folder, trial=False):
    goal = "campaign-trial" if trial else "campaign-player"
    name = "campaign-trial" if trial else "campaign"
    log = folder / (name + ".log")
    with log.open("wb") as trace:
        # One compiler at a time. Parallel SDCC invocations have been
        # killed under memory pressure during the three-build comparison.
        result = subprocess.run(["make", "-C", "mine", "-j1", goal], cwd=folder,
                                stdout=trace, stderr=subprocess.STDOUT)
    if result.returncode:
        raise RuntimeError(log.read_text()[-2400:])
    return products(folder / "mine/build" / name)


def products(folder):
    return {name: info(folder / name) for name in sorted(PUBLISHED)}


def difference(a, b):
    return [name for name in a if a[name] != b[name]]


def compare(scratch):
    assert git("rev-parse", PARENT).decode().strip() == PARENT
    assert b"gpgsig -----BEGIN SSH SIGNATURE-----" in git("cat-file", "commit", PARENT)
    pristine = scratch / "signed"
    working = scratch / "working"
    pristine.mkdir()
    working.mkdir()
    archive = git("archive", PARENT, "--", *PATHS)
    with tarfile.open(fileobj=io.BytesIO(archive)) as bundle:
        bundle.extractall(pristine, (x for x in bundle if not x.name.startswith("mine/build/")),
                          filter="data")
    # Include both staged and yet-to-be-staged sources, never object files.
    names = git("ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", *PATHS)
    files = sorted(set(os.fsdecode(x) for x in names.split(b"\0") if x))
    inputs = {}
    for name in files:
        if name.startswith("mine/build/") or not (ROOT / name).is_file():
            continue
        dest = working / name
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / name, dest)
        inputs[name] = info(dest)["sha256"]
    assert not (working / "mine/build").exists()
    print("Building signed Pit Books sources", flush=True)
    signed = build(pristine)
    assert signed == PUBLISHED, difference(signed, PUBLISHED)
    print("Building the default cartridge on the feature branch", flush=True)
    normal = build(working)
    assert difference(normal, signed) == ["codex.json"]
    def book(source):
        data = json.loads((source / "mine/build/campaign/codex.json").read_text())
        return data.pop("inputs"), data
    old, before = book(pristine)
    new, after = book(working)
    assert before == after and old.keys() == new.keys()
    changed = difference(old, new)
    for name in changed:
        assert old[name] == info(pristine / "mine" / name)["sha256"]
        assert new[name] == info(working / "mine" / name)["sha256"]
    print("Building the optional cartridge and checking both outputs", flush=True)
    trial = build(working, True)
    assert normal == products(working / "mine/build/campaign")
    assert normal["undertaking.gbc"] != trial["undertaking.gbc"]
    for name, rebuilt in (("campaign", normal), ("campaign-trial", trial)):
        existing = products(ROOT / "mine/build" / name)
        assert rebuilt == existing, (name, difference(rebuilt, existing))
    return dict(parent=PARENT, signed=signed, default=normal, trial=trial,
                changed_default_codex_input_hashes=changed, same_default_codex_content=True,
                working_source_files=len(inputs),
                working_source_sha256=sha256(json.dumps(inputs,sort_keys=True).encode()).hexdigest(),
                sealed_default_while_building_trial=True, matched_working_products=14,
                node=subprocess.check_output(["node", "-v"], text=True).strip())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, help="Write an independently generated receipt")
    args = parser.parse_args()
    assert __debug__
    with TemporaryDirectory(prefix="undertaking-rebuild-") as directory:
        receipt = compare(Path(directory))
    if args.out:
        args.out.write_text(json.dumps(receipt, indent=2, sort_keys=True) + "\n")
    else:
        assert receipt == json.loads((HERE / "rebuild.json").read_text())
    print("PASS 7 signed products, 14 branch products, unchanged default Codex text and isolated trial")
