#!/usr/bin/env python3
"""Replay the blind mine route with PyBoy. The only observations are LCD frames."""

import argparse
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory

from pyboy import PyBoy


CHECKPOINTS = Path("acceptance/undertaking-first-shift/lessons/checkpoints")

# A colon gives the held button duration in frames. A dot waits with no input.
# Every button release is followed by two frames. Intermediate rows preserve
# the exact input and timing of the blind exploration.
NINE_BELLS = """
boot .:180
entry a .:30
entry2 a:8 .:30
resume a:8 .:30
yard .:180
mine_works a:8 .:24
mine_back b:8 .:24
enter_mine down:8 down:8 a:8 .:40
map_select select:8 .:24
map_start start:8 .:24
map_a a:8 .:24
map_return .:120 b:8 b:8 .:24
map_down down:12 .:12
map_left left:12 .:12
map_right right:12 .:12
map_restore b:8 .:32
move_down down:36 .:12
move_left left:26 .:12
move_right right:26 .:12
shaft_up up:12 .:10
shaft_a a:8 .:24
shaft_b b:8 .:24
move_upper_left left:22 up:8 .:24
upper_left_a a:8 .:20
upper_left_b b:8 .:20
left_end left:40 .:12
left_a a:8 .:24
x7_d7 b:8 right:8 right:8 right:8 right:8 a:8 .:20
x7_d8 b:8 down:8 a:8 .:20
x8_d8 b:8 right:8 a:8 .:20
x9_d8 b:8 right:8 a:8 .:20
x10_d8 b:8 right:8 a:8 .:20
x11_d8 b:8 right:8 a:8 .:20
x12_d8 b:8 right:8 a:8 .:20
drill_reliever a:8 .:24
drill_b1 b:8 .:12
drill_cut down:8 down:8 a:8 .:24
hire_review down:8 a:8 .:24
hire_back b:8 .:30
roster_condition down:8 a:8 .:24
to_map b:8 .:32 b:8 .:100
right_drill_context a:8 .:24
inspect_cutting down:8 down:8 a:8 .:35
back_crew b:8 .:45
back_prompt b:8 .:75
inspect_attempt down:8 down:8 a:8 .:65
inspect_b b:8 .:45
drill_study down:8 .:20
drill_extra down:8 .:20
drill_extra2 down:8 .:20
drill_extra3 down:8 .:20
upgrade_select up:8 a:8 .:30
upgrade_cancel b:8 .:24
upgrade_again a:8 .:28
upgrade_sign a:8 .:80
rank_back b:8 .:40
purchase_review down:8 a:8 .:40
rank_terms right:8 .:30
rank_review_cancel b:8 .:50
rank_exit b:8 .:75
rank_selector a:8 .:50
rank_sign down:8 a:8 .:24 a:8 .:130
rank_success b:8 .:80
fit_review a:8 .:55
fit_back b:8 .:35 b:8 .:70
fit_a a:8 .:45
fit_cancel b:8 .:50
fit_review_again a:8 .:42
fit_spend down:8 a:8 .:90
heavy_context a:8 .:35
heavy_inspect down:8 down:8 a:8 .:38
heavy_wait b:8 b:8 .:930
heavy_reinspect a:8 down:8 down:8 a:8 .:35
fuel_orders b:8 .:35 up:8 a:8 .:75
fuel_orders_right right:8 .:33
fuel_back left:8 .:20
fuel_quote down:8 a:8 .:45
fuel_cancel b:8 .:40
fuel_route_back b:8 .:75
hire_route up:8 a:8 .:55
hire_quote down:8 a:8 .:38
hire_sign a:8 .:120
hire_receipt_back b:8 .:48
hire_stations right:8 .:38
hire_station_apply a:8 .:35
assign_left_cancel b:8 .:45
assign_unstaff_heavy down:8 a:8 .:38
assign_unstaff_sign a:8 .:105
assign_vacancy b:8 .:40
assign_quote a:8 .:42
assign_sign a:8 .:105
assign_verify b:8 .:42
exit_stations b:8 .:50
exit_context b:8 .:35
holdings select:8 .:40 down:8 a:8 .:65
"""

RED_ABBEY = """
second_boot .:180 a a:8 .:30 a:8 .:75
second_stable .:110
second_resume a:8 .:210
second_select select:8 .:35
second_holdings down:8 a:8 .:55
second_other down:8 .:25
second_enter a:8 .:55
second_actions a:8 .:45
second_action_quote a:8 .:45
second_travel a:8 .:180
second_arrive .:120
second_notes_b b:8 .:60
second_yard_open a:8 .:60
second_find_work a:8 .:60
second_work_list a:8 .:45
second_paid_review b:8 .:32 down:8 down:8 a:8 .:42
second_paid_sign a:8 .:175
second_work_exit b:8 .:58
second_lease_review a:8 .:45
second_lease_sign a:8 .:128
second_fuel down:8 down:8 down:8 down:8 a:8 .:55
second_fuel_cancel b:8 .:50
second_map up:8 up:8 a:8 .:60
second_descend down:8 down:8 down:8 down:8 down:8 down:8 down:8 down:8 .:33
second_left left:8 left:8 left:8 .:25
second_drill_ctx a:8 .:45
second_drill_correct b:8 up:8 up:8 up:8 up:8 a:8 .:35
second_drill_inspect down:8 down:8 a:8 .:45
second_context_fuel b:8 .:30 up:8 a:8 .:58
second_context_back b:8 .:62
second_heavy_offer down:8 down:8 down:8 .:30
second_heavy_open a:8 .:55
"""

CAPTURES = {
    "enter_mine": "01-nine-bells-map",
    "x12_d8": "02-drill-context",
    "inspect_attempt": "03-drill-cutting",
    "roster_condition": "04-health-field-notes",
    "upgrade_select": "05-total-upgrade",
    "purchase_review": "06-rank-review",
    "rank_exit": "07-cancelled-review",
    "rank_sign": "08-rank-receipt",
    "fit_a": "09-pit-warning",
    "heavy_inspect": "10-heavy-cutting",
    "heavy_reinspect": "11-heavy-waiting",
    "fuel_quote": "12-nine-bells-coal",
    "hire_sign": "13-hire-receipt",
    "assign_quote": "14-heavy-posting-review",
    "assign_verify": "15-heavy-staffed",
    "second_lease_review": "16-red-abbey-lease",
    "second_drill_inspect": "17-red-abbey-cutting",
    "second_context_fuel": "18-red-abbey-coal",
}


def play(rom, checkpoint, route, output):
    with TemporaryDirectory(prefix="undertaking-mine-", dir=output) as temp:
        copy = Path(temp) / "undertaking.gbc"
        shutil.copyfile(rom, copy)
        shutil.copyfile(checkpoint, copy.with_suffix(".gbc.ram"))
        game = PyBoy(str(copy), window="null", sound_emulated=False)
        game.set_emulation_speed(0)
        try:
            for line in route.strip().splitlines():
                label, *inputs = line.split()
                for instruction in inputs:
                    button, _, duration = instruction.partition(":")
                    frames = int(duration or "1")
                    if button == ".":
                        game.tick(frames)
                    else:
                        game.button_press(button)
                        game.tick(frames)
                        game.button_release(button)
                        game.tick(2)
                if label in CAPTURES:
                    game.screen.image.save(output / f"{CAPTURES[label]}.png")
        finally:
            game.stop(save=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path)
    parser.add_argument("--workspace", default=Path.cwd(), type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    checkpoints = args.workspace / CHECKPOINTS
    play(args.rom, checkpoints / "four-ore-sold.sav", NINE_BELLS, args.output)
    play(args.rom, checkpoints / "a-second-mine.sav", RED_ABBEY, args.output)


if __name__ == "__main__":
    main()
