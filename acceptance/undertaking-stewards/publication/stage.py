#!/usr/bin/env python3
"""Copy a checked campaign into an existing Undertaking Sites source checkout."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
SITE = ROOT / "site"
sys.path.insert(0, str(SITE / "scripts"))
from campaign_release import (BUILD, INPUTS, PAST, PREVIOUS, RELEASE, ROM_SHA256,
                              campaign_assets)


def checked_inputs():
    campaign_assets(ROOT)
    assets = [RELEASE / name for name in INPUTS] + [PREVIOUS]
    for short in PAST:
        if short != "7ff2f4da":
            assets.append(Path(f"site/playtests/undertaking-{short}.html"))
    for name in (
        "app/route.ts", "app/mine/route.ts", "app/player-release.ts",
        "app/releases/[commit]/[...asset]/route.ts", "app/layout.tsx",
        "scripts/archive-campaign.py", "scripts/build-hosted.sh", "scripts/package-undertaking.py",
        "scripts/campaign_release.py", "README.md", "campaign.ico", "THIRD_PARTY_NOTICES.txt",
        "package-lock.json", "tsconfig.json", "next.config.ts", "vite.config.ts",
    ):
        assets.append(Path("site") / name)
    return assets


def source_bytes(path, commit):
    data = (ROOT / path).read_bytes()
    if commit:
        prior = subprocess.check_output(["git", "show", f"{commit}:{path.as_posix()}"], cwd=ROOT)
        if prior != data:
            raise ValueError(f"{path} differs from the specified GitHub commit")
    return data


def stage(target, project, commit):
    if target == ROOT or not (target / "site/scripts/build-hosted.sh").is_file():
        raise ValueError("Use the checkout of the existing Undertaking Site")
    for folder in (target, target / "site"):
        if json.loads((folder / ".openai/hosting.json").read_bytes())["project_id"] != project:
            raise ValueError("The selected project does not match the hosting manifests")
    if commit and not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("Expected the full GitHub source commit")
    data = {path: source_bytes(path, commit) for path in checked_inputs()}
    manifest = json.loads(source_bytes(Path("site/package.json"), commit))
    # Sites calls build inside site/. GitHub's workflow calls the standalone build.
    manifest["scripts"].pop("prebuild", None)
    manifest["scripts"]["build"] = "sh scripts/build-hosted.sh"
    data[Path("site/package.json")] = (json.dumps(manifest, indent=2, ensure_ascii=False) + "\n").encode()
    receipt = target / RELEASE / "github-source.json"
    if not commit and receipt.exists():
        raise ValueError("Use the approved source commit when refreshing an existing staged release")
    for name, payload in data.items():
        path = target / name
        if path.resolve() != path:
            raise ValueError(f"Refusing a symlinked output at {name}")
        path.parent.mkdir(exist_ok=True, parents=True)
        if not path.is_file() or path.read_bytes() != payload:
            path.write_bytes(payload)
    if commit:
        receipt.write_text(json.dumps(dict(source_sha=commit, rom_sha256=ROM_SHA256), indent=2) + "\n")
    pages = campaign_assets(target)
    if json.loads(pages["build.json"])["source_sha"] != commit:
        raise ValueError("Incorrect published source")
    return dict(build=BUILD, source_sha=commit, rom_sha256=ROM_SHA256,
                paths={k: sha256(v).hexdigest() for k, v in sorted(pages.items())})


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--checkout", required=True, type=Path)
    parser.add_argument("--project-id", required=True)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--source", help="Verified full commit on GitHub")
    mode.add_argument("--preview", action="store_true", help="Local checks before the signed commit")
    args = parser.parse_args()
    print(json.dumps(stage(args.checkout.resolve(), args.project_id, args.source), indent=2))
