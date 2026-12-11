"""Verify native UI consumption of adjacent one-LCD A and B at the mine shaft."""

from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import sys

sys.path.insert(0, str(Path.cwd() / "mine/tools/replay"))
from native import ACTIVE, CONTEXT, FIELD, UI_FIELDS, digest, require, rom_location
from zoom_pad import ZoomReplay, write_report

parser = ArgumentParser(description=__doc__)
parser.add_argument("--rom", type=Path, required=True)
parser.add_argument("--expected-sha256", required=True)
parser.add_argument("--expected-noi-sha256", required=True)
parser.add_argument("--out", type=Path, required=True)
args = parser.parse_args()
identity = args.expected_sha256, args.expected_noi_sha256
noi = args.rom.with_suffix(".noi")
require((digest(args.rom), digest(noi)) == identity, "candidate hash differs")
replay = ZoomReplay(args.rom, args.out)
boy = replay.boy
events, trials = [], []
elapsed = 0
bank, pc = rom_location(replay.labels["_ui_input"])

def consume(_):
    events.append({"input_time_lcd_frames": elapsed, "lcd_line": boy.memory[0xFF44],
                   "mask": boy.memory[replay.labels["_mine_pad_sample"]],
                   "interaction_at_entry": boy.memory[replay.labels["_ui"] + UI_FIELDS.index("interaction")]})

def tick(count):
    global elapsed
    for _ in range(count):
        elapsed += 1
        require(boy.tick(1, False, False), "emulator stopped")

try:
    replay.enter_field()
    replay.switch_zoom(3)
    replay.move_detail("y", 8)
    replay.settle()
    require(replay.verify_view().site == (10, 8), "queued input fixture missed the shaft")
    checkpoint = BytesIO()
    boy.save_state(checkpoint)
    boy.hook_register(bank, pc, consume, None)
    try:
        for offset in (5, 21, 37, 53, 69):
            checkpoint.seek(0)
            boy.load_state(checkpoint)
            events.clear()
            elapsed = -offset
            tick(offset)
            boy.button_press("a")
            tick(1)
            boy.button_release("a")
            boy.button_press("b")
            tick(1)
            boy.button_release("b")
            tick(45)
            state = replay.snapshot()
            require([entry["mask"] for entry in events] == [16, 32] and
                    [entry["interaction_at_entry"] for entry in events] == [FIELD, CONTEXT] and
                    state.ui["mode"] == ACTIVE and state.ui["interaction"] == FIELD and
                    (state.ui["x"], state.ui["y"]) == (10, 8) and replay.view().scale == 3,
                    f"one-frame A/B did not open and close at the shaft at phase {offset}: {events}, {state.ui}")
            trials.append({"offset_lcd_frames": offset, "ui_input": list(events),
                           "readback": {"scale": 3, "site": (10, 8), "interaction": FIELD}})
    finally:
        boy.hook_deregister(bank, pc)
    require((digest(args.rom), digest(noi)) == identity, "candidate changed during replay")
    write_report(args.out / "adjacent-input.json", {
        "result": "pass", "rom_sha256": identity[0], "noi_sha256": identity[1], "memory_writes": 0,
        "method": "Each trial restores the same genuine pad-built snapshot. A is held one LCD frame, release coincides with B held one frame, then play drains.",
        "cpu_read_hook": {"symbol": "_ui_input", "bank": bank, "address": pc},
        "snapshot_frame": replay.frame, "setup_pad_trace": replay.steps, "trials": trials,
    })
finally:
    replay.boy.stop(save=False)
