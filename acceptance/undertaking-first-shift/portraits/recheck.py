#!/usr/bin/env python3
"""Verify the first shift and all hiring portraits on a linked House of Hours ROM."""

import argparse
import hashlib
import json
import os
from importlib.metadata import version
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BASELINE = REPO / "acceptance/undertaking-hours"
REVISED_ROM_SHA = "185fe5a6e5d8b46abebe6531c28ca1576f622571bb50dc704f366276cb71ca07"
BASELINE_ROM_SHA = "86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3"
SHIFT_2_SHA = "693b6ae3b29008b4bdc39762be555172cda60149dd884303e4921d5c2cf316f6"


def read_json(path):
    return json.loads(path.read_text())


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def title_at(game, row):
    return game.lines()[row].strip()


def show(game, name):
    game.capture(name)
    record = game.captures[name]
    record["text"] = game.lines()
    return record


def assert_window_separation(game):
    """Read the two VRAM tilemap banks and verify text starts at y=40."""
    assert game.u("start") == 5, game.dump()
    assert game.m[0xff40] & 0x60 == 0x60
    assert not game.m[0xff40] & 0x10
    assert (game.m[0xff4b], game.m[0xff4a]) == (7, 0)
    for row in range(18):
        address = 0x9c00 + row * 32
        if row < 5:
            start = 20 * row
        elif row < 10:
            start = 20 * row + 28
        else:
            start = 96 + 20 * (row - 10)
        assert game.m[0, address:address + 20] == list(range(start, start + 20)), (game.page, row)
        banks = [value & 8 for value in game.m[1, address:address + 20]]
        assert banks == [8 if row >= 10 else 0] * 20, (game.page, row, banks)
    for i in range(game.u("choices")):
        assert 5 <= game.u("row", i) < 17, (game.page, i)


def portrait(game, label, card, title=None, duty=None):
    game.check()
    assert_window_separation(game)
    if title is not None:
        assert title_at(game, 5) == title, game.dump()
    if duty is not None:
        assert duty in title_at(game, 6), game.dump()
    actual = sha(game.p.screen.image.convert("RGB").crop((0, 0, 160, 40)).tobytes())
    expected = REFERENCE[card]
    assert actual == expected, (label, game.page, card, expected, actual)
    result = show(game, label)
    result.update(portrait_id=card, portrait_rgb_sha256=actual, menu_boundary_y=40)
    return result


def officer_card(game, label, slot, card, name, duty):
    assert game.page == "OFFICER" and game.u("ref") == slot, game.dump()
    base = game.s["_realm"] + TABLE["Realm"]["hours"][0] + TABLE["Hours"]["leader"][0]
    identity = game.read("HoursLeader", base + slot*SIZE["HoursLeader"], "identity")
    assert game.agent(slot, "hired") and identity == card, (slot, card, identity)
    result = portrait(game, label, card, name, duty)
    result.update(roster_slot=slot, recorded_identity=identity)
    return result


def reopen_from_roster(game, slot):
    game.desk()
    game.nav("OFFICERS")
    game.nav("OFFICER", slot)


def checkpoint(game, directory):
    result, raw = game.stop()
    assert len(raw) == 8192 and result["journal_records"], "Save the House from the Start menu"
    (directory / "house.sav").write_bytes(raw)
    return result, raw


def opening(args):
    """Replay the supplied guided first day from a battery-free boot."""
    route = read_json(HERE / "opening-pad.json")
    assert route["deed"] == "51A7" and route["tutorial"] == "On" and route["hold_frames"] == 4
    folder = args.out / "first-day"
    game = Run(folder, rom=args.rom)
    timeline = [(frame, 1, button) for frame, button in route["buttons"]]
    timeline += [(frame, 0, name) for name, frame in route["checkpoints"].items()]
    try:
        for frame, is_button, value in sorted(timeline):
            assert frame >= game.p.frame_count
            game.advance(frame - game.p.frame_count)
            if is_button:
                game.buttons.append((frame, value))
                game.p.button(value, delay=4)
            elif value == "interview-shaw":
                assert game.page == "CANDIDATE" and game.u("ref") == 0
                portrait(game, value, 0, "Inez Shaw")
            elif value == "shaw-at-liberty":
                officer_card(game, value, 0, 0, "Inez Shaw", "At liberty")
            else:
                show(game, value)
        game.advance(48)
        assert game.r("seed") == 0x51A7 and game.r("turn") == 2
        assert game.lease(E["HOME_PIT"], "officer") == 1
        assert game.captures["saved-journal"]["page"] == "FILE"
        reopen_from_roster(game, 0)
        officer_card(game, "shaw-appointed-record", 0, 0, "Inez Shaw", "Nine Bells")
    except BaseException:
        game.p.stop(save=False)
        raise
    result, raw = checkpoint(game, folder)
    assert sha(raw) == SHIFT_2_SHA, "Opening must reproduce the signed Shift 2 battery bytes"
    write_json(folder / "record.json", result)
    return raw, count_portraits(result)


def interview_register(args, seed):
    folder = args.out / "hiring-hall"
    game = Run(folder, ram=seed, rom=args.rom)
    candidates = {}
    try:
        game.resume(2)
        game.desk()
        seal = portrait(game, "house-seal", 48)
        game.nav("CANDIDATES")
        for tab in range(3):
            game.tab(tab)
            for leaf in range(4):
                game.leaf(leaf)
                show(game, f"hall-{tab}-{leaf}")
                options = [(index, arg) for index, (op, arg) in enumerate(game.options())
                           if op == E["PG_CANDIDATE"]]
                assert len(options) == 4
                for index, card in options:
                    name = title_at(game, game.u("row", index))
                    assert card not in candidates
                    assert card in REFERENCE and REFERENCE_ROLE[card] == tab
                    game.nav("CANDIDATE", card)
                    shot = portrait(game, f"interview-{card:02d}", card, name)
                    assert game.u("ref") == card and title_at(game, 16) == "Return to the hall"
                    candidates[card] = dict(id=card, name=name, tab=tab, page=leaf, screenshot=shot)
                    game.back("CANDIDATES")
                    assert (game.u("tab"), game.u("leaf"), game.u("cursor")) == (tab, leaf, index)
        assert sorted(candidates) == list(range(48))
    finally:
        report, unchanged = game.stop()
        assert unchanged == seed
        write_json(folder / "record.json", report | {"candidates": candidates})
    return candidates, seal


def signed(game, action, value):
    game.pick(E["OP_REVIEW"] + E["ACT_" + action], value, "CONFIRM")
    game.pick("OP_ACCEPT", target="NEWS")


def check_cold(args, folder, battery, slot, card, name, turn):
    game = Run(folder / "cold-reboot", ram=battery, rom=args.rom)
    try:
        game.resume(turn)
        assert game.r("seed") == 0x51A7
        assert game.lease(E["HOME_PIT"], "officer") == slot + 1
        reopen_from_roster(game, slot)
        officer_card(game, "appointed-record-restored", slot, card, name, "Nine Bells")
        game.desk()
        game.nav("CANDIDATES")
        game.nav("CANDIDATE", card)
        portrait(game, "signed-interview-restored", card, name)
        assert title_at(game, 13) == "The House signed this name."
        game.nav("OFFICER", slot)
        officer_card(game, "exact-personnel-link-restored", slot, card, name, "Nine Bells")
        if slot:
            reopen_from_roster(game, 0)
            officer_card(game, "shaw-still-herself", 0, 0, "Inez Shaw", "At liberty")
    finally:
        result, unchanged = game.stop()
        assert unchanged == battery
        write_json(game.out / "record.json", result)
    return result


def lifetime(args, seed, candidate, opening_portraits):
    card, name = candidate["id"], candidate["name"]
    if card == 0:
        cold = check_cold(args, args.out / "first-day", seed, 0, card, name, 2)
        return {"id": card, "name": name, "slot": 0, "save_sha256": sha(seed),
                "runtime_portraits": opening_portraits, "cold_portraits": count_portraits(cold)}
    folder = args.out / "appointments" / f"{card:02d}"
    game = Run(folder, ram=seed, rom=args.rom)
    place = E["HOME_PIT"]
    try:
        game.resume(2)
        game.desk()
        game.nav("CANDIDATES")
        game.tab(candidate["tab"])
        game.leaf(candidate["page"])
        game.nav("CANDIDATE", card)
        portrait(game, "interview", card, name)
        cash = game.r("cash")
        signed(game, "RECRUIT", card)
        receipt = show(game, "signed-retainer")
        assert title_at(game, 4) == name and cash - game.r("cash") > 0, receipt
        game.nav("OFFICER")
        slot = game.u("ref")
        assert slot > 0
        officer_card(game, "retained-record", slot, card, name, "At liberty")
        game.nav("WATCH", slot)
        signed(game, "ASSIGN", (place << 4) | (slot + 1))
        appointment = show(game, "signed-appointment")
        assert title_at(game, 6) == f"Steward    {name}", appointment
        assert game.lease(place, "officer") == slot + 1
        reopen_from_roster(game, slot)
        officer_card(game, "appointed-record", slot, card, name, "Nine Bells")
        game.save("signed-journal")
        turn = game.r("turn")
    except BaseException:
        game.p.stop(save=False)
        raise
    result, battery = checkpoint(game, folder)
    assert battery != seed and any(r["turn"] == turn for r in result["journal_records"])
    write_json(folder / "record.json", result)
    cold = check_cold(args, folder, battery, slot, card, name, turn)
    return {"id": card, "name": name, "slot": slot, "save_sha256": sha(battery),
            "runtime_portraits": count_portraits(result), "cold_portraits": count_portraits(cold)}


def count_portraits(result):
    return sum("portrait_id" in snap for snap in result["captures"].values())


def reference_cards(path):
    cards = {record["id"]: record for record in read_json(path)["cards"]}
    assert sorted(cards) == list(range(49))
    assert len({record["sha256"] for record in cards.values()}) == 49
    return cards


def set_reference(cards):
    global REFERENCE, REFERENCE_ROLE
    REFERENCE = {card: record["sha256"] for card, record in cards.items()}
    REFERENCE_ROLE = {card: record["role"] for card, record in cards.items()}


def linked_banks(rom, reference):
    symbols = {}
    for line in rom.with_suffix(".noi").read_text().splitlines():
        if line.startswith("DEF "):
            _, name, address = line.split()
            symbols[name] = int(address, 16)
    art = [("hours_portrait", "70"), ("hours_portrait_reach", "71")]
    banks = []
    for name, probe_bank in art:
        bank = symbols["b_" + name]
        start = symbols[f"s__CODE_{bank}"]
        used = symbols[f"l__CODE_{bank}"]
        assert start == (bank << 16) | 0x4000
        assert used == reference["bankCodeBytes"][probe_bank] <= 0x4000
        banks.append({"bank": bank, "probe_bank": int(probe_bank), "used_bytes": used,
                      "free_bytes": 0x4000 - used})
    return banks


def compare_baseline(args, seed, candidates, seal, revised_reference):
    baseline_rom = BASELINE / "release/undertaking.gbc"
    assert sha(baseline_rom.read_bytes()) == BASELINE_ROM_SHA
    baseline_reference = reference_cards(BASELINE / "portraits/native-report.json")
    legacy = [*range(7), 48]
    assert all(baseline_reference[card] == revised_reference[card] for card in legacy)
    assert all(baseline_reference[card]["sha256"] != revised_reference[card]["sha256"]
               for card in range(7, 48))
    assert all(baseline_reference[card]["role"] == revised_reference[card]["role"] for card in range(49))
    set_reference(baseline_reference)
    baseline = argparse.Namespace(rom=baseline_rom, out=args.out / "baseline")
    baseline_seed, _ = opening(baseline)
    assert baseline_seed == seed
    old_candidates, old_seal = interview_register(baseline, seed)
    for card, candidate in candidates.items():
        old_candidate = old_candidates[card]
        for field in ("id", "name", "tab", "page"):
            assert old_candidate[field] == candidate[field], (card, field)
        if card < 7:
            assert old_candidate["screenshot"]["sha256"] == candidate["screenshot"]["sha256"], card
    assert old_seal["sha256"] == seal["sha256"]
    return {"rom_sha256": BASELINE_ROM_SHA,
            "same_opening_battery_bytes": True,
            "same_hiring_ids_names_vocations_and_pages": True,
            "legacy_lcd_matches": legacy,
            "changed_later_card_ids": list(range(7, 48))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path, help="New scratch directory for captures and results")
    args = parser.parse_args()
    args.rom = HERE.parent / "release/undertaking.gbc"
    assert sha(args.rom.read_bytes()) == REVISED_ROM_SHA
    assert version("pyboy") == "2.9.0"
    args.out.mkdir(parents=True)
    os.environ["UNDERTAKING_HOURS"] = "1"
    os.environ.pop("UNDERTAKING_TRIAL", None)
    sys.path[:0] = [str(REPO / "mine/campaign"), str(REPO / "mine/tools/replay")]
    global Run, E, TABLE, SIZE
    from playtest import E, Run, SIZE, TABLE
    reference_path = HERE / "native-report.json"
    reference = reference_cards(reference_path)
    set_reference(reference)
    report = {"emulator": "PyBoy " + version("pyboy"), "rom_sha256": REVISED_ROM_SHA,
              "symbols_sha256": sha(args.rom.with_suffix(".noi").read_bytes()),
              "native_reference_sha256": sha(reference_path.read_bytes()),
              "opening_pad_sha256": sha((HERE / "opening-pad.json").read_bytes()),
              "career_checks": [], "verdict": "fail"}
    try:
        report["linked_art_banks"] = linked_banks(args.rom, read_json(reference_path))
        seed, opening_portraits = opening(args)
        report["first_day_save_sha256"] = sha(seed)
        candidates, seal = interview_register(args, seed)
        report["interviews"] = [{field: candidate[field] for field in ("id", "name", "tab", "page")}
                                for _, candidate in sorted(candidates.items())]
        report["seal_rgb_sha256"] = seal["portrait_rgb_sha256"]
        print("48 interviews and the House seal match the native RGB reference", flush=True)
        for card in sorted(candidates):
            entry = lifetime(args, seed, candidates[card], opening_portraits)
            report["career_checks"].append(entry)
            print(f"{card:02d} {entry['name']}: retainer, appointment and cold save passed", flush=True)
        report["revised_portrait_checks"] = len(candidates) + 1 + sum(
            entry["runtime_portraits"] + entry["cold_portraits"] for entry in report["career_checks"])
        report["baseline_comparison"] = compare_baseline(args, seed, candidates, seal, reference)
        report["verdict"] = "pass"
        print("Legacy screens, hiring register and signed Shift 2 battery match the baseline", flush=True)
    finally:
        write_json(args.out / "report.json", report)


if __name__ == "__main__":
    main()
