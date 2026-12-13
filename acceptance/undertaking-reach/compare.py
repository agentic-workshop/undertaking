"""Compare an independently built cartridge and controller runs against a clean checkout."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess

from archive import CARDS, MODELS, ROOT, digest, dump, read

SOURCES = ("mine/Makefile", "mine/src", "mine/house", "mine/campaign",
           "acceptance/undertaking-reach", "SignalLostResearchStation/build/web/js")
PRODUCTS = (*CARDS, "Undertaking.html", *(i + ".json" for i in (*MODELS, "ink", "atlas")))


def reconcile(checkout, original, reruns):
    if not __debug__:
        raise RuntimeError("Enable assertions for comparison")
    checkout = checkout.resolve()
    first = original.resolve()
    clean = checkout / "mine/build/campaign"
    assert first != clean

    def git(*args):
        return subprocess.check_output(["git", "-C", checkout, *args], text=True).strip()

    assert not git("status", "--porcelain")
    sources, products, reports = {}, {}, {}
    for line in git("ls-files", *SOURCES).splitlines():
        path = Path(line)
        if "release" in path.parts or path.suffix == ".md":
            continue
        expected = digest(checkout/path)
        assert digest(ROOT/path) == expected, line
        sources[line] = expected
    for name in PRODUCTS:
        expected = digest(clean/name)
        assert digest(first/name) == expected, name
        products[name] = expected
    for key, test in read(clean/"playtest/qualification.json")["suites"].items():
        expected = test["sha256"]
        rel = test["report"]
        assert digest(clean/"playtest"/rel) == expected, key
        assert digest(reruns.get(key, first/"playtest")/rel) == expected, key
        reports[rel] = expected
    assert set(reruns).issubset(i.split("/")[0] for i in reports)
    return {"commit": git("rev-parse", "HEAD"), "worktree_clean": True,
            "sources": sources, "identical_products": products,
            "identical_native_reports": reports, "individually_rerun": sorted(reruns)}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path, help="clean repository with complete test output")
    parser.add_argument("result", type=Path)
    parser.add_argument("--original", type=Path, default=ROOT/"mine/build/campaign")
    parser.add_argument("--rerun", action="append", nargs=2, metavar=("SUITE", "TEST_ROOT"), default=[])
    args = parser.parse_args()
    dump(args.result, reconcile(args.checkout, args.original, {k: Path(p) for k, p in args.rerun}))
