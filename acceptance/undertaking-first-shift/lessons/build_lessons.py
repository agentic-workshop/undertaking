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
REPO = HERE.parents[2]
MANIFEST = json.loads((HERE / "manifest.json").read_text(encoding="utf-8"))
EXPECTED_ROM = MANIFEST["rom_sha256"]
EXPECTED_SYMBOLS = "5477d2ebce23a54aae52ae29fd94e5543a017fb6f5b3641c3093e715f13733d0"
EXPECTED_PLAYER = "ddb7fe92c9b37784e86639adac9102d61565e52e5ccae15cef58fa43dcccc9ee"

# Each route begins at the saved state. Prompts use the game’s menu names.
CHAPTERS = (
    ("first-shifts", "The first shifts", "Practise staffing a drill, reading the accounts, taking a lease and deciding a case.", (
        ("a-spare-hand", "A spare hand", 2, 0, "PIT", "A pit head and its buildings under a red sky",
         "Inez Shaw is in charge at Nine Bells. One hand runs the drill. The other is idle.",
         "At Nine Bells, choose Hands, rigs and coal. Read Crew, then press Right for Stations.",
         "Check which drill has a worker posted."),
        ("four-ore-sold", "Four ore sold", 4, 0, "MILL", "Steam gears and machines in a mine works",
         "Both drills are staffed. The last shift sold four ore and used two sacks of coal.",
         "At Nine Bells, choose Pit statement.",
         "Read the wages paid and the cash sent to the House."),
        ("back-from-town", "Back from town", 7, 1, "EXCHANGE", "The iron and glass roof of the Saint Orra Exchange",
         "You have filed two pieces of evidence in Bread on the Tally and bought Haulage I.",
         "Press Select. On Deed, choose Casebook & relics. Open Petitions, then choose Bread on the Tally.",
         "Choose Compare the debt books and read the location and fee."),
        ("a-second-mine", "A second mine", 9, 0, "ATLAS", "A survey map with roads, woods and settlements",
         "The House has $51. Nine Bells has five sacks of coal.",
         "Press Select. On Desk, choose Lease a second mine, then Find Red Abbey. Press A to open the road quote.",
         "Choose Set out and read Take the lease at Red Abbey. Check how much the lease costs."),
        ("the-widows-claim", "The widow’s claim", 13, 3, "PAPER", "An open book, a quill and an inkwell",
         "You are at Red Abbey. Bread on the Tally is ready for the last piece of evidence.",
         "Choose Regional map. Press Right twice and Down once to highlight Saint Orra. Press A, then choose Set out.",
         "Press Select. On Deed, choose Casebook & relics. Open Petitions, then choose Bread on the Tally. "
         "Sign Compare the debt books and choose Return to the file. Sign a verdict, then reset and try the other. "
         "Which group gains standing?"),
    )),
    ("further-afield", "Further afield", "Compare a turret upgrade, freight prices, patrol cover and a steward’s order.", (
        ("the-cavern-watch", "The cavern watch", 66, 3, "CAVE", "A dark gallery with a glimmer below the beams",
         "A staffed turret guards the shaft at depth 24.",
         "At Nine Bells, choose Take command. Press Right once, then move Down to depth 24.",
         "Wait for the next wave to clear. Open the turret’s INFO panel and read its HP."),
        ("glass-for-white-stair", "Glass for White Stair", 20, 0, "EXPRESS", "A steam train with its carriages at sunset",
         "You have three panes of Glass and can sell two locally or send two by rail.",
         "At the Exchange, choose Glass, then First to sell. Press Right to set the quantity to two.",
         "Read the price. Press B to leave the quote. Open Consignment Office and compare it with Eberl’s Express offer."),
        ("two-quiet-watches", "Two quiet watches", 16, 2, "CHAPEL", "Carved stone and lamps in an abbey chapel",
         "Miss Cato runs Red Abbey. A lamp rail and two patrol checks cover the pit.",
         "At Red Abbey, choose Mine sheet. Open Risk, then choose Compare chances and cover.",
         "Press B twice to return to Red Abbey. Choose Run one shift until Shift 19, then read the forecast again. Check how many patrol checks remain."),
        ("a-house-patent", "A House patent", 16, 1, "LAB", "Colourful bottles and instruments in the College",
         "Inez Shaw is Master of Works. Lamp Round requires Drainage I and Ventilation I.",
         "Press Select. On Staff, choose Company register, Inez Shaw, then Choose tactical kit.",
         "Open Study Ventilation I. Read its price and open Study Drainage to check the other price."),
    )),
    ("at-the-council", "At the Council", "Review the support and bond needed to take office.", (
        ("one-more-vote", "One more vote", 49, 0, "CROWN", "A crown and lamps in the Council chamber",
         "Two wards support you. Glassworks needs one more point of support to count.",
         "Press Select. On Deed, choose City Council, then Compare ward support.",
         "Choose Glassworks and read the price of Canvass. After canvassing, read the election bond before signing."),
    )),
)


def make_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO, help="Ono Sendai checkout")
    parser.add_argument("--rom", type=Path, required=True,
                        help="Verified undertaking.gbc alongside undertaking.noi and the linked Undertaking.html")
    parser.add_argument("--out", type=Path, required=True, help="Destination LESSONS.html")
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
    shift = f"Shift {turn}" + ("", "¼", "½", "¾")[quarter]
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
    if sha256(args.rom.read_bytes()).hexdigest() != EXPECTED_ROM:
        parser.error(f"Lessons require the illustrated playtest ROM {EXPECTED_ROM}")
    if sha256(symbols.read_bytes()).hexdigest() != EXPECTED_SYMBOLS:
        parser.error(f"Lessons require the linked symbol file {EXPECTED_SYMBOLS}")
    if sha256(player_file.read_bytes()).hexdigest() != EXPECTED_PLAYER:
        parser.error("Recreate the original linked Undertaking.html using the pack command in README.md.")
    identity, player, skyline = load_player(args.rom)
    for old, new in (
        ("Undertaking · Saved visit", "Undertaking · Lesson"),
        ('id="dialog-title">Visit journal', 'id="dialog-title">Lesson journal'),
        ("Visit journal and controls", "Lesson journal and controls"),
        ("Copy in this visit", "Copy in this lesson"),
        ("Export visit .sav", "Export lesson .sav"),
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
    provenance = {"rom_sha256": identity, "lessons": {}}
    for _, _, _, entries in CHAPTERS:
        for slug, title, shift, quarter, art, *_ in entries:
            data = (HERE / "checkpoints" / f"{slug}.sav").read_bytes()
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
    if provenance != MANIFEST:
        raise ValueError(
            "Rebuilt page or lesson metadata differs from the archive "
            f"(HTML SHA-256 {provenance['html_sha256']}). "
            "Check that the ROM is beside the original linked player and check the encoder versions in README.md."
        )
    args.out.write_bytes(html)
    args.out.with_suffix(".json").write_text(json.dumps(provenance, indent=2) + "\n", encoding="utf-8")
    print(f"{args.out.name} verified: {provenance['html_sha256']}")


if __name__ == "__main__":
    main()
