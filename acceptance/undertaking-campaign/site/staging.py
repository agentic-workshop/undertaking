"""Verify both Sites targets and check rejection paths in a disposable tree."""
from argparse import ArgumentParser
import base64
from hashlib import sha256
import json
from pathlib import Path
import re
from shutil import copyfile, copytree
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "site/scripts"))
from campaign_release import RELEASE, ROM_SHA256

KIT = json.loads((ROOT / RELEASE / "checks/kit.json").read_text())
ROM = RELEASE / "undertaking.gbc"


def digest(f):
    return sha256(f.read_bytes()).hexdigest()


def inventory(folder):
    return {file.relative_to(folder).as_posix(): digest(file)
            for file in sorted(folder.rglob("*")) if file.is_file()}


def inspect(site, campaign):
    assets = inventory(site / ".generated/player")
    dist = site / "dist"
    client = dist / "client"
    manifest = json.loads((dist / ".openai/hosting.json").read_text())
    assert manifest == {"d1": None, "r2": None}
    worker = json.loads((dist / "server/wrangler.json").read_text())
    assert (dist / "server" / worker["main"]).is_file()
    assert (dist / "server" / worker["assets"]["directory"]).resolve() == client.resolve()
    for name, expected in assets.items():
        assert digest(client / name) == expected, name
    assert assets["THIRD_PARTY_NOTICES.txt"] == digest(ROOT / "site/THIRD_PARTY_NOTICES.txt")
    if campaign:
        assert set(assets) == {"play.html", "favicon.ico", "THIRD_PARTY_NOTICES.txt"}
        assert assets["favicon.ico"] == digest(ROOT / "site/campaign.ico")
        assert assets["play.html"] == KIT["files"]["Undertaking.html"]
        html = (client / "play.html").read_bytes()
        match = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", html)
        assert match and base64.b64decode(match[1], validate=True) == (ROOT / ROM).read_bytes()
        assert not any((client / name).exists() for name in ("current.gbc", "telemetry.json", "state-model.json"))
        card = digest(ROOT / ROM)
        assert card == KIT["files"]["undertaking.gbc"] == ROM_SHA256
    else:
        card = digest(ROOT / "mine/build/ono-sendai-mine.gbc")
        assert card == assets["current.gbc"] == json.loads((client / "telemetry.json").read_text())["rom_sha256"]
        assert {"state-model.json", "js/binjgb.js", "js/binjgb.wasm"} <= assets.keys()
        assert "favicon.ico" not in assets
    return dict(rom_sha256=card, files=assets, manifest=manifest, worker=worker["main"])


def exercise(root, expected):
    pack = Path("site/scripts/package-undertaking.py")
    for relative in (pack, pack.with_name("campaign_release.py"), ROM, RELEASE / "checks/kit.json",
                     "mine/house/pack.mjs",
                     "mine/tools/preview/serve.py", "site/THIRD_PARTY_NOTICES.txt", "site/campaign.ico"):
        target = root / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        copyfile(ROOT / relative, target)
    for relative in ("mine/campaign", "SignalLostResearchStation/build/web/js"):
        copytree(ROOT / relative, root / relative)
    staged = root / "site/.generated/player"
    rejected = []

    def run(fault=None, *args):
        command = [sys.executable, "-B", str(pack), "--campaign", *args]
        p = subprocess.run(command, cwd=root, capture_output=True, text=True)
        if fault:
            assert p.returncode and fault in p.stderr, (command, p.stderr)
            rejected.append(fault)
        else:
            assert not p.returncode, p.stderr
        assert inventory(staged) == expected

    # No local build inputs. A rejected update must keep the last valid stage.
    run()
    rom = root / ROM
    clean = rom.read_bytes()
    rom.write_bytes(clean[:-1] + bytes([clean[-1] ^ 1]))
    run("Campaign cartridge does not match the reviewed release")
    rom.write_bytes(clean)
    page = root / "mine/campaign/player.html"
    template = page.read_bytes()
    page.write_bytes(template + b"\n<!-- changed -->")
    run("Campaign player differs from the reviewed offline HTML")
    page.write_bytes(template)
    run("--campaign uses its own reviewed ROM and evidence", "--rom", str(rom))
    # A work-in-progress local file must never silently replace a reviewed ROM.
    work = root / "mine/build/campaign"
    work.mkdir(parents=True)
    (work / "undertaking.gbc").write_bytes(b"local work")
    run()
    assert (work / "undertaking.gbc").read_bytes() == b"local work"
    (work / "undertaking.gbc").write_bytes(clean)
    subprocess.run(["node", "house/pack.mjs", "--campaign"], cwd=root / "mine",
                   stdout=subprocess.PIPE, check=True)
    assert digest(work / "Undertaking.html") == expected["play.html"]
    return rejected


def verify(campaign, stock):
    if not __debug__:
        raise ValueError("Python assertions must be enabled")
    result = dict(campaign=inspect(campaign, True), stock=inspect(stock, False))
    with TemporaryDirectory() as temp:
        result["rejected"] = exercise(Path(temp), result["campaign"]["files"])
    return result


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--campaign", type=Path, required=True, help="site directory after build:campaign")
    parser.add_argument("--stock", type=Path, required=True, help="second site directory after build")
    args = parser.parse_args()
    print(json.dumps(verify(args.campaign, args.stock), indent=2))
