"""Stage a reviewed House release without recompiling the cartridge."""
from base64 import b64decode
from hashlib import sha256
import json
from pathlib import Path
import re

BUILD = "002"
RELEASE = Path("acceptance/undertaking-stewards/release")
PREVIOUS = Path("acceptance/undertaking-edition/release/Undertaking.html")
ROM_SHA256 = "07faf1b9efd4c6c9864aa0c93accc648d2909a384999734a2dcd8dee3136249c"
PLAYER_SHA256 = "9efddd28e93dbedfb99f3c4a4495aeaef46cb1aaecf280f51440e59028bc8d45"
GUIDE = f"Undertaking-Build-{BUILD}.pdf"
PAGES = {"play.html": "Undertaking.html", "guide.pdf": GUIDE,
         "journeys.html": "Player-Journeys.html", "atlas.html": "Menu-Atlas.html"}
PAST = {
    "7ff2f4da": "982f386eb43579ee1b88c2552c2d12d77567517739ac3749c57eb8012d771e97",
    "1d7fb4c5": "f15870c19cf606c45c30bf4e49d6a115f58c4bfc59ae6db97358f7b1d5eab26c",
    "49da9ceb": "47000a20d266482bd3408e181fe34d7d3488cbca29da4840979604435a8fc270",
    "0e8d9167": "24d0d5d9ed8fb94fa624be0c604ff5db1b4ffd87a5a624a6b6a84737a8467471",
}
EVIDENCE = ("bundle.json", "verification.json", "guide-check.json", "summary.json")
INPUTS = (*PAGES.values(), "undertaking.gbc", *EVIDENCE)


def digest(data):
    return sha256(data).hexdigest()


def embedded(page):
    match = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", page)
    if not match:
        raise ValueError("No embedded cartridge")
    return b64decode(match[1], validate=True)


def reviewed_release(release):
    files = {name: (release / name).read_bytes() for name in INPUTS}
    bundle, checks, guide, summary = [json.loads(files[name]) for name in EVIDENCE]
    if bundle["build"] != f"Undertaking-Build-{BUILD}-{ROM_SHA256[:8]}" or bundle["rom_sha256"] != ROM_SHA256:
        raise ValueError("Wrong play kit")
    for name, data in files.items():
        if name != "bundle.json" and bundle["files"][name] != {"sha256": digest(data), "bytes": len(data)}:
            raise ValueError(f"Play kit checksum failed for {name}")
    rom, player = files["undertaking.gbc"], files["Undertaking.html"]
    if (len(rom) != 2097152 or digest(rom) != ROM_SHA256 or embedded(player) != rom
            or digest(player) != PLAYER_SHA256 or f'id="build-label">Build {BUILD}<'.encode() not in player):
        raise ValueError("Campaign player and cartridge must match the approved release")
    if (checks["verdict"] != "pass" or checks["rom_sha256"] != ROM_SHA256
            or checks["html_sha256"] != PLAYER_SHA256
            or not {"patrol", "repayments", "journeys", "player", "practice"} <= set(checks["checks"])
            or summary["verdict"] != "pass" or summary["cartridge"] != ROM_SHA256
            or summary["suites"] != len(checks["checks"]) or set(summary["checks"]) != set(checks["checks"])):
        raise ValueError("Missing cartridge, controller or browser qualification")
    if (guide["verdict"] != "pass" or guide["rom_sha256"] != ROM_SHA256
            or guide["pdf_sha256"] != digest(files[GUIDE])):
        raise ValueError("Guide does not match this release")
    return {route: files[name] for route, name in PAGES.items()}


def campaign_assets(root):
    release = root / RELEASE
    pages = reviewed_release(release)
    # Only the Sites checkout carries this file. It refers to the signed
    # GitHub source, whose commit id does not yet exist during local staging.
    receipt = release / "github-source.json"
    source = None
    if receipt.exists():
        metadata = json.loads(receipt.read_bytes())
        source = metadata["source_sha"]
        if not re.fullmatch("[0-9a-f]{40}", source) or metadata["rom_sha256"] != ROM_SHA256:
            raise ValueError("Mismatched GitHub source receipt")
    for short, checksum in PAST.items():
        name = f"playtests/undertaking-{short}.html"
        path = root / (PREVIOUS if short == "7ff2f4da" else Path("site") / name)
        data = path.read_bytes()
        if digest(data) != checksum or not digest(embedded(data)).startswith(short):
            raise ValueError(f"Unrecognised archived player {short}")
        pages[name] = data
    details = dict(build=BUILD, source_sha=source, rom_sha256=ROM_SHA256, html_sha256=PLAYER_SHA256,
                   guide_sha256=digest(pages["guide.pdf"]), journeys_sha256=digest(pages["journeys.html"]),
                   atlas_sha256=digest(pages["atlas.html"]), previous="/playtests/undertaking-7ff2f4da.html")
    pages["build.json"] = (json.dumps(details, indent=2) + "\n").encode()
    return pages
