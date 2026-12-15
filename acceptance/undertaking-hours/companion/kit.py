"""Build or verify the offline House of Hours journal edition."""

import argparse
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from zipfile import BadZipFile

from edition import make_guide, make_journal

RELEASE = Path(__file__).resolve().parent.parent / "release"
PLAY = "PLAY.html"
JOURNAL = "JOURNAL.html"
START = "START-HERE.txt"
SUMS = "JOURNAL-SHA256SUMS"


def quick_start(original):
    heading, opening, instructions = original.decode("utf-8").split("\n\n", 2)
    if not opening.startswith("Unpack the ZIP before playing."):
        raise ValueError("The first-edition quick start has an unexpected opening")
    replacement = """Unpack the ZIP and keep all three HTML files together.
Open PLAY.html in a browser. No server is needed. From the field book,
choose Playtest journal to open JOURNAL.html.

Spoiler alert. The playable journal includes late decisions and endings.
For a first decision, open JOURNAL.html, choose Decisions, then choose
Sell locally or book the Express? Use Play at the decision on either offer.
When the live screen is ready, choose Take over. In Journeys, use the arrows
below the picture to select a screen. Choose Play this screen, then Take over.

To keep your changes, press Enter in the House books and choose Save to
cartridge. Open the book icon and choose Export visit .sav before closing.
Reopening restores the original checkpoint."""
    instructions = instructions.replace(
        "Cabinet or Mine Office.", "Cabinet or Mine Command (the Mine Office)."
    )
    return f"{heading}\n\n{replacement}\n\n{instructions}".encode()


def render_kit():
    # Load the first edition under its own name because both scripts are kit.py.
    spec = spec_from_file_location("hours_baseline", RELEASE / "kit.py")
    if spec is None or spec.loader is None:
        raise ValueError("Could not load the first-edition packager")
    baseline = module_from_spec(spec)
    spec.loader.exec_module(baseline)

    baseline.verify(RELEASE, baseline.MASTER)
    members, identity = baseline.inputs(RELEASE, baseline.MASTER)
    journal_count = sum(name.startswith("journals/") for name in members)
    baseline.require(journal_count == 16, "Expected sixteen signed field-book visits")

    members[PLAY] = make_guide(members.pop(baseline.GUIDE))
    members[JOURNAL] = make_journal()
    members[START] = quick_start(members[START])
    members[baseline.SUMS] = baseline.hashes(members)

    archive = f"Undertaking-Hours-Journal-{identity[:8]}.zip"
    outputs = {
        PLAY: members[PLAY],
        JOURNAL: members[JOURNAL],
        archive: baseline.zip_content(members),
    }
    outputs[SUMS] = baseline.hashes(outputs)
    return outputs, archive, len(members), journal_count


def verify(folder, expected):
    for name, contents in expected.items():
        path = folder / name
        if path.is_symlink() or path.read_bytes() != contents:
            raise ValueError(f"{name} differs from the generated journal edition")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group()
    action.add_argument(
        "--out", type=Path, help="Build and verify in a new or empty folder"
    )
    action.add_argument(
        "--verify", type=Path, help="Verify a folder (default is the release folder)"
    )
    args = parser.parse_args()
    folder = args.out or args.verify or RELEASE

    try:
        if args.out and (
            folder.is_symlink()
            or (folder.exists() and (not folder.is_dir() or any(folder.iterdir())))
        ):
            raise ValueError(
                f"Choose a new or empty output directory instead of {folder}"
            )

        outputs, archive, member_count, journal_count = render_kit()
        if args.out:
            folder.mkdir(parents=True, exist_ok=True)
            for name, data in outputs.items():
                with (folder / name).open("xb") as artifact:
                    artifact.write(data)
        verify(folder, outputs)
    except (OSError, ValueError, BadZipFile, KeyError) as error:
        parser.exit(1, f"Journal kit check failed. {error}\n")

    print(
        f"Verified {archive} with {member_count} members and {journal_count} portable journals"
    )
    print(outputs[SUMS].decode("utf-8"), end="")


if __name__ == "__main__":
    main()
