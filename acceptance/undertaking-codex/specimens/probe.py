#!/usr/bin/env python3
"""Build a temporary GBDK art bench and compare its native LCD to the field.

Run from any directory with the campaign Python and GBDK_HOME. This tests
the real illustration loaders before a catalogue or text change is linked.
Run the reader crawl separately for the complete campaign ROM.
"""
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import re
from shutil import copyfile
import subprocess
import sys
from tempfile import TemporaryDirectory

from pyboy import PyBoy
from validation import Atlas, INK, MINE, table


def program(atlas):
    order = ["RIDER", "DISTRICT", "PAPER", "ATLAS", "NONE"]
    order += [name for name in atlas.sources if name not in order]
    entries = [(art, 0, 0, 0, 0) for art in order]
    for i in range(1, len(atlas.names)):
        for phase in (0, 16):
            entries.append(("RAIL", i, phase, 0, 0))
    count = len(atlas.icons)-1
    for start in range(1, count+1, 7):
        # 6 -> 0 has the same parity. It must still use the other buffer.
        for flag in [128, *range(193, 199), 192, 64]:
            entries.append(("PAPER", 0, 0, start, flag))
    assert len(entries) < 256
    screen = (MINE / "house/screen.c").read_text()
    header = [f"#define MARKS {count}u", "static const TestFrame frames[]={"]
    for art, *data in entries:
        header.append("    {" + ",".join(map(str, [order.index(art), *data])) + "},")
    header.append("};")
    for name, values in [("pointer", table(screen, "marks")[16:]), ("enamel", table(screen, "enamel"))]:
        kind = "uint8_t" if name == "pointer" else "uint16_t"
        header.append("static const %s %s[]={%s};" % (kind, name, ",".join(map(str, values))))
    faces = dict(RIDER="rider", MASTER="master", BANK="director", CLUB="broker")
    calls = []
    for i, key in enumerate(order):
        if key in ("DISTRICT", "ATLAS"):
            draw = f"codex_engrave(I_{key})"
        elif key == "NONE":
            continue
        elif key in faces:
            draw = f"load_{faces[key]}()"
        else:
            declaration = f"print_{key.lower()}(void) MINE_BANKED;"
            header.append("void " + declaration)
            draw = f"print_{key.lower()}()"
        calls.append(f"case {i}: {draw}; break;")
    header.append("static void banner(uint8_t key) { switch(key) {")
    return entries, "\n".join([*header, *calls, "}}", ""])


def build(path, source):
    def run(args, cwd=path):
        subprocess.run(args, check=True, cwd=cwd, stdout=subprocess.DEVNULL)

    lcc = Path(os.environ["GBDK_HOME"]).resolve() / "bin/lcc"
    for js in ("house/art", "campaign/art", "campaign/codex/engraving", "campaign/codex/specimens"):
        run(["node", js+"/export.mjs", path], MINE)
    copyfile(Path(__file__).with_name("bench.c"), path / "bench.c")
    copyfile(MINE / "src/hal.c", path / "hal.c")
    (path / "program.inc").write_text(source)
    flags = ["-DMINE_BANKED_ROM", "-DMINE_HOUSE", "-DMINE_CAMPAIGN"]
    flags += ["-I" + str(MINE / part) for part in ("src", "campaign", "house")]
    modules = dict(bench=0, hal=0, rider=11, master=11, director=12, broker=13,
                   folio8=36, folio9=37, folio10=38, engraving=41, specimens=60)
    for name, bank in modules.items():
        opt = [f"-Wf-bo{bank}"] if bank else []
        run([lcc, *flags, *opt, "-c", "-o", name+".o", name+".c"])
    run([lcc, "-Wl-m", "-Wl-j", "-Wm-yC", "-Wm-ynENGRAVING", "-Wm-yt0x19", "-Wm-yo64",
         "-o", "test.gbc", *[name+".o" for name in modules]])


def qualify(folder):
    atlas = Atlas()
    entries, commands = program(atlas)
    folder.mkdir(parents=True, exist_ok=True)
    samples, changes = [], 0
    with TemporaryDirectory() as dest:
        path = Path(dest)
        build(path, commands)
        symbols = dict(re.findall(r"^DEF (\w+) (0x[0-9A-F]+)", (path / "test.noi").read_text(), re.M))
        address = int(symbols["_viewed"], 16)
        p = PyBoy(str(path / "test.gbc"), window="null", sound_emulated=False)
        p.set_emulation_speed(0)
        last = None
        try:
            for i, (art, index, phase, group, flag) in enumerate(entries):
                during = []
                for _ in range(180):
                    p.tick(1, True, False)
                    if phase or flag & 64:
                        during.append(p.screen.image.tobytes())
                    if p.memory[address] == i+1:
                        break
                assert p.memory[address] == i+1, i
                p.tick(2, True, False)
                image = p.screen.image
                keys = [atlas.icons[1+(group-1+n) % (len(atlas.icons)-1)] for n in range(7)] if group else []
                view = atlas.check(image, art, atlas.names[index], keys, flag & 7, bool(flag & 128), p.memory)
                if index and atlas.names[index] in ("DRILL", "THREATS"):
                    assert view["phase"] == phase//16
                if art == "NONE":
                    assert image.convert("RGB").crop((0, 0, 160, 80)).getcolors() == [(12800, INK)]
                end = image.tobytes()
                assert all(x == last or x == end for x in during), ("split pose", i)
                changes += len(during)
                last = end
                filename = f"{i+1:03d}-{art.lower()}.png"
                image.save(folder / filename)
                samples.append(dict(file=filename, frame=p.frame_count, icons=keys, flags=flag, **view))
                p.button("a", delay=4)
        finally:
            p.stop(save=False)
        summary = dict(bench_sha256=sha256((path/"test.gbc").read_bytes()).hexdigest(), pyboy=version("pyboy"),
                       specimens_bytes=int(symbols["l__CODE_60"], 16), engraving_bytes=int(symbols["l__CODE_41"], 16),
                       transitions=changes, views=len(samples), objects=max(s["objects"] for s in samples),
                       scanline=max(s["peak"] for s in samples), samples=samples)
    (folder / "probe.json").write_text(json.dumps(summary, indent=2) + "\n")
    return summary


if __name__ == "__main__":
    result = qualify(Path(sys.argv[1]))
    print("Art bench passed", result["views"], "views,", result["transitions"], "intermediate frames")
