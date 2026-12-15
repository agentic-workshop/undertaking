from collections import defaultdict
import io
import json
from pathlib import Path
import re
import sys
from pyboy import PyBoy

rom, trace, ram, frames, verbose = sys.argv[1:]
rom = Path(rom)
trace = json.loads(Path(trace).read_text())
sym = {name: int(addr, 16) for name, addr in re.findall(
    r"^DEF (\S+) 0x([0-9A-Fa-f]+)$", rom.with_suffix(".noi").read_text(), re.M
)}
p = PyBoy(io.BytesIO(rom.read_bytes()), window="null", sound_emulated=False,
          ram_file=io.BytesIO(Path(ram).read_bytes()), log_level="ERROR", symbols=None)
p.set_emulation_speed(0)
at = defaultdict(list)
for f, key, *hold in trace["pad"]:
    at[f].append((key, True))
    at[f + (hold[0] if hold else trace["hold_frames"])].append((key, False))
captures = {data["frame"]: k for k, data in trace["captures"].items()}
def read(symbol, n):
    a = sym[symbol]
    return p.memory[a] if n == 1 else list(p.memory[a:a+n])
for frame in range(int(frames)):
    for key, on in at[frame]:
        (p.button_press if on else p.button_release)(key)
    p.tick(1, render=frame + 1 in captures, sound=False)
    if frame + 1 in captures or frame >= int(verbose):
        key = captures.get(frame + 1)
        entry = dict(frame=frame+1, inputs=at[frame],
                     ui=read("_ui", 7), zoom=read("_mine_zoom_telemetry", 17),
                     sampled=read("_mine_pad_sample", 1), settled=read("_mine_frame_settled", 1),
                     pending=read("_mine_view_pending", 1))
        if key:
            entry["capture"] = key
        print(json.dumps(entry))
p.stop(save=False)
