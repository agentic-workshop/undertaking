"""Play three shifts across the two workshop players and a native CGB control.

Build both offline players from the matching checkouts. Run with the Playwright
Python, --pyboy pointing to the emulator Python, --prior pointing at the
d000a433 Undertaking.html and --out pointing at a new scratch directory.
The original ONO-100 test stays pinned to 0e8d9167 and its earlier menus.
"""
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
from importlib.metadata import version
from io import BytesIO
import json
from pathlib import Path
import re
from shutil import which
from subprocess import run
import sys

ROOT = Path(__file__).resolve().parents[3]
CAMPAIGN = ROOT / "acceptance/undertaking-campaign"
BUILD = ROOT / "mine/build/campaign"
PRIOR = CAMPAIGN / "editions/d000a433/undertaking.gbc"
NEW = BUILD / "undertaking.gbc"
sys.path.insert(0, str(CAMPAIGN / "transfer"))
import browser as proof


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def source(out):
    sys.path.insert(0, str(ROOT / "mine/campaign"))
    from playtest import Run
    from pyboy import PyBoy
    game = Run(out/"start", rom=PRIOR)
    try:
        game.spread()
        assert game.r("where") == 5 and game.r("seed") == 0x51a7
        first = game.r("turn")
        game.save()
    finally:
        report, ram = game.stop()
    (out/"start/pad.json").write_text(json.dumps(report, indent=2)+"\n")
    (out/"start.sav").write_bytes(ram)
    assert proof.slot(ram,0)["shift"] == first
    # Repeat the browser's exact button intervals on real ROMs. A file
    # written by either game must contain both complete journal records.
    for i, rom in enumerate([PRIOR, NEW, PRIOR]):
        p = PyBoy(BytesIO(rom.read_bytes()), ram_file=BytesIO(ram),
                  window="null", sound_emulated=False)
        p.set_emulation_speed(0)

        def step(key, frames, capture=None):
            p.button(key, delay=4)
            assert p.tick(frames, True, False)
            if capture:
                p.screen.image.save(out/f"native-{i}-{capture}.png")

        assert p.tick(200, True, False)
        step("a",96,"resume")
        step("a",180,"town")
        for key in proof.QUAY:
            step(key,40)
        step("start",40,"journal")
        if i==1:
            step("right",40,"options")
            step("left",40,"journal-back")
        step("a",250,"signed")
        f = BytesIO()
        p.stop(ram_file=f)
        ram = f.getvalue()
        assert proof.slot(ram,(i+1)%2)["shift"] == first+i+1
        (out/f"native-{i}.sav").write_bytes(ram)
    (out/"start.json").write_text(json.dumps(dict(first=first,pyboy=version("pyboy"),
        start_sha256=digest(out/"start.sav"),pad_sha256=digest(out/"start/pad.json"))))


def compare(out, i, shift):
    from PIL import Image
    raw = proof.battery(out, f"native-{i}")
    files = [f"browser-{shift+1}",f"reopen-{shift+1}"]
    if i<2:
        files.append(f"imported-{shift+1}")
    assert all(proof.battery(out,name)==raw for name in files)
    palette = bytes(i >> 3 for i in range(256))

    def pixels(name):
        with Image.open(out/(name+".png")) as img:
            assert img.size == (160,144)
            return img.convert("RGB").tobytes().translate(palette)
    names = ["resume","town","journal","signed"]
    if i==1:
        names.extend(["options","journal-back"])
    lcd = {}
    for name in names:
        turn = shift if name in ("resume","town") else shift+1
        frame = pixels(f"native-{i}-{name}")
        assert frame == pixels(f"browser-{turn}-{name}"),(i,shift,name)
        lcd[name] = proof.digest(frame)
    return dict(shift=shift+1, bytes=len(raw), matching_files=files, sha256=proof.digest(raw),
                active=proof.slot(raw,(i+1)%2), fallback=proof.slot(raw,i%2), lcd_rgb555=lcd)


def main():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    ap=ArgumentParser(description=__doc__)
    ap.add_argument("--prior",type=Path,required=True)
    ap.add_argument("--pyboy",required=True)
    ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--native",action="store_true")
    ap.add_argument("--chromium",default=which("chromium"))
    args=ap.parse_args()
    out=args.out.resolve()
    args.out=out
    args.player, args.candidate_player = args.prior, BUILD/"Undertaking.html"
    assert digest(PRIOR) == "d000a433e855309543f4794b0932a8418dd8e552b3f644b780d98fab88e34423"
    assert digest(PRIOR) != digest(NEW)
    for html,rom in [(args.player,PRIOR),(args.candidate_player,NEW)]:
        match = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html.read_bytes())
        assert match and b64decode(match[1],validate=True)==rom.read_bytes()
    if args.native:
        source(out)
        return
    from playwright.sync_api import sync_playwright
    out.mkdir(exist_ok=True,parents=True)
    assert not any(out.iterdir()),"Choose an empty directory"
    run([args.pyboy, "-B", __file__, *sys.argv[1:], "--native"], check=True)
    start=json.loads((out/"start.json").read_text())
    first=start["first"]
    result=dict(prior=digest(PRIOR),candidate=digest(NEW),prior_html=digest(args.player),
                candidate_html=digest(args.candidate_player),source=start,exchange=[],
                test=digest(Path(__file__)),browser_helper=digest(Path(proof.__file__)))
    with sync_playwright() as api:
        browser=api.chromium.launch(executable_path=args.chromium,headless=True)
        result["chromium"]=browser.version
        for i in range(3):
            shift=first+i
            label="start" if i==0 else f"browser-{shift}"
            result["exchange"].append(proof.transfer(browser,args,label,shift,candidate=i==1))
        browser.close()
    assert proof.battery(out,f"imported-{first}")==proof.battery(out,"start")
    result["control"]=[compare(out,i,first+i) for i in range(3)]
    result["passed"]=True
    (out/"exchange.json").write_text(json.dumps(result,indent=2)+"\n")
    print("PASS d000a433 to",digest(NEW)[:8],"and back, shifts",first,"to",first+3,flush=True)


if __name__=="__main__":
    main()
