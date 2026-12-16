"""Export the witnessed frames under the Field Edition source paths."""

import json
from shutil import copyfile


STAGE_FOLDERS = {
    "01-first": ("first/captures",),
    "02-ore": ("second/ore-recovery",),
    "03-town": ("third/bread", "town-r3"),
    "04-cart": ("fourth/works",),
    "05-abbey": ("fifth/red-abbey",),
}
OFFICE_PHASES = (
    "01-red-abbey-starter", "01-cold-resume-home", "01-resumed-in-town",
    "01-lease-physic-lease-quote", "01-physic-canvass-one-order",
    "01-election-quote", "01-cold-resume-summit",
)
ALIASES = {
    "01-first": {"extra/station": "station"},
    "02-ore": {"extra/drill-site": "page-20-site", "extra/first-cut": "page-20-first-cut"},
    "03-town": {"third/bread/bakehouse-testimony-quote": "slate-at-f7",
                "third/bread/bread-next-clue": "box-fee"},
    "gallery-witness": {"extra/branch-zoom": "branch-zoom"},
    "ward-witness": {"third/bread/ward-door": "ward-door"},
    "title-witness": {"fourth/title-preview/red-abbey-arrived": "red-abbey-arrived",
                      "fourth/title-preview/standing-bid-filled": "standing-bid-filled"},
    "06-warden": {"bread-end/bakehouse-verdict-quote": "04-bakehouse-quote",
                  "bread-end/bakehouse-city-note-last-filed": "07-dated-note",
                  "bread-end/bakehouse-nine-bells-note-cleared": "09-note-paid"},
}


def export_frames(output, stage, captures):
    manifest_path = output / "manual-frames.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.is_file() else {}
    aliases = {f"{folder}/{name}": name for folder in STAGE_FOLDERS.get(stage, ()) for name in captures}
    aliases.update(ALIASES.get(stage, {}))
    if stage == "06-warden":
        phase = 0
        for name in captures:
            if name in OFFICE_PHASES:
                phase = OFFICE_PHASES.index(name) + 1
            if phase and not name.startswith("quill-"):
                aliases[f"office/{phase:02d}-{name}"] = name
    for alias, name in aliases.items():
        source = output / stage / f"{name}.png"
        destination = output / "training" / f"{alias}.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        copyfile(source, destination)
        manifest[str(destination.relative_to(output))] = {
            "source": str(source.relative_to(output)),
            "frame": captures[name]["frame"],
            "sha256": captures[name]["sha256"],
        }
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")
