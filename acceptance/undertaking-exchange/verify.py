"""Independently reconcile the checked-in cartridge, player kit and native captures."""
from argparse import ArgumentParser
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from pathlib import Path
import re
from struct import unpack
from zipfile import ZipFile

from archive import BOOKS, CARDS, MODELS, NATIVE, REACH, RELEASE, ROM_SHA256, ROOT, digest, read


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


def monitored(checks, name, run):
    base = checks / name
    result = read(base / "summary.json")
    assert result["rom_sha256"] == ROM_SHA256 and result["symbols_sha256"] == run["symbols_sha256"]
    totals = result["totals"]
    assert totals["stack_reserve"] > 0 and totals["uniform_after_entry"] == 0
    assert totals["objects"] <= 40 and totals["objects_per_line"] <= 10
    for counter in ("blocked_vram", "blocked_palette", "blocked_oam", "active_dma",
                    "active_scroll", "clipped"):
        assert totals["counters"][counter] == 0, counter
    for image in result["screens"]:
        assert native_png(base / image["path"]) == image["sha256"], image["path"]
    return result


def journals(path):
    """Read the two signed payloads independently of the emulator's RAM fill."""
    data = path.read_bytes()
    assert len(data) == 8192
    records = []
    for number in range(2):
        slot = data[4096 * number:4096 * (number + 1)]
        header = slot[4080:4093]
        assert header[:3] == b"UT\x05"
        size = int.from_bytes(header[10:12], "little")
        assert 0 < size <= 4080
        records.append(dict(number=number, turn=int.from_bytes(header[7:9], "little"),
                            size=size, sha256=sha256(slot[:size] + header).hexdigest()))
    return records


def counter(checks, run, network):
    base = checks / "counter"
    orders = read(base / "counter.json")
    pad = read(base / "pad.json")
    cases = orders["tests"]
    prior = read(checks / "baseline/sales.json")
    previous = prior["tests"]["surplus-10"]
    assert orders["baseline_rom"] == prior["rom"] and prior["rom"].startswith("69e50c3b")
    assert orders["opening"] == prior["opening"] and orders["opening"]["turn"] == 64
    assert orders["seed"] == prior["seed"] == "51A7"
    assert orders["deed_sha256"] == digest(checks / "baseline/deed.sav")
    assert cases["surplus"]["final"] == cases["singles"]["final"] == previous["final"]
    assert cases["surplus"]["sold"] == previous["sold"] == [23, 16, 11]
    assert cases["surplus"]["controls"] == 29 < previous["controls"] == 61
    assert cases["surplus"]["frames"] < previous["frames"]
    for route in ("surplus", "purchase"):
        resumed = cases[route + "-resume"]
        assert resumed["restored"] and resumed["final"] == cases[route]["final"]
        assert journals(base / route / "signed.sav") == resumed["journal_records"]
    for route in ("overshoot", "overbuy"):
        trial = cases[route]
        assert len(trial["steps"]) == 6 and not trial["changed"]
        assert trial["final"] == trial["empty"] == prior["tests"][route]["empty"]
    peer = monitored(checks, "counter-cores", run)
    for field in ("rom_sha256", "symbols_sha256", "deed_sha256", "seed", "opening"):
        assert peer[field] == orders[field], field
    assert peer["monitor_sha256"] == network["monitor_sha256"]
    assert peer["pyboy_pad_sha256"] == digest(base / "pad.json")
    assert peer["lots"]["pyboy"] == orders["comparison"]["lots"]
    assert set(cases) == set(pad) == set(peer["cases"]) and len(pad) == 10
    for name, final in peer["balances"].items():
        assert cases[name]["final"] == final, name
    animated = 0
    for name, route in pad.items():
        other = peer["cases"][name]
        assert other["presses"] == len(route["pad"]) and other["pyboy_frames"] == route["frames"]
        assert other["journals"] == route["journal_records"] == cases[name]["journal_records"]
        for stem, difference in other["harbor_differences"].items():
            assert route["captures"][stem]["page"] in ("GOOD", "MARKET") and 0 < difference <= 12
            animated += 1
    assert animated == peer["animated_harbor"] == 4
    assert peer["matched_rgb555"] + animated == sum(len(t["captures"]) for t in pad.values())
    return orders


def exchange_browser(checks, orders, worker):
    base = checks / "consumer"
    browser = read(base / "browser.json")
    pad = read(base / "pad.json")
    assert not browser["page_errors"] and not browser["external_requests"]
    for key in ("rom_sha256", "symbols_sha256", "deed_sha256", "seed", "opening"):
        assert browser[key] == orders[key], key
    for key in ("rom_sha256", "html_sha256", "deed_sha256", "signed_sha256", "pad_sha256", "totals"):
        assert browser[key] == worker[key], key
    assert browser["pad_sha256"] == digest(base / "pad.json")
    assert browser["signed_sha256"] == digest(checks / "counter/surplus/signed.sav")
    assert browser["shift"] == 64 and browser["units"] == orders["tests"]["surplus"]["sold"]
    assert browser["sale_inputs"] == 29 < browser["previous_inputs"] == 61
    assert pad.keys() == browser["runs"].keys() == worker["cases"].keys()
    assert set(pad) == {"surplus", "resumed", "purchase", "controls", "hold", "overshoot", "overbuy"}
    for name, route in pad.items():
        offline = browser["runs"][name]
        local = worker["cases"][name]
        assert offline["frames"] == local["frames"] == route["frames"]
        assert offline["inputs"] == local["inputs"] == len(route["pad"])
        assert offline["closing"] == route["closing"]
        # The keyboard controls route signs one sale and buys it back.
        # The longer native controls route cancels each quote.
        if name == "controls":
            assert route["closing"]["inventory"] == orders["opening"]["inventory"]
            assert route["closing"]["cash"] == orders["opening"]["cash"] - 2
        else:
            key = "surplus-resume" if name == "resumed" else name
            assert route["closing"] == orders["tests"][key]["final"], name
        captures = route["captures"]
        assert len(captures) == offline["exact_lcds"]
        assert local["rgb555_sha256"] == {k: v["rgb555_sha256"] for k, v in captures.items()}
        for stem, photo in captures.items():
            assert native_png(base / name / (stem + ".png")) == photo["sha256"], stem
    assert browser["totals"] == dict(boots=len(pad), matched_save_bytes=8192,
        exact_lcds=sum(len(v["captures"]) for v in pad.values()),
        frames=sum(v["frames"] for v in pad.values()), inputs=sum(len(v["pad"]) for v in pad.values()))


def districts(checks, run, worker):
    recovery = read(checks / "recovery/recovery.json")
    restart = read(checks / "restart/restart.json")
    assert recovery["symbols_sha256"] == restart["symbols_sha256"] == run["symbols_sha256"]
    assert restart["source_sha256"] == run["suites"]["restart"]["source_sha256"]
    cases = restart["cases"]
    assert not cases["unguided"]["notes"] and not any(cases["stopped"]["flags_after"])
    assert cases["guided-same"]["flags"] == cases["resume"]["flags"]
    assert cases["guided-same"]["seed_after"] == "51A7" != cases["guided-reroll"]["seed_after"]
    assert cases["guided-same"]["replay"]["journal_records"] == cases["resume"]["replay"]["journal_records"]
    routes = {"restart/" + key: value["replay"] for key, value in cases.items()}
    routes.update({"recovery/" + boot["name"]: boot for boot in recovery["boots"]})
    opposed = routes["recovery/0BB0"]["captures"]
    assert opposed["opposed"]["expenses"] == opposed["terms"]["expenses"] + 12
    assert opposed["favour-spent"]["support"] == 3 and not opposed["favour-spent"]["leverage"]
    ward = routes["recovery/8FFF"]["captures"]
    assert ward["closed-remedy"]["page"] == "UPKEEP" and ward["stalled-remedy"]["page"] == "WARD"
    assert ward["collecting"]["support"] == 1 and ward["next-bank"]["stage"] == 1
    assert routes.keys() == worker["cases"].keys() and len(routes) == 7
    for key, route in routes.items():
        case = worker["cases"][key]
        suite = key.split("/")[0]
        assert case["report_sha256"] == run["suites"][suite]["sha256"]
        assert case["frames"] == route["frames"] and case["inputs"] == len(route["pad"])
        assert case["signed"] == route["journal_records"]
        assert case["rgb555_sha256"].keys() == route["captures"].keys()
    assert worker["totals"]["exact_lcds"] == sum(len(r["captures"]) for r in routes.values())


def sites(checks, run, offline, orders, site_zip):
    base = checks / "site"
    site = read(base / "local-worker.json")
    artifact = read(base / "archive.json")
    assert site["local_worker"] and not site["published"] and not artifact["published"]
    assert site["rom_sha256"] == artifact["rom_sha256"] == ROM_SHA256
    assert site["html_sha256"] == artifact["html_sha256"] == offline["html_sha256"]
    if site_zip:
        assert digest(site_zip) == artifact["sha256"] and site_zip.stat().st_size == artifact["bytes"]
        with ZipFile(site_zip) as package:
            assert len(package.namelist()) == artifact["members"] and not package.testzip()
            assert sha256(package.read("client/play.html")).hexdigest() == site["html_sha256"]
    for key in ("reports", "selected_screenshots"):
        for file, expected in site[key].items():
            assert digest(base / file) == expected, file
    campaign = read(base / "staging.json")["campaign"]
    assert campaign["rom_sha256"] == ROM_SHA256 and campaign["files"]["play.html"] == site["html_sha256"]
    for name in ("local-wards/worker.json", "local-exchange/worker.json",
                 "local-reach/worker.json", "results/browser.json"):
        report = read(base / name)
        assert report["rom_sha256"] == ROM_SHA256 and report["html_sha256"] == site["html_sha256"]
        assert not report["errors"] and not report["blocked"] and not report["external_requests"]
    exchange = read(base / "local-exchange/worker.json")
    wards = read(base / "local-wards/worker.json")
    assert exchange["totals"] == site["exchange"] and wards["totals"] == site["district_and_restart"]
    exchange_browser(checks, orders, exchange)
    districts(checks, run, wards)


def verify(folder, candidate, sources, site_zip=None):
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
    assert len(run["suites"]) == 35 and len(gate["checks"]) == 19
    for base, group, entry in ((checks, run["suites"], "report"), (book, gate["checks"], "log")):
        for v in group.values():
            assert digest(base / v[entry]) == v["sha256"], v[entry]
            if sources:
                assert digest(ROOT / v["source"]) == v["source_sha256"], v["source"]
    rebuild = read(checks/"rebuild.json")
    assert rebuild["worktree_clean"]
    products = {*CARDS, "Undertaking.html", *(name + ".json" for name in MODELS)}
    assert set(rebuild["identical_products"]) == products
    assert rebuild["identical_album_sha256"] == album["html_sha256"]
    assert rebuild["identical_codex_logs"] == {test["log"]: test["sha256"]
                                              for test in gate["checks"].values()}
    assert rebuild["identical_codex_reports"] == gate["reports"]
    assert rebuild["identical_native_reports"] == {test["report"]: test["sha256"]
                                                  for test in run["suites"].values()}
    for product, expected in rebuild["identical_products"].items():
        if product in kit["files"]:
            assert kit["files"][product] == expected, product
        else:
            assert digest(checks/"model"/product) == expected, product
    count = 0
    for name in NATIVE:
        report = checks / run["suites"][name]["report"]
        data = read(report)
        assert data["rom_sha256"] == ROM_SHA256, name
        captures = images(read(report.parent / "pad.json") if name == "counter" else data)
        assert captures and captures == Counter(native_png(f) for f in report.parent.rglob("*.png")), name
        count += sum(captures.values())
    assert read(checks / "capital/capital.json")["ending"] == "SEALED"
    assert read(checks / "tutorial/tutorial.json")["contextual_lessons"] == 40
    pan = read(checks/"pans/pans.json")
    assert pan["movements"] == 716 and pan["rom_sha256"] == ROM_SHA256
    for name, captured in pan["captures"].items():
        assert native_png(checks/"pans"/(name+".png")) == captured["sha256"], name
    network = monitored(checks, "network", run)
    orders = counter(checks, run, network)
    sites(checks, run, offline, orders, site_zip)
    film = read(checks/"film/the-salt-line.json")
    colour = read(checks/"film/colour-check.json")
    assert colour["manifest_sha256"] == digest(checks / "film/the-salt-line.json")
    assert film["tape_sha256"] == colour["tape_sha256"] == run["suites"]["capital"]["sha256"]
    assert film["rom_sha256"] == colour["rom_sha256"] == ROM_SHA256
    assert film["mp4_sha256"] == colour["mp4_sha256"] == files["the-salt-line.mp4"]
    coverage = read(book / "book/coverage.json")
    model = checks / "model/codex.json"
    assert digest(model) == gate["build"]["codex.json"] == coverage["manifest_sha256"]
    text = read(model)
    assert text["leaves"] == coverage["public"]["checked_pages"]
    assert sum(len(page["targets"]) for r in text["records"] for page in r["pages"]) == coverage["public"]["followed_edges"]
    if sources:
        for item in ("deed.sav", "sales.json"):
            assert digest(checks / "baseline" / item) == digest(REACH / item)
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
    print(f"PASS {folder.name}, 35 cartridge suites, 19 reader checks, "
          f"{count} map, tutorial, route and book captures, {len(files)} files and offline kit")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--release", type=Path, default=RELEASE)
    parser.add_argument("--kit", type=Path, help="Verify a downloaded copy of the player ZIP")
    parser.add_argument("--site", type=Path, help="Verify the separately staged local Sites ZIP")
    parser.add_argument("--sources", action="store_true", help="Compare the active checkout to the locked inputs")
    args = parser.parse_args()
    verify(args.release, args.kit, args.sources, args.site)
