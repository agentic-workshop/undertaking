#!/usr/bin/env python3
"""Measure LCD response and short button delivery on the native Hours ROM."""

from argparse import ArgumentParser
from dataclasses import dataclass, replace
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
CHECKPOINT = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav"
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "mine/campaign"), str(ROOT / "mine/tools/replay")]

from playtest import Run, TABLE


@dataclass(frozen=True)
class Case:
    name: str
    route: tuple
    before: dict
    first: str
    first_result: dict
    follow: str
    follow_result: dict
    lcd_box: tuple
    follow_hold: int = 0
    protect: bool = False
    continuation_topic: int | None = None


CORE = ("select",)
STAFF = CORE + ("right",)
SHIFT = STAFF + ("right", "a")
INDEX = CORE + ("right",) * 4
CITY = CORE + ("down", "down", "a")

CASES = (
    Case("core-tabs", CORE, {"page": "DESK", "tab": 0},
         "right", {"page": "DESK", "tab": 1},
         "right", {"page": "DESK", "tab": 2}, (0, 24, 160, 136)),
    Case("core-focus", CORE, {"page": "DESK", "cursor": 0},
         "down", {"page": "DESK", "cursor": 1},
         "down", {"page": "DESK", "cursor": 2}, (0, 40, 155, 72)),
    Case("core-open-after-focus", CORE, {"page": "DESK", "cursor": 0},
         "down", {"page": "DESK", "cursor": 1},
         "a", {"page": "TITLES"}, (0, 40, 155, 72)),
    Case("core-scroll", STAFF + ("down",) * 5, {"page": "DESK", "tab": 1, "cursor": 5},
         "down", {"page": "DESK", "tab": 1, "cursor": 6, "offset": 1},
         "down", {"page": "DESK", "tab": 1, "cursor": 7, "offset": 2}, (0, 40, 160, 136)),
    Case("shift-tabs", SHIFT, {"page": "SHIFT", "tab": 0},
         "right", {"page": "SHIFT", "tab": 1},
         "right", {"page": "SHIFT", "tab": 2}, (0, 56, 160, 136)),
    Case("shift-short-back", SHIFT, {"page": "SHIFT", "tab": 0},
         "right", {"page": "SHIFT", "tab": 1},
         "b", {"page": "DESK", "tab": 2}, (0, 56, 160, 136)),
    Case("shift-hold-back", SHIFT, {"page": "SHIFT", "tab": 0},
         "right", {"page": "SHIFT", "tab": 1},
         "b", {"page": "FIELD", "depth": 0}, (0, 56, 160, 136), 35),
    Case("city-pan", CITY, {"page": "TOWN", "city": 71},
         "right", {"page": "TOWN", "city": 72},
         "right", {"page": "TOWN", "city": 73}, (0, 24, 160, 144)),
    Case("city-open-after-pan", CITY, {"page": "TOWN", "city": 71},
         "right", {"page": "TOWN", "city": 72},
         "a", {"page": "CLAUSE", "ref": 72}, (0, 24, 160, 144)),
    Case("city-lens-after-pan", CITY, {"page": "TOWN", "city": 71, "overlay": 0},
         "right", {"page": "TOWN", "city": 72, "overlay": 0},
         "a+b", {"page": "TOWN", "city": 72, "overlay": 1}, (0, 24, 160, 144)),
    Case("city-back-from-overview", CITY + ("right",), {"page": "TOWN", "city": 72},
         "a", {"page": "CLAUSE", "ref": 72},
         "b", {"page": "TOWN", "city": 72}, (0, 48, 160, 144)),
    Case("definition-index-scroll", INDEX,
         {"page": "MANUAL", "ref": 255, "leaf": 0, "offset": 0},
         "down", {"page": "MANUAL", "ref": 255, "leaf": 0, "offset": 1},
         "down", {"page": "MANUAL", "ref": 255, "leaf": 0, "offset": 2},
         (0, 72, 160, 136)),
    Case("definition-link-focus", INDEX,
         {"page": "MANUAL", "ref": 255, "cursor": 0, "leaf": 0},
         "a", {"page": "MANUAL", "ref": 112, "cursor": 0},
         "down", {"page": "MANUAL", "ref": 112, "cursor": 1},
         (0, 24, 160, 144)),
    Case("definition-continuation", INDEX,
         {"page": "MANUAL", "ref": 102, "leaf": 0},
         "down", {"page": "MANUAL", "ref": 102, "leaf": 1},
         "up", {"page": "MANUAL", "ref": 102, "leaf": 0},
         (0, 24, 160, 144), continuation_topic=102),
    Case("definition-short-back", INDEX,
         {"page": "MANUAL", "ref": 255, "cursor": 0, "leaf": 0},
         "a", {"page": "MANUAL", "ref": 112},
         "b", {"page": "MANUAL", "ref": 255, "cursor": 0, "leaf": 0},
         (0, 24, 160, 144)),
    Case("shift-choose-three", SHIFT, {"page": "SHIFT", "tab": 0, "cursor": 0, "turn": 2},
         "down", {"page": "SHIFT", "cursor": 1, "turn": 2},
         "a", {"page": "CONFIRM", "ref": 3, "turn": 2}, (0, 72, 160, 136)),
    Case("shift-cancel-three", SHIFT + ("down",),
         {"page": "SHIFT", "tab": 0, "cursor": 1, "turn": 2},
         "a", {"page": "CONFIRM", "ref": 3, "turn": 2},
         "b", {"page": "SHIFT", "cursor": 1, "turn": 2}, (0, 24, 160, 144)),
    Case("protect-shift-signature", SHIFT, {"page": "SHIFT", "tab": 0, "turn": 2},
         "a", {"page": "CONFIRM", "turn": 2},
         "a", {"page": "SHIFT", "turn": 3}, (0, 24, 160, 144), protect=True),
    Case("protect-journal-save", (), {"page": "MINE", "turn": 2},
         "start", {"page": "GUIDE", "cursor": 0},
         "a", {"page": "FILE"}, (0, 40, 160, 144), protect=True),
    Case("protect-journal-save-chord", (), {"page": "MINE", "turn": 2},
         "start", {"page": "GUIDE", "cursor": 0},
         "a+right", {"page": "FILE"}, (0, 40, 160, 144), protect=True),
)

FIELDS = ("tab", "leaf", "ref", "cursor", "city", "depth", "overlay", "ready", "first", "quiet")
# Twelve packed eleven-byte ReturnPoints precede the live MenuState.
MENU_OFFSET, MENU_PAINT = 136, 138
TAB_ROW, LIST_TOP, VISIBLE_CHOICES = 320, 321, 324
COMMIT_CALLS = ("campaign_act", "campaign_save")
FOLLOW_HOOKS = ("page_key", "menu_back_live", *COMMIT_CALLS)
HOOKS = ("page_key", "hal_pad", "menu_poll", "page_build", "page_render", "menu_row",
         "hal_zoom_bg_pattern", "hal_window_row", "menu_turn", "menu_repaint",
         "page_point", "shift_dial_book", "menu_back_live")
VIDEO_FRAMES = 110
CORE_BURSTS = {
    "four_tab_steps": (("right", "right", "right", "right"), (0, 2, 4, 6), (4, 0)),
    "mixed_focus_and_tabs": (("right", "down", "down", "right", "down"), (0, 8, 16, 24, 32), (2, 1)),
}


def canvas(game, offset):
    return game.m[2, game.s["_album"] + TABLE["Album"]["printed"][0] + offset]


def measurement_crop(case, game):
    # MenuCanvas stores the tab strip and list's first rendered row.
    if case.name in ("shift-tabs", "shift-short-back", "shift-hold-back"):
        return replace(case, lcd_box=(0, 8 * canvas(game, TAB_ROW), 160, 136))
    if case.name in ("shift-choose-three", "definition-index-scroll"):
        return replace(case, lcd_box=(0, 8 * canvas(game, LIST_TOP), 160, 144))
    return case


def status(game):
    page = game.page
    if page == "opening-0" and game.r("looking"):
        page = "FIELD"
    return {"page": page, "turn": game.r("turn"),
            "offset": game.m[2, game.s["_menu_state"] + MENU_OFFSET],
            **{name: game.u(name) for name in FIELDS}}


def composition(game):
    return dict(paint=game.m[2, game.s["_menu_state"] + MENU_PAINT],
                header_rows=game.u("start"), art=game.u("art"))


def matches(actual, expected):
    return all(actual[name] == value for name, value in expected.items())


def rom_symbols(path):
    symbols = {}
    for line in path.read_text().splitlines():
        fields = line.split()
        if len(fields) == 3 and fields[0] == "DEF":
            symbols[fields[1]] = int(fields[2], 16)
    return symbols


class Timing:
    def __init__(self, game, symbols, hooks=HOOKS):
        self.game = game
        self.events = []
        self.start = 0
        self.registered = []
        for name in hooks:
            if "_" + name in symbols:
                absolute = symbols["_" + name]
                address = (absolute >> 16, absolute & 0xffff)
                game.p.hook_register(*address, self.event, name)
                self.registered.append(address)

    def event(self, name):
        self.events.append([self.game.p.frame_count - self.start, self.game.m[0xff44], name])

    def arm(self):
        self.start = self.game.p.frame_count
        self.events.clear()

    def close(self):
        for address in self.registered:
            self.game.p.hook_deregister(*address)


def new_game(rom, folder):
    game = Run(folder, CHECKPOINT.read_bytes(), rom=rom)
    game.key("a", "RESUME")
    game.key("a", "MINE")
    return game


def settled_press(game, key):
    game.p.button(key, delay=4)
    for elapsed in range(200):
        game.p.tick(1, False, False)
        if game.settled() and elapsed >= 6:
            break
    else:
        raise AssertionError((key, status(game)))
    game.p.tick(24, False, False)
    assert game.settled() and not game.u("invalid"), status(game)


def select_continuation(game, ref):
    assert game.page == "MANUAL" and game.u("ref") == 255, status(game)
    target = game.find("PG_MANUAL", ref)
    assert target is not None, (ref, game.dump())
    keys = ["down"] * (target - game.u("cursor")) + ["a"]
    for key in keys:
        settled_press(game, key)
    assert game.page == "MANUAL" and game.u("ref") == ref and game.u("leaves") > 1, game.dump()
    remaining = max(0, game.u("choices") - game.u("cursor") - 1)
    for _ in range(remaining):
        settled_press(game, "down")
    return [*keys, *(["down"] * remaining)]


def snapshot(game):
    assert game.settled() and not game.u("invalid"), status(game)
    game.p.tick(2, True, False)
    stream = BytesIO()
    game.p.save_state(stream)
    return stream


def prepare_case(game, case):
    route = []
    if game.r("tutor"):
        for key in ("start", "right"):
            settled_press(game, key)
            route.append(key)
        assert game.page == "GUIDE" and game.u("tab") == 1, game.dump()
        target = game.find("OP_TUTOR", 0)
        assert target is not None, game.dump()
        keys = ["down"] * (target - game.u("cursor")) + ["a", "b"]
        for key in keys:
            settled_press(game, key)
        route.extend(keys)
    assert game.page == "MINE" and not game.r("tutor"), game.dump()
    for key in case.route:
        settled_press(game, key)
    route.extend(case.route)
    if case.route == INDEX:
        assert game.page == "DESK" and game.u("tab") == 4, game.dump()
        target = game.find("PG_MANUAL", 255)
        assert target is not None and target >= game.u("cursor"), game.dump()
        keys = ["down"] * (target - game.u("cursor")) + ["a"]
        for key in keys:
            settled_press(game, key)
        route.extend(keys)
        assert game.page == "MANUAL" and game.u("ref") == 255, game.dump()
    if case.name == "definition-index-scroll":
        # Locate the first movement that scrolls the authored list.
        target = canvas(game, VISIBLE_CHOICES) - 1
        assert 0 <= target and target + 2 < game.u("choices"), game.dump()
        while game.u("cursor") < target:
            settled_press(game, "down")
            route.append("down")
        case = replace(case, before={**case.before, "cursor": target},
                       first_result={**case.first_result, "cursor": target + 1},
                       follow_result={**case.follow_result, "cursor": target + 2})
    if case.continuation_topic is not None:
        route.extend(select_continuation(game, case.continuation_topic))
        case = replace(case, follow_result={**case.follow_result, "cursor": game.u("cursor")})
    return snapshot(game), route, measurement_crop(case, game)


def reload(game, stream):
    stream.seek(0)
    game.p.load_state(stream)
    game.p.tick(2, True, False)


def video(game, snapshot, case, timing):
    reload(game, snapshot)
    timing.arm()
    samples = [status(game)]
    windows = [game.m[0xff4a]]
    images = [game.p.screen.image.crop(case.lcd_box).convert("RGB").tobytes()]
    game.p.button(case.first, delay=1)
    for _ in range(VIDEO_FRAMES):
        game.advance(1)
        samples.append(status(game))
        windows.append(game.m[0xff4a])
        images.append(game.p.screen.image.crop(case.lcd_box).convert("RGB").tobytes())

    assert matches(samples[-1], case.first_result) and game.settled(), (case, samples[-1])
    initial, final = images[0], images[-1]
    changed = [i for i in range(0, len(initial), 3) if initial[i:i+3] != final[i:i+3]]
    assert changed, case.name
    first_delta = None
    first_target = None
    first_90 = None
    first_exact = None
    for frame, pixels in enumerate(images[1:], 1):
        if windows[frame] != 0:
            continue
        if first_delta is None and initial != pixels:
            first_delta = frame
        target = sum(pixels[i:i+3] == final[i:i+3] for i in changed)
        if first_target is None and target >= max(1, (len(changed) + 9) // 10):
            first_target = frame
        if first_90 is None and target * 10 >= len(changed) * 9:
            first_90 = frame
        if first_exact is None and final == pixels:
            first_exact = frame

    accepted = [f + 1 for f, _, name in timing.events if name == "page_key"]
    assert accepted, (case.name, "no page input dispatch", timing.events)
    initial_action = accepted[0]
    ready = next(f for f in range(initial_action, len(samples)) if samples[f]["ready"])
    curtain = [f for f, window in enumerate(windows) if window != 0]
    first_matching_state = next(f for f, s in enumerate(samples) if matches(s, case.first_result))
    return {
        "first_dispatch_frame": initial_action,
        "first_matching_state_frame": first_matching_state,
        "first_ready_after_dispatch_frame": ready,
        "curtain_frames": curtain,
        "first_lcd_delta_frame": first_delta,
        "first_10_pct_target_pixels_frame": first_target,
        "first_90_pct_target_pixels_frame": first_90,
        "first_matching_lcd_crop_frame": first_exact,
        "changed_lcd_pixels": len(changed),
        "final": samples[-1],
        "composition": composition(game),
        "hooks": timing.events[:],
    }


def follow(game, snapshot, case, offsets, width, timing):
    final_states = {}
    for offset in offsets:
        reload(game, snapshot)
        timing.arm()
        game.p.button(case.first, delay=1)
        game.p.tick(offset, False, False)
        for button in case.follow.split("+"):
            game.p.button(button, delay=width)
        grace = 110 if case.protect else 62
        game.p.tick(max(112 - offset, width + grace), False, False)
        final = status(game)
        final_states[offset] = {
            "accepted": matches(final, case.follow_result) and (
                case.protect or final["page"] == "FIELD" or game.settled()
            ),
            "state": {name: final[name] for name in case.follow_result},
            "dispatch_frames": [f + 1 for f, _, name in timing.events if name == "page_key"],
            "hold_exit_frames": [f + 1 for f, _, name in timing.events if name == "menu_back_live"],
            "commits": [[f + 1, name] for f, _, name in timing.events if name in COMMIT_CALLS],
        }
    return final_states


def hold_directions(game, snapshot, start_cursor=0):
    reload(game, snapshot)
    assert game.u("cursor") == start_cursor
    game.p.button("down", delay=58)
    moves = []
    previous = game.u("tab"), game.u("leaf"), game.u("cursor")
    for frame in range(1, 94):
        game.p.tick(1, False, False)
        now = game.u("tab"), game.u("leaf"), game.u("cursor")
        if now != previous:
            moves.append([frame, *now])
            previous = now
    return moves


def core_bursts(game, snapshot, timing):
    report = {}
    for name, (buttons, offsets, expected) in CORE_BURSTS.items():
        reload(game, snapshot)
        timing.arm()
        previous = 0
        for button, offset in zip(buttons, offsets):
            if offset > previous:
                game.p.tick(offset - previous, False, False)
            game.p.button(button, delay=1)
            previous = offset
        game.p.tick(300, False, False)
        dispatch = [f + 1 for f, _, label in timing.events if label == "page_key"]
        commits = [[f + 1, label] for f, _, label in timing.events if label in COMMIT_CALLS]
        tab, cursor = game.u("tab"), game.u("cursor")
        report[name] = {
            "buttons": list(zip(offsets, buttons)),
            "dispatch_frames": dispatch,
            "final_tab": tab,
            "final_cursor": cursor,
            "commits": commits,
            "passed": game.page == "DESK" and (tab, cursor) == expected
                      and len(dispatch) == len(buttons) and not commits,
        }
    return report


def protected_burst(game, snapshot, case, first_visible, timing):
    reload(game, snapshot)
    timing.arm()
    game.p.button(case.first, delay=1)
    offsets = [offset for offset in (2, 5, 8, 11) if offset < first_visible]
    assert len(offsets) >= 2, (case.name, first_visible)
    last = 0
    for offset in offsets:
        game.p.tick(offset - last, False, False)
        for button in case.follow.split("+"):
            game.p.button(button, delay=1)
        last = offset
    game.p.tick(130, False, False)
    commits = [[f + 1, label] for f, _, label in timing.events if label in COMMIT_CALLS]
    final = status(game)
    return dict(offsets=offsets, commits=commits, final=final,
                passed=matches(final, case.first_result) and game.settled() and not commits)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="Native Hours .gbc with matching adjacent .noi")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--case", action="append", choices=[case.name for case in CASES])
    parser.add_argument("--offsets", type=int, nargs="+", default=list(range(2, 81, 2)))
    parser.add_argument("--widths", type=int, nargs="+", default=[1, 4])
    parser.add_argument("--require-pass", action="store_true",
                        help="Return failure for missed navigation, early commits or failed late controls")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    if min(args.offsets) < 2 or min(args.widths) < 1:
        parser.error("Use offsets of at least 2 and pulse widths of at least 1 frame.")
    symbols = args.rom.with_suffix(".noi")
    linked = rom_symbols(symbols)
    missing = [name for name in FOLLOW_HOOKS if "_" + name not in linked]
    if missing:
        parser.error("Linked symbols are missing required hooks for " + ", ".join(missing))
    report = {
        "rom_sha256": sha256(args.rom.read_bytes()).hexdigest(),
        "symbols_sha256": sha256(symbols.read_bytes()).hexdigest(),
        "checkpoint_sha256": sha256(CHECKPOINT.read_bytes()).hexdigest(),
        "pyboy": version("pyboy"),
        "frame_ms": 1000 * 70224 / 4194304,
        "cases": {},
        "failures": [],
    }
    with TemporaryDirectory(prefix="undertaking-response-") as directory:
        for original in CASES:
            if args.case and original.name not in args.case:
                continue
            game = new_game(args.rom, Path(directory))
            try:
                record, route, case = prepare_case(game, original)
                before = composition(game)
                assert matches(status(game), case.before), (case, status(game))
                timing = Timing(game, linked)
                try:
                    screen = video(game, record, case, timing)
                finally:
                    timing.close()
                timing = Timing(game, linked, FOLLOW_HOOKS)
                try:
                    trials = {
                        str(width): follow(game, record, case, sorted(set(args.offsets + [90])),
                                           width, timing)
                        for width in ([case.follow_hold] if case.follow_hold else args.widths)
                    }
                    # A separate late control confirms the action is available.
                    # A short late probe can itself fall between pad samples.
                    control_case = replace(case, follow="a") if case.protect else case
                    late = follow(game, record, control_case, [120], case.follow_hold or 8, timing)[120]
                    if case.name == "core-tabs":
                        report["core_bursts"] = core_bursts(game, record, timing)
                        for burst, result in report["core_bursts"].items():
                            if not result["passed"]:
                                report["failures"].append({"case": case.name, "burst": burst})
                    if case.protect:
                        first_visible = screen["first_matching_lcd_crop_frame"]
                        assert first_visible is not None, (case.name, screen)
                        burst = protected_burst(game, record, case, first_visible, timing)
                finally:
                    timing.close()
                report["cases"][case.name] = {
                    "route": ["a", "a", *route],
                    "first": case.first,
                    "follow": case.follow,
                    "expected": case.follow_result,
                    "lcd_box": case.lcd_box,
                    "composition_before": before,
                    "primary": screen,
                    "follow_trials": trials,
                    "late_control": late,
                }
                if not late["accepted"]:
                    report["failures"].append({"case": case.name, "failure": "late control"})
                if case.protect:
                    commits = {width: [offset for offset, outcome in rows.items()
                                       if offset < first_visible and (outcome["accepted"] or outcome["commits"])]
                               for width, rows in trials.items()}
                    report["cases"][case.name]["commits_before_complete_lcd"] = commits
                    report["cases"][case.name]["protected_burst"] = burst
                    if any(commits.values()):
                        report["failures"].append({"case": case.name, "early_commits": commits})
                    if not burst["passed"]:
                        report["failures"].append({"case": case.name, "failure": "early burst committed"})
                    expected = "campaign_act" if case.name == "protect-shift-signature" else "campaign_save"
                    if [name for _, name in late["commits"]] != [expected]:
                        report["failures"].append({"case": case.name, "failure": "late control commit count"})
                else:
                    misses = {width: [offset for offset, outcome in rows.items() if not outcome["accepted"]]
                              for width, rows in trials.items()}
                    if any(misses.values()):
                        report["failures"].append({"case": case.name, "missed_follow_up": misses})
                    commits = {width: [offset for offset, outcome in rows.items() if outcome["commits"]]
                               for width, rows in trials.items()}
                    if any(commits.values()):
                        report["failures"].append({"case": case.name, "unexpected_commits": commits})
                    if case.follow_hold:
                        repeated = {width: [offset for offset, outcome in rows.items()
                                            if outcome["hold_exit_frames"] != [offset + 31]]
                                    for width, rows in trials.items()}
                        if any(repeated.values()):
                            report["failures"].append({"case": case.name, "hold_exit_dispatches": repeated})
                if case.name == "core-tabs":
                    report["core_hold_down"] = hold_directions(game, record)
                if case.name == "definition-short-back":
                    report["definition_index_hold_down"] = hold_directions(game, record)
                print(case.name, "ready", screen["first_ready_after_dispatch_frame"],
                      "LCD 90%", screen["first_90_pct_target_pixels_frame"],
                      "late control", late["accepted"], flush=True)
            except AssertionError as error:
                failure = str(error) or repr(game.dump())
                report["failures"].append({"case": original.name, "failure": failure})
                print(f"{original.name}: {failure}", file=sys.stderr, flush=True)
            finally:
                game.p.stop(save=False)
    args.out.mkdir(parents=True, exist_ok=True)
    output = args.out / "report.json"
    report["passed"] = not report["failures"]
    output.write_text(json.dumps(report, indent=2) + "\n")
    if args.require_pass and report["failures"]:
        raise SystemExit(f'{len(report["failures"])} replay failures. See {output}.')


if __name__ == "__main__":
    main()
