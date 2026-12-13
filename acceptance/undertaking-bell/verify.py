"""Verify the shipped Sixth Bell kit without a compiler or network."""
from argparse import ArgumentParser
from base64 import b64decode
import json
from pathlib import Path
import re
from struct import unpack
from zipfile import ZipFile

from art import verify_plate
from release import PRIOR, RELEASE, ROM, ROOT, VISITS, digest, read, sha, sources, sums


def cartridge(data, rom_hash=ROM):
    assert len(data) == 1048576 and sha(data) == rom_hash
    assert data[0x143] == 0xc0 and data[0x147:0x14a] == bytes([0x1b, 5, 2])
    assert data[0x14d] == (-sum(data[0x134:0x14d]) - 25) % 256
    assert int.from_bytes(data[0x14e:0x150], "big") == (sum(data[:0x14e]) + sum(data[0x150:])) % 65536


def embedded(html, rom):
    copies = re.findall(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
    assert len(copies) == 1 and b64decode(copies[0], validate=True) == rom


def verify_visits(dest, rom, kit, rom_hash=ROM):
    r = dest / "visits"
    test = read(r / "checks/browser.json")
    assert test["rom_sha256"] == rom_hash and test["player_sha256"] == kit["files"]["Undertaking.html"]
    assert test["ordinary_storage_writes"] == 0 and test["corrupt_journals_rejected"] == 2
    assert not any(test[k] for k in ("external_requests", "console", "page_errors"))
    name = f"Undertaking-Saved-Shifts-{rom_hash[:8]}.zip"
    with ZipFile(dest / name) as z:
        assert len(z.namelist()) == len(VISITS) + 3 and not z.testzip()
        assert z.read("SHA256SUMS").decode() == "".join(
            f"{sha(z.read(f))}  {f}\n" for f in sorted(z.namelist()) if f != "SHA256SUMS")
        html = z.read("Saved-shifts.html")
        embedded(html, rom)
        assert sha(html) == test["html_sha256"]
        visitor = json.JSONDecoder().raw_decode(html.split(b"const visitor=", 1)[1].decode())[0]
        assert visitor["source"] == test["player_sha256"]
        assert tuple(e["slug"] for e in visitor["entries"]) == VISITS
        for entry in visitor["entries"]:
            slug = entry["slug"]
            meta = read(r / "journals" / (slug + ".json"))
            save = z.read("saves/" + slug + ".sav")
            assert len(save) == 8192 and save == b64decode(entry["data"], validate=True)
            assert meta["rom_sha256"] == rom_hash
            assert sha(save) == digest(r / "journals" / (slug + ".sav")) == meta["save_sha256"]
            assert meta["image_sha256"] == digest(r / "journals" / (slug + ".png"))
            assert sha(b64decode(entry["image"], validate=True)) == meta["image_sha256"]
            played = test["runs"][slug]
            assert played["source_sha256"] == sha(save) and played["preview_frame"] == meta["preview_frame"]
            assert played["resigned_sha256"] == meta["roundtrip"]["save_sha256"]
            for key in ("turn", "cash", "seed", "preview", "action", "goal"):
                assert entry[key] == meta[key]
            if slug == "freight":
                assert played["next_shift_sha256"] == digest(dest / "checks/tenders/sponsor/journal.sav")
                assert sha(save) == digest(dest / "checks/tenders/setup/journal.sav")
    return test


def verify_orders(checks, run, rom, rom_hash=ROM):
    base = checks / "tenders"
    trial = read(base / "tenders.json")
    assert digest(base / "tenders.json") == run["suites"]["tenders"]["sha256"]
    assert trial["rom_sha256"] == run["rom_sha256"] == rom_hash
    assert trial["symbols_sha256"] == run["symbols_sha256"]
    assert trial["setup"]["loaded_sha256"] == digest(ROOT / trial["source"])
    assert trial["setup"]["saved"]["inventory"][3] == 2
    art = read(checks / "mail.json")
    offsets = art.pop("offsets")
    assert verify_plate(rom, offsets, trial["setup"]["night_mail"]) == art
    for key in ("setup", "idle", "invoice", "sponsor", "reload"):
        branch = trial[key]
        for name, meta in branch["replay"]["captures"].items():
            frame = base / key / (name + ".png")
            assert digest(frame) == meta["sha256"]
            assert unpack(">II", frame.read_bytes()[16:24]) == (160, 144)
        if "saved_sha256" in branch:
            assert digest(base / key / "journal.sav") == branch["saved_sha256"]
    idle = trial["idle"]["after"]
    for k, payment, support in (("invoice", 36, 2), ("sponsor", 12, 3)):
        branch = trial[k]
        assert branch["loaded_sha256"] == trial["setup"]["saved_sha256"]
        end = branch["after"]
        assert end["cash"] - idle["cash"] == payment == branch["quoted"]
        assert end["votes"][0] == support and end["turn"] == 23
        assert end["rng"] == idle["rng"] and end["inventory"][3] == 1
    assert trial["reload"]["loaded_sha256"] == trial["sponsor"]["saved_sha256"]
    assert trial["reload"]["quoted"] == 43 and trial["reload"]["after"]["inventory"][3] == 0
    old = read(checks / "continuity/summary.json")
    assert old["passed"] and old["rom_sha256"] == rom_hash
    assert old["witness_rom_sha256"] == digest(PRIOR / "release/1d7fb4c5/undertaking.gbc")
    assert set(old["visits"]) == set(VISITS[1:]) and set(old["counter"]) == {"surplus", "purchase"}
    for slug, record in old["visits"].items():
        assert digest(PRIOR / "visits/1d7fb4c5/journals" / (slug + ".sav")) == record["resave"]["save_sha256"]
        assert digest(checks / "continuity" / slug / "outcome.png") == record["witness_outcome_sha256"]


def verify(dest, compare_sources=False, site=None, rom_hash=ROM, extras=()):
    if not __debug__:
        raise RuntimeError("Enable Python assertions")
    assert (dest / "SHA256SUMS").read_text() == sums(dest)
    checks = dest / "checks"
    rom = (dest / "undertaking.gbc").read_bytes()
    cartridge(rom, rom_hash)
    run, book, kit = (read(checks / f) for f in ("qualification.json", "guide.json", "kit.json"))
    products = read(checks / "rebuild.json")
    assert len(run["suites"]) == 36 + len(extras) and len(book["checks"]) == 19
    assert run["rom_bytes"] == len(rom) and run["sram_bytes"] == 8192
    assert len(run["bank_bytes"]) == 64 and max(run["bank_bytes"]) <= 16384
    if compare_sources:
        assert sources() == products["inputs"]
        for entry in (*run["suites"].values(), *book["checks"].values()):
            assert digest(ROOT / entry["source"]) == entry["source_sha256"], entry["source"]
    for name, key in (("undertaking.gbc", "rom_sha256"), ("undertaking-volatile.gbc", "volatile_sha256"),
                      ("undertaking.noi", "symbols_sha256")):
        actual = digest(dest / name)
        assert actual == products["products"][name] == kit["files"][name] == run[key] == book["build"][name]
    path = dest / kit["archive"]
    assert digest(path) == kit["sha256"] and path.stat().st_size == kit["bytes"]
    with ZipFile(path) as z:
        assert sorted(z.namelist()) == sorted(kit["files"]) and not z.testzip()
        assert all(sha(z.read(k)) == v for k, v in kit["files"].items())
        embedded(z.read("Undertaking.html"), rom)
        assert z.read("undertaking.gbc") == rom
        assert sha(z.read("Field-Codex.html")) == book["reports"]["Field-Codex.html"]
        album = read(checks / "album-qa.json")
        assert album["passed"] and album["html_sha256"] == sha(z.read("Playtest-Album.html"))
        assert album["reach"]["tenders"] == 16 and not album["external_requests"]
        offline = read(checks / "offline.json")
        assert offline["html_sha256"] == sha(z.read("Undertaking.html")) == products["products"]["Undertaking.html"]
        assert offline["rom_sha256"] == rom_hash and not offline["page_errors"] and not offline["external_requests"]
    with ZipFile(checks / "reports.zip") as z:
        assert not z.testzip()
        for entry in run["suites"].values():
            assert sha(z.read("playtest/" + entry["report"])) == entry["sha256"]
        for key, value in book["reports"].items():
            if key != "Field-Codex.html":
                assert sha(z.read("codex-proof/" + key)) == value
    verify_orders(checks, run, rom, rom_hash)
    test = verify_visits(dest, rom, kit, rom_hash)
    assert len(test["runs"]) == 7
    if site:
        with ZipFile(site) as z:
            assert not z.testzip() and "server/wrangler.json" in z.namelist()
            assert json.loads(z.read(".openai/hosting.json")) == {"d1": None, "r2": None}
            assert sha(z.read("client/play.html")) == kit["files"]["Undertaking.html"]
            embedded(z.read("client/play.html"), rom)
    print("PASS", rom_hash, len(run["suites"]), "cartridge suites, 19 guide checks, eight station cels, seven visits and eight older journals")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, default=RELEASE)
    parser.add_argument("--sources", action="store_true")
    parser.add_argument("--site", type=Path)
    args = parser.parse_args()
    verify(args.release, args.sources, args.site)
