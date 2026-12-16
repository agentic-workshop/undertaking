"""Replay a sight-led PyBoy pad session. Pass the ROM and SRAM paths."""
from pathlib import Path
from io import BytesIO
import argparse

from pyboy import PyBoy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("rom", type=Path)
    parser.add_argument("save", type=Path)
    parser.add_argument("--replay", type=Path)
    parser.add_argument("--interactive", action="store_true", help="Accept pad input after replay")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()
    buttons = {key[0]: key for key in ("up", "down", "left", "right", "a", "b")}
    buttons.update(s="start", e="select")
    boy = PyBoy(BytesIO(args.rom.read_bytes()), ram_file=BytesIO(args.save.read_bytes()),
                window="null", sound_emulated=False)
    boy.set_emulation_speed(0)
    boy.tick(120)
    args.out.mkdir(parents=True, exist_ok=True)
    print("Booted. Enter SCREEN_NAME [PAD] ... or quit.", flush=True)

    def record(line):
        if line.strip() in ("quit", ""):
            return
        name, *commands = line.strip().split()
        for command in commands:
            if command.startswith("wait"):
                boy.tick(int(command[4:]))
                continue
            button = buttons[command[0]]
            frames = int(command[1:] or 2)
            boy.button(button, delay=frames)
            boy.tick(frames + 4)
        boy.screen.image.save(args.out / (name + ".png"))
        print(name, flush=True)

    if args.replay:
        for line in args.replay.read_text().splitlines():
            record(line)
    if args.replay is None or args.interactive:
        with (args.out / "pad.log").open("a") as log:
            while True:
                line = input()
                if line.strip() == "quit":
                    break
                record(line)
                log.write(line + "\n")
                log.flush()
    boy.stop(save=False)


if __name__ == "__main__":
    main()
