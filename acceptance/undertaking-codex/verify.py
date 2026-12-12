"""Check the archived playtest and optionally a locally downloaded player kit."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from struct import unpack
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RELEASE = HERE / "release/49da9ceb"
CHECKS = RELEASE / "checks"
GATE = CHECKS / "codex"
BOOK = GATE / "book"


def read(f):
    return json.loads(f.read_text())


def check(f, expected):
    data = f.read_bytes()
    if sha256(data).hexdigest() != expected:
        raise ValueError(f"Digest mismatch for {f}")
    return data


def cartridge(f, digest, header):
    rom = check(f, digest)
    assert len(rom) == 1 << 20
    assert rom[0x143] == 0xc0 and rom[0x147:0x14a] == bytes(header)
    assert rom[0x14d] == (-sum(rom[0x134:0x14d])-25) % 256
    assert int.from_bytes(rom[0x14e:0x150], "big") == (sum(rom[:0x14e])+sum(rom[0x150:])) % 65536
    return rom


def verify(kit, sources):
    if not __debug__:
        raise ValueError("Python assertions must be enabled")
    campaign, book = (read(p / "qualification.json") for p in (CHECKS, GATE))
    package = read(CHECKS / "kit.json")
    files = package["files"]
    assert package["release"] == RELEASE.name == campaign["rom_sha256"][:8]
    images = {}
    for name, key in [("undertaking.gbc", "rom_sha256"),
                      ("undertaking-volatile.gbc", "volatile_sha256"),
                      ("undertaking.noi", "symbols_sha256")]:
        images[name] = files[name]
        assert files[name] == campaign[key] == book["build"][name]
    main = cartridge(RELEASE / "undertaking.gbc", campaign["rom_sha256"], (0x1b, 5, 2))
    alt = cartridge(RELEASE / "undertaking-volatile.gbc", campaign["volatile_sha256"], (0x19, 5, 0))
    assert [i for i, (a, b) in enumerate(zip(main, alt)) if a != b] == campaign["header_change_offsets"]
    check(RELEASE / "undertaking.noi", campaign["symbols_sha256"])
    assert (RELEASE / "SHA256SUMS").read_text() == "".join(
        f"{digest}  {name}\n" for name, digest in sorted(images.items()))

    assert len(campaign["suites"]) == 24 and len(book["checks"]) == 19
    for group, base, field in [(campaign["suites"], CHECKS, "report"), (book["checks"], GATE, "log")]:
        for entry in group.values():
            check(base / entry[field], entry["sha256"])
            if sources:
                check(ROOT / entry["source"], entry["source_sha256"])
    assert files["Undertaking.html"] == book["build"]["Undertaking.html"]
    assert files["Playtest-Album.html"] == read(CHECKS / "album-qa.json")["html_sha256"]
    assert files["Field-Codex.html"] == book["reports"]["Field-Codex.html"]
    check(CHECKS / "sealed/run.json", book["build"]["run.json"])
    for name, digest in book["reports"].items():
        if name != "Field-Codex.html":
            check(GATE / name, digest)

    coverage = read(BOOK / "coverage.json")
    assert coverage["manifest_sha256"] == book["build"]["codex.json"]
    manifest = json.loads(check(CHECKS / "model/codex.json", coverage["manifest_sha256"]))
    if sources:
        for name, digest in manifest["inputs"].items():
            check(ROOT / "mine" / name, digest)
    pages = [page for record in manifest["records"] for page in record["pages"]]
    assert coverage["public"]["checked_pages"] == manifest["leaves"] == len(pages)
    assert coverage["public"]["followed_edges"] == sum(len(page["targets"]) for page in pages)
    captures = 0
    for case in ("smoke", "boundaries", "public", "volatile", "known", "legacy"):
        folder, result = BOOK / case, coverage[case]
        assert read(folder / "result.json") == result
        check(folder / "index.json", result["index_sha256"])
        pad = json.loads(check(folder / "pad.json", result["pad_sha256"]))
        key = "volatile_sha256" if case == "volatile" else "rom_sha256"
        assert pad["rom_sha256"] == result["rom_sha256"] == campaign[key]
        assert len(pad["captures"]) == result["png"] == result["cold_matches"]
        for name, screen in pad["captures"].items():
            png = check(folder / (name + ".png"), screen["sha256"])
            assert png[:8] == b"\x89PNG\r\n\x1a\n" and unpack(">II", png[16:24]) == (160, 144)
            captures += 1
    for case in ("reader", "prior"):
        core = CHECKS / "cores"
        record = read(core / (case + ".json"))
        check(core / case / "pad.json", record["pad_sha256"])
        if case == "reader":
            assert record["rom_sha256"] == campaign["rom_sha256"]
            assert record["manifest_sha256"] == coverage["manifest_sha256"]
        assert not any(record["mismatched_pixels"].values())
        for engine in ("pyboy", "sameboy"):
            for name, screen in record[engine]["screens"].items():
                check(core / case / engine / (name + ".png"), screen["sha256"])
    video = read(CHECKS / "compare/replay.json")
    assert video["rom_sha256"] == campaign["rom_sha256"]
    check(RELEASE / "first-shift.mp4", video["video_sha256"])
    for route in ("stay", "ride"):
        folder = CHECKS / "compare" / route
        trace = json.loads(check(folder / "trace.json", video[route]["trace_sha256"]))
        assert trace["rom_sha256"] == campaign["rom_sha256"]
        for name, entry in trace["proof"]["captures"].items():
            check(folder / (name + ".png"), entry["sha256"])
    if kit:
        check(kit, package["sha256"])
        with ZipFile(kit) as z:
            assert sorted(z.namelist()) == sorted(files)
            for name, digest in files.items():
                assert sha256(z.read(name)).hexdigest() == digest, name
    print(f'PASS {RELEASE.name}, {captures} native captures, 24 campaign suites, 19 reader checks')


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--kit", type=Path, help="also verify a local ZIP against the reviewed release")
    parser.add_argument("--sources", action="store_true", help="also compare this checkout with the tested inputs")
    options = parser.parse_args()
    verify(options.kit, options.sources)
