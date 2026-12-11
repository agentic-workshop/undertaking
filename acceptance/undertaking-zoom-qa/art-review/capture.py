#!/usr/bin/env python3
"""Capture starter 3x poses on the archived UNDERTAKING cartridge."""

from dataclasses import asdict
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
BUILD = ROOT / "acceptance/undertaking-zoom"
ROM = BUILD / "cartridge/ono-sendai-mine.gbc"
NOI = ROM.with_suffix(".noi")
OUT = HERE / "native"
VISUAL = BUILD / "qualification/native/visual"
ROM_HASH = "18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1"
NOI_HASH = "79159f25d8f34a9d557e6cf589cb4b3ae92063d82d36177c550bd63084a42e8a"

sys.dont_write_bytecode = True
sys.path.insert(0, str(ROOT / "mine/tools/replay"))
from zoom_stress import ZoomStress

LANES = {
    (10, 8): {
        1104: ("starter-empty-cart", 64),
        1131: ("starter-loaded-cart-drill-compact", 66),
        1135: ("starter-loaded-cart", 66),
        1150: ("starter-drill-next-pose", 67),
        1256: ("starter-shaft-cart", 74),
        1464: ("starter-cart-and-cage", 86),
        1494: ("starter-loaded-cage", 88),
        1527: ("starter-ascending-cage", 90),
    },
    (14, 4): {
        1674: ("yard-worker-idle", 96),
        1718: ("yard-transfer-compact-worker", 99),
        1726: ("yard-transfer-expanded-worker", 99),
        1741: ("yard-transfer-next-pose", 100),
        1798: ("yard-loaded-truck", 104),
        1893: ("yard-truck-away", 110),
    },
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def capture(site, selection):
    replay = ZoomStress(ROM, OUT)
    frames = []
    try:
        replay.enter_field()
        replay.move(*site)
        replay.switch_zoom(3)
        while replay.frame < max(selection):
            # Render only the selected LCD samples and the frame leading into each.
            next_frame = replay.frame + 1
            replay.frame_advance(render=next_frame in selection or next_frame + 1 in selection)
            if replay.frame not in selection:
                continue
            name, tick = selection[replay.frame]
            view = replay.view()
            assert replay.settled_view(3, site) and view.tick == tick and view.panel_phase == 0
            assert len(replay.breakpoints) == 0
            image = replay.boy.screen.image.convert("RGB")
            assert image.size == (160, 144)
            path = OUT / f"{name}.png"
            image.save(path)
            state = replay.previous
            oam, peak_scanline = replay.oam()
            frames.append({
                "file": path.name,
                "sha256": digest(path),
                "frame": replay.frame,
                "view": asdict(view),
                "machine_states": state.machines,
                "cart_states": [cart for cart in state.carts if cart["y"] < 64],
                "lift_state": state.lift,
                "yard_state": {key: state.mine[key] for key in (
                    "crane_load", "crane_tier", "truck_load", "truck_tier", "truck_away", "sold")},
                "oam_entries": len(oam),
                "peak_scanline_entries": peak_scanline,
                "submitted_obj_role_pixels": replay.obj_role_pixels(image),
            })
        return {"target_site": site, "frames": frames, "input_trace": replay.steps}
    finally:
        replay.boy.stop(save=False)


def confirm_heavy_drill_sites():
    archive = json.loads((VISUAL / "threat-views.json").read_text())
    assert (archive["rom_sha256"], archive["noi_sha256"]) == (ROM_HASH, NOI_HASH)
    shot = next(frame for frame in archive["native_frames"]
                if frame["file"] == "deep-defence-and-freight.png")
    target = shot["frame"]
    replay = ZoomStress(ROM, OUT)
    try:
        frame = 0
        for action in archive["input_trace"]:
            stop = min(action["frame"], target - 2)
            if stop > frame:
                replay.boy.tick(stop - frame, False, False)
            frame = stop
            if frame == target - 2:
                break
            replay.button(tuple(action["held"]), action["action"])
        assert frame == target - 2
        replay.boy.tick(1, True, False)
        replay.boy.tick(1, True, False)
        assert replay.ready() and asdict(replay.view()) == shot["view"]
        with Image.open(VISUAL / shot["file"]) as source:
            assert source.convert("RGB").tobytes() == replay.boy.screen.image.convert("RGB").tobytes()
        state, topology = replay.snapshot(), replay.topology()
        machines = []
        for x, y in ((12, 52), (12, 56)):
            machine = state.machine(x, y)
            assert machine["kind"] == 6
            cell_flags = topology["cells"][y][x]
            machines.append({"machine": machine, "cell_flags": cell_flags, "track_bits": cell_flags & 24})
        return {"archive_frame": target, "native_pixels_match_archive": True, "sites": machines}
    finally:
        replay.boy.stop(save=False)


def main():
    assert (digest(ROM), digest(NOI)) == (ROM_HASH, NOI_HASH)
    OUT.mkdir(exist_ok=True)
    receipt = {
        "method": "Two cold New Game runs, public pad to move and select zoom, then idle. Read-only symbols and PyBoy LCD. No state injection or breakpoint installation.",
        "rom_sha256": ROM_HASH,
        "noi_sha256": NOI_HASH,
        "pyboy": version("pyboy"),
        "lanes": [capture(site, selection) for site, selection in LANES.items()],
        "crowded_heavy_drill": confirm_heavy_drill_sites(),
    }
    assert (digest(ROM), digest(NOI)) == (ROM_HASH, NOI_HASH)
    (HERE / "starter-capture.json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    main()
