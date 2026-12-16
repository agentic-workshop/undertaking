#!/usr/bin/env python3
"""Bind the Clock Edition's offline player, guided visits and controller journal."""

from argparse import ArgumentParser
from collections import defaultdict
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / "acceptance/undertaking-first-shift/playtest"))
import rebind
rebind.load_helpers(ROOT)
sys.path.insert(0, str(HERE.parent / "journeys"))
from compare import compare as compare_campaign

archive, baseline, build, edition = rebind.archive, rebind.baseline, rebind.build, rebind.edition
require = build.require
replace = build.replace
PERSISTENT_STORAGE = re.compile(r"\b(?:localStorage|sessionStorage|indexedDB)\b")
VISIT_SANDBOX = "allow-scripts allow-downloads"


def isolated_visit(player, host):
    require(not PERSISTENT_STORAGE.search(player), "Visit player can reach persistent storage")
    require(host.count(f"setAttribute('sandbox', '{VISIT_SANDBOX}')") == 1,
            "Visit renderer must keep its iframe in an opaque origin")


def journal(player, files, traces, replay, report):
    identity = replay["rom_sha256"]
    labels = json.loads(edition.asset("route-labels.json"))
    features, sources = edition.records.load(ROOT)
    require(labels.keys() == traces.keys(), "Journey labels differ from the controller archive")
    references = defaultdict(list)
    for feature, entry in features.items():
        require(1 <= len(entry["routes"]) <= 5 and set(entry["routes"]) <= labels.keys(),
                f"Invalid journey references for {feature}")
        for name in entry["routes"]:
            references[name].append(feature)
    children = defaultdict(list)
    for name, trace in traces.items():
        children[trace["parent"]].append(name)
    require(children[None] == ["deed"], "The deed must start the journal")
    previews = {
        key: {"title": title, "route": route}
        for _, key, _, title, _, _, route, _, _ in edition.VISITS
    }
    require(len(previews) == 16 and previews.keys() <= labels.keys(), "Missing guided visits")

    def clock(name):
        state = traces[name]["final"]
        return state["shift"] * 4 + state["quarter"]

    images, books, routes = {}, {}, {}
    order = sorted(labels, key=lambda name: (clock(traces[name]["parent"] or "deed"), clock(name), name))
    for name in order:
        trace, label = traces[name], labels[name]
        require(label["frame"] in trace["captures"] and references[name],
                f"Missing preview or feature evidence in {name}")
        battery = trace["battery_sha256"]
        books[battery] = edition.encode(files[f"{name}/book.sav"])
        captures = edition.captures(name, trace, files, replay["routes"][name]["lcd"], images)
        routes[name] = dict(
            label, id=name, keys=trace["pad"], parent=trace["parent"],
            children=sorted(children[name], key=clock), captures=captures,
            pad=len(trace["pad"]), frames=trace["frames"], ending=trace["ending"],
            state={key: trace["final"][key] for key in
                   ("shift", "quarter", "cash", "debt", "extracted", "crafted", "clock")},
            book=battery, features=references[name], preview=previews.get(name),
        )
    counts = len(routes), sum(len(route["captures"]) for route in routes.values()), len(books)
    require(counts == (100, 1017, 67), f"Unexpected journal inventory {counts}")
    review = "acceptance/undertaking-hours/coverage/COMMISSION.md"
    proof = "acceptance/undertaking-shift-clock/playtest/journeys/README.md"
    for path in (review, proof):
        sources[path] = (ROOT / path).read_text(encoding="utf-8")
    data = dict(routes=routes, features=features, choices=edition.read_choices(routes),
                rom=identity, review=review, proof=proof, sources=sources)
    html = edition.asset("index.html")
    html = replace(html, "ROM 86c5c497  ·  Emulator playtest", f"ROM {identity[:8]}  ·  Clock Edition")
    js = edition.asset("player.js")
    js = replace(js, "the same inputs were replayed in Chromium",
                 "the same inputs were replayed in the bundled Binjgb WebAssembly engine")
    js = replace(js, "<h3>Explore the records</h3>",
                 "<p>The Clock Edition replays each chosen screen from the recorded inputs. "
                 f"The browser engine matched all {counts[1]:,} native screens and the signed "
                 f"cartridge records for all {counts[0]} journeys. "
                 f"All {report['matching_action_streams']} economic action sequences match the signed Hours edition.</p>"
                 "<h3>Explore the records</h3>")
    replay_player = edition.player_with_replay(player, edition.asset)
    isolated_visit(replay_player, js)
    for marker, value in (
        ("ROM", identity),
        ("CSS", edition.asset("style.css") + "\n" + (edition.ART / "reader.css").read_text(encoding="utf-8")),
        ("JS", js + "\n" + (edition.ART / "reader.js").read_text(encoding="utf-8")),
        ("DATA", edition.payload(data)),
        ("IMAGES", edition.payload(images)),
        ("PLAYER", edition.payload(replay_player)),
        ("BOOKS", edition.payload(books)),
    ):
        html = replace(html, "CHRONICLE_" + marker, value)
    require(not edition.records.HOST_PATH.search(html) and str(ROOT) not in html,
            "A workstation path entered the offline journal")
    return html.encode("utf-8")


def guide(html, visit_player, touch_player):
    isolated_visit(touch_player, html)
    html = replace(html, build.script_json(visit_player), build.script_json(touch_player))
    html = replace(html, "Experimental cartridge edition", "Clock Edition")
    html = replace(html, "Open the Cabinet. In the mine, open Mine Office.",
                   "Open the Cabinet. In the mine, open Mine Command.")
    html = replace(html, "Open the field guide and save menu.",
                   "Open the journal and save menu, or pause in the mine.")
    html = replace(html, "</style>", """
    .hero-links .book {color:var(--vellum);border-color:#d9bc8e;background:#1f1422ba}
    .hero-links .book:hover {background:#563245}
    .hero .journal-note {font-size:.86rem;margin:12px 0 0;color:#ffe7bd;max-width:45ch}
    @media (max-width:520px){.hero-links{gap:10px 16px}}
    </style>""")
    html = replace(html, '<a class="sample" href="#visit-depths">',
                   '<a class="button book" href="./JOURNAL.html">Playtest journal '
                   '<span aria-hidden="true">↗</span></a>\n          <a class="sample" href="#visit-depths">')
    html = replace(html, "        </div>\n      </div>\n    </div>\n  </header>",
                   '        </div>\n        <p class="journal-note">'
                   'The journal lets you play from a recorded screen. It reveals decisions and endings.</p>'
                   "\n      </div>\n    </div>\n  </header>")
    html = replace(html, "Four quarters make a shift.",
                   "The dial fills clockwise above the shift number. At the fourth quarter, "
                   "the bell advances the shift and later receipts can change the cash in hand.")
    html = replace(html, "Town business uses the same clock as mine work.",
                   "Town business uses the same clock as mine work. At a ward, open Canvass with "
                   "<strong>A</strong>. Read the unsigned offer and its price. Release <strong>A</strong>, "
                   "then press it again to sign, or press <strong>B</strong> to return to the ward. "
                   "At the summit, <strong>A</strong> commits the highlighted answer immediately.")
    html = replace(html, "Compare the freight fee, time and the patron offering the contract.",
                   "Compare the freight fee, time and the patron offering the contract. "
                   "The Express uses the patron's family stamp. Read the signed amount on the receipt "
                   "and check cash in hand after settlement.")
    return html.encode("utf-8")


def bind(linked, evidence, output):
    require(not output.exists() and not output.is_symlink(), "Choose a fresh output directory")
    report_path = output.with_name(output.name + "-binjgb.json")
    require(not report_path.exists() and not report_path.is_symlink(), "Choose a fresh Binjgb report path")
    rom = linked / baseline.ROM
    player_path = linked / baseline.PLAYER
    identity, visit_player, _ = build.load_player(rom)
    symbols = archive.digest((linked / baseline.SYMBOLS).read_bytes())
    files, index = archive.verify(evidence)
    require(index["rom_sha256"] == identity, "Controller evidence belongs to another cartridge")
    require(index["symbols_sha256"] == symbols, "Controller evidence belongs to different linked symbols")
    report = compare_campaign(baseline.MASTER, evidence)
    traces = {name: json.loads(files[f"{name}/trace.json"]) for name in index["stages"]}
    with TemporaryDirectory(dir=output.parent, prefix="clock-binding-") as temp:
        result = rebind.compare(files, traces, identity, player_path, Path(temp))
        with report_path.open("x", encoding="utf-8") as output_report:
            json.dump(result, output_report, indent=2)
            output_report.write("\n")
        require(result["verdict"] == "pass", f"Binjgb replay mismatch. See {report_path}")

        # The published packager verifies the ROM, licence, images, cold-boot
        # lineage and v7 winning slot before constructing each of the 16 visits.
        payload, actual = baseline.inputs(linked, evidence)
        require(actual == identity and sum(name.startswith("journals/") for name in payload) == 16,
                "Expected sixteen portable journals bound to the linked cartridge")
        controls = (edition.HERE / "touch/controls.js").read_text(encoding="utf-8")
        touch_player = replace(visit_player, "start().catch(failure);", controls + "\nstart().catch(failure);")
        payload["PLAY.html"] = guide(payload.pop(baseline.GUIDE).decode("utf-8"), visit_player, touch_player)
        payload["JOURNAL.html"] = journal(touch_player, files, traces, result, report)
        linked_player_digest = archive.digest(payload[baseline.PLAYER])
        campaign = replace(payload[baseline.PLAYER].decode("utf-8"),
                           "'undertaking.hours.journal.'+version",
                           f"'undertaking.hours.clock.{identity}.'+version")
        payload[baseline.PLAYER] = campaign.encode("utf-8")
        instructions = payload["START-HERE.txt"].decode("utf-8").split("\n\n", 1)[1]
        instructions = replace(instructions, "START-HERE.html", "PLAY.html")
        instructions = replace(instructions, "Keep both HTML files together.", "Keep all three HTML files together.")
        payload["START-HERE.txt"] = ("Undertaking · House of Hours\nClock Edition "
                                    f"{identity[:8]}\n\n{instructions}\n"
                                    "The Playtest journal includes later decisions and endings.\n").encode("utf-8")
        summary = dict(
            rom_sha256=identity, symbols_sha256=symbols, native_routes=index["stage_count"],
            native_captures=index["capture_count"], changed_screens=len(report["changed_images"]),
            changed_screen_text=len(report["changed_text"]), portable_saves=16,
            matching_action_streams=report["matching_action_streams"],
            native_valid_v7_slots=report["valid_v7_slots"], linked_player_sha256=linked_player_digest,
            standalone_player_sha256=archive.digest(payload[baseline.PLAYER]),
            controller_archive_sha256=report["clock_archive_sha256"],
            binjgb_screens=sum(len(row["lcd"]) for row in result["routes"].values()),
            binjgb_exact_sram=sum(row["exact_sram"] for row in result["routes"].values()),
            binjgb_adjusted=sum(shot["frame_offset"] != 0 for row in result["routes"].values()
                                for shot in row["lcd"].values()),
        )
        payload["REPLAY.json"] = (json.dumps(summary, indent=2) + "\n").encode()
        payload["SHA256SUMS"] = baseline.hashes(payload)
        staged = Path(temp) / "payload"
        for name, content in payload.items():
            target = staged / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
        staged.rename(output)
    print(json.dumps(summary, indent=2))


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--linked", type=Path, required=True, help="Directory containing the matching .gbc, .noi and HTML")
    parser.add_argument("--evidence", type=Path, required=True, help="Archive from the Clock Edition campaign runner")
    parser.add_argument("--out", type=Path, required=True, help="Fresh output directory under an existing parent")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with Python assertions enabled")
    try:
        bind(args.linked.resolve(), args.evidence.resolve(), args.out.absolute())
    except (OSError, ValueError, AssertionError, KeyError) as error:
        parser.exit(1, f"Clock Edition binding failed: {error}\n")


if __name__ == "__main__":
    main()
