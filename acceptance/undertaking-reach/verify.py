"""Independently reconcile the checked-in cartridge, player kit and native captures."""
from argparse import ArgumentParser
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
from struct import unpack
from zipfile import ZipFile

from archive import BOOKS, CARDS, NATIVE, ROOT, digest, read

# The current Sites pin moves with each release. Retain the original Reach identity.
ROM_SHA256 = "69e50c3bdad1b99ee9a1aaadf12e602a83cd29da231b51d5259f3a040a71d1e8"
RELEASE = Path("acceptance/undertaking-reach/release") / ROM_SHA256[:8]


def cartridge(path, expected, header):
    rom = path.read_bytes()
    assert len(rom) == 1 << 20 and digest(path) == expected
    assert rom[0x143] == 0xc0 and rom[0x147:0x14a] == bytes(header)
    assert rom[0x14d] == (-sum(rom[0x134:0x14d])-25) % 256
    assert int.from_bytes(rom[0x14e:0x150], "big") == (sum(rom[:0x14e])+sum(rom[0x150:])) % 65536
    return rom


def native_png(path):
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and unpack(">II", data[16:24]) == (160, 144), path
    return sha256(data).hexdigest()


def images(record):
    if isinstance(record, list):
        return sum((images(v) for v in record), Counter())
    if isinstance(record, dict):
        if isinstance(record.get("captures"), dict):
            return Counter(c["sha256"] for c in record["captures"].values())
        return sum((images(v) for v in record.values()), Counter())
    return Counter()


def archive_zip(path, kit, rom):
    assert path.stat().st_size == kit["bytes"] and digest(path) == kit["sha256"]
    with ZipFile(path) as player:
        assert sorted(player.namelist()) == sorted(kit["files"])
        for member, expected in kit["files"].items():
            assert sha256(player.read(member)).hexdigest() == expected, member
        match = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", player.read("Undertaking.html"))
        assert match and b64decode(match[1], validate=True) == player.read("undertaking.gbc") == rom
        for row in player.read("SHA256SUMS").decode().splitlines():
            expected, name = row.split()
            assert kit["files"][name] == expected


def verify(folder, candidate, sources):
    if not __debug__:
        raise RuntimeError("Enable Python assertions for release verification")
    checks = folder / "checks"
    book = checks / "codex"
    run = read(checks / "qualification.json")
    gate = read(book / "qualification.json")
    kit = read(checks / "kit.json")
    assert run["rom_sha256"] == ROM_SHA256 and kit["release"] == folder.name == ROM_SHA256[:8]
    files = read(folder / "files.json")
    assert set(files) == {p.relative_to(folder).as_posix() for p in folder.rglob("*")
                          if p.is_file() and p != folder/"files.json"}
    for item, expected in files.items():
        assert digest(folder / item) == expected, item
    for item in CARDS:
        assert files[item] == kit["files"][item] == gate["build"][item], item
    assert (folder / "SHA256SUMS").read_text() == "".join(
        f"{files[item]}  {item}\n" for item in sorted(CARDS))
    main = cartridge(folder / CARDS[0], ROM_SHA256, (0x1b, 5, 2))
    alt = cartridge(folder / CARDS[1], run["volatile_sha256"], (0x19, 5, 0))
    assert [i for i,(a,b) in enumerate(zip(main, alt)) if a != b] == run["header_change_offsets"]
    assert files[CARDS[2]] == run["symbols_sha256"]
    archive_zip(candidate or folder / kit["archive"], kit, main)
    offline = read(checks / "offline.json")
    assert not offline["external_requests"] and not offline["page_errors"]
    assert offline["previous_deed"]["versions"] == [4, 5] and offline["previous_deed"]["bytes"] == 8192
    assert offline["rom_sha256"] == ROM_SHA256
    assert kit["files"]["Undertaking.html"] == offline["html_sha256"] == gate["build"]["Undertaking.html"]
    assert kit["files"]["Field-Codex.html"] == gate["reports"]["Field-Codex.html"]
    album = read(checks/"album-qa.json")
    assert album["passed"] and album["html_sha256"] == kit["files"]["Playtest-Album.html"]
    assert digest(checks / "sealed/run.json") == gate["build"]["run.json"]
    for name, expected in gate["reports"].items():
        if name != "Field-Codex.html":
            assert digest(book / name) == expected, name
    assert len(run["suites"]) == 32 and len(gate["checks"]) == 19
    for base, group, entry in ((checks, run["suites"], "report"), (book, gate["checks"], "log")):
        for v in group.values():
            assert digest(base / v[entry]) == v["sha256"], v[entry]
            if sources:
                assert digest(ROOT / v["source"]) == v["source_sha256"], v["source"]
    rebuild = read(checks/"rebuild.json")
    assert rebuild["worktree_clean"] and len(rebuild["identical_products"]) == 12
    assert rebuild["identical_native_reports"] == {test["report"]: test["sha256"]
                                                  for test in run["suites"].values()}
    for product, expected in rebuild["identical_products"].items():
        if product in kit["files"]:
            assert kit["files"][product] == expected, product
        elif (checks/"model"/product).exists():
            assert digest(checks/"model"/product) == expected, product
    count = 0
    for name in NATIVE:
        report = checks / run["suites"][name]["report"]
        data = read(report)
        assert data["rom_sha256"] == ROM_SHA256, name
        captures = images(data)
        assert captures and captures == Counter(native_png(f) for f in report.parent.rglob("*.png")), name
        count += sum(captures.values())
    assert read(checks / "capital/capital.json")["ending"] == "SEALED"
    assert read(checks / "tutorial/tutorial.json")["contextual_lessons"] == 40
    pan = read(checks/"pans/pans.json")
    assert pan["movements"] == 716 and pan["rom_sha256"] == ROM_SHA256
    for name, captured in pan["captures"].items():
        assert native_png(checks/"pans"/(name+".png")) == captured["sha256"], name
    net = read(checks/"network/summary.json")
    assert net["rom_sha256"] == ROM_SHA256 and net["symbols_sha256"] == run["symbols_sha256"]
    assert net["totals"]["stack_reserve"] > 0 and net["totals"]["uniform_after_entry"] == 0
    for counter in ("blocked_vram", "blocked_palette", "blocked_oam", "active_dma",
                    "active_scroll", "clipped"):
        assert net["totals"]["counters"][counter] == 0, counter
    for image in net["screens"]:
        assert native_png(checks/"network"/image["path"]) == image["sha256"], image["path"]
    site = read(checks/"site/local-worker.json")
    assert site["local_worker"] and not site["published"]
    assert site["rom_sha256"] == ROM_SHA256 and site["html_sha256"] == offline["html_sha256"]
    for key in ("reports", "selected_screenshots"):
        for file, expected in site[key].items():
            assert digest(checks/"site"/file) == expected, file
    film = read(checks/"film/the-salt-line.json")
    colour = read(checks/"film/colour-check.json")
    assert film["tape_sha256"] == run["suites"]["capital"]["sha256"]
    assert film["rom_sha256"] == colour["rom_sha256"] == ROM_SHA256
    assert film["mp4_sha256"] == colour["mp4_sha256"] == files["the-salt-line.mp4"]
    coverage = read(book / "book/coverage.json")
    model = checks / "model/codex.json"
    assert digest(model) == gate["build"]["codex.json"] == coverage["manifest_sha256"]
    text = read(model)
    assert text["leaves"] == coverage["public"]["checked_pages"]
    assert sum(len(page["targets"]) for r in text["records"] for page in r["pages"]) == coverage["public"]["followed_edges"]
    if sources:
        for item, expected in text["inputs"].items():
            assert digest(ROOT / "mine" / item) == expected, item
        for item, expected in read(checks / "rebuild.json")["sources"].items():
            assert digest(ROOT / item) == expected, item
    for case in BOOKS:
        base = book / "book" / case
        result = read(base / "result.json")
        assert result == coverage[case] and result["pad_sha256"] == digest(base / "pad.json")
        assert result["index_sha256"] == digest(base / "index.json")
        pad = read(base / "pad.json")
        assert pad["rom_sha256"] == (run["volatile_sha256"] if case == "volatile" else ROM_SHA256)
        assert len(pad["captures"]) == result["png"] == result["cold_matches"]
        for name, meta in pad["captures"].items():
            assert native_png(base / (name + ".png")) == meta["sha256"]
            count += 1
    core = read(checks / "cores/reader.json")
    assert core["rom_sha256"] == ROM_SHA256 and not any(core["mismatched_pixels"].values())
    assert digest(checks / "cores/reader/pad.json") == core["pad_sha256"]
    for engine in ("pyboy","sameboy"):
        for name, screen in core[engine]["screens"].items():
            assert native_png(checks / "cores/reader" / engine / (name+".png")) == screen["sha256"]
    shaft = read(checks / "hardware/secondcore/report.json")
    assert shaft["rom_sha256"] == ROM_SHA256 and shaft["orders"] == 75
    assert digest(checks / "hardware/secondcore/pad.csv") == shaft["pad_sha256"]
    print(f"PASS {folder.name}, 32 cartridge suites, 19 reader checks, "
          f"{count} map, tutorial, route and book captures, {len(files)} files and offline kit")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, default=ROOT / RELEASE)
    parser.add_argument("--kit", type=Path, help="Verify a downloaded copy of the player ZIP")
    parser.add_argument("--sources", action="store_true", help="Compare the active checkout to the locked inputs")
    args = parser.parse_args()
    verify(args.release, args.kit, args.sources)
