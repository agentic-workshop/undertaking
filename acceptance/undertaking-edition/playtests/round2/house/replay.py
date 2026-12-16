"""Replay the House office and mine appointment playtest on the visible GBC LCD."""

import argparse
import hashlib
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageChops
from pyboy import PyBoy


ROUTE = """
01-enter a
02-title t 90
03-resume a 90
04-back b
05-context 90
06-master t 60
07-master b 60 s 60
08-house a 60
09-roster ddddda 60
10-hiring-hall da 80
11-elsa-candidate dda 60
12-elsa-skills a 60
13-hire b 60 da 60
14-hired a 100
15-appointment a 60
16-mine-review a 60
17-staff s 60 r 60
18-works ddda 60
19-works-review dda 60
20-works-signed a 100
21-house-sheet a 60
22-works-return bb 60
23-person ua 60
24-person-sheet dddda 60
25-person-work r 60
26-person-risk r 60
27-person-orders r 60
28-mine-improved a 60 a 60
29-mine-appointed a 100
30-forecast a 60
31-notes b 60
32-defences r 60
33-risk-detail a 60
34-core-return s 60
35-holdings da 60
36-holding-sheet a 60
37-holding-steward r 60
38-holding-state a 60
39-compare b 60 dddda 60
40-all-risks a 60
41-wilds ddda 60
42-forecast-back bb 60
43-back-b b 60
44-back-b b 60
45-back-world bb 90
46-back-b bb 60
47-back-b b 60
48-person-state b 60 lll 60
49-back-portrait b 60
50-back-world bbb 90
51-world b 60 b 60 b 60 b 60 b 100
52-context-mine a 90
53-world-after-b b 60 b 90
54-context-service ddda 80
55-protection r 60
56-patrol-review ddda 60
57-patrol-signed a 100
58-protected-forecast a 80
59-desk-return b 60 b 60 b 60
60-mine-sheet ddda 60
61-mine-sheet-risk rr 60
62-mine-sheet-orders r 60
63-context-steward lll 60 da 60
64-core-from-person s 60 r 60 a 60
65-master-person da 60 dddda 60
66-person-to-holding da 60
67-person-restored b 60
""".strip()

KEYS = {
    "a": "a",
    "b": "b",
    "u": "up",
    "d": "down",
    "l": "left",
    "r": "right",
    "t": "start",
    "s": "select",
}

ROM_SHA256 = "5f47102372f434cef137ad89f17bbe90999c9275e16c61726f6369621095d0fb"
SAVE_SHA256 = "693b6ae3b29008b4bdc39762be555172cda60149dd884303e4921d5c2cf316f6"
RECORD = Path(__file__).resolve().parent
CHECKPOINT = Path("acceptance/undertaking-first-shift/lessons/checkpoints/a-spare-hand.sav")


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="Reviewed undertaking.gbc")
    parser.add_argument("--workspace", type=Path, default=RECORD.parents[4])
    parser.add_argument("--output", type=Path, required=True, help="Directory for replay screenshots")
    parser.add_argument("--all", action="store_true", help="Also save intermediate LCDs")
    return parser.parse_args()


def check_hash(path, expected):
    actual = hashlib.sha256(path.read_bytes()).hexdigest()
    if actual != expected:
        raise SystemExit(f"Unexpected SHA-256 for {path}: {actual}")


def replay(args):
    checkpoint = args.workspace / CHECKPOINT
    check_hash(args.rom, ROM_SHA256)
    check_hash(checkpoint, SAVE_SHA256)
    references = {path.stem: path for path in (RECORD / "screens").glob("*.png")}
    if len(references) != 18:
        raise SystemExit(f"Expected 18 reference LCDs, found {len(references)}.")
    args.output.mkdir(parents=True, exist_ok=True)
    checked = set()

    with TemporaryDirectory(prefix="undertaking-replay-", dir=args.output) as tmp:
        rom = Path(tmp) / "undertaking.gbc"
        copyfile(args.rom, rom)
        copyfile(checkpoint, rom.with_suffix(".gbc.ram"))
        boy = PyBoy(str(rom), window="null", sound_emulated=False)
        try:
            boy.set_emulation_speed(0)
            boy.tick(180, False)
            boy.tick(1)
            if args.all:
                boy.screen.image.convert("RGB").save(args.output / "00-title.png")

            for line in ROUTE.splitlines():
                label, *controls = line.split()
                for control in controls:
                    if control.isdecimal():
                        boy.tick(int(control))
                    else:
                        for shortcut in control:
                            boy.button(KEYS[shortcut], delay=2)
                            boy.tick(12)
                reference_path = references.get(label)
                if reference_path or args.all:
                    lcd = boy.screen.image.convert("RGB")
                    lcd.save(args.output / f"{label}.png")
                if reference_path:
                    with Image.open(reference_path) as reference:
                        if ImageChops.difference(lcd, reference.convert("RGB")).getbbox():
                            raise SystemExit(f"LCD differs at {label}.")
                    checked.add(label)
        finally:
            boy.stop(save=False)

    if checked != references.keys():
        raise SystemExit(f"Skipped reference LCDs: {sorted(references.keys() - checked)}.")
    print(f"Verified {len(checked)} native LCDs across {len(ROUTE.splitlines())} steps.")


if __name__ == "__main__":
    replay(parse_args())
