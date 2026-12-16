#!/usr/bin/env python3
"""Bundle the illustrated Undertaking practice room and its in-memory player."""
import argparse
from base64 import b64encode
from hashlib import sha256
from html import escape
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
CHECKPOINTS = Path("acceptance/undertaking-first-shift/lessons/checkpoints")
MANIFEST = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
EXPECTED_ROM = MANIFEST["rom_sha256"]
EXPECTED_SYMBOLS = MANIFEST["symbols_sha256"]
EXPECTED_PLAYER = MANIFEST["linked_player_sha256"]

# Lessons follow the field guide in order. Prompts begin at the saved state.
CHAPTERS = (
    ("first-shifts", "The first shifts", "Staff a second drill, follow a lead into town and lease Red Abbey.", (
        ("a-spare-hand", "A spare hand", 2, 0, "PIT", "A pit head and its buildings under a red sky",
         "Inez Shaw runs Nine Bells. One hand runs the drill. One hand is idle.",
         "At Nine Bells, choose Hands, rigs and coal. Read Crew, then press Right for Stations.",
         "Check which drill has a worker. Take command to build a second drill or look for fuel."),
        ("four-ore-sold", "Four ore sold", 4, 0, "MILL", "Steam gears and machines in a mine works",
         "Both drills are staffed. The last shift sold four ore and used two sacks of coal.",
         "Open Pit statement to read wages and the cash sent to the House. Press B, then choose Regional map.",
         "On the map, tap Right, then Up to highlight Saint Orra. Review the trip and choose Set out. "
         "In town, open Deed, then Casebook & relics, Petitions and Bread on the Tally. "
         "Review Read the bakehouse slate."),
        ("back-from-town", "Back from town", 7, 1, "EXCHANGE", "The iron and glass roof of the Saint Orra Exchange",
         "You have Haulage I and two pieces of evidence in Bread on the Tally.",
         "At Nine Bells, choose Hands, rigs and coal, then Fuel locker. Press Right for Standing bid.",
         "Review the $3 per sack limit. The clerk can buy four sacks when the bunker runs low. "
         "Reset to the starter at any time to try fitting a fast cart in the pit."),
        ("a-second-mine", "A second mine", 9, 0, "ATLAS", "A survey map with roads, woods and settlements",
         "The House has $51, five sacks of coal at Nine Bells and a standing bid for more.",
         "Press Select. On Desk, choose Lease a second mine, then Find Red Abbey. Press A to open the road quote.",
         "Compare the one-shift road and $53 lease. For a funded start, buy four sacks and work two gangs "
         "at Nine Bells before you set out."),
        ("the-widows-claim", "The widow’s claim", 13, 3, "PAPER", "An open book, a quill and an inkwell",
         "You are at Red Abbey. One piece of evidence remains in Bread on the Tally.",
         "Choose Regional map. Tap Right twice and Down once to highlight Saint Orra. Press A, then choose Set out.",
         "Press Select. On Deed, choose Casebook & relics, then Petitions and Bread on the Tally. "
         "Review Compare the debt books, sign and return to the file. Try one verdict, then reset and try the other. "
         "Compare the standing changes and check for Aster’s Blue Tally."),
    )),
    ("further-afield", "Further afield", "Compare a turret upgrade, freight prices, patrol cover and a steward’s orders.", (
        ("the-cavern-watch", "The cavern watch", 66, 3, "CAVE", "A dark gallery with a glimmer below the beams",
         "A staffed turret guards the shaft at depth 24. The fourth wave is due.",
         "At Nine Bells, choose Take command. Press Right once, then move Down to depth 24.",
         "After the wave, move two squares left to X 9. Press A and open INFO to read the turret’s HP. "
         "Reset, tunnel at X 8 and depth 24, then choose ARC TURRET at X 9 to compare the same fight."),
        ("glass-for-white-stair", "Glass for White Stair", 20, 0, "EXPRESS", "A steam train with its carriages at sunset",
         "Three panes of Glass are in your warehouse. You can sell two locally or send two by rail.",
         "At the Exchange, choose Glass, then First to sell. Press Right to set the quantity to two.",
         "Press B to leave the quote. At the Consignment Office, compare Eberl’s Express price, "
         "the fee and the family stamp with the local sale."),
        ("two-quiet-watches", "Two quiet watches", 16, 2, "CHAPEL", "Carved stone and lamps in an abbey chapel",
         "Miss Cato runs Red Abbey. A lamp rail and two patrol checks cover the pit.",
         "At Red Abbey, choose Mine sheet. Press Right twice for Risk, then choose Compare chances and cover.",
         "Run one shift three times and check for one patrol left at Shift 19. In Mine works, send $24 to the pit "
         "for wages. Run to Shift 32 and read the forecast again."),
        ("a-house-patent", "A House patent", 16, 1, "LAB", "Colourful bottles and instruments in the College",
         "Inez Shaw is Master of Works. Lamp Round requires Drainage I and Ventilation I.",
         "Press Select. On Staff, choose Company register, Inez Shaw, then Choose tactical kit.",
         "Open Study Ventilation I, then Study Drainage and Review purchase. Sign for $15. "
         "Return to Ventilation I and sign for $24. Return to Orders, then review and sign Lamp Round. "
         "Check Darkness in the Nine Bells forecast."),
    )),
    ("at-the-council", "At the Council", "Review a ward’s support and the bond needed to take office.", (
        ("one-more-vote", "One more vote", 49, 0, "CROWN", "A crown and lamps in the Council chamber",
         "You have two votes. Glassworks needs one more support point to count.",
         "Press Select. On Deed, choose City Council, then Compare ward support. "
         "Choose Manage support under Glassworks. Press A on Canvass +1 to review.",
         "Press B to cancel, then reopen the offer. Sign with a fresh press of A. "
         "Canvassing ends the shift and starts the countdown. Return to the Council and read the election bond before you sign."),
    )),
)


def make_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO, help="Ono Sendai checkout")
    parser.add_argument("--rom", type=Path, required=True,
                        help="Verified undertaking.gbc alongside undertaking.noi and the linked Undertaking.html")
    parser.add_argument("--out", type=Path, required=True, help="Destination LESSONS.html")
    parser.add_argument("--record-release", action="store_true",
                        help="Write a candidate receipt for a new linked build with the same signed lessons")
    return parser


def art_uri(folder, registry, name):
    width, height = 160, registry[name]["rows"] * 8
    source = (folder / f"{name}.rgb").read_bytes()
    image = Image.frombytes("RGB", (width, height), source)
    output = BytesIO()
    image.save(output, format="PNG", optimize=True)
    encoded = b64encode(output.getvalue()).decode("ascii")
    return width, height, f"data:image/png;base64,{encoded}"


def render_card(entry, art):
    slug, title, turn, quarter, plate, alt, story, first, watch = entry
    width, height, uri = art[plate]
    shift = f"Shift {turn} · {quarter}/4 spent"
    if slug == "one-more-vote":
        shift += " · Late game"
    return f"""
      <article class="lesson" id="{slug}" tabindex="-1" aria-labelledby="{slug}-title">
        <img src="{uri}" width="{width}" height="{height}" alt="{escape(alt)}">
        <div class="leaf">
          <p class="shift">{shift}</p>
          <h3 id="{slug}-title">{escape(title)}</h3>
          <p class="story">{escape(story)}</p>
          <p><strong>First move</strong> {escape(first)}</p>
          <p><strong>Look for</strong> {escape(watch)}</p>
          <button class="play" type="button" data-play="{slug}" aria-label="Play lesson {escape(title)}">Play lesson <span aria-hidden="true">→</span></button>
        </div>
      </article>"""


def main():
    parser = make_parser()
    args = parser.parse_args()
    if args.out.suffix.lower() != ".html" or args.out.name.lower() == "undertaking.html":
        parser.error("--out must be an .html path distinct from the campaign player Undertaking.html")
    if args.out.with_suffix(".json").resolve() == (HERE / "manifest.json").resolve():
        parser.error("--out would overwrite the archive manifest")
    repo = args.repo.resolve()
    sys.path.insert(0, str(repo / "acceptance/undertaking-hours/fieldbook"))
    from build import load_player, replace, script_json, winning_slot

    symbols = args.rom.with_suffix(".noi")
    player_file = args.rom.with_name("Undertaking.html")
    for path in (args.rom, symbols, player_file):
        if not path.is_file():
            parser.error(f"Missing {path.name}. Keep the ROM, symbols and linked player in one directory.")
    actual = {
        "rom_sha256": sha256(args.rom.read_bytes()).hexdigest(),
        "symbols_sha256": sha256(symbols.read_bytes()).hexdigest(),
        "linked_player_sha256": sha256(player_file.read_bytes()).hexdigest(),
    }
    if not args.record_release:
        if actual["rom_sha256"] != EXPECTED_ROM:
            parser.error(f"Lessons require the Clock Edition ROM {EXPECTED_ROM}")
        if actual["symbols_sha256"] != EXPECTED_SYMBOLS:
            parser.error(f"Lessons require the linked symbol file {EXPECTED_SYMBOLS}")
        if actual["linked_player_sha256"] != EXPECTED_PLAYER:
            parser.error("Recreate the linked Clock Edition player using the pack command in README.md.")
    identity, player, skyline = load_player(args.rom)
    for old, new in (
        ("Undertaking · Saved visit", "Undertaking · Lesson"),
        ('id="dialog-title">Visit journal', 'id="dialog-title">Lesson journal'),
        ("Visit journal and controls", "Lesson journal and controls"),
        ("Copy in this visit", "Copy in this lesson"),
        ("Export visit .sav", "Export lesson .sav"),
        ("+ '-visit.sav'", "+ '-lesson.sav'"),
        (
            "Return here to export the latest signed journal. Closing the visit discards this session's copy.",
            "Press the book button and choose <strong>Export lesson .sav</strong>. "
            "The file contains the last signed journal. Resetting or closing the lesson restores the starter next time.",
        ),
        ("Visit copy · Shift ", "Lesson copy · Shift "),
        ("Visit saved · Shift ", "Lesson saved · Shift "),
    ):
        # As in the fieldbook, changes are display text. Native button handlers,
        # emulator input, battery validation and export filenames stay untouched.
        if old == "Visit journal and controls":
            if player.count(old) != 2:
                raise ValueError("Unexpected player journal label")
            player = player.replace(old, new)
        else:
            player = replace(player, old, new)

    saves = {}
    provenance = dict(actual, lessons={})
    for _, _, _, entries in CHAPTERS:
        for slug, title, shift, quarter, art, *_ in entries:
            data = (repo / CHECKPOINTS / f"{slug}.sav").read_bytes()
            _, version, turn, seed = winning_slot(data)
            digest = sha256(data).hexdigest()
            expected = MANIFEST["lessons"][slug]
            if version != 7 or turn != shift or f"{seed:04X}" != expected["seed"]:
                raise ValueError(f"{title}: expected the signed v7 journal at shift {shift} for deed {expected['seed']}")
            if digest != expected["journal_sha256"]:
                raise ValueError(f"{title}: checkpoint SHA-256 differs from the archived journal")
            saves[slug] = b64encode(data).decode("ascii")
            provenance["lessons"][slug] = {
                "title": title, "shift": shift, "quarter": quarter, "seed": f"{seed:04X}",
                "journal_sha256": digest, "engraving": art,
            }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="undertaking-engravings-", dir=args.out.parent) as temporary:
        folder = Path(temporary)
        source = repo / "acceptance/undertaking-codex/engraving/reference.mjs"
        subprocess.run(["node", str(source), str(folder)], check=True)
        registry = json.loads((folder / "public.json").read_text(encoding="utf-8"))
        art = {name: art_uri(folder, registry, name) for name in {
            entry[4] for _, _, _, entries in CHAPTERS for entry in entries
        }}
        for record in provenance["lessons"].values():
            record["engraving_source"] = registry[record["engraving"]]["origin"]

    index = "".join(f'<a href="#{slug}">{escape(title)}</a>' for slug, title, _, _ in CHAPTERS)
    navigation = "".join(f'<li><a href="#{entry[0]}">{escape(entry[1])}</a></li>'
                         for slug, title, subtitle, entries in CHAPTERS for entry in entries)
    lessons = []
    for slug, title, subtitle, entries in CHAPTERS:
        cards = "".join(render_card(entry, art) for entry in entries)
        lessons.append(f"""
    <section class="chapter" id="{slug}" aria-labelledby="{slug}-title">
      <header><h2 id="{slug}-title">{escape(title)}</h2><p>{escape(subtitle)}</p></header>
      <div class="leaves">{cards}
      </div>
    </section>""")

    output = (HERE / "lessons.html.in").read_text(encoding="utf-8")
    for marker, value in (
        ("ROM_SHA", identity), ("SKYLINE", skyline), ("INDEX", index), ("NAVIGATION", navigation),
        ("LESSONS", "".join(lessons)), ("PACKED_PLAYER", script_json(player)),
        ("PACKED_SAVES", script_json(saves)),
        ("LESSONS_CSS", (HERE / "lessons.css").read_text(encoding="utf-8")),
        ("LESSONS_JS", (HERE / "lessons.js").read_text(encoding="utf-8")),
    ):
        output = replace(output, "%%" + marker + "%%", value)

    html = output.encode("utf-8")
    provenance["html_sha256"] = sha256(html).hexdigest()
    if provenance["lessons"] != MANIFEST["lessons"]:
        raise ValueError("The lesson metadata differs from the archived starters")
    if not args.record_release and provenance != MANIFEST:
        raise ValueError(
            "Rebuilt page or lesson metadata differs from the archive "
            f"(HTML SHA-256 {provenance['html_sha256']}). "
            "Check that the ROM is beside the original linked player and check the encoder versions in README.md."
        )
    args.out.write_bytes(html)
    args.out.with_suffix(".json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    status = "recorded" if args.record_release else "verified"
    print(f"{args.out.name} {status}: {provenance['html_sha256']}")


if __name__ == "__main__":
    main()
