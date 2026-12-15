"""Bind the field book and the interactive journal to the same v7 cartridge."""

import base64
import json
import sys
from collections import defaultdict
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
HOURS = HERE.parent
RELEASE = HOURS / "release"
ROOT = HOURS.parents[1]
ART = HERE / "journal"
CARTRIDGE = "86c5c497f01b946d5b39ee0e35de7b0fed2066b6bded3c5b54560a8a0689aae3"
BROWSER = "71b56932f1b325ea6c86606481a3f803f3f51d53dfed38e6a92b1b9e6424fc2a"
FIELD_BOOK = "fb0feca18e82eb5ce567a43963a4c38c276a7c8c89776c49b1107a45fb3fd243"

sys.path[:0] = [str(HOURS / "journeys"), str(HOURS / "fieldbook"), str(ART)]
import archive
import build
import records
from replay_player import player_with_replay
from visits import VISITS


def asset(name):
    return (ART / ("chronicle-" + name)).read_text(encoding="utf-8")


def checked_player():
    rom, player, _ = build.load_player(RELEASE / "undertaking.gbc")
    build.require(rom == CARTRIDGE, "Cartridge has changed")
    build.require(
        sha256((RELEASE / "Undertaking.html").read_bytes()).hexdigest() == BROWSER,
        "Browser campaign has changed",
    )
    controls = (HERE / "touch/controls.js").read_text(encoding="utf-8")
    updated = build.replace(
        player, "start().catch(failure);", controls + "\nstart().catch(failure);"
    )
    return player, updated


def make_guide(field_book_bytes: bytes) -> bytes:
    """Retain the signed visits, chapter order, marks and native player."""
    build.require(
        sha256(field_book_bytes).hexdigest() == FIELD_BOOK,
        "Unexpected earlier field book",
    )
    player, updated = checked_player()
    text = build.replace(
        field_book_bytes.decode(), build.script_json(player), build.script_json(updated)
    )
    text = build.replace(
        text,
        "Open the Cabinet. In the mine, open Mine Office.",
        "Open the Cabinet. In the mine, open Mine Command (the Mine Office).",
    )
    text = build.replace(
        text,
        "Open the field guide and save menu.",
        "Open the journal and save menu, or pause in the mine.",
    )
    text = build.replace(
        text,
        "</style>",
        """
    .hero-links .book {color:var(--vellum);border-color:#d9bc8e;background:#1f1422ba}
    .hero-links .book:hover {background:#563245}
    .hero .journal-note {font-size:.86rem;margin:12px 0 0;color:#ffe7bd;max-width:45ch}
    @media (max-width:520px){.hero-links{gap:10px 16px}}
    </style>""",
    )
    text = build.replace(
        text,
        '<a class="sample" href="#visit-depths">',
        """<a class="button book" href="./JOURNAL.html">Playtest journal <span aria-hidden="true">↗</span></a>
          <a class="sample" href="#visit-depths">""",
    )
    text = build.replace(
        text,
        "        </div>\n      </div>\n    </div>\n  </header>",
        """        </div>
        <p class="journal-note">The journal lets you play from a recorded screen. It reveals decisions and endings.</p>
      </div>
    </div>
  </header>""",
    )
    return text.encode()


def encode(data):
    return base64.b64encode(data).decode("ascii")


def payload(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")).replace(
        "<", r"\u003c"
    )


def captures(name, trace, files, eyes, images):
    """Attach each controller boundary to the measured browser display phase."""
    build.require(
        trace["hold_frames"] == 4 and all(len(p) == 2 for p in trace["pad"]),
        f"Unsupported pad envelope in {name}",
    )
    build.require(
        trace["captures"].keys() == eyes.keys(), f"Incomplete comparison for {name}"
    )
    frames = []
    for label, shot in trace["captures"].items():
        match = eyes[label]
        offset = match["frame_offset"]
        frame = shot["frame"]
        build.require(
            match["verdict"] == "match"
            and offset in (-1, 0, 1)
            and match["frame"] == frame,
            f"Unqualified screen {name}/{label}",
        )
        # Captures occur before input at this frame. One later LCD latch may
        # never send a button that would already commit the next choice.
        build.require(
            all(at + 4 <= frame + offset for at, key in trace["pad"] if at < frame),
            f"An input crosses the handoff at {name}/{label}",
        )
        digest = shot["sha256"]
        images.setdefault(digest, encode(files[f"{name}/{label}.png"]))
        frames.append(
            {
                "id": label,
                "png": digest,
                "frame": frame,
                "label": label.replace("-", " ").strip().capitalize(),
                "lines": shot.get("lines", []),
                "offset": offset,
            }
        )
    return sorted(frames, key=lambda item: item["frame"])


def routes_for(features, images, books):
    labels = json.loads(asset("route-labels.json"))
    files, index = archive.verify(HOURS / "journeys/journals.zip")
    parity = json.loads((HOURS / "qualification/player/parity11.json").read_bytes())
    build.require(
        parity["rom_sha256"] == index["rom_sha256"] == CARTRIDGE
        and parity["verdict"] == "pass",
        "Wrong journey archive or comparison",
    )
    build.require(
        labels.keys() == parity["routes"].keys() == set(index["stages"]),
        "Journey names do not agree",
    )
    references = defaultdict(list)
    for feature_id, feature in features.items():
        build.require(
            1 <= len(feature["routes"]) <= 5
            and set(feature["routes"]) <= labels.keys(),
            f"Check journey references for {feature_id}",
        )
        for route in feature["routes"]:
            references[route].append(feature_id)
    previews = {
        key: {"title": title, "route": route}
        for _, key, _, title, _, _, route, _, _ in VISITS
    }
    build.require(
        len(previews) == 16 and previews.keys() <= labels.keys(),
        "Missing guided visits",
    )
    traces = {n: json.loads(files[f"{n}/trace.json"]) for n in labels}
    children = defaultdict(list)
    for name, trace in traces.items():
        children[trace["parent"]].append(name)
    build.require(
        children[None] == ["deed"] and len(children) == 67,
        "Expected a deed and 66 parent journals",
    )

    def clock(key):
        state = traces[key]["final"]
        return state["shift"] * 4 + state["quarter"]

    ordered = sorted(
        labels, key=lambda n: (clock(traces[n]["parent"] or "deed"), clock(n), n)
    )
    routes = {}
    for name in ordered:
        trace, label = traces[name], labels[name]
        parent = trace["parent"]
        build.require(
            label["frame"] in trace["captures"] and references[name],
            f"Missing preview or feature reference in {name}",
        )
        expected = traces[parent]["battery_sha256"] if parent else None
        build.require(
            trace["source_sha256"] == expected, f"Wrong starting journal for {name}"
        )
        battery = trace["battery_sha256"]
        books[battery] = encode(files[f"{name}/book.sav"])
        routes[name] = {
            **label,
            "id": name,
            "keys": trace["pad"],
            "parent": parent,
            "children": sorted(children[name], key=clock),
            "captures": captures(
                name, trace, files, parity["routes"][name]["lcd"], images
            ),
            "pad": len(trace["pad"]),
            "frames": trace["frames"],
            "ending": trace["ending"],
            "state": {
                k: trace["final"][k]
                for k in (
                    "shift",
                    "quarter",
                    "cash",
                    "debt",
                    "extracted",
                    "crafted",
                    "clock",
                )
            },
            "book": battery,
            "features": references[name],
            "preview": previews.get(name),
        }
    total = sum(len(r["captures"]) for r in routes.values())
    adjusted = sum(abs(c["offset"]) for r in routes.values() for c in r["captures"])
    build.require(
        (len(routes), total, adjusted, len(books)) == (100, 1017, 5, 67),
        "The replay inventory has changed",
    )
    return routes


def read_choices(routes):
    choices = json.loads(asset("choices.json"))
    build.require(len(choices) == 11, "Expected eleven decisions")
    for choice in choices:
        build.require(
            choice["a"]["stage"] != choice["b"]["stage"], "Duplicate decision"
        )
        for option in (choice["a"], choice["b"]):
            route = routes[option["stage"]]
            frames = {c["id"] for c in route["captures"]}
            build.require(
                route["parent"] == choice["parent"]
                and {option["frame"], option["meet"]} <= frames,
                f"Check the decision in {choice['title']}",
            )
    return choices


def make_journal() -> bytes:
    _, player = checked_player()
    features, sources = records.load(ROOT)
    images, books = {}, {}
    routes = routes_for(features, images, books)
    review = "acceptance/undertaking-hours/coverage/COMMISSION.md"
    proof = "acceptance/undertaking-hours/qualification/README.md"
    for key in (review, proof):
        sources[key] = (ROOT / key).read_text(encoding="utf-8")
    content = {
        "routes": routes,
        "features": features,
        "choices": read_choices(routes),
        "rom": CARTRIDGE,
        "review": review,
        "proof": proof,
        "sources": sources,
    }
    html = asset("index.html")
    for marker, value in (
        ("ROM", CARTRIDGE),
        (
            "CSS",
            asset("style.css")
            + "\n"
            + (ART / "reader.css").read_text(encoding="utf-8"),
        ),
        (
            "JS",
            asset("player.js") + "\n" + (ART / "reader.js").read_text(encoding="utf-8"),
        ),
        ("DATA", payload(content)),
        ("IMAGES", payload(images)),
        ("PLAYER", payload(player_with_replay(player, asset))),
        ("BOOKS", payload(books)),
    ):
        html = build.replace(html, "CHRONICLE_" + marker, value)
    build.require(
        not records.HOST_PATH.search(html) and str(ROOT) not in html,
        "A workstation path entered the offline journal",
    )
    return html.encode()
