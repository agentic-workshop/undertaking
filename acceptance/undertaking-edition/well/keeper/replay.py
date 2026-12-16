#!/usr/bin/env python3
"""Play the E7 keeper routes through the native controller and check the game state."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE.parents[1] / "audit/routes"), str(ROOT / "mine/campaign"),
                str(ROOT / "mine/tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, TABLE
from sweep import INK_BODY, READING, Run, canvas, press, read_state, restore, snapshot

JOURNAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-house-patent.sav"
WELL = "HOURS_RECEIPT"  # PG_WELL shares a legacy page number.
WELL_CELL = 58
EXCHANGE = 71
CASE_REVIEW = E["OP_REVIEW"] + E["ACT_CASE"]
VENUES = ("RELAY", "HOME_PIT", "CITY")
PATRONS = (
    ("Bell", "The Bell Below", "Who owes the dead?", 0, "The Six Coats",
     "Take Corda's crossing", "Dove Relay", "The Bell calls the dead", 3, 2, "Forty Blank Keys"),
    ("Stag", "The Hollow Stag", "Who owns the old roads?", 6, "A Gate for One Cow",
     "Walk with the drover", "Nine Bells", "The Stag wants its old paths", 6, 3, "The Gaoler's Milk"),
    ("Moth", "The Moth Queen", "Can a body belong to two?", 12, "The Second Sitting",
     "Sit in Vey's studio", "Saint Orra", "The Moth Queen offers a way", 12, 1, "A Face in Custody"),
)


def digest(data):
    return sha256(data).hexdigest()


def hours_base(game):
    return game.s["_realm"] + TABLE["Realm"]["hours"][0]


def values(game, name, count):
    return [game.read("Hours", hours_base(game), name, index) for index in range(count)]


def world(game):
    state = {key: game.r(key) for key in ("turn", "cash", "clock", "where", "travelling",
                                        "patron", "sleeper", "pact", "expenses")}
    state["inventory"] = [game.r("inventory", i) for i in range(7)]
    for name, count in (("quarter", 1), ("cases", 24), ("case_flags", 4), ("relic", 3),
                        ("standing", 8), ("audience", 8), ("duties", 1), ("acclaim", 1)):
        state[name] = values(game, name, count)
    return state


def check_text(game, *wanted):
    lines = [" ".join(line.split()) for line in game.lines()]
    for text in wanted:
        assert any(text in line for line in lines), (text, game.dump())


def check_motive(game, text):
    state = read_state(game)
    lines = state["lines"]
    if state["paint"] == READING:
        rendered = lines[3:17]
    else:
        rendered = [lines[canvas(game, "source", row)] for row in range(17)
                    if canvas(game, "style", row) == INK_BODY]
    assert text in " ".join(" ".join(rendered).split()), (text, rendered, state)


def position(game):
    return (game.page, *(game.u(key) for key in ("ref", "tab", "leaf", "cursor",
                                                 "depth", "city", "overlay", "start")))


def tap(game, button):
    game.buttons.append((game.p.frame_count, button))
    press(game, button)


def follow(game, op, arg, page):
    # Select the live menu command using the pad, then save the exact
    # return position with the corresponding command highlighted.
    game.highlight(op, arg)
    previous = position(game)
    tap(game, "a")
    game.check(page)
    return previous


def back(game, previous):
    tap(game, "b")
    game.check(previous[0])
    assert position(game) == previous, (previous, position(game), game.dump())


def caption(game, screens, name):
    game.advance(3)
    game.check()
    game.capture(name)
    state = read_state(game)
    if game.page == WELL:
        state["page"] = "WELL"
    state["position"] = position(game)
    screens[name] = state
    return state


def picture(game, screens, name, art):
    state = caption(game, screens, name)
    assert state["art"] == state["painted_art"] == E["I_" + art], state
    image = game.p.screen.image.convert("RGB").crop((0, 0, 160, 80))
    assert len(image.getcolors()) >= 6
    return digest(image.tobytes())


def boot(game):
    tap(game, "start")
    game.check("RESUME")
    tap(game, "a")
    game.check("TOWN")
    assert game.r("seed") == 0x51a7 and game.u("city") == EXCHANGE
    tap(game, "up")
    game.check("TOWN")
    assert game.u("city") == WELL_CELL


def enter(game):
    map_position = position(game)
    tap(game, "a")
    game.check(WELL)
    assert game.u("ref") == 0
    return map_position


def keepers(game, screens):
    start = world(game)
    map_position = enter(game)
    mask = picture(game, screens, "01-keeper", "WELL")
    check_all_three_visible(game)
    check_text(game, "Saint's Well", "Choose an investigation",
               "Bell 0/6 solved", "Stag 0/6 solved", "Moth 0/6 solved")
    portraits = {}
    for chapter, (short, title, motive, first, case_name, task, venue, story, _, _, _) in enumerate(PATRONS):
        keeper_pos = follow(game, "PG_HOURS_RECEIPT", chapter + 1, WELL)
        portrait = picture(game, screens, f"02-{short.lower()}-lead", short.upper())
        portraits[short] = portrait
        check_all_three_visible(game)
        check_text(game, title, motive, case_name, "All six cases", "Ask the keeper")

        lead_pos = follow(game, "PG_HOURS_RECEIPT", chapter + 4, WELL)
        check_motive(game, story)
        caption(game, screens, f"03-{short.lower()}-testimony")
        back(game, lead_pos)

        lead_pos = follow(game, "PG_CASES", chapter + 1, "CASES")
        assert game.u("tab") == chapter and game.u("leaf") == 0
        assert [arg for op, arg in game.options() if op == E["PG_CASE"]] == list(range(first, first+6))
        caption(game, screens, f"04-{short.lower()}-casebook")
        # Detour to a different file to prove B restores the chapter and selected file.
        casebook_pos = follow(game, "PG_CASE", first + 1, "CASE")
        back(game, casebook_pos)
        casebook_pos = follow(game, "PG_TREASURY", None, "TREASURY")
        assert game.u("tab") == chapter, game.dump()
        back(game, casebook_pos)
        back(game, lead_pos)

        lead_pos = follow(game, "PG_CASE", first, "CASE")
        assert game.u("ref") == first
        check_text(game, task, venue)
        dossier = caption(game, screens, f"05-{short.lower()}-dossier")
        assert dossier["title"] == case_name
        if chapter < 2:
            verify_travel(game, screens, short, VENUES[chapter], start)
        dossier_pos = follow(game, CASE_REVIEW, first, "CONFIRM")
        check_text(game, task, venue)
        if chapter < 2:
            check_text(game, f"Route to {venue}")
            assert game.find("OP_ACCEPT") is None
            for point in open_journey(game, E[VENUES[chapter]]):
                back(game, point)
        else:
            check_text(game, "Ready to sign", "$2")
            assert game.find("OP_ACCEPT") is not None
        caption(game, screens, f"06-{short.lower()}-review")
        back(game, dossier_pos)
        back(game, lead_pos)
        back(game, keeper_pos)
        assert world(game) == start
    assert len(set(portraits.values()) | {mask}) == 4
    back(game, map_position)
    return {"mask_rgb_sha256": mask, "portraits_rgb_sha256": portraits, "before": start}


def check_all_three_visible(game):
    assert game.u("choices") == 3 and not game.u("bar"), read_state(game)
    rows = [canvas(game, "focus", index) for index in range(3)]
    assert rows == sorted(set(rows)) and all(0 <= row < 17 for row in rows), rows


def open_journey(game, place):
    target = game.r("posts", place)
    if game.find("PG_RIDE", target) is not None:
        dossier = follow(game, "PG_RIDE", target, "RIDE")
        detours = [dossier]
    else:
        dossier = follow(game, "OP_STATION", place, "WORLD")
        assert game.r("focus") == target, game.dump()
        regional = position(game)
        tap(game, "a")
        game.check("TERMS")
        assert game.u("ref") == target
        venue = position(game)
        tap(game, "a")
        game.check("RIDE")
        detours = [venue, regional, dossier]
    assert game.u("ref") == target, game.dump()
    assert game.find(E["OP_ACTION"] + E["ACT_TRAVEL"], target) is not None, game.dump()
    return detours


def verify_travel(game, screens, short, venue, unchanged):
    detours = open_journey(game, E[venue])
    caption(game, screens, f"05-{short.lower()}-travel-quote")
    for point in detours:
        back(game, point)
    assert world(game) == unchanged


def sign_moth(game, screens):
    before = world(game)
    map_position = enter(game)
    follow(game, "PG_HOURS_RECEIPT", 3, WELL)
    follow(game, "PG_CASE", 12, "CASE")
    follow(game, CASE_REVIEW, 12, "CONFIRM")
    follow(game, "OP_ACCEPT", None, "NEWS")
    check_text(game, "Sit in Vey's studio", "First testimony")
    caption(game, screens, "07-moth-signed-testimony")
    after = world(game)
    expected_cases = before["cases"].copy()
    expected_cases[12] = 1
    assert after["cases"] == expected_cases and after["cash"] == before["cash"] - 2
    assert game.r("act_cost") == 2
    assert 4 * after["turn"] + after["quarter"][0] == 4 * before["turn"] + before["quarter"][0] + 1
    for key in ("inventory", "patron", "sleeper", "pact", "case_flags", "relic", "standing", "duties"):
        assert before[key] == after[key], (key, before[key], after[key])
    for _ in range(6):
        if game.page == "TOWN":
            break
        tap(game, "b")
    assert position(game) == map_position, (map_position, position(game), game.dump())
    enter(game)
    follow(game, "PG_HOURS_RECEIPT", 3, WELL)
    follow(game, "PG_CASE", 12, "CASE")
    check_text(game, "First testimony", "Wash the iris plate")
    caption(game, screens, "08-moth-next-evidence")
    assert world(game) == after
    return {"before": before, "after": after}


def sign_case(game, screens, step, label, fee):
    follow(game, CASE_REVIEW, 12 | (step << 5), "CONFIRM")
    check_text(game, label, f"${fee}")
    before = world(game)
    follow(game, "OP_ACCEPT", None, "NEWS")
    assert game.r("act_cost") == fee
    after = world(game)
    assert after["cases"][12] == step + 1
    assert 4 * after["turn"] + after["quarter"][0] == 4 * before["turn"] + before["quarter"][0] + 1
    check_text(game, label)
    caption(game, screens, f"08-moth-receipt-{step}")
    tap(game, "b")
    game.check("CASE")
    return {"before": before, "after": after, "fee": fee}


def complete_moth(game, screens):
    salt = E["SALT"]
    city, depot = E["CITY"], E["DEPOT_YARD"]
    game.district(4)
    game.nav("GOOD", salt)
    game.pick(E["OP_ACTION"] + E["ACT_BUY_GOOD"], salt, "GOOD")
    assert game.r("inventory", salt) == 0
    tap(game, "a")
    assert game.r("inventory", salt) == 1 and game.r("act_cost") == 10
    caption(game, screens, "08-moth-bought-salt")
    game.here()
    game.point(WELL_CELL, True)
    enter(game)
    follow(game, "PG_HOURS_RECEIPT", 3, WELL)
    follow(game, "PG_CASE", 12, "CASE")
    washing = sign_case(game, screens, 1, "Wash the iris plate", 3)
    assert washing["after"]["inventory"][salt] == 0

    open_journey(game, depot)
    caption(game, screens, "08-moth-iron-depot-petition")
    game.act("TRAVEL", game.r("posts", depot))
    assert game.r("where") == depot and not game.r("travelling")
    game.check("CASE")
    assert game.u("ref") == 12 and game.u("leaf") == 0, game.dump()
    caption(game, screens, "08-moth-file-at-depot")
    tap(game, "b")
    game.check("LAND")
    verify_remote_keeper(game, screens)
    game.desk()
    game.tab(0)
    game.nav("CABINET")
    game.tab(2)
    game.nav("CASES")
    game.tab(2)
    game.nav("CASE", 12)
    hearing = sign_case(game, screens, 2, "Ask Mara about Rose", 3)

    game.travel(city)
    game.point(WELL_CELL, True)
    map_position = enter(game)
    follow(game, "PG_HOURS_RECEIPT", 3, WELL)
    follow(game, "PG_CASE", 12, "CASE")
    verdict = sign_case(game, screens, 3, "Buy back Mara's face", 5)
    before, after = verdict["before"], verdict["after"]
    assert after["cash"] == before["cash"] - 5
    assert after["relic"][1] == before["relic"][1] | 16
    assert after["standing"][E["HF_UNION"]] == before["standing"][E["HF_UNION"]] + 6
    assert after["standing"][E["HF_GLASS"]] == before["standing"][E["HF_GLASS"]] - 4
    check_text(game, "First verdict filed", "Iris Plate")
    closed = follow(game, "PG_RELIC", 12, "RELIC")
    check_text(game, "Iris Plate", "In the Treasury", "Invoke this privilege")
    caption(game, screens, "08-moth-earned-iris-plate")
    back(game, closed)
    follow(game, "PG_APPEAL", 1, "APPEAL")
    check_text(game, "Sealed hearing", "Hear the supporting witness")
    assert not any(op == E["OP_REVIEW"] + E["ACT_CURATE"] for op, _ in game.options())
    caption(game, screens, "08-moth-appeal-awaiting-witness")
    for _ in range(6):
        if game.page == "TOWN":
            break
        tap(game, "b")
    assert position(game) == map_position
    enter(game)
    check_text(game, "Moth 1/6 solved")
    follow(game, "PG_HOURS_RECEIPT", 3, WELL)
    check_text(game, "The Lamp Ward")
    assert game.find("PG_CASE", 15) is not None
    caption(game, screens, "08-moth-next-local-case")
    assert world(game) == after
    return {"wash_plate": washing, "hear_mara": hearing, "verdict": verdict,
            "earned_heirloom": "Iris Plate", "next_case": 15}


def verify_remote_keeper(game, screens):
    unchanged = world(game)
    game.desk()
    game.tab(0)
    core = follow(game, "PG_TOWN", None, "TOWN")
    game.point(WELL_CELL, True)
    remote_map = position(game)
    tap(game, "a")
    game.check("CLAUSE")
    assert game.u("ref") == WELL_CELL
    assert game.find("PG_HOURS_RECEIPT") is None
    assert game.find("PG_CASES") is not None and game.find("PG_TREASURY") is not None
    check_text(game, "Away from Saint Orra", "Review journey to Orra")
    caption(game, screens, "08-moth-remote-well-map")
    back(game, remote_map)
    back(game, core)
    assert world(game) == unchanged


def set_hours(game, field, index, value):
    field_offset, width = TABLE["Hours"][field]
    assert width == 1
    game.m[2, hours_base(game) + field_offset + index] = value


def fixture(game, screens):
    # Seed both completed verdicts. No simulated case or hearing is signed.
    for case_id in range(18):
        set_hours(game, "cases", case_id, 4 + case_id % 2)
    for index, mask in enumerate((255, 255, 3)):
        set_hours(game, "relic", index, values(game, "relic", 3)[index] | mask)
    for index in (19, 21, 22):
        set_hours(game, "cases", index, 1)
    complete = world(game)
    map_position = enter(game)
    check_text(game, "Bell 6/6 solved", "Stag 6/6 solved", "Moth 6/6 solved")
    check_all_three_visible(game)
    caption(game, screens, "09-keeper-all-solved")
    solved = {}
    for chapter, (short, _, _, first, _, _, _, _, hearing_case, hearing, hearing_name) in enumerate(PATRONS):
        keeper_pos = follow(game, "PG_HOURS_RECEIPT", chapter + 1, WELL)
        lead_pos = follow(game, "PG_TREASURY", chapter + 1, "TREASURY")
        assert game.u("tab") == chapter
        assert [arg for op, arg in game.options() if op == E["PG_RELIC"]] == list(range(first, first+6))
        caption(game, screens, f"10-{short.lower()}-treasury")
        treasury_pos = follow(game, "PG_RELIC", hearing_case, "RELIC")
        relic_pos = follow(game, "PG_CASE", hearing_case, "CASE")
        check_text(game, "verdict filed", "Read the witness appeal")
        dossier_pos = follow(game, "PG_APPEAL", hearing, "APPEAL")
        check_text(game, hearing_name)
        caption(game, screens, f"11-{short.lower()}-hearing")
        back(game, dossier_pos)
        back(game, relic_pos)
        back(game, treasury_pos)
        treasury_pos = follow(game, "PG_CASES", None, "CASES")
        assert game.u("tab") == chapter, game.dump()
        solved[short] = {"hearing": hearing_name, "hearing_case": hearing_case,
                         "treasury_casebook_tab": game.u("tab")}
        back(game, treasury_pos)
        back(game, lead_pos)
        back(game, keeper_pos)
    back(game, map_position)
    assert world(game) == complete
    return {"seeded_cases": complete["cases"], "seeded_relic_bytes": complete["relic"],
            "chapters": solved, "economy_unchanged": True}


def active_fixture(game, screens):
    # Strix and Claret may both be awaiting a verdict. Claret's opening
    # testimony only needs Strix at stage 3. Strix's first ruling belongs
    # to Iron Depot, but the second can be signed in Saint Orra for $3.
    for index, stage in enumerate((4, 3, 3)):
        set_hours(game, "cases", index, stage)
    set_hours(game, "relic", 0, 1)
    unchanged = world(game)
    map_position = enter(game)
    check_text(game, "Bell 1/6 solved")
    keeper_pos = follow(game, "PG_HOURS_RECEIPT", 1, WELL)
    check_text(game, "Strix's Spare Hour")
    caption(game, screens, "12-bell-recommends-local-alternate-verdict")
    lead_pos = follow(game, "PG_CASE", 1, "CASE")
    check_text(game, "Verdict due")
    first = 1 | (3 << 5)
    other = 1 | (4 << 5)
    dossier_pos = follow(game, CASE_REVIEW, first, "CONFIRM")
    check_text(game, "Route to Iron Depot")
    assert game.find("OP_ACCEPT") is None
    for point in open_journey(game, E["DEPOT_YARD"]):
        back(game, point)
    back(game, dossier_pos)
    dossier_pos = follow(game, CASE_REVIEW, other, "CONFIRM")
    assert game.find("OP_ACCEPT") is not None
    caption(game, screens, "13-bell-local-alternate-verdict-review")
    back(game, dossier_pos)
    back(game, lead_pos)
    back(game, keeper_pos)
    back(game, map_position)
    assert world(game) == unchanged
    return {"seeded_cases": unchanged["cases"], "recommended_case": 1,
            "local_verdict": 4, "economy_unchanged": True}


def read_only_route(rom, out, battery, screens):
    game = Run(out, battery, rom=rom)
    saved = BytesIO()
    try:
        boot(game)
        route = keepers(game, screens)
    finally:
        game.p.stop(save=True, ram_file=saved)
    assert saved.getvalue() == battery
    return route, game


def native(rom, out, battery):
    screens = {}
    route, initial = read_only_route(rom, out, battery, screens)
    game = Run(out, battery, rom=rom)
    try:
        boot(game)
        untouched = snapshot(game)
        first_evidence = sign_moth(game, screens)
        moth_verdict = complete_moth(game, screens)
        fresh_route = list(game.buttons)
        game.buttons.clear()
        restore(game, untouched)
        completed = fixture(game, screens)
        solved_pad = list(game.buttons)
        game.buttons.clear()
        restore(game, untouched)
        active = active_fixture(game, screens)
    finally:
        game.p.stop(save=False)
    return {"controller": route, "signed_moth_evidence": first_evidence,
            "completed_moth_mission": moth_verdict,
            "controlled_all_solved_fixture": completed, "controlled_active_verdict_fixture": active,
            "pad": {"read_only": initial.buttons, "live_moth": fresh_route,
                    "all_solved_fixture": solved_pad, "active_fixture": game.buttons},
            "screens": screens, "captures": initial.captures | game.captures,
            "initial_battery_unchanged_after_read_only_route": True,
            "max_objects": max(game.objects, initial.objects),
            "max_objects_per_scanline": max(game.scanline, initial.scanline)}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep Python assertions enabled")
    if not (args.rom.is_file() and args.rom.with_suffix(".noi").is_file()):
        parser.error("Supply a linked ROM with its adjacent .noi symbols")
    battery = JOURNAL.read_bytes()
    result = {"rom_sha256": digest(args.rom.read_bytes()), "journal_sha256": digest(battery),
              "pyboy": version("pyboy"), "verdict": "fail", "passed": False}
    args.out.mkdir(parents=True, exist_ok=True)
    try:
        result.update(native(args.rom, args.out, battery))
        result.update(verdict="pass", passed=True)
    except (AssertionError, RuntimeError) as error:
        result["failure"] = str(error)
        raise
    finally:
        (args.out / "report.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print("PASS native Saint's Well keeper, live testimony and three solved families")


if __name__ == "__main__":
    main()
