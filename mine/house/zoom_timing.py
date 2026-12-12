#!/usr/bin/env python3
"""Qualify the exact Saint Orra cartridge's 3× sprite fix and native timing."""

import argparse
from collections import Counter
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

from playtest import DEED, PAGE, READY, inspect_rom

from native import ACTIVE, RESTART_CONFIRM, TITLE, digest, open_rows, require
from qualify_rom import read_symbols
from stress import INPUT_BUDGET, INPUT_PHASES, TICK_BUDGET, profile
from zoom_atlas import Atlas
from zoom_stress import (DIAGNOSTIC_FRAMES, SECOND_DEEP_ROW, ZoomStress, measured_switch,
                         paid_setup, run_scale, summary_for_scale)
from zoom_visual import obj_patterns, run_check, save_capture, west_pan


MINE = Path(__file__).resolve().parents[1]
PAN_FRAMES = 8
SWITCH_FRAMES = 28
STACK_BOUND = 0xdc40
THREAT_SITE = (10, 8)
THREAT_CAMERA = (168, 88)
FIRST_THREAT_TICK = 450


class HouseReplay(ZoomStress):
    def start_deed(self, action):
        self.button("a", action)
        for _ in range(160):
            self.frame_advance()
            if (self.read("_house", PAGE + 1)[PAGE] == DEED
                    and self.read("_house_video", READY + 1)[READY]):
                break
        else:
            raise AssertionError("The Deed did not open.")
        self.button("", "release A at the Deed")
        for _ in range(2):
            self.frame_advance()
        self.button("b", "stay at the mine")
        self.settle()
        self.button("", "release B in the mine")
        return self.settle()

    def enter_field(self):
        before = self.settle()
        require(before.ui["mode"] == TITLE and before.ui["session"] == 0
                and before.ui["title_selection"] == 0, "expected the cold title with New Game selected")
        state = self.start_deed("start a New Game")
        require(state.ui["mode"] == ACTIVE and state.ui["session"] == 1 and self.verify_view().scale == 1,
                "new game did not open the mine in overview")
        return state

    def tap(self, button, label=None, measure=False, on_settle=None):
        # The paid stress fixture starts a new seed through the pause menu.
        if self.previous and self.previous.ui["mode"] == RESTART_CONFIRM and button == "a":
            require(not measure and on_settle is None, "restart uses a separate House pad receipt")
            return self.start_deed(label or "confirm the new shift")
        return super().tap(button, label, measure, on_settle)


def stamp_witness(atlas, name, site, flip, objects, image):
    x, y = (24 * cell - origin for cell, origin in zip(site, THREAT_CAMERA))
    role = atlas.names.index("ZOOM_OBJ_" + name)
    stamp = [(left, top, flags & 0x67, pattern)
             for left, top, flags, pattern in atlas.stamp(role, (x, y), flip)]
    ink = atlas.ink(stamp)
    return {"role": name, "site": site, "pieces": len(stamp),
            "oam_matching_pieces": sum((Counter(stamp) & objects).values()),
            "authored_pixels": len(ink),
            "lcd_matching_pixels": sum(image.getpixel(point) == color for point, color in ink.items())}


def complete(witness):
    return (witness["pieces"] == witness["oam_matching_pieces"]
            and witness["authored_pixels"] == witness["lcd_matching_pixels"])


def first_threat(replay):
    replay.enter_field()
    require(replay.previous.mine["seed"] == 0x51a7, "first-threat fixture requires default seed 51A7")
    switch = replay.switch_zoom(3)
    replay.move_detail("y", THREAT_SITE[1])
    replay.until_tick(FIRST_THREAT_TICK - 2)
    require(replay.view().camera == THREAT_CAMERA, "first-threat fixture reached a different camera")
    atlas = Atlas(replay, MINE / "src")
    entries, cadence, captures = [], [], {}
    ticks = (FIRST_THREAT_TICK - 1, FIRST_THREAT_TICK)
    equipment = (("CAGE_EMPTY", (10, 4), 0), ("CART_G1", (9, 8), 0),
                 ("WORKER_0", (11, 4), 0x20), ("PLANT_DRILL_EXHAUSTED_OBJ", (7, 8), 0))
    for _ in range(8 * TICK_BUDGET):
        before = replay.view()
        observed = replay.previous
        if replay.settled_view(3, THREAT_SITE) and (not cadence or cadence[-1]["tick"] != before.tick):
            cadence.append({"tick": before.tick, "frame": replay.frame})
        inspect = replay.settled_view(3, THREAT_SITE) and before.tick in ticks
        if inspect:
            sample_frame = replay.frame
            objects = Counter(obj_patterns(replay))
            oam, scanline = replay.oam_counts()
        replay.frame_advance(render=inspect)
        if before.tick >= FIRST_THREAT_TICK + 4:
            break
        if (not inspect or before != replay.view() or
                any(tuple(line) != (before.scx, before.scy, 0, 128)
                    for line in replay.boy.screen.tilemap_position_list[:128])):
            continue
        image = replay.boy.screen.image.convert("RGB")
        row = {"tick": before.tick, "lcd_frame": replay.frame, "oam_after_frame": sample_frame,
               "oam": oam, "scanline": scanline, "live_hostiles": observed.hostiles(),
               "equipment": [stamp_witness(atlas, *cue, objects, image) for cue in equipment]}
        if before.tick == FIRST_THREAT_TICK:
            row["fungus"] = stamp_witness(atlas, "FUNGUS_0_COMPACT", THREAT_SITE, 0, objects, image)
        entries.append(row)
        if before.tick not in captures:
            captures[before.tick] = save_capture(replay, image, f"first-threat-tick-{before.tick}.png")

    at_spawn = [row for row in entries if row["tick"] == FIRST_THREAT_TICK]
    before_spawn = [row for row in entries if row["tick"] == FIRST_THREAT_TICK - 1]
    intervals = [right["frame"] - left["frame"] for left, right in zip(cadence, cadence[1:])]
    checks = {
        "same_site_cold_switch": switch["before"]["reticle_x"] == switch["after"]["reticle_x"]
        and switch["before"]["reticle_y"] == switch["after"]["reticle_y"]
        and switch["response_in_budget"] and switch["settled_lcd_frames"] <= SWITCH_FRAMES,
        "consecutive_scanout_samples": len(before_spawn) >= 2 and len(at_spawn) >= 2,
        "equipment_remains_full": bool(entries) and all(
            complete(witness) for row in entries for witness in row["equipment"]),
        "first_fungus_is_visible_in_compact_form": bool(at_spawn) and all(
            row["live_hostiles"] == 1 and complete(row["fungus"]) for row in at_spawn)
        and bool(before_spawn) and all(row["live_hostiles"] == 0 for row in before_spawn),
        "hardware_oam_limits": bool(entries) and all(row["oam"] <= 40 and row["scanline"] <= 10
                                                   for row in entries),
        "cadence": len(cadence) == 7 and all(right["tick"] == left["tick"] + 1
                                           for left, right in zip(cadence, cadence[1:]))
        and profile(intervals)["p95_lcd_frames"] <= TICK_BUDGET,
    }
    return {"checks": checks, "issues": [name for name, passed in checks.items() if not passed],
            "camera": THREAT_CAMERA, "site": THREAT_SITE, "samples": entries, "captures": captures,
            "cadence": cadence, "intervals": profile(intervals), "cold_switch": switch}


def sample_hardware(replay):
    frames = replay.display_frames.values()
    oam = max((row["oam"] for row in frames), default=0)
    scanline = max((max(row["scanlines"]) for row in frames), default=0)
    writes = Counter()
    for sample in replay.write_samples.values():
        writes.update(sample)
    min_sp = min(replay.stack_floor, replay.stack_call_floor)
    checks = {
        "oam": bool(frames) and oam <= 40 and scanline <= 10
        and not any(row["hud_overlap_slots"] for row in frames),
        "stack": replay.stack_call_samples > 0 and min_sp > STACK_BOUND,
        "safe_vram_write_modes": not replay.write_errors and
        {(kind, bank) for kind, bank, _, _ in writes} >=
        {("map", 0), ("map", 1), ("pattern", 0), ("pattern", 1)},
    }
    return {"checks": checks, "oam": oam, "scanline": scanline, "frame_samples": len(frames),
            "wram_stack_ceiling": hex(STACK_BOUND), "min_sp": hex(min_sp),
            "stack_margin_bytes": min_sp - STACK_BOUND, "stack_call_samples": replay.stack_call_samples,
            "vram_errors": replay.write_errors,
            "linked_byte_writes": [[kind, bank, mode, writer, count]
                                   for (kind, bank, mode, writer), count in sorted(writes.items())]}


def crowded(replay, options):
    result = {"scales": {}}
    replay.enter_field()
    replay.until_tick(54)
    paid_setup(replay)
    require(open_rows(replay.topology()) == [8, 24, 40, SECOND_DEEP_ROW, 56],
            "paid setup did not commission the full freight network")
    replay.maintain_paid_workload()
    result["paid_setup_pad_timeline"] = [step.copy() for step in replay.steps]
    result["paid_setup_transactions"] = replay.economy
    switches = []
    for scale in (1, 3):
        run_scale(replay, scale, INPUT_PHASES, DIAGNOSTIC_FRAMES, result)
        replay.case = f"{scale}x-to-{4 - scale}x-loaded-switch"
        replay.register_breakpoints()
        replay.stack_probe_active = True
        try:
            switches.append(measured_switch(replay, 4 - scale))
        finally:
            replay.stack_probe_active = False
            replay.deregister_breakpoints()
    timing = {label: summary_for_scale(row, options) for label, row in result["scales"].items()}
    hardware = sample_hardware(replay)
    checks = {
        "both_scales_coframed": all(row["field"]["coframed"] for row in result["scales"].values()),
        "first_response_and_pan": all(probe["pass"] for row in timing.values()
                                     for probe in row["pad_sweeps"].values()),
        "steady_tick_cadence": all(row["cadence_pass"] for row in timing.values()),
        "panel_and_restoration": all(row["panel_pass"] for row in timing.values()),
        "loaded_switches": all(row["loaded_at_office_entry"]["coframed"]
                               and row["loaded_at_confirmation"]["coframed"]
                               and row["same_tick_canonical_match"]
                               and row["response_in_budget"] and row["settled_lcd_frames"] <= SWITCH_FRAMES
                               for row in switches),
        **hardware["checks"],
    }
    return {"checks": checks, "issues": [name for name, passed in checks.items() if not passed],
            "scales": result["scales"], "timing": timing, "switches": switches, "hardware": hardware,
            "paid_setup_transactions": result["paid_setup_transactions"],
            "paid_setup_pad_timeline": result["paid_setup_pad_timeline"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="the linked House ROM")
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-noi-sha256", required=True)
    parser.add_argument("--out", required=True, type=Path, help="new replay evidence directory")
    options = parser.parse_args()
    options.pan_frames = PAN_FRAMES
    rom = options.rom.resolve()
    noi = rom.with_suffix(".noi")
    expected = options.expected_sha256.lower(), options.expected_noi_sha256.lower()
    linked = inspect_rom(rom, read_symbols(noi))
    require((linked["rom_sha256"], linked["symbols_sha256"]) == expected,
            "ROM or matching symbol digest differs from the exact candidate")
    options.out.mkdir(parents=True)
    with TemporaryDirectory(prefix="ono-house-timing-") as directory:
        staged = Path(directory) / rom.name
        staged.write_bytes(rom.read_bytes())
        staged.with_suffix(".noi").write_bytes(noi.read_bytes())
        require((digest(staged), digest(staged.with_suffix(".noi"))) == expected,
                "ROM or matching symbols changed during staging")

        def replay():
            return HouseReplay(staged, options.out)

        checks = {
            "west_pan": run_check(replay, lambda play: west_pan(play, PAN_FRAMES)),
            "first_threat": run_check(replay, first_threat),
            "crowded_mine": run_check(replay, lambda play: crowded(play, options)),
        }
    failed = any(check["issues"] for check in checks.values())
    receipt = {"result": "fail" if failed else "pass", "linked_house": linked,
               "probe_sha256": digest(Path(__file__)), "pyboy": version("pyboy"),
               "budgets_lcd_frames": {"response": INPUT_BUDGET, "pan": PAN_FRAMES,
                                      "switch": SWITCH_FRAMES, "tick_p95": TICK_BUDGET},
               "checks": checks}
    path = options.out / "house-zoom-timing.json"
    path.write_text(json.dumps(receipt, indent=2) + "\n")
    for name, result in checks.items():
        print(f"{name}: {'FAIL' if result['issues'] else 'PASS'}")
        for issue in result["issues"]:
            print(f"  {issue}")
    print(f"Evidence: {path}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
