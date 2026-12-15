"""Compare the production VRAM renderer from a native banked probe to the sources."""
import json
from pathlib import Path
import re
import sys

from PIL import Image, ImageDraw
from pyboy import PyBoy

out = Path(sys.argv[1])

def assert_bank_size(name, bank):
    header = re.search(fr"^A _CODE_{bank} size ([A-F0-9]+) ",
                       (out / f"{name}.o").read_text(), re.MULTILINE)
    size = int(header[1], 16)
    assert size <= 15500, (name, size)
    return size

banks = {str(b): assert_bank_size(n, b) for b, n in
         [(70, "portraits"), (71, "portraits_reach")]}
core = PyBoy(str(out / "probe.gbc"), window="null")
core.set_emulation_speed(0)
core.tick(90, True)
report = json.loads((out / "portrait-report.json").read_text())
frames = {}

def witness(identity):
    picture = core.screen.image.convert("RGB")
    actual = picture.crop((0, 0, 160, 40))
    assert actual.tobytes() == (out / f"card{identity}.rgb").read_bytes(), identity
    assert picture.crop((0, 40, 160, 144)).getextrema() == ((16, 16), (8, 8), (32, 32)), identity
    frames[identity] = actual

def press(direction):
    core.button_press(direction)
    core.tick(24, True)
    core.button_release(direction)
    core.tick(2, True)

try:
    witness(0)
    for identity in range(1, 49):
        press("right")
        witness(identity)
    press("right")
    witness(0)
    press("left")
    witness(48)
finally:
    core.stop(save=False)

sheet = Image.new("RGB", (510, 17 * 54), (24, 20, 32))
caption = ImageDraw.Draw(sheet)
for identity in range(49):
    x, y = (identity % 3)*170+5, (identity // 3)*54+3
    sheet.paste(frames[identity], (x, y))
    role = report[identity]["role"]
    label = "House seal" if role is None else f"{identity:02d}  {['Mine', 'Rail', 'Ward'][role]}"
    caption.text((x, y+39), label, fill=(172, 148, 137))
sheet.save(out / "native-cards.png")
(out / "native-report.json").write_text(json.dumps({
    "edition": "Undertaking, House of Hours",
    "environment": "Isolated native banked CGB renderer, PyBoy 2.9",
    "bankCodeBytes": banks,
    "pixelMatchedCards": len(frames),
    "revisits": [0, 48],
    "cards": report,
}, indent=2) + "\n")
print(f"PyBoy matched {len(frames)} cards pixel for pixel. Bank code bytes {banks}.")
