"""Run the Field Codex gate on a compiled campaign and its complete ending routes."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

CHECKS = Path(__file__).resolve().parent
ROOT = CHECKS.parents[1]
MINE = ROOT / "mine"
BUILD = MINE / "build/campaign"
ROM = BUILD / "undertaking.gbc"
VOLATILE = BUILD / "undertaking-volatile.gbc"
MANIFEST = BUILD / "codex.json"
PREVIOUS = CHECKS / "veil/previous.py"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def identity():
    return {p.name: digest(p) for p in [ROM, VOLATILE, MANIFEST, ROM.with_suffix(".noi"),
                                        BUILD / "Undertaking.html", BUILD / "playtest/sealed/run.json"]}


def qualify(out, browser, node, jobs):
    if not __debug__:
        raise ValueError("Python assertions must be enabled")
    out = out.resolve()
    out.mkdir(parents=True, exist_ok=True)
    initial = identity()
    logs = {}

    def run(key, *cmd, suffix="log"):
        target = out / (key+"."+suffix)
        print("Checking", key, flush=True)
        with target.open("w") as log:
            process = subprocess.run(cmd, cwd=ROOT, stdout=log, stderr=subprocess.PIPE, text=True)
        if process.returncode:
            raise RuntimeError(key+"\n"+target.read_text()[-1200:]+"\n"+process.stderr[-2600:])
        if suffix == "json":
            json.loads(target.read_text())
        logs[key] = dict(source=str(Path(cmd[2] if cmd[1]=="-B" else cmd[1]).relative_to(ROOT)),
                         log=target.name, sha256=digest(target))
        print("PASS", key, flush=True)

    def reference():
        run("catalogue", node, CHECKS/"catalogue/check.mjs", "--paths", suffix="json")
        run("pages", node, CHECKS/"pages/proof.mjs")
        run("compiler", node, MINE/"campaign/codex/compiler/verify.mjs", BUILD, ROM, suffix="json")
        run("subjects", node, CHECKS/"mine/check.mjs", suffix="json")
        run("remittances", node, CHECKS/"house/check.mjs")
        run("disclosure", node, CHECKS/"veil/guard.mjs", MANIFEST, suffix="json")

    py = (sys.executable, "-B")

    def books():
        run("previous", *py, PREVIOUS, out/"previous", suffix="json")
        run("veil", *py, CHECKS/"veil/disclosure.py", out/"veil")
        book = out/"book"
        run("walk", *py, CHECKS/"replay/crawl.py", book, "--crisis",
            out/"veil/deed-1/live/awake.sav", "--legacy", out/"previous/awake.sav")
        coverage = json.loads((book/"coverage.json").read_text())
        assert coverage["rom_sha256"] == digest(ROM)
        assert coverage["manifest_sha256"] == digest(MANIFEST)
        assert coverage["symbols_sha256"] == digest(ROM.with_suffix(".noi"))
        for case in ["smoke", "boundaries", "public", "volatile", "known", "legacy"]:
            assert coverage[case]["pad_sha256"] == digest(book/case/"pad.json")
        gallery = out/"Field-Codex.html"
        run("bind", node, CHECKS/"browser/gallery.mjs", "--manifest", MANIFEST, "--public",
            book/"public", "--out", gallery)
        run("album", browser, "-B", CHECKS/"browser/gallery_test.py", "--manifest", MANIFEST,
            "--public", book/"public", "--gallery", gallery, "--out", out/"gallery")
        run("offline", browser, "-B", CHECKS/"browser/replay.py", "--smoke", book/"smoke/pad.json",
            "--sealed", BUILD/"playtest/sealed/run.json", "--out", out/"browser")

    def art():
        run("sources", *py, CHECKS/"specimens/validation.py", out/"sources.json")
        run("art", *py, CHECKS/"specimens/probe.py", out/"probe")

    def mine():
        run("mine", *py, CHECKS/"mine/pad.py", out/"gauges")
        run("pause", *py, CHECKS/"entrances/mine.py", out/"pause")
        run("rapid", *py, CHECKS/"entrances/rapid.py", out/"rapid")

    def house():
        run("journal", *py, CHECKS/"entrances/house.py", out/"house")
        run("industry", *py, CHECKS/"industry/replay.py", MINE, suffix="json")

    reference()
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        tasks = [pool.submit(check) for check in (books, house, mine, art)]
        for task in tasks:
            task.result()
    assert initial == identity(), "build changed while reading"
    for entry in logs.values():
        entry["source_sha256"] = digest(ROOT/entry["source"])
    files = ["book/coverage.json", "veil/disclosure.json", "gauges/mine.json", "house/house.json",
             "pause/mine.json", "rapid/rapid.json", "probe/probe.json", "sources.json", "gallery/gallery.json",
             "browser/browser.json", "Field-Codex.html"]
    result = dict(build=initial, reports={s:digest(out/s) for s in files}, checks=logs)
    (out/"qualification.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("PASS", len(logs), "Codex checks,", initial[ROM.name])


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=BUILD/"codex-proof")
    parser.add_argument("--jobs", type=int, default=2)
    parser.add_argument("--node", default=os.environ.get("NODE", "node"))
    parser.add_argument("--browser-python", default=os.environ.get("BROWSER_PYTHON", "python3"))
    options = parser.parse_args()
    qualify(options.out, options.browser_python, options.node, options.jobs)
