#!/usr/bin/env python3
"""Replay two observed mine journeys using saved journals and the Game Boy pad."""

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path

from pyboy import PyBoy


CHECKPOINTS = Path(__file__).resolve().parents[3] / "undertaking-first-shift" / "lessons" / "checkpoints"
BUTTONS = {
    "l": "left",
    "r": "right",
    "u": "up",
    "d": "down",
    "s": "start",
    "e": "select",
    "a": "a",
    "b": "b",
}
BOOT_FRAMES = 180
PRESS_FRAMES = 4
RELEASE_FRAMES = 18
PORTRAIT_BOUNDS = (8, 16, 56, 56)

# A number is a wait in emulated frames. Each line ends in one LCD capture.
SPARE_HAND = """
01-boot
02-enter a
03-start s
04-wait 40
05-resume a 45
06-mine-works a
07-works-down d
08-works-down d
09-works-down d
10-works-down d
11-all-review u a
12-all-decline b
13-spare-review u u a
14-spare-decline b
15-all-review d d a 35
16-unsafe-default a
17-mine-back b
18-survey u u u a 20
19-survey a 35
20-survey-down d
21-survey-right r
22-survey-up u
23-plan-budget a 35
24-plan-back b
25-works-back b
26-pit-back b
27-pit-more d d d d d
28-pit-more d
29-pit-more d
30-pit-more d
31-status a 35
32-cost-page r
33-cost-page r
34-cost-page r
35-status-back b
36-statement u u a 35
37-accounts a 35
38-accounts-down d
39-read-account a 35
40-account-back b
41-statement-back b
42-status-again d d a 35
43-status-drills a 35
44-clock-right r 35
45-clock-down d 35
46-clock-link a 35
47-clock-back b 35
48-clock-back b 35
49-clock-back b 35
50-clock-back b 35
51-mine-sheet d a 35
52-worksheet-tab r 35
53-worksheet-tab r 35
54-worksheet-tab r 35
55-mine-sheet-back b 35
56-take-command u u u u a 35
57-pause s 35
58-pause-down d
59-pause-down d
60-pause-down d
61-pause-down d
62-pause-down d
63-codex a 35
64-codex-down d 35
65-codex-down d 35
66-codex-down d 35
67-codex-down d 35
68-codex-work a 35
69-codex-work-next d 35
70-codex-work-next d 35
71-codex-work-back b 35
72-codex-threat-focus d d
73-codex-threat a 35
74-creature-entry a 35
75-creature-next d 35
76-creature-back b 35
77-threat-back b 35
78-codex-back b 35
79-pause-back b 35
80-field-context a 35
81-lift-back b
82-depth-5 d
83-depth-6 d
84-depth-7 d
85-depth-8 d
86-depth-9 d
87-depth-10 d
88-aim-drill u u l l l
89-drill-orders a 35
90-drill-down d
91-rail-quote a 35
92-rail-cancel b
93-drill-info-focus d d
94-drill-info a 35
95-drill-info-down d 35
96-drill-info-read a 35
97-staffed-link d 35
98-staffed-link d 35
99-staffed-link d 35
100-staffed-link d 35
101-staffed-link d 35
102-staffed-link d 35
103-staffed-link d
104-staffed-link d
105-staffed-link d
106-staffed-bunker d
107-bunker-note a 35
108-bunker-boiler-focus d 35
109-boiler-note a 35
110-nested-select e 35
111-nested-back b 35
112-nested-back b 35
113-info-restored b 35
114-drill-orders-back b
115-drill-info-restored 40
116-staffed-again a 35
117-crew-payroll-focus u 35
118-drill-note a 35
119-notes-core e 35
120-home a 35
121-home-back-to-core b 80
122-core-back-to-drill-note b 80
"""

CAVERN_WATCH = """
c01-boot
c02-start s 60
c03-resume a 50
c04-command d d a 65
c05-survey d d d d
c06-survey d d d d l l
c07-square a 50
c08-return b 45
c09-scout d d d d d d d d
c10-wait 240
c11-scout d d d d d d d d
c12-wait 768
c21-aim u u u u r r
c22-creature-order a 35
c23-square
c24-giant-fungus d a 35
c25-giant-fungus-links r 50
c26-giant-fungus-links d d 50
c27-giant-fungus-link a 60
c28-return-creature b 80
c29-return-square b 80
c30-return-land
c31-live-square a 35
c32-live-info d a 35
c33-page-two d d d d d 35
c34-return-to-field b 55
c35-shift-paused s 55
c36-journal d a 55
c37-options r 55
c38-journal-back b 55
c39-core e 55
c40-staff r 55
c41-staff-open a 55
c42-stations r 55
c43-core-back b 45
c44-core-go l 45
c45-mine-commands d d d d a 55
c46-mine-command-down d
c47-mine-command-down d
c48-mine-command-down d
c49-crew u a 55
c50-stations r 55
c51-register-back b 55
c52-live-status u u a 55
c53-live-accounts r 55
c54-live-readings r 55
c55-fuel-note a 55
c56-fuel-note-down d 45
c57-fuel-link a 55
c58-bunker-page-two d d d d 55
c59-bunker-last d 55
c60-core-from-help e 55
c61-home a 55
"""


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def capture_journey(rom, out, checkpoint, steps):
    destination = out / checkpoint
    destination.mkdir(parents=True, exist_ok=True)
    journal = CHECKPOINTS / f"{checkpoint}.sav"
    before = digest(journal)
    frame = BOOT_FRAMES
    captures = {}
    controller = []
    boy = PyBoy(str(rom), ram_file=BytesIO(journal.read_bytes()), window="null", log_level="ERROR")
    boy.set_emulation_speed(0)

    try:
        boy.tick(BOOT_FRAMES)
        for label, *inputs in (line.split() for line in steps.strip().splitlines()):
            for entry in inputs:
                if entry.isdecimal():
                    wait = int(entry)
                    boy.tick(wait)
                    frame += wait
                else:
                    button = BUTTONS[entry]
                    boy.button_press(button)
                    boy.tick(PRESS_FRAMES)
                    boy.button_release(button)
                    boy.tick(RELEASE_FRAMES)
                    frame += PRESS_FRAMES + RELEASE_FRAMES
            lcd = boy.screen.image.convert("RGB")
            capture = destination / f"{label}.png"
            lcd.save(capture)
            captures[label] = lcd
            controller.append({
                "inputs": [BUTTONS.get(entry, entry) for entry in inputs],
                "frame": frame,
                "lcd": str(capture.relative_to(out)),
                "sha256": digest(capture),
            })
    finally:
        boy.stop(save=False)

    after = digest(journal)
    if after != before:
        raise RuntimeError(f"Checkpoint changed during replay: {journal}")
    return captures, {"checkpoint_sha256": before, "controller": controller}


def colors_in_portrait_area(lcd):
    return {color: count for count, color in lcd.crop(PORTRAIT_BOUNDS).getcolors(48 * 40)}


def portrait_check(plain_note, bestiary_lcd, article_lcd):
    """Check that the note reclaimed the portrait's window area for normal text."""
    plain_colors = colors_in_portrait_area(plain_note)
    note_background = max(plain_colors, key=plain_colors.get)
    note_ink = plain_colors.keys() - {note_background}
    portrait = colors_in_portrait_area(bestiary_lcd)
    article = colors_in_portrait_area(article_lcd)

    portrait_colors = portrait.keys() - plain_colors.keys()
    portrait_pixels = sum(portrait[color] for color in portrait_colors)
    leaked_pixels = sum(article.get(color, 0) for color in portrait_colors)
    article_ink_pixels = sum(article.get(color, 0) for color in note_ink)
    return {
        "portrait_pixels": portrait_pixels,
        "leaked_portrait_pixels": leaked_pixels,
        "article_ink_pixels": article_ink_pixels,
        "passed": portrait_pixels > 0 and leaked_pixels == 0 and article_ink_pixels > 0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    rom_before = digest(args.rom)
    spare, spare_trace = capture_journey(args.rom, args.out, "a-spare-hand", SPARE_HAND)
    cavern, cavern_trace = capture_journey(args.rom, args.out, "the-cavern-watch", CAVERN_WATCH)
    if digest(args.rom) != rom_before:
        raise RuntimeError(f"ROM changed during replay: {args.rom}")

    portrait_checks = {
        "cave_creature_article": portrait_check(
            spare["96-drill-info-read"],
            cavern["c24-giant-fungus"],
            cavern["c27-giant-fungus-link"],
        ),
        "giant_fungus_page_two": portrait_check(
            spare["96-drill-info-read"],
            cavern["c32-live-info"],
            cavern["c33-page-two"],
        ),
    }
    manifest = {
        "rom_sha256": rom_before,
        "a-spare-hand": spare_trace,
        "the-cavern-watch": cavern_trace,
        "portrait_checks": portrait_checks,
    }
    manifest_path = args.out / "replay.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
    print(manifest_path)
    failed_checks = [name for name, result in portrait_checks.items() if not result["passed"]]
    if failed_checks:
        print(f"Portrait clearing checks failed: {', '.join(failed_checks)}")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
