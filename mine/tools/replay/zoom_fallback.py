#!/usr/bin/env python3
"""Exercise exact-ROM overview recovery with a single diagnostic renderer fault."""

import argparse
from dataclasses import asdict
from importlib.metadata import version
from pathlib import Path

from native import TAP_BUDGET, digest, require, rom_location
from zoom_pad import ZoomReplay, write_report


def exercise(replay, maximum_frames, report):
    replay.enter_field()
    replay.follow("x", 8)
    replay.follow("y", 8)
    before = replay.advance(lambda state: any(cart["load"] and (cart["x"], cart["y"]) == (8, 8)
                                              for cart in state.carts), 3000, "loaded cart at the selected dock")
    replay.case = "out-of-range camera recovery with a loaded cart"
    world = replay.topology()
    report["before"] = {"ui": before.ui, "canonical": asdict(before) | {"ui": {}},
                        "topology_sha256": replay.topology_identity(), "view": asdict(replay.verify_view())}
    request_address = replay.labels["_mine_zoom_request"]
    bank, address = rom_location(replay.labels["_render_frame"])
    writes = report["diagnostic_writes"]

    def reject_camera(_):
        request = replay.read("_mine_zoom_request", 4)
        if request[0] == 3 and not writes:
            invalid_x = 255
            replay.boy.memory[request_address + 1] = invalid_x
            writes.append({"frame_before_callback": replay.frame, "bank": bank, "hook_address": address,
                           "wram_address": request_address + 1, "original_value": request[1], "value": invalid_x})

    replay.boy.hook_register(bank, address, reject_camera, None)
    try:
        recovered = replay.switch_zoom(3)
    finally:
        replay.boy.hook_deregister(bank, address)
    report["recovery"] = recovered
    require(len(writes) == 1, "the diagnostic camera fault was not applied exactly once")
    view = replay.verify_view()
    require(view.scale == 1 and view.fallback_reason == 1 and view.site == (8, 8),
            f"invalid detail did not acknowledge same-site overview recovery: {view}")
    replay.no_order_effect(before, world, "overview recovery from invalid detail")
    require(recovered["settled_lcd_frames"] <= maximum_frames,
            f"overview recovery exceeded {maximum_frames} LCD frames")
    require(recovered["first_visible_response_lcd_frames"] is not None and
            recovered["first_visible_response_lcd_frames"] <= TAP_BUDGET,
            f"overview recovery missed the {TAP_BUDGET}-LCD-frame first-response budget")
    report["after"] = {"view": asdict(view), "canonical": asdict(replay.previous) | {"ui": {}},
                       "topology_sha256": replay.topology_identity()}
    replay.case = "valid detail after diagnostic recovery"
    resumed = replay.switch_zoom(3)
    require(replay.verify_view().scale == 3 and replay.site() == (8, 8) and not replay.view().fallback_reason,
            "valid detail request could not recover at the same site")
    replay.mark("detail-after-fallback", "Valid detail after same-site overview fallback")
    report["healthy_retry"] = resumed
    report["captures"] = replay.captures
    report["input_trace"] = replay.steps
    report["observed_model_edges"] = replay.zoom_model_samples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--expected-sha256", required=True)
    parser.add_argument("--expected-noi-sha256", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--recovery-frames", type=int, required=True,
                        help="admitted complete recovery limit in LCD frames")
    args = parser.parse_args()
    if args.recovery_frames < 1:
        parser.error("recovery limit must be a positive LCD frame count")
    identity = args.expected_sha256, args.expected_noi_sha256
    noi = args.rom.with_suffix(".noi")
    require((digest(args.rom), digest(noi)) == identity, "ROM or symbols differ from the frozen zoom candidate")
    replay = ZoomReplay(args.rom, args.out)
    report = {"result": "pending", "rom_sha256": identity[0], "noi_sha256": identity[1], "pyboy": version("pyboy"),
              "method": "A PyBoy execution hook changes one requested camera byte before native rendering. "
                        "All mine state and control interactions use the cartridge and public pad input.",
              "maximum_recovery_lcd_frames": args.recovery_frames, "diagnostic_writes": []}
    try:
        exercise(replay, args.recovery_frames, report)
        require((digest(args.rom), digest(noi)) == identity, "candidate changed during diagnostic fallback")
        report["result"] = "pass"
    except Exception as error:
        report.update(result="failed", failure=str(error))
        raise
    finally:
        write_report(replay.out / "zoom-fallback-results.json", report)
        replay.boy.stop(save=False)


if __name__ == "__main__":
    main()
