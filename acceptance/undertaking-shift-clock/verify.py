#!/usr/bin/env python3
"""Cross-check the release bytes and test receipts without running a device writer."""

from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "release/kit"))
from bundle import verify as verify_kit


def read(relative):
    return json.loads((HERE / relative).read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sums(data):
    pairs = [line.split("  ", 1) for line in data.decode().splitlines()]
    assert len({name for _, name in pairs}) == len(pairs)
    return {name: code for code, name in pairs}


def cartridge_source(release):
    record = read("release/build-proof.json")
    source = release / record["archive"]["name"]
    assert digest(source) == record["archive"]["sha256"]
    with ZipFile(source) as kit:
        hashes = sums(kit.read("SHA256SUMS"))
        assert sorted(kit.namelist()) == sorted([*hashes, "SHA256SUMS"])
        assert len(kit.namelist()) == record["archive"]["regular_files"]
        for name, code in hashes.items():
            assert sha256(kit.read(name)).hexdigest() == code, name
    for name in ("undertaking.gbc", "undertaking.noi", "link.json"):
        output = record["outputs"][name]
        assert output["byte_identical_to_release"] and output["sha256"] == digest(release / name), name
    return digest(source)


def books(rom, files):
    source = HERE / "books" / f"Undertaking-Clock-Edition-Source-{rom[:8]}.zip"
    base = "Undertaking-Clock-Edition-Source/"
    with ZipFile(source) as kit:
        hashes = sums(kit.read(base + "SHA256SUMS"))
        assert sorted(kit.namelist()) == sorted(base + f for f in [*hashes, "SHA256SUMS"])
        for name, code in hashes.items():
            assert sha256(kit.read(base + name)).hexdigest() == code, name
        mirror = HERE / "books/edition"
        for file in mirror.rglob("*"):
            if file.is_file() and file.suffix in (".py", ".mjs", ".json", ".md", ".txt"):
                assert digest(file) == hashes[file.relative_to(mirror).as_posix()], file
        assert sums(kit.read(base + "ROM.sha256")) == {"undertaking.gbc": rom}
        ref = sums(kit.read(base + "PDF.sha256"))
    guide = read("books/checks/first-shift-check.json")
    atlas = read("books/checks/gazetteer-check.json")
    usage = read("books/checks/manual-usage-check.json")
    pictures = read("books/checks/training-illustrations.json")
    assert guide["sha256"] == ref["book/first-shift.pdf"] == files["guide/Undertaking-Your-First-Shift.pdf"]
    assert atlas["sha256"] == ref["book/gazetteer.pdf"] == files["guide/Undertaking-Playthrough-Atlas-Expanded.pdf"]
    assert usage["pdf_sha256"] == pictures["pdf_sha256"] == guide["sha256"]
    assert usage["rom_sha256"] == pictures["rom_sha256"] == rom
    assert not (usage["flagged_sentences"] or pictures["mismatches"] or guide["missing_fonts"] or guide["warnings"])
    assert len(guide["candidates"]) == 5 and all(c[0] == 68 for c in guide["candidates"])
    assert (guide["pages"], guide["outline"], guide["links"]) == (136, 136, 1147)
    assert (atlas["pages"], atlas["outline_entries"], atlas["internal_links"]) == (630, 630, 7657)
    assert not (atlas["link_collisions"] or atlas["layout_collision_candidates"])
    assert all(any(p["linked_replay"].values()) for p in pictures["other_training"])
    assert all(p["embedded_rgb_matches"] for group in ["other_training", "detours", "non_training"]
               for p in pictures[group])
    return dict(guide=guide["sha256"], atlas=atlas["sha256"], source=digest(source),
                source_files=len(hashes), links=guide["links"] + atlas["internal_links"])


def journeys(rom, symbols, files):
    recordings = HERE / "playtest/journeys/clock-recordings.zip"
    result = read("playtest/journeys/candidate-h/comparison.json")
    replay = read("playtest/binding/REPLAY.json")
    assert digest(recordings) == replay["controller_archive_sha256"] == result["clock_archive_sha256"]
    assert digest(HERE / "playtest/binding/REPLAY.json") == files["REPLAY.json"]
    assert result["clock"]["rom_sha256"] == replay["rom_sha256"] == rom
    assert result["clock"]["symbols_sha256"] == replay["symbols_sha256"] == symbols
    assert result["matching_action_streams"] == 100 and result["valid_v7_slots"] == 199
    endings = Counter(v["ending"] for v in result["endings"].values())
    assert len(endings) == 4 and sum(endings.values()) == 14
    core = read("playtest/binding/cross-core.json")
    assert core["rom_sha256"] == rom and core["verdict"] == "pass"
    assert core["html_sha256"] == replay["linked_player_sha256"]
    assert replay["standalone_player_sha256"] == files["Undertaking.html"]
    offsets, raw = [], []
    frames = presses = lcds = 0
    with ZipFile(recordings) as tape:
        traces = [n for n in tape.namelist() if n.endswith("/trace.json")]
        assert len(traces) == len(core["routes"]) == 100
        for name in traces:
            trace = json.loads(tape.read(name))
            route = name.split("/")[0]
            other = core["routes"][route]
            assert trace["rom_sha256"] == rom and trace["symbols_sha256"] == symbols
            assert sha256(tape.read(route + "/book.sav")).hexdigest() == trace["battery_sha256"]
            assert other["verdict"] == "pass" and other["cartridge_records_match"] and other["exported_records_match"]
            assert trace["captures"].keys() == other["lcd"].keys()
            if not other["exact_sram"]:
                raw.append(route)
            for key, screen in other["lcd"].items():
                native = trace["captures"][key]
                assert sha256(tape.read(f"{route}/{key}.png")).hexdigest() == native["sha256"]
                assert screen["verdict"] == "match" and native["frame"] == screen["frame"]
                if screen["frame_offset"]:
                    offsets.append([route, key, screen["frame_offset"]])
            frames += trace["frames"]
            presses += len(trace["pad"])
            lcds += len(trace["captures"])
    assert (frames, presses, lcds) == (407035, 25543, 1017)
    assert raw == ["deed"] and offsets == [["empty-chair", "trial-2", -1]]
    deed = read("playtest/binding/deed/result.json")
    assert deed["rom_sha256"] == rom and deed["verdict"] == "pass" and deed["retain_cold_values"]
    assert deed["differing_bytes"] == 6137
    return dict(archive=digest(recordings), routes=len(traces), frames=frames, presses=presses, screens=lcds,
                valid_slots=result["valid_v7_slots"], endings=endings, offsets=offsets, cold_sram=raw)


def checks(rom, symbols):
    native = read("playtest/native/summary.json")
    assert native["inputs_sha256"]["undertaking.gbc"] == rom
    assert native["inputs_sha256"]["undertaking.noi"] == symbols
    assert native["build_unchanged"] and len(native["suites"]) == 28
    assert all(x["exit_code"] == 0 and x["verdict"] == "pass" for x in native["suites"])
    for path in (
        "dial/sequence/report", "dial/layout/native", "dial/pit/captures/replay", "dial/drum/report",
        "art/appearances/report", "art/motion/proof", "accounts/observed", "controls/footer/native",
        "controls/field/observed", "controls/candidate-link", "playtest/lessons/controller",
        "playtest/lessons/baths-return/observed", "playtest/lessons/coal-install/qualified",
        "playtest/first-shift/skip-hand/observed", "playtest/timing/pacing", "playtest/timing/chord",
        "playtest/timing/directions", "playtest/timing/holds", "playtest/native/steam",
    ):
        d = read(path + ".json")
        assert d["rom_sha256"] == rom and d.get("symbols_sha256", symbols) == symbols, path
    assert read("playtest/journals/observed.json")["binaries"]["clock"]["rom_sha256"] == rom
    assert read("playtest/first-shift/qualified.json")["rom"] == rom
    assert read("playtest/first-shift/detours/observed.json")["rom"] == rom
    assert read("art/cards/rom-report.json")["preservedSitterPixels"] == 52480
    gallery = read("art/gallery/report.json")
    assert gallery["rom"] == rom and (gallery["cards_checked"], gallery["career_cold_starts"]) == (429, 48)
    for item in gallery["paintings"]:
        assert digest(HERE / "art/gallery/lcd" / f"sitting-{item['id']}.png") == item["sha256"]
    motion = read("art/motion/proof.json")
    for k in ("well", "gallery"):
        assert digest(HERE / "art/motion" / motion[k]["file"]) == motion[k]["sha256"]
    paid = read("playtest/first-shift/paid-work/observed.json")
    assert paid["rom_sha256"] == rom
    job = paid["one_job"]["readings"]
    assert "Check the till after the bell." in job["transfer-at-last-quarter"]["text"]
    assert "Check the till after the bell." not in job["transfer-at-new-shift"]["text"]
    assert (job["transfer-swept"]["pit_cash"], job["drill-funding"]["pit_cash"]) == (28, 52)
    dial = read("dial/archive.json")
    assert dial["rom_sha256"] == rom and dial["active_screens"] == 916 and dial["verdict"] == "pass"
    assert read("dial/drum/report.json")["fast_table_faces"] == 400
    assert not read("playtest/timing/pacing.json")["timing_or_display_exceptions"]
    assert not read("dial/pit/sky.json")["exceptions"]
    assert read("playtest/timing/chord.json")["passed"]
    assert read("playtest/timing/dense.json")["candidate"]["successes"] == {"1": 24, "4": 24}
    assert set(read("playtest/timing/directions.json")["counts"].values()) == {38}
    pulse = read("playtest/timing/gallery-pulse.json")
    assert pulse["roms"]["candidate"] == rom
    assert [v["successes"] for v in pulse["summary"] if v["rom"] == "candidate"] == [38] * 4
    assert [v["passed"] for v in read("playtest/timing/holds.json")["summary"].values()] == [38, 38]


def main():
    if not __debug__:
        raise SystemExit("Use Python with assertions enabled.")
    release = HERE / "release"
    rom = digest(release / "undertaking.gbc")
    symbols = digest(release / "undertaking.noi")
    link = read("release/link.json")
    assert link["verdict"] == "pass" and link["rom_sha256"] == rom and link["symbols_sha256"] == symbols
    receipt = read("release/bundle.json")
    assert verify_kit(release / receipt["archive"], rom) == receipt
    files = receipt["files"]
    assert files["undertaking.gbc"] == rom and files["undertaking.noi"] == symbols
    qa = read("release/kit-qa.json")
    assert qa["rom_sha256"] == rom and qa["verdict"] == "pass" and qa["save_count"] == 36
    assert not (qa["external_requests"] or qa["page_errors"])
    assert qa["each_copy_exported_byte_for_byte"] and qa["each_resumed_screen_matched_native"]
    assert qa["campaign_preserved_after_each_reload"]
    for name, path, field in (("Undertaking", "offline/campaign", "player_sha256"),
                              ("PLAY", "offline/visits", "fieldbook_sha256"),
                              ("LESSONS", "lessons-offline/browser", "html_sha256"),
                              ("JOURNAL", "offline/decision-check", "journal_sha256")):
        assert read("playtest/" + path + ".json")[field] == files[name + ".html"], name
    decisions = read("playtest/offline/decision-check.json")
    assert len(decisions["matches"]) == 22 and decisions["mismatch_refused"] and decisions["clean_reopen"]
    flash = read("hardware/player-01.json")
    written = flash["flash"]["result"]["rom"]["sha256"]
    assert flash["flash"]["state"] == "succeeded"
    assert written == flash["inspectedSha256"] == digest(HERE.parents[1] / flash["qualifiedFile"])
    assert written != rom
    checks(rom, symbols)
    print(json.dumps(dict(rom=rom, symbols=symbols, kit=receipt["sha256"], previous_write=written,
                          cartridge_source=cartridge_source(release),
                          books=books(rom, files), campaign=journeys(rom, symbols, files), verdict="pass"),
                     indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
