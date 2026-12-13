"""Compare a clean Exchange build to an independent build and its controller runs.

Use --rerun SUITE PLAYTEST_DIR for a controller script run again against the
original ROM. The directory must contain SUITE/<report> just like playtest/.
"""
from argparse import ArgumentParser
from pathlib import Path
import subprocess

from archive import CARDS, MODELS, ROOT, ROM_SHA256, digest, dump, read

PRODUCTS = (*CARDS, "Undertaking.html", *(name + ".json" for name in MODELS))
INPUTS = ("mine/Makefile", "mine/src", "mine/house", "mine/campaign",
          "mine/tools/fsm_graph.py", "mine/tests", "mine/tools/coverage/run.py",
          "SignalLostResearchStation/build/web/js/binjgb.js",
          "SignalLostResearchStation/build/web/js/binjgb.wasm",
          "acceptance/undertaking-codex/qualify.py", "acceptance/undertaking-codex/house/model.c",
          "acceptance/undertaking-codex/specimens/bench.c",
          "acceptance/undertaking-exchange/browser", "acceptance/undertaking-reach/atlas/atlas_test.c",
          "acceptance/undertaking-reach/balance/sales.py",
          "acceptance/undertaking-reach/release/69e50c3b/checks/economy/deed.sav",
          "acceptance/undertaking-reach/release/69e50c3b/checks/economy/sales.json")


def reconcile(checkout, original, reruns):
    if not __debug__:
        raise RuntimeError("Enable assertions for comparison")
    checkout = checkout.resolve()
    clean = (checkout / "mine/build/campaign").resolve()
    first = original.resolve()
    assert clean != first, "Need two independent builds"

    def git(*args):
        return subprocess.check_output(["git", "-C", checkout, *args], text=True).strip()

    def compare(name, other=None):
        reference = clean / name
        path = first / name if other is None else other
        assert not path.samefile(reference), name
        expected = digest(reference)
        assert digest(path) == expected, path
        return expected

    assert not git("status", "--porcelain"), "Dirty reference checkout"
    products = {name: compare(name) for name in PRODUCTS}
    assert products["undertaking.gbc"] == ROM_SHA256
    album = compare("Playtest-Album.html")
    native = read(clean / "playtest/qualification.json")
    previous = read(first / "playtest/qualification.json")
    assert native["rom_sha256"] == ROM_SHA256
    assert native["volatile_sha256"] == products["undertaking-volatile.gbc"]
    assert native["symbols_sha256"] == products["undertaking.noi"]
    assert len(native["suites"]) == 35 and set(reruns) <= native["suites"].keys()
    reports = {}
    for suite, test in native["suites"].items():
        name = test["report"]
        replay = reruns.get(suite, first / "playtest") / name
        reports[name] = compare("playtest/" + name, replay)
        assert reports[name] == test["sha256"], name
        if suite in reruns:
            # Only the two digests can change when a test script is revised.
            entry = previous["suites"][suite]
            entry.update(sha256=test["sha256"], source_sha256=test["source_sha256"])
    assert previous == native, "Native build or suite metadata differs"
    assert len(reports) == 35
    player = {name: compare("playtest/" + name)
              for name in ("offline.json", "album-qa.json", "sealed/run.json", "usurped/run.json",
                           "ascended/run.json", "devoured/run.json")}
    assert read(clean / "playtest/album-qa.json")["html_sha256"] == album

    compare("codex-proof/qualification.json")
    book = read(clean / "codex-proof/qualification.json")
    identity = {name: products[name] for name in (*CARDS, "Undertaking.html", "codex.json")}
    identity["run.json"] = player["sealed/run.json"]
    assert book["build"] == identity
    logs = {}
    for check in book["checks"].values():
        name = check["log"]
        logs[name] = compare("codex-proof/" + name)
        assert logs[name] == check["sha256"], name
    assert len(logs) == len(book["checks"]) == 19
    for name, expected in book["reports"].items():
        assert compare("codex-proof/" + name) == expected, name

    # Use the clean commit's inputs. Later packaging and release notes live
    # alongside the game but do not produce the cartridge or its replays.
    paths = {name for name in git("ls-files", *INPUTS).splitlines() if not name.endswith(".md")}
    # The runtime license is embedded verbatim in the offline player.
    paths.add("SignalLostResearchStation/build/web/js/README.md")
    tests = [*native["suites"].values(), *book["checks"].values()]
    paths.update(test["source"] for test in tests)
    sources = {name: digest(checkout / name) for name in sorted(paths)}
    for name, expected in sources.items():
        assert digest(ROOT / name) == expected, name
    for test in tests:
        assert sources[test["source"]] == test["source_sha256"], test["source"]
    return {"commit": git("rev-parse", "HEAD"), "worktree_clean": True,
            "sources": sources, "identical_products": products,
            "identical_album_sha256": album, "identical_player_reports": player,
            "identical_native_reports": reports, "individually_rerun": sorted(reruns),
            "identical_codex_logs": logs, "identical_codex_reports": book["reports"]}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="clean repository with complete test output")
    parser.add_argument("result", type=Path)
    parser.add_argument("--original", type=Path, default=ROOT / "mine/build/campaign")
    parser.add_argument("--rerun", action="append", nargs=2, metavar=("SUITE", "TEST_ROOT"), default=[])
    args = parser.parse_args()
    dump(args.result, reconcile(args.checkout, args.original, {k: Path(p) for k, p in args.rerun}))
