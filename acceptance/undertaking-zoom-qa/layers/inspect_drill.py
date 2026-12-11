"""Decompose actual starter-drill LCD pixels into background and object sources."""
import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "mine/tools/replay"))
from native import digest
from zoom_pad import ZoomReplay
from zoom_stress import PanelPixelWitness

SITE = (7, 8)
ROM_HASH = "18b33391c2844767f9f2797799ba3c5711c41ed2264173a4fbb9829c2f7debc1"
NOI_HASH = "79159f25d8f34a9d557e6cf589cb4b3ae92063d82d36177c550bd63084a42e8a"


def examine(replay, view):
    lcd = replay.boy.screen.image.convert("RGB")
    witness = PanelPixelWitness(replay, lcd, view)
    display = witness.before
    x0, y0 = SITE[0] * 24 - view.camera_x, SITE[1] * 24 - view.camera_y
    if not (0 <= x0 <= 136 and 0 <= y0 <= 104):
        raise ValueError("The whole drill cell must be visible")
    shown = lcd.crop((x0, y0, x0 + 24, y0 + 24))
    base, objs = Image.new("RGB", (24, 24)), Image.new("RGB", (24, 24), "#171b22")
    ink, mismatch = {}, 0
    roles = replay.read("_mine_zoom_oam_roles", 40)
    for y in range(24):
        for x in range(24):
            pixel, obj, _ = witness.resolve(display, x0 + x, y0 + y)
            base.putpixel((x, y), witness.resolve(display, x0 + x, y0 + y, omit=display.sprites)[0])
            mismatch += pixel != shown.getpixel((x, y))
            if obj:
                ink[(obj.slot, roles[obj.slot])] = ink.get((obj.slot, roles[obj.slot]), 0) + 1
                objs.putpixel((x, y), pixel)
    return {
        "frame": replay.frame, "tick": view.tick, "camera": list(view.camera),
        "site_top_left_px": [x0, y0], "lcd_reconstruction_mismatches": mismatch,
        "visible_sprite_ink": [{"slot": slot, "role": role, "pixels": count}
                               for (slot, role), count in sorted(ink.items())],
        "bg_crop_rgb_sha256": hashlib.sha256(base.tobytes()).hexdigest(),
    }, (shown, base, objs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROOT / "acceptance/undertaking-zoom/cartridge/ono-sendai-mine.gbc")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--expect-rom", default=ROM_HASH)
    parser.add_argument("--expect-noi", default=NOI_HASH)
    args = parser.parse_args()
    if (digest(args.rom), digest(args.rom.with_suffix(".noi"))) != (args.expect_rom, args.expect_noi):
        raise ValueError("ROM and symbol hashes must match the chosen build")
    args.out.mkdir(exist_ok=True, parents=True)
    declarations = (ROOT / "mine/src/art_assets.h").read_text().split("enum MineObjTile {", 1)[1].split("};", 1)[0]
    names = re.findall(r"ART_S_[A-Z0-9_]+", declarations)
    drill_roles = {names.index(name) for name in ("ART_S_DRILL_R0", "ART_S_DRILL_R1")}
    shots = {}
    with tempfile.TemporaryDirectory() as tmp:
        replay = ZoomReplay(args.rom, Path(tmp))
        try:
            replay.enter_field()
            replay.move(8, 9)
            replay.switch_zoom(3)
            for _ in range(110):
                replay.frame_advance(render=True)
                view = replay.view()
                if view.scale != 3 or replay.previous.mine["tick"] != view.tick or not replay.ready():
                    continue
                info, crops = examine(replay, view)
                if info["lcd_reconstruction_mismatches"]:
                    continue
                # Exclude observations where a moving cart obscures the drill.
                ink = info["visible_sprite_ink"]
                if not ink or any(entry["role"] not in drill_roles for entry in ink):
                    continue
                mode = "Single piece" if len(ink) == 1 else "Expanded"
                shots.setdefault(mode, (info, crops))
                if len(shots) == 2:
                    break
            pad = list(replay.steps)
        finally:
            replay.boy.stop(save=False)

    if not shots:
        raise RuntimeError("No pixel-matched, unobscured drill observation")
    sheet = Image.new("RGB", (620, 69 + 169 * len(shots)), "#f5f1e6")
    pen = ImageDraw.Draw(sheet)
    font = ImageFont.load_default(size=16)
    pen.text((14, 9), "Starter drill at (7, 8)   /   3x cartridge view", font=font, fill="#181f27")
    for i, label in enumerate(("Cartridge LCD", "Background alone", "Object ink alone")):
        pen.text((18 + 206 * i, 42), label, font=font, fill="#343b46")
    records = {}
    for row, (mode, (info, crops)) in enumerate(shots.items()):
        y = 67 + row * 169
        for i, crop in enumerate(crops):
            sheet.paste(crop.resize((120, 120), Image.Resampling.NEAREST), (18 + 206 * i, y))
        pen.text((18, y + 124), f"{mode}   ·   LCD frame {info['frame']}   ·   tick {info['tick']}",
                 font=font, fill="#343b46")
        records[mode] = info
    sheet.save(args.out / "starter-drill-layers.png")
    doc = {"rom_sha256": args.expect_rom, "symbols_sha256": args.expect_noi, "site": SITE,
           "method": "Public pad, no memory writes. Pixel-by-pixel LCD, CGB BG and OAM reconstruction of the 24×24 cell. Accepted scenes require all 576 RGB pixels to match.",
           "captures": records, "input": pad}
    (args.out / "starter-drill-layers.json").write_text(json.dumps(doc, indent=2) + "\n")
    print({name: (r["frame"], len(r["visible_sprite_ink"])) for name, r in records.items()})


if __name__ == "__main__":
    main()
