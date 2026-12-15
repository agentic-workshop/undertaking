#!/usr/bin/env python3
"""Pack the Hours field book and signed visits as one offline HTML file."""

from argparse import ArgumentParser
from base64 import b64decode, b64encode
from binascii import crc_hqx
from hashlib import sha256
from html import escape
import json
from pathlib import Path
import re
from struct import unpack

HERE = Path(__file__).resolve().parent


def require(condition, message):
    if not condition:
        raise ValueError(message)


def replace(text, old, new):
    require(text.count(old) == 1, f"Missing or ambiguous template text: {old[:72]}")
    return text.replace(old, new, 1)


def splice(text, start, stop, content):
    beginning = text.index(start)
    end = text.index(stop, beginning)
    return replace(text, text[beginning:end], content)


def encode(data):
    return b64encode(data).decode("ascii")


def script_json(data):
    # Inline script elements must never see a literal closing tag.
    return json.dumps(data, ensure_ascii=True).replace("<", "\\u003c")


def word(data, offset):
    return int.from_bytes(data[offset : offset + 2], "little")


def winning_slot(data):
    require(len(data) == 8192, "Expected an 8 KiB cartridge journal")
    slots = {}
    for offset in (0, 4096):
        header = data[offset + 4080 : offset + 4096]
        version, sequence, mate = header[2:5]
        size = word(header, 10)
        if (
            header[:2] != b"UT"
            or version not in (4, 5, 6, 7)
            or sequence ^ mate != 255
            or header[9] != 0x7C
            or not 0 < header[12] < 8
            or not 0 < size <= 4080
        ):
            continue
        body = data[offset : offset + size]
        crc = crc_hqx(header[7:13], crc_hqx(body, 0xFFFF) ^ sequence ^ (version if version > 4 else 0))
        if word(header, 5) == crc:
            slots[offset] = (sequence, version, word(header, 7), word(body, 0))
    require(slots, "No signed journal slot")
    distance = (slots[4096][0] - slots[0][0]) & 255 if len(slots) == 2 else 0
    return slots[4096] if 0 < distance < 128 else slots.get(0) or slots[4096]


def load_player(rom_path):
    data = rom_path.read_bytes()
    require(
        len(data) == 2 * 1024 * 1024
        and data[0x134:0x143].rstrip(b"\0") == b"UNDERTAKINGHRS"
        and data[0x143] == 0xC0
        and data[0x147:0x14A] == b"\x1b\x06\x02",
        "Expected a 2 MiB House of Hours cartridge with battery",
    )
    require(data[0x14D] == (-sum(data[0x134:0x14D]) - 25) & 255, "Incorrect ROM header checksum")
    require(
        int.from_bytes(data[0x14E:0x150], "big") == (sum(data) - sum(data[0x14E:0x150])) & 65535,
        "Incorrect ROM global checksum",
    )
    require(rom_path.with_suffix(".noi").is_file(), "Keep the linked symbol file next to the ROM")
    identity = sha256(data).hexdigest()
    player = rom_path.with_name("Undertaking.html").read_text(encoding="utf-8")
    copies = re.findall(r"const rom=decode\('([A-Za-z0-9+/=]+)'\)", player)
    require(
        len(copies) == 1 and b64decode(copies[0], validate=True) == data,
        "Undertaking.html embeds a different cartridge",
    )
    require(
        f'<meta name="rom-sha256" content="{identity}">' in player,
        "Undertaking.html identifies a different cartridge",
    )
    (skyline,) = re.findall(r'background:url\("data:image/png;base64,([A-Za-z0-9+/=]+)"\)', player)

    player = replace(
        player, "<title>Undertaking · House of Hours</title>", "<title>Undertaking · Saved visit</title>"
    )
    player = replace(player, 'id="dialog-title">Guide &amp; journal', 'id="dialog-title">Visit journal')
    player = replace(player, "<h3>House journal</h3>", "<h3>Copy in this visit</h3>")
    player = replace(
        player,
        'aria-label="Quick start, save files and controls" title="Quick start, save files and controls"',
        'aria-label="Visit journal and controls" title="Visit journal and controls"',
    )
    player = splice(
        player,
        '  <div class="file-actions">',
        "  <h3>First deed</h3>",
        (HERE / "visit-journal.html").read_text(encoding="utf-8"),
    )
    player = splice(player, "  <h3>First deed</h3>", "  <h3>House books and field work</h3>", "")
    player = splice(
        player,
        "  <h3>Read Codex</h3>",
        "  <h3>Keyboard</h3>",
        "  <h3>Read Codex</h3>\n"
        "  <p><strong>Up / Down</strong> move through rows and leaves. Use <strong>A</strong> to follow a link, "
        "<strong>B</strong> to retrace, <strong>Select</strong> for Contents and <strong>Start</strong> to exit.</p>\n",
    )
    player = replace(player, "const version=7, storageKey='undertaking.hours.journal.'+version;", "")
    player = replace(player, "(h[2]<4||h[2]>version)", "h[2]!==7")
    player = replace(player, "(h[2]===4?0:h[2])", "h[2]")
    player = splice(
        player,
        "// Opening a file is a trial.",
        "// Both normal playback",
        (HERE / "visit-journal.js").read_text(encoding="utf-8") + "\n",
    )
    player = splice(
        player,
        "  dialog.onclose=()=>{cancelImport();release()};",
        "  addEventListener('blur'",
        "  dialog.onclose=release;\n",
    )
    require(
        not re.search(r"\b(localStorage|sessionStorage|indexedDB)\b", player),
        "Visit player contains a persistent storage reference",
    )
    require(player.count("FIELD_BOOK_ENTRY") == 1, "Visit player must have exactly one initial journal")
    return identity, player, skyline


def read_visits(path, identity):
    metadata = json.loads(path.read_text(encoding="utf-8"))
    require(metadata["rom_sha256"] == identity, "The visit manifest is for a different cartridge")
    visits = metadata["visits"]
    require(isinstance(visits, list) and visits, "Add at least one saved visit")
    seen = set()
    for visit in visits:
        key = visit["id"]
        require(
            isinstance(key, str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key),
            "Use a lowercase hyphenated visit ID",
        )
        require(key not in seen, f"Repeated visit ID: {key}")
        seen.add(key)
        for field in ("title", "preceding", "choice", "route", "caption", "alt"):
            if field not in ("title", "preceding", "choice") and field not in visit:
                continue
            message = visit[field]
            require(isinstance(message, str) and message.strip(), f"{key} has no {field}")
        for field, maximum in (("shift", 65535), ("quarter", 3)):
            require(
                type(visit[field]) is int and 0 <= visit[field] <= maximum, f"{key} has an invalid {field}"
            )
        save = (path.parent / visit["save"]).read_bytes()
        _, version, shift, seed = winning_slot(save)
        require(
            version == 7 and shift == visit["shift"],
            f"{key} must contain a signed version 7 journal at shift {visit['shift']}",
        )
        screen = (path.parent / visit["image"]).read_bytes()
        require(
            len(screen) >= 24
            and screen[:16] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\x0dIHDR"
            and unpack(">II", screen[16:24]) == (160, 144),
            f"{key} needs a native 160 × 144 PNG",
        )
        yield dict(visit, seed=f"{seed:04X}", save=encode(save), image=encode(screen))


def render_visits(visits):
    tabs, panels = [], []
    for i, visit in enumerate(visits):
        key = visit["id"]
        selected = i == 0
        v = {k: escape(str(value), quote=True) for k, value in visit.items()}
        tabs.append(f'''
        <button type="button" id="tab-{key}" role="tab" aria-controls="visit-{key}"
          aria-selected="{str(selected).lower()}" tabindex="{0 if selected else -1}">
          <span class="visit-time">Shift {v["shift"]}</span>
          <span>{v["title"]}</span>
        </button>''')
        route = f'<p class="route">{v["route"]}</p>' if "route" in v else ""
        alt = v.get("alt", f"Cartridge LCD for {v['title']}")
        caption = v.get("caption", v["title"])
        panels.append(f'''
        <article id="visit-{key}" role="tabpanel" aria-labelledby="tab-{key}" tabindex="0"
          {"hidden" if not selected else ""}>
          <figure class="lcd">
            <img src="data:image/png;base64,{v["image"]}" width="160" height="144" alt="{alt}">
            <figcaption><span>Cartridge LCD</span>{caption}</figcaption>
          </figure>
          <div class="visit-story">
            <p class="visit-time">Deed {v["seed"]} · Shift {v["shift"]} · Quarter {v["quarter"]}</p>
            <h3>{v["title"]}</h3>
            <p>{v["preceding"]}</p>
            <p class="choice">{v["choice"]}</p>
            {route}
            <div class="visit-actions">
              <button class="button button-ink" type="button" data-play="{key}">Play this visit <span aria-hidden="true">→</span></button>
              <a class="save-link" href="data:application/octet-stream;base64,{v["save"]}"
                download="undertaking-{key}.sav" aria-label="Download .sav for {v["title"]}">Download .sav <span aria-hidden="true">↓</span></a>
            </div>
          </div>
        </article>''')
    return "".join(tabs), "".join(panels)


def render_sections(visits):
    """Match the cartridge's horizontal subjects and vertical reading lists."""
    groups = {}
    for visit in visits:
        group = visit.get("group", "Visits")
        require(isinstance(group, str) and group.strip(), "Give the subject a name")
        groups.setdefault(group, []).append(visit)
    subjects, pages = [], []
    for i, (group, entries) in enumerate(groups.items()):
        tabs, panels = render_visits(entries)
        subjects.append(f'''
          <button id="subject-{i}" type="button" role="tab"
            aria-selected="{str(i == 0).lower()}" aria-controls="chapter-{i}"
            tabindex="{0 if not i else -1}">{escape(group)}</button>''')
        pages.append(f'''
        <div id="chapter-{i}" class="dispatch" role="tabpanel" aria-labelledby="subject-{i}"
          {"" if not i else "hidden"}>
          <div class="visit-tabs" role="tablist" aria-orientation="vertical"
            aria-label="{escape(group)} visits">{tabs}</div>
          <div class="visit-leaves">{panels}</div>
        </div>''')
    return "".join(subjects), "".join(pages)


def trade_key():
    """Reproduce the cartridge's actual seven-pixel glyphs from its typeface."""
    source = (HERE.parents[2] / "mine/campaign/hours/marks.h").read_text(encoding="utf-8")
    face = source.split("mark_face[][7]={", 1)[1].split("};", 1)[0]
    glyphs = re.findall(r"\{([^}]+)\}", face)
    goods = re.findall(r'#define WARE_\w+\s+"\\[0-7]{3}([a-zA-Z]+)"', source)
    require(
        goods == ["Cinder", "Salt", "Ichor", "Glass", "Tonic", "Coil", "Seal"],
        "The warehouse has changed. Review the recipes and their glyphs.",
    )
    recipes = (
        ("Ore", "Glassworks needs Cinder and Salt. Keep another Cinder for the Coil at Engine Hall."),
        ("Ore", "Both Glassworks and Physic Row need Salt. To make a Seal from scratch, keep two Salt."),
        (
            "Ore",
            "Physic Row combines Ichor with Salt. Ore at drills counts the accessible seam. Ichor held counts the House supply.",
        ),
        ("Glassworks", "Cinder + Salt. Take the finished pane to Engine Hall or keep it for a case."),
        (
            "Physic Row",
            "Salt + Ichor. Seal Court wants Tonic, and so does Ash Chapel. Before swearing an oath, count what the climb will cost.",
        ),
        (
            "Engine Hall",
            "Glass + Cinder. First study Metallurgy I at the College. Keep one Coil for Seal Court.",
        ),
        (
            "Seal Court",
            "Coil + Tonic. Study Binding I. The Council checks for a Seal when you stand for office. You keep it for the mountain.",
        ),
    )
    buttons, descriptions = [], []
    for i, (name, (place, detail)) in enumerate(zip(goods, recipes)):
        rows = [int(value, 16) for value in glyphs[i].split(",")]
        require(len(rows) == 7 and all(v in range(256) for v in rows), "Malformed ware glyph")
        pixels = "".join(
            f"M{x} {y}h1v1h-1z" for y, bits in enumerate(rows) for x in range(8) if bits & (128 >> x)
        )
        buttons.append(f'''
          <button role="tab" id="ware-{i}" type="button" aria-controls="recipe-{i}"
            aria-selected="{str(i == 0).lower()}" tabindex="{0 if not i else -1}">
            <svg aria-hidden="true" width="24" height="21" viewBox="0 0 8 7" fill="currentColor"
              shape-rendering="crispEdges"><path d="{pixels}"/></svg>{name}</button>''')
        descriptions.append(f"""
          <div id="recipe-{i}" class="recipe" role="tabpanel" tabindex="0"
            aria-labelledby="ware-{i}" {"" if not i else "hidden"}>
            <strong>{place}</strong> · {detail}
          </div>""")
    return "".join(buttons), "".join(descriptions)


def build(rom, manifest, output):
    identity, player, skyline = load_player(rom)
    tabs, panels = render_sections(read_visits(manifest, identity))
    marks, recipes = trade_key()
    html = (HERE / "start.html").read_text(encoding="utf-8")
    for placeholder, data in (
        ("FIELD_BOOK_CSS", (HERE / "start.css").read_text(encoding="utf-8")),
        ("FIELD_BOOK_SKYLINE", skyline),
        ("FIELD_BOOK_SHA256", identity),
        ("FIELD_BOOK_SHORT_SHA", identity[:8]),
        ("FIELD_BOOK_TABS", tabs),
        ("FIELD_BOOK_PANELS", panels),
        ("FIELD_BOOK_MARKS", marks),
        ("FIELD_BOOK_RECIPES", recipes),
        ("FIELD_BOOK_PLAYER", script_json(player)),
        ("FIELD_BOOK_SCRIPT", (HERE / "start.js").read_text(encoding="utf-8")),
    ):
        html = replace(html, placeholder, data)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(html, encoding="utf-8")
    print(f"Packed {output} with House of Hours {identity[:8]}")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument(
        "--rom", required=True, type=Path, help="Linked Hours ROM beside Undertaking.html and .noi"
    )
    parser.add_argument(
        "--visits", required=True, type=Path, help="Visit manifest and paths relative to it"
    )
    parser.add_argument("--output", required=True, type=Path, help="Path to the generated START-HERE.html")
    args = parser.parse_args()
    try:
        build(args.rom, args.visits, args.output)
    except (ValueError, TypeError, KeyError, OSError) as error:
        parser.exit(1, f"Field book build failed: {error}\n")


if __name__ == "__main__":
    main()
