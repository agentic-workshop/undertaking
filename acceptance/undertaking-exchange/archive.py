"""Freeze the Exchange cartridge, player kit and evidence from a clean qualification.

Supply the verified emulator, browser, core, build and local Sites reports
with --extras and a fresh staging directory with --out. The historical
Reach deed and sales report are the inputs to the Exchange comparison.
"""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CODICES = HERE.parent / "undertaking-codex"
ROM_SHA256 = "1d7fb4c57ce418ccf5e3c209dca4cda2e6faf3fd4ffbbc74021822c59679a54f"
RELEASE = HERE / "release" / ROM_SHA256[:8]
REACH = HERE.parent / "undertaking-reach/release/69e50c3b/checks/economy"
CARDS = ("undertaking.gbc", "undertaking-volatile.gbc", "undertaking.noi")
NATIVE = ("capital", "tutorial", "streets", "maps", "rail", "frontier",
          "panorama", "saturation", "passages", "deep", "sprites",
          "counter", "recovery", "restart")
ENDINGS = ("sealed", "usurped", "devoured", "ascended")
BOOKS = ("smoke", "boundaries", "public", "volatile", "known", "legacy")
MODELS = ("balance", "opening", "lending", "compiler", "codex", "trail", "ink", "atlas")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def pack(build, dest):
    spec = spec_from_file_location("player_kit", CODICES/"package.py")
    kit = module_from_spec(spec)
    spec.loader.exec_module(kit)
    return kit.package(build, dest)


def take(src, dest, name):
    if Path(name).is_absolute() or ".." in Path(name).parts:
        raise ValueError(f"Expected a relative evidence path, got {name}")
    path = dest / name
    path.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(src / name, path)


def archive(build, extra, dest):
    if not __debug__:
        raise RuntimeError("Enable Python assertions for release checks")
    build = build.resolve()
    player = build / "playtest"
    reader = build / "codex-proof"
    run = read(player / "qualification.json")
    book = read(reader / "qualification.json")
    assert len(run["suites"]) == 35 and len(book["checks"]) == 19
    assert ROM_SHA256 == run["rom_sha256"] == book["build"]["undertaking.gbc"] == digest(build / CARDS[0])
    rebuild = read(extra / "rebuild.json")
    assert rebuild["worktree_clean"]
    for entry in run["suites"].values():
        assert rebuild["identical_native_reports"][entry["report"]] == entry["sha256"], entry["report"]
        assert rebuild["sources"][entry["source"]] == entry["source_sha256"], entry["source"]
    for report in ("budget.json", "pans/pans.json", "counter-cores/summary.json",
                   "network/summary.json", "consumer/browser.json",
                   "site/archive.json", "site/local-worker.json"):
        assert read(extra / report)["rom_sha256"] == ROM_SHA256, report
    name = run["rom_sha256"][:8]
    dest.mkdir(exist_ok=True, parents=True)
    release = dest / name
    if release.exists():
        raise FileExistsError(f"{release} already exists. Use a fresh staging folder.")
    with TemporaryDirectory(dir=dest) as temporary:
        scratch = Path(temporary)
        folder = scratch / name
        tests = folder / "checks"
        tests.mkdir(parents=True)
        kit = pack(build, scratch)
        assert kit["release"] == name
        dump(tests / "kit.json", kit)
        take(scratch, folder, kit["archive"])
        for item in CARDS:
            take(build, folder, item)
        (folder / "SHA256SUMS").write_text("".join(
            f"{digest(folder / item)}  {item}\n" for item in sorted(CARDS)))
        for item in ("qualification.json", "offline.json", "album-qa.json"):
            take(player, tests, item)
        for entry in run["suites"].values():
            take(player, tests, entry["report"])
        for item in ENDINGS:
            take(player, tests, item + "/run.json")
            for path in (player / item).glob("*.png"):
                take(player, tests, path.relative_to(player))
        # Keep the original, lossless screenshots of the new systems
        # beside their controller traces. The kit also has a searchable
        # album of the older mine, trading and ending routes.
        for item in NATIVE:
            # Sprite subfolders are additional state fixtures, separate
            # from the capture list in sprites/qualification.json.
            pattern = "*.png" if item == "sprites" else "**/*.png"
            for path in (player / item).glob(pattern):
                take(player, tests, path.relative_to(player))
        # The counter report has ledger results. Its frame schedules and
        # signed batteries are separate outputs needed for cold replays.
        for item in ("pad.json", "surplus/signed.sav", "purchase/signed.sav"):
            take(player / "counter", tests / "counter", item)
        for item in ("deed.sav", "sales.json"):
            take(REACH, tests / "baseline", item)
        target = tests / "codex"
        take(reader, target, "qualification.json")
        for entry in book["checks"].values():
            take(reader, target, entry["log"])
        for item in book["reports"]:
            if item != "Field-Codex.html":
                take(reader, target, item)
        for item in BOOKS:
            for path in (reader / "book" / item).iterdir():
                if path.suffix in (".json", ".png"):
                    take(reader, target, path.relative_to(reader))
        for item in MODELS:
            take(build, tests / "model", item + ".json")
        for item in ("budget.json", "rebuild.json", "model/host.txt", "model/stock.txt"):
            take(extra, tests, item)
        for item in ("hardware", "cores", "network", "site", "consumer",
                     "counter-cores", "film", "pans"):
            directory = extra / item
            for path in directory.rglob("*"):
                if path.is_file() and path.suffix in (".json", ".png", ".csv", ".txt", ".sav"):
                    take(extra, tests, path.relative_to(extra))
        take(extra, folder, "the-salt-line.mp4")
        # The manifest covers complete files, including the tests and film.
        # This also detects omitted files in a partial or sparse checkout.
        dump(folder / "files.json", {
            path.relative_to(folder).as_posix(): digest(path)
            for path in sorted(folder.rglob("*")) if path.is_file()})
        folder.rename(release)
    return release


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--build", type=Path, default=ROOT/"mine/build/campaign")
    parser.add_argument("--extras", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    print(archive(args.build, args.extras, args.out))
