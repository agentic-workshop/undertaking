"""Capture the active threat slots across two native detail fields using public pad input."""

from argparse import ArgumentParser
from pathlib import Path
import sys

from PIL import Image

sys.path.insert(0, str(Path.cwd() / "mine/tools/replay"))
from native import digest, require
from zoom_pad import write_report
from zoom_stress import ZoomStress, paid_setup, scene_anchors

parser = ArgumentParser(description=__doc__)
parser.add_argument("--rom", type=Path, required=True)
parser.add_argument("--expected-sha256", required=True)
parser.add_argument("--expected-noi-sha256", required=True)
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args()
rom_hash, noi_hash = digest(args.rom), digest(args.rom.with_suffix(".noi"))
require((rom_hash, noi_hash) == (args.expected_sha256, args.expected_noi_sha256), "candidate hash differs")
replay = ZoomStress(args.rom, args.out)
captures = []
try:
    replay.enter_field()
    replay.until_tick(54)
    paid_setup(replay)
    replay.maintain_paid_workload()
    replay.switch_zoom(3)
    replay.render_settled()
    captures.append(replay.capture_loaded("deep-defence-and-freight"))
    outside = [anchor for anchor in scene_anchors(replay.previous, replay.view())
               if anchor["kind"] == "threat" and not anchor["overlaps_field"]]
    if outside:
        nearest = min(outside, key=lambda anchor: anchor["site"][1])
        x, y = nearest["site"]
        replay.move_detail("x", x)
        replay.move_detail("y", max(0, y - 1))
        replay.render_settled()
        captures.append(replay.capture_loaded("upper-threats-and-cart"))
    visible = sorted({slot for shot in captures for slot in shot["visible_threat_anchors"]})
    for shot in captures:
        source = args.out / shot["file"]
        enlarged = source.with_name(source.stem + "-4x.png")
        with Image.open(source) as image:
            image.resize((640, 576), Image.Resampling.NEAREST).save(enlarged)
        shot["enlarged"] = {"file": enlarged.name, "sha256": digest(enlarged)}
    require(visible == [0, 1, 2], "the exact view pair did not capture all three active threat slots")
    require((digest(args.rom), digest(replay.noi)) == (rom_hash, noi_hash), "candidate changed during capture")
    write_report(args.out / "threat-views.json", {
        "result": "pass", "rom_sha256": rom_hash, "noi_sha256": noi_hash, "native_frames": captures,
        "threat_slots_visible_across_fields": visible, "method": "Cold boot and public pad with legal paid setup.",
        "input_trace": replay.steps, "paid_setup_transactions": replay.economy,
    })
finally:
    replay.boy.stop(save=False)
