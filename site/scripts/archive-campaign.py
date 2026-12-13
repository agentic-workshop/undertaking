"""Bundle a local campaign build for Sites, keeping the hidden hosting manifest."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from campaign_release import RELEASE, ROM_SHA256

SITE = Path(__file__).resolve().parents[1]


def bundle(dest):
    kit = json.loads((SITE.parent/RELEASE/"checks/kit.json").read_bytes())
    root = SITE/"dist"
    data = {}
    for path in sorted(root.rglob("*")):
        name = path.relative_to(root)
        if (name.parts[0] not in ("client", "server", ".openai")
                or path.is_symlink() or ".wrangler" in name.parts
                or path.name.startswith((".env", ".dev.vars"))):
            raise ValueError(f"Unexpected file or runtime data in the build: {name}")
        if path.is_file():
            data[name.as_posix()] = path.read_bytes()
    if json.loads(data[".openai/hosting.json"]) != {"d1": None, "r2": None}:
        raise ValueError("Storage configuration changed")
    if "server/wrangler.json" not in data or "server/index.js" not in data:
        raise ValueError("Missing Sites worker")
    player = sha256(data["client/play.html"]).hexdigest()
    if kit["files"]["undertaking.gbc"] != ROM_SHA256 or kit["files"]["Undertaking.html"] != player:
        raise ValueError("Run npm run build:campaign with the current cartridge")
    dest.mkdir(parents=True, exist_ok=True)
    target = dest / f"Undertaking-Sites-{ROM_SHA256[:8]}.zip"
    if not target.exists():
        with ZipFile(target, "x") as z:
            for name, raw in data.items():
                meta = ZipInfo(name, (2026, 12, 13, 0, 0, 0))
                meta.external_attr = 0o100644 << 16
                z.writestr(meta, raw, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(target) as z:
        if z.namelist() != list(data) or any(z.read(k) != v for k, v in data.items()):
            raise ValueError("ZIP differs from this build. Choose a new output folder.")
    return {"file": target.name, "members": len(data), "bytes": target.stat().st_size,
            "sha256": sha256(target.read_bytes()).hexdigest(), "rom_sha256": ROM_SHA256,
            "html_sha256": player, "published": False}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="directory for the ZIP")
    print(json.dumps(bundle(parser.parse_args().out), indent=2))
