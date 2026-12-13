"""Verify and bind the six controller runs to the reviewed player and cartridge."""
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE = Path(__file__).resolve().parent
RELEASE = HERE.parent / "release/1d7fb4c5"
SCENES = ("lamps", "junction", "rents", "pit", "surplus", "election")


def digest(data):
    return sha256(data).hexdigest()


def pad(words):
    return " ".join(k.upper() if k.startswith("a") or k=="b" else k.title() for k in words)


def assemble(visits, player, proof):
    if not __debug__:
        raise RuntimeError("Assertions must be enabled.")
    kit = json.loads((RELEASE/"checks/kit.json").read_bytes())
    rom = (RELEASE/"undertaking.gbc").read_bytes()
    html = player.read_bytes()
    report = json.loads(proof.read_bytes())
    assert digest(rom) == kit["files"]["undertaking.gbc"] == report["rom_sha256"]
    assert digest(html) == report["html_sha256"]
    assert report["player_sha256"] == kit["files"]["Undertaking.html"]
    assert not report["external_requests"] and not report["page_errors"] and not report["console"]
    assert report["ordinary_storage_writes"] == 0 and report["matched_export_bytes"] == 8192
    assert report["corrupt_journals_rejected"] == 2
    assert set(report["runs"]) == set(SCENES)
    payloads = re.findall(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)",html)
    assert len(payloads) == 1 and b64decode(payloads[0], validate=True) == rom
    visitor = json.JSONDecoder().raw_decode(html.split(b"const visitor=",1)[1].decode())[0]
    assert visitor["source"] == report["player_sha256"]
    assert [e["slug"] for e in visitor["entries"]] == list(SCENES)
    files = {"Saved-shifts.html":html}
    text = [
        "SAINT ORRA    /    SIX SAVED SHIFTS    /    1d7fb4c5", "",
        "Open Saved-shifts.html and choose with the D-pad. B shows the route.",
        "Press A to visit. Choose Enter, then Resume on the cartridge.",
        "Keyboard   arrows   Z for A   X for B   Shift for Select   Enter for Start",
        "Tap the book for directions. To keep a visit, save in the game then",
        "use the book to export the .sav. Reload to choose a different shift.", "",
        "The saves folder contains six ordinary 8 KiB journals for the same",
        "cartridge. Copy your own battery save somewhere safe before trying",
        "one. Each route below starts at the title. A+B is a simultaneous press.",
    ]
    for entry in visitor["entries"]:
        slug = entry["slug"]
        record = json.loads((visits/(slug+".json")).read_bytes())
        assert record["rom_sha256"] == digest(rom)
        assert all(entry[k]==record[k] for k in ("seed","turn","cash","preview","action","goal","slug"))
        save = (visits/(slug+".sav")).read_bytes()
        png = (visits/(slug+".png")).read_bytes()
        assert len(save) == 8192 and save == b64decode(entry["data"], validate=True)
        assert digest(save) == record["save_sha256"] == record["boots"][-1]["save_sha256"]
        assert digest(png) == record["image_sha256"] and png == b64decode(entry["image"],validate=True)
        assert report["runs"][slug]["source_sha256"] == digest(save)
        files["saves/"+slug+".sav"] = save
        text += ["", f'{entry["title"]}    /    {slug}.sav    /    Shift {entry["turn"]}',
                 entry["goal"], "    Route    "+pad(entry["preview"]),
                 "    Order    "+pad(entry["action"])]
    files["READ-ME.txt"] = ("\n".join(text)+"\n").encode("ascii")
    files["SHA256SUMS"] = "".join(f"{digest(b)}  {k}\n" for k,b in sorted(files.items())).encode()
    return files


def bundle(files, target):
    if not target.exists():
        with ZipFile(target,"x") as z:
            for name,data in sorted(files.items()):
                info = ZipInfo(name,(2026,12,13,0,0,0))
                info.create_system = 3
                info.external_attr = 0o100644<<16
                z.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=9)
    with ZipFile(target) as z:
        assert z.namelist()==sorted(files) and all(z.read(k)==v for k,v in files.items())
    print("PASS",target.name,digest(target.read_bytes()),"including",len(SCENES),"journals")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--visits",type=Path,required=True)
    p.add_argument("--player",type=Path,required=True)
    p.add_argument("--proof",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    bundle(assemble(args.visits,args.player,args.proof),args.out)
