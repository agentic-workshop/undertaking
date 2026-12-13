"""Assemble a reproducible player kit from a completed codex-qualify run."""
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[2]
BUILD = ROOT / "mine/build/campaign"


def digest(data):
    return sha256(data).hexdigest()


def readme(release):
    return f"""UNDERTAKING    /    THE HOUSE OF SAINT ORRA
Chromatic playtest {release}

Open Undertaking.html in a desktop browser to play the exact game in
undertaking.gbc. No server, installation or network is needed. Use the
player's Export .sav command after saving in the game. A browser may
discard local storage when you move a file or leave a private window.

The primary cartridge uses 8 KiB of battery-backed RAM. Protect the
existing game and save before any write. Check the cartridge and reader
first. The optional undertaking-volatile.gbc uses a temporary bookmark
that disappears when you switch off. undertaking.noi is for debugging.
This kit was checked in emulators. Physical retention is unverified.

CONTROLS

D-pad    Arrows       Move or choose a line
A        Z            Follow a link or confirm an order
B        X            Retrace or cancel
A+B      Z+X          Change between 1x and 3x in the mine
Select   Shift        Mine Office, House desk or Codex Contents
Start    Enter        Pause, open Journal or exit the Codex

YOUR FIRST DEED

Choose Enter. On A New Deed, press Select for seed 51A7 and A to sign.
When Inez speaks, choose Stay and work the pit. Watch the drill and lift.
On a second run, take the first ride to Saint Orra and wait for the post.
Work time passes in the pit and on the first town map. Menus stop it.

The drum must be financed. Choose the Bank, Club or Well, read the
repayment terms and sign one advance. Return to the lift and use A to
order the $12 fitting. Now B from the pit opens the House. Press Start
there for the Journal, your save command and your next objective.

THE BOOKS

Use Up and Down to choose, Left and Right to turn a numbered page.
Try Read Codex from the title or Journal. In the mine use Start, then
Info / Codex. Try Freight, Ore route, Stalled loads. Or find Empty truck
in A to Z. B retraces. Select jumps home. Start exits. Time stands still.

For the first batch, follow the pipes on Recipe map. Glass needs Cinder
and Salt. Guests pay $4 to work the bench. Lease the works to install
permanent fittings or put a steward on a standing order.

Field-Codex.html contains every public page and a search box.
Playtest-Album.html contains actual playthroughs and native screenshots.
Ending images are hidden until you choose to reveal them.
SHA256SUMS covers all the other files in this folder.
""".encode("utf-8")


def package(build, dest):
    if not __debug__:
        raise ValueError("Python assertions must be enabled")
    play, codex = build/"playtest", build/"codex-proof"
    campaign = json.loads((play/"qualification.json").read_text())
    gate = json.loads((codex/"qualification.json").read_text())
    files = {name:(build/name).read_bytes() for name in (
        "undertaking.gbc", "undertaking-volatile.gbc", "undertaking.noi",
        "Undertaking.html", "Playtest-Album.html")}
    files["Field-Codex.html"]=(codex/"Field-Codex.html").read_bytes()
    for name,key in [("undertaking.gbc","rom_sha256"),("undertaking.noi","symbols_sha256"),
                     ("undertaking-volatile.gbc","volatile_sha256")]:
        assert digest(files[name]) == campaign[key] == gate["build"][name],name
    for row in campaign["suites"].values():
        assert digest((play/row["report"]).read_bytes()) == row["sha256"]
    for f, expected in gate["reports"].items():
        assert digest((codex/f).read_bytes()) == expected, f
    assert {"rapid","walk","offline","album","previous","veil"} <= gate["checks"].keys()
    album = json.loads((play/"album-qa.json").read_text())
    gallery = json.loads((codex/"gallery/gallery.json").read_text())
    native = json.loads((codex/"book/coverage.json").read_text())
    assert album["passed"] and album["html_sha256"] == digest(files["Playtest-Album.html"])
    assert gallery["gallery_sha256"] == digest(files["Field-Codex.html"])
    assert native["rom_sha256"] == gallery["rom_sha256"] == campaign["rom_sha256"]
    assert gallery["leaves"] == native["public"]["checked_pages"]
    assert gallery["links"] == native["public"]["followed_edges"]
    html = files["Undertaking.html"]
    assert digest(html) == gate["build"]["Undertaking.html"]
    match = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)",html)
    assert match and b64decode(match[1],validate=True)==files["undertaking.gbc"]
    release = campaign["rom_sha256"][:8]
    folder = dest/("Chromatic-"+release)
    folder.mkdir(parents=True,exist_ok=True)
    reach = "capital" in campaign["suites"]
    if reach:
        assert {"frontier","saturation","rail","streets","panorama","tutorial","maps"} <= campaign["suites"].keys()
        offline = json.loads((play/"offline.json").read_text())
        assert offline["rom_sha256"] == campaign["rom_sha256"] and offline["html_sha256"] == digest(html)
        assert offline["reach_replays"]["identical_frame"] and not offline["page_errors"] and not offline["external_requests"]
        edition = "undertaking-exchange" if "counter" in campaign["suites"] else "undertaking-reach"
        if "tenders" in campaign["suites"]:
            edition = "undertaking-bell"
        if {"approach", "route"} <= campaign["suites"].keys():
            edition = "undertaking-survey"
        guide = ROOT / "acceptance" / edition / "START-HERE.txt"
        files["START-HERE.txt"] = guide.read_bytes().replace(b"@release@", release.encode("ascii"))
    else:
        files["START-HERE.txt"]=readme(release)
    files["SHA256SUMS"]="".join(f"{digest(v)}  {k}\n" for k,v in sorted(files.items())).encode("ascii")
    target=dest/("Undertaking-Chromatic-"+release+".zip")
    for name, data in files.items():
        path=folder/name
        if path.exists() and path.read_bytes()!=data:
            raise FileExistsError(f"{path} differs. Choose a new destination.")
    if target.exists():
        with ZipFile(target) as z:
            if sorted(z.namelist())!=sorted(files) or any(z.read(k)!=v for k,v in files.items()):
                raise FileExistsError(f"{target} differs. Choose a new destination.")
    else:
        with ZipFile(target,"x") as z:
            for name,data in sorted(files.items()):
                info=ZipInfo(name, (2026,12,13 if reach else 12,0,0,0))
                info.create_system=3
                info.external_attr=0o100644<<16
                z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(target) as z:
        assert not z.testzip() and len(z.namelist())==len(files)
        for name,data in files.items():
            assert z.read(name)==data
            (folder/name).write_bytes(data)
    return dict(release=release,archive=target.name,bytes=target.stat().st_size,
                sha256=digest(target.read_bytes()),files={k:digest(v) for k,v in sorted(files.items())})


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--build",type=Path,default=BUILD)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    print(json.dumps(package(args.build,args.out),indent=2))
