#!/usr/bin/env python3
"""Verify the Hours commission, evidence, native journeys and local release without a compiler."""

import argparse
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

HERE = Path(__file__).resolve().parent
HOURS = HERE.parent
ROOT = HOURS.parents[1]
QA = HOURS / "qualification"
FINAL = QA / "final"
DELIVERY = HOURS / "release"
sys.path[:0] = [str(DELIVERY), str(HOURS / "journeys")]
import archive
import kit


def check(ok, detail):
    if not ok:
        raise ValueError(detail)


def sha(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def inside(folder, link):
    filename = (folder / unquote(link)).resolve()
    check(filename.is_relative_to(ROOT), f"Path outside project {link}")
    check(filename.exists(), f"Missing {filename.relative_to(ROOT)}")
    return filename


def commission(pending):
    members = {f"ONO-{n}" for n in range(170, 239)}
    scopes = read(ROOT / "dispatch/build-scopes.json")["builds"]
    build = next(b for b in scopes if b["id"] == "undertaking-hours")
    rev = next(b for b in build["revisions"] if b["revision"] == 6)
    check(
        len(rev["members"]) == len(members) and set(rev["members"]) == members,
        "Unexpected revision 6 scope",
    )
    rows = [
        s.split("|")[1] for s in (HERE / "COMMISSION.md").read_text().splitlines() if s.startswith("| ")
    ]
    listed = Counter()
    for row in rows:
        for start, end in re.findall(r"ONO-(\d+)(?:[–-](?:ONO-)?(\d+))?", row):
            listed.update(f"ONO-{n}" for n in range(int(start), int(end or start) + 1))
    check(listed == Counter(members), f"Review request mapping {set(listed) ^ members} or duplicate owners")
    check(pending <= members, "Unknown pending feature")
    records, artifacts, packets = [], [], []
    for name in sorted(members):
        (packet,) = (ROOT / "FEATURES").glob(f"{name}-*.md")
        packets.append(packet)
        body = packet.read_text()
        completion = list((ROOT / "acceptance").glob(f"{name}-complete-*.json"))
        if name in pending:
            check(not completion and "\nStatus: planned\n" in body, f"{name} is no longer pending")
            continue
        check(len(completion) == 1 and "\nStatus: completed\n" in body, f"{name} not uniquely complete")
        records.extend(completion)
        record = read(completion[0])
        check(
            record["feature_id"] == name and record["verdict"] == "accepted" and record["reviewer"].strip(),
            f"{name} missing acceptance",
        )
        evidence = record["evidence_artifacts"]
        check(evidence, f"{name} has no evidence")
        for artifact in evidence:
            path = inside(ROOT, artifact["path"])
            check(
                path.stat().st_size == artifact["size_bytes"] and sha(path) == artifact["sha256"],
                f"{name} evidence changed: {artifact['path']}",
            )
            check(
                artifact["path"] in body.split("## Execution Evidence")[-1],
                f"{name} packet omits {artifact['path']}",
            )
            artifacts.append(path)
    count = 0
    for doc in [*packets, *HOURS.rglob("*.md")]:
        for href in re.findall(r"\]\(([^)\n]+)\)", doc.read_text(encoding="utf-8")):
            target = urlsplit(href.strip("<>"))
            if target.scheme or not target.path:
                continue
            try:
                inside(doc.parent, target.path)
            except ValueError as error:
                raise ValueError(f"{doc.relative_to(ROOT)}: {error}") from error
            count += 1
    print(
        f"Revision 6: {len(listed)} mapped, {len(records)} accepted, {len(artifacts)} evidence hashes, {count} local links"
    )
    return set(packets + records + artifacts)


def report(path, rom):
    item = read(path)
    check(item["rom_sha256"] == rom, f"{path} refers to a different cartridge")
    return item


def cartridge(rom, symbols, page):
    linked = report(FINAL / "link.json", rom)
    memory = report(FINAL / "memory.json", rom)
    check(linked["verdict"] == memory["verdict"] == "pass", "Link or memory verdict")
    check(len(linked["bank_bytes"]) == 128 and linked["sram_bytes"] == 8192, "Cartridge geometry")
    check(memory["symbols_sha256"] == linked["symbols_sha256"] == symbols, "Symbol identity")
    check(memory["volatile"]["rom_sha256"] == linked["volatile_sha256"], "Alternate image mismatch")
    check(
        memory["layout"]["fixed_rom_free"] > 0 and memory["layout"]["fixed_wram_free"] > 0,
        "Fixed bank overflow",
    )
    check(min(memory[mode]["sampled_stack_margin"] for mode in ("battery", "volatile")) > 0, "Stack limit")
    native = read(FINAL / "native.json")
    identities = native["inputs_sha256"]
    check(
        native["build_unchanged"]
        and identities["undertaking.gbc"] == rom
        and identities["undertaking.noi"] == symbols
        and identities["undertaking.map"] == memory["map_sha256"]
        and identities["undertaking-volatile.gbc"] == linked["volatile_sha256"],
        "Mixed native inputs",
    )
    suites = native["suites"]
    check(
        len(suites) == len({x["suite"] for x in suites}) == 28
        and all(x["verdict"] == "pass" and not x["exit_code"] for x in suites),
        "Native suite coverage",
    )
    host = (FINAL / "host.txt").read_text().splitlines()
    check(
        host[-1] == "Hours host suites: 51 passed, 0 failed."
        and len(set(host[:-1])) == len(host) - 1 == 51
        and all(s.startswith("PASS ") for s in host[:-1]),
        "Host suite coverage",
    )
    reader = report(FINAL / "reader.json", rom)
    check(
        reader["verdict"] == "pass"
        and reader["public"]["checked_pages"] == 323
        and len(reader["revealed"]) == 6,
        "Illustrated reader coverage",
    )
    links = sections = 0
    for name in ("live", "low", "high"):
        data = json.loads(gzip.decompress((FINAL / "help" / (name + ".json.gz")).read_bytes()))
        check(
            data["profile"] == name
            and data["rom_sha256"] == rom
            and data["symbols_sha256"] == symbols
            and not data["failures"]
            and not data["semantic_findings"]
            and not data["save_calls"]
            and data["battery_zero"],
            f"Help probe {name}",
        )
        sections += sum(data["screens"].values())
        links += len(data["links"])
    check((sections, links) == (1674, 4745), "Incomplete contextual help sweep")
    browser = FINAL / "browser/browser.json"
    imports = read(FINAL / "browser/migration.json")
    check(
        report(browser, rom)["html_sha256"] == page
        and imports["browser_report_sha256"] == sha(browser)
        and imports["verdict"] == "pass"
        and imports["assets"]
        == dict(battery_sha256=rom, volatile_sha256=linked["volatile_sha256"], html_sha256=page),
        "Browser migration inputs",
    )
    print(
        f"51 host and {len(suites)} native suites, {links} exact help returns, player and journal imports"
    )


def displays(rom):
    pacing = report(FINAL / "pacing/results.json", rom)
    cases = pacing["cases"]
    measured = [x for x in cases.values() if "frames" in x]
    check(len(measured) == 35 and not pacing["timing_or_display_exceptions"], "Pacing coverage")
    for scene in measured:
        check(
            not scene["first_issue"]
            and not scene["first_timing_exception"]
            and not scene["ticks_over_24_frames"]
            and not scene.get("response_over_6_frames")
            and scene["peak_oam"] <= 40
            and scene["peak_oam_per_line"] <= 10
            and scene["stack_cache_margin"] > 0,
            scene["image"],
        )
    proof = cases["full-registry-visible"]
    check(not proof["missing_expected_body"] and len(proof["machine_cells"]) == 24, "Placement visibility")
    dense = report(FINAL / "density/results.json", rom)
    for scale, shot in zip((1, 3), dense["crowd"], strict=True):
        check(
            shot["view"]["scale"] == scale
            and len(shot["machines"]) == 24
            and len(shot["enemies"]) == 3
            and shot["peak_scanline"] <= 10
            and sha(FINAL / "density" / shot["image"]) == shot["image_sha256"],
            f"Dense {scale}x",
        )
    chord = report(FINAL / "chord.json", rom)
    check(chord["passed"] and len(chord["captures"]) == 29, "A+B transitions")
    for name, frame in chord["captures"].items():
        check(sha(QA / "chord" / (name + ".png")) == frame["sha256"], f"Chord capture {name}")
    audio = report(FINAL / "audio.json", rom)
    check(all(data["silent_tail_frames"] == 90 for data in audio["pauses"].values()), "Sound during pause")
    for segment, values in audio["levels"].items():
        check((values["peak"] == 0) == segment.startswith("muted_"), f"Audio {segment}")
    sky = read(QA / "sky/results.json")
    check(
        sky["cartridges"]["11"]["rom_sha256"] == rom
        and not sky["comparisons"]["09-to-11"]
        and sky["matching_lcd_frames"]["11"] == 64,
        "Sky scanout",
    )
    pulse = QA / "pulse/results"
    movement = read(pulse / "gallery-vblank.json")
    rows = [r for r in movement["summary"] if r["rom"] == "candidate"]
    check(
        movement["roms"]["candidate"] == rom
        and len(rows) == 4
        and all(r["successes"] == r["attempts"] == 38 for r in rows),
        "Short directional presses",
    )
    yard = read(pulse / "dense-vblank.json")["candidate"]
    check(yard["rom_sha256"] == rom and yard["successes"] == {"1": 24, "4": 24}, "Crowded input")
    check(set(report(pulse / "directions-vblank.json", rom)["counts"].values()) == {38}, "Diagonal input")
    held = read(pulse / "hold-vblank.json")
    check(
        held["trace"] == movement["trace"] == sha(QA / "pulse/original-gallery.json")
        and held["roms"]["candidate"] == rom
        and all(held["report"]["same_frames"].values()),
        "Held movement changed",
    )
    print(f"{len(measured)} pacing cases, 24 machines, both lenses, weather and controls")


def journeys(rom, symbols, page):
    docs, index = archive.verify(kit.MASTER)
    check((index["rom_sha256"], index["symbols_sha256"]) == (rom, symbols), "Mismatched controller archive")
    result = report(QA / "player/parity11.json", rom)
    check(
        result["verdict"] == "pass"
        and result["html_sha256"] == page
        and not result["page_errors"]
        and not result["external_requests"],
        "Offline run",
    )
    check(result["routes"].keys() == index["stages"].keys(), "Browser and cartridge route sets differ")
    heard, filed, terminal = set(), set(), Counter()
    total = Counter()
    for name, stage in index["stages"].items():
        web = result["routes"][name]
        trace = json.loads(docs[f"{name}/trace.json"])
        if trace["ending"]:
            terminal[trace["ending"]] += 1
        final = trace["final"]
        heard.update(i for i in range(8) if final["rulings"] & (1 << i))
        filed.update(i for i, v in enumerate(final["cases"]) if v in (4, 5))
        check(
            web["verdict"] == "pass"
            and all(web[k] == stage[k] for k in ("frames", "inputs", "parent", "ending"))
            and web.get("boot_journal_sha256") == stage["source_sha256"],
            f"{name} native / offline route",
        )
        check(stage["captures"].keys() == web["lcd"].keys(), f"{name} LCD set")
        for scene, lcd in web["lcd"].items():
            check(
                lcd["verdict"] == "match"
                and lcd["frame"] == trace["captures"][scene]["frame"]
                and abs(lcd["frame_offset"]) <= 1,
                f"{name}/{scene} screen comparison",
            )
            total["adjacent_frame" if lcd["frame_offset"] else "same_frame"] += 1
        audio = web["audio"]
        check(
            audio["state"] == "running" and min(audio["varying_left"], audio["varying_right"]) > 0,
            f"{name} stereo playback",
        )
        book = web["journal"]
        check(
            book["native_sha256"] == stage["battery_sha256"] and book["verdict"] == "match",
            f"{name} battery",
        )
        native = archive.journal_records(docs[f"{name}/book.sav"], name)
        check(
            sorted(x["sha256"] for x in native) == sorted(x["record_sha256"] for x in book["records"]),
            f"{name} slot mismatch",
        )
        check(book["full_sram_byte_match"] or name == "deed", f"{name} unexpected SRAM mismatch")
        total["exact_sram"] += book["full_sram_byte_match"]
        total["signed_bytes"] += book["signed_bytes"]
        total["boots"] += 1
        total["inputs"] += stage["inputs"]
        total["frames"] += stage["frames"]
    check(
        len(filed) == 24 and len(heard) == 8 and len(terminal) == 4,
        "Incomplete case, court or ending coverage",
    )
    check(total == Counter(result["totals"]) and total["boots"] == 100, "Recount differs")
    extracted = report(QA / "player/extracted11.json", rom)
    check(
        extracted["verdict"] == "pass"
        and extracted["html_sha256"] == page
        and len(extracted["routes"]) == 16,
        "Extracted kit comparison",
    )
    for name, part in extracted["routes"].items():
        original = result["routes"][name]
        check(
            part["lcd"] == original["lcd"] and part["journal"] == original["journal"],
            f"{name}: extracted copy differs from original run",
        )
    print(
        f"{total['boots']} controller boots, {sum(terminal.values())} final ledgers, {len(filed)} cases and {len(heard)} hearings"
    )
    print(
        f"{total['same_frame']} same-frame and {total['adjacent_frame']} adjacent-frame matches, {total['signed_bytes']} signed bytes"
    )


def visits(rom):
    field = report(HOURS / "fieldbook/visits.json", rom)
    check(
        field["verdict"] == "pass"
        and not field["page_errors"]
        and not field["external_requests"]
        and field["storage_untouched"]
        and field["fieldbook_sha256"] == sha(DELIVERY / kit.GUIDE),
        "Field book identity or isolation",
    )
    names = field["visits"]
    check(
        len(names) == 16 and field["subjects"] == ["Mines", "House", "City", "Old Gods"], "Visit coverage"
    )
    check(
        len(set(field["shortcuts"])) == 6
        and all(href in {"#visit-" + k for k in names} for href in field["shortcuts"]),
        "Guide links",
    )
    check(sum(len(v["rgb555_matches"]) for v in names.values()) == 49, "Visit capture count")
    for key, item in names.items():
        check(
            sha(DELIVERY / "journals" / f"undertaking-{key}.sav") == item["initial_sha256"],
            f"Wrong visit {key}",
        )
        check(all(x["frame_offset"] == 0 for x in item["rgb555_matches"].values()), f"Visit screen {key}")
    print(f"{len(names)} independent saved visits, export and storage isolation")


def check_index(required):
    # Restrict the inventory to the folders touched by the commission.
    paths = [
        "acceptance/undertaking-hours",
        ".gitattributes",
        "mine/Makefile",
        "mine/house",
        "FEATURES",
        "acceptance/ONO-*-complete-*.json",
        "mine/src",
        "mine/campaign",
        "dispatch",
        "PRD.md",
        "ARCHITECTURE.md",
        "README.md",
        "FEATURE_DECOMPOSITION.md",
    ]

    def git(*args):
        return subprocess.check_output(["git", *args, "--", *paths], cwd=ROOT)

    missing = [p for p in git("ls-files", "--others", "--exclude-standard", "-z").decode().split("\0") if p]
    check(not missing, f"Untracked program files {missing[:5]}")
    tracked = set(git("ls-files", "-z").decode().split("\0"))
    for file in required:
        check(str(file.relative_to(ROOT)) in tracked, f"Missing index entry {file}")
    check(not git("diff", "--name-only"), "Program files changed since staging")
    print("Index covers the playtest, packets, acceptance records and linked evidence")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pending", nargs="+", default=[], help="Explicit packets awaiting review during assembly"
    )
    parser.add_argument(
        "--index", action="store_true", help="Also check that release files have been staged"
    )
    args = parser.parse_args()
    try:
        paths = commission(set(args.pending))
        kit.verify(DELIVERY, kit.MASTER)
        rom, symbols, page = (sha(DELIVERY / name) for name in (kit.ROM, kit.SYMBOLS, kit.PLAYER))
        cartridge(rom, symbols, page)
        displays(rom)
        journeys(rom, symbols, page)
        visits(rom)
        if args.index:
            paths.update(p for p in DELIVERY.rglob("*") if p.is_file() and "__pycache__" not in p.parts)
            check_index(paths)
    except (OSError, ValueError, KeyError, StopIteration, subprocess.CalledProcessError) as error:
        parser.exit(1, f"Hours coverage check failed: {error}\n")


if __name__ == "__main__":
    main()
