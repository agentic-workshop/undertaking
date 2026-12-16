#!/usr/bin/env python3
"""Bind a fresh local Undertaking visual playtest to its own controller evidence."""

import argparse
import base64
from collections import defaultdict
import importlib.util
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile

from PIL import Image

SCRATCH = Path(__file__).resolve().parent
TO_FIVE = bytes(i >> 3 for i in range(256))
OLD = "86c5c497"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def read_json(data):
    return json.loads(data)


def load_helpers(repo):
    global edition, archive, build, records, baseline
    hours = repo / "acceptance/undertaking-hours"
    sys.path.insert(0, str(hours / "companion"))
    import edition
    from edition import archive, build, records
    spec = importlib.util.spec_from_file_location("release_packager", hours / "release/kit.py")
    baseline = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(baseline)


def native_lcd(png):
    with Image.open(BytesIO(png)) as image:
        require(image.size == (160, 144), "Expected a native 160 × 144 recording")
        return archive.digest(image.convert("RGB").tobytes().translate(TO_FIVE))


def routes_and_references(evidence, identity, symbols):
    files, index = archive.verify(evidence)
    require(index["rom_sha256"] == identity, "Controller evidence belongs to another cartridge")
    require(index["symbols_sha256"] == symbols, "Controller evidence belongs to different linked symbols")
    historical, original_index = archive.verify(baseline.MASTER)
    require(index["stages"].keys() == original_index["stages"].keys(), "Journey names have changed")
    traces, images_changed, text_changed = {}, 0, 0
    for name in index["stages"]:
        route_path = f"{name}/trace.json"
        traces[name] = trace = read_json(files[route_path])
        original = read_json(historical[route_path])
        for key in ("final", "parent", "ending"):
            require(trace[key] == original[key], f"Gameplay field {key} changed in {name}")
        require(trace["captures"].keys() == original["captures"].keys(), f"Capture names changed in {name}")
        for label, shot in trace["captures"].items():
            old = original["captures"][label]
            require(shot.get("page") == old.get("page"), f"Recorded page changed at {name}/{label}")
            text_changed += shot.get("lines") != old.get("lines")
            images_changed += native_lcd(files[f"{name}/{label}.png"]) != native_lcd(historical[f"{name}/{label}.png"])
    return files, index, traces, images_changed, text_changed


def compare(files, traces, identity, player_path, directory):
    books, routes, expected = {}, [], {}
    html_hash = archive.digest(player_path.read_bytes())
    for name, trace in traces.items():
        parent = trace["parent"]
        if parent is not None and parent not in books:
            books[parent] = edition.encode(files[f"{parent}/book.sav"])
        require(trace["hold_frames"] == 4 and all(len(p) == 2 for p in trace["pad"]),
                f"Unsupported handover controller cadence in {name}")
        eyes, handover_only = {}, {}
        expected[name] = {}
        for label, shot in trace["captures"].items():
            frame = shot["frame"]
            eyes[label] = {
                offset: frame + offset for offset in (0, -1, 1)
                if 0 <= frame + offset <= trace["frames"]
                and all(at + 4 <= frame + offset for at, _ in trace["pad"] if at < frame)
                and not (offset == 1 and any(at == frame for at, _ in trace["pad"]))
            }
            if frame + 1 <= trace["frames"] and any(at == frame for at, _ in trace["pad"]):
                handover_only[label] = frame + 1
            expected[name][label] = native_lcd(files[f"{name}/{label}.png"])
        routes.append(dict(name=name, parent=parent, frames=trace["frames"], pad=trace["pad"],
                           eyes=eyes, handoverOnly=handover_only, expected=expected[name]))

    plan = directory / "plan.json"
    plan.write_text(json.dumps(dict(rom=identity, html=html_hash, routes=routes, books=books)))
    result = dict(engine="Binjgb WebAssembly in Node", rom_sha256=identity, html_sha256=html_hash, routes={})
    proc_args = ["node", str(SCRATCH / "replay.cjs"), str(player_path), str(plan)]
    with subprocess.Popen(proc_args, stdout=subprocess.PIPE, text=True) as process:
        route_iter = iter(routes)
        try:
            for line in process.stdout:
                if not line.startswith("BINJGB_RESULT "):
                    continue
                route = next(route_iter, None)
                require(route is not None, "Binjgb returned extra replay results")
                output = read_json(line.removeprefix("BINJGB_RESULT "))
                name = route["name"]
                require(output["route"] == name, f"Unexpected replay result for {name}")
                actual = output["comparisons"]
                lcd = {}
                for label, wanted in expected[name].items():
                    observed = {offset: actual.get(str(frame)) for offset, frame in route["eyes"][label].items()}
                    if label in output["handoverOnly"]:
                        observed[1] = output["handoverOnly"][label]
                    chosen = next((offset for offset, found in observed.items() if found == wanted), None)
                    lcd[label] = dict(frame=traces[name]["captures"][label]["frame"], rgb555_sha256=wanted,
                                      frame_offset=chosen, verdict="match" if chosen is not None else "mismatch")
                    if chosen is None:
                        lcd[label]["observed"] = observed
                native = files[f"{name}/book.sav"]
                actual_ram = base64.b64decode(output["finalRam"], validate=True)
                saved = base64.b64decode(output.get("saved", ""), validate=True)
                native_records = archive.journal_records(native, name)
                journal_ok = archive.journal_records(actual_ram, name) == native_records
                export_ok = bool(saved) and archive.journal_records(saved, name) == native_records
                passed = journal_ok and export_ok and all(eye["verdict"] == "match" for eye in lcd.values())
                result["routes"][name] = dict(lcd=lcd, cartridge_records_match=journal_ok, exported_records_match=export_ok,
                                              exact_sram=actual_ram == native, verdict="pass" if passed else "fail")
                print(f"{'PASS' if passed else 'FAIL'} Binjgb {name} ({len(lcd)} screens)", flush=True)
            require(process.wait() == 0, "Binjgb controller replay failed")
        finally:
            if process.poll() is None:
                process.terminate()
    require(result["routes"].keys() == traces.keys(), "Binjgb omitted route results")
    result["verdict"] = "pass" if all(row["verdict"] == "pass" for row in result["routes"].values()) else "fail"
    return result


def journal(repo, player, files, traces, comparison, identity, changed):
    labels = read_json(edition.asset("route-labels.json"))
    features, sources = records.load(repo)
    require(labels.keys() == traces.keys(), "Journey labels no longer match the replay")
    references = defaultdict(list)
    for feature, item in features.items():
        require(1 <= len(item["routes"]) <= 5 and set(item["routes"]) <= labels.keys(),
                f"Invalid journey references for {feature}")
        for name in item["routes"]:
            references[name].append(feature)
    children = defaultdict(list)
    for name, trace in traces.items():
        children[trace["parent"]].append(name)
    require(children[None] == ["deed"] and len(children) == 67, "Unexpected journal lineage")
    previews = {key: dict(title=title, route=route)
                for _, key, _, title, _, _, route, _, _ in edition.VISITS}
    require(len(previews) == 16 and previews.keys() <= labels.keys(), "Missing guided visits")

    def clock(name):
        return traces[name]["final"]["shift"] * 4 + traces[name]["final"]["quarter"]

    images, books, routes = {}, {}, {}
    ordered = sorted(labels, key=lambda n: (clock(traces[n]["parent"] or "deed"), clock(n), n))
    for name in ordered:
        trace, label = traces[name], labels[name]
        require(label["frame"] in trace["captures"] and references[name], f"Missing preview or evidence in {name}")
        battery = trace["battery_sha256"]
        books[battery] = edition.encode(files[f"{name}/book.sav"])
        shots = edition.captures(name, trace, files, comparison["routes"][name]["lcd"], images)
        routes[name] = dict(label, id=name, keys=trace["pad"], parent=trace["parent"],
                            children=sorted(children[name], key=clock), captures=shots,
                            pad=len(trace["pad"]), frames=trace["frames"], ending=trace["ending"],
                            state={key: trace["final"][key] for key in
                                   ("shift", "quarter", "cash", "debt", "extracted", "crafted", "clock")},
                            book=battery, features=references[name], preview=previews.get(name))
    require((len(routes), sum(len(r["captures"]) for r in routes.values()), len(books)) == (100, 1017, 67),
            "The replay inventory has changed")
    review = "acceptance/undertaking-hours/coverage/COMMISSION.md"
    proof = "acceptance/undertaking-hours/qualification/README.md"
    for path in (review, proof):
        sources[path] = (repo / path).read_text(encoding="utf-8")
    data = dict(routes=routes, features=features, choices=edition.read_choices(routes), rom=identity,
                review=review, proof=proof, sources=sources)
    html = edition.asset("index.html")
    html = build.replace(html, f"ROM {OLD}  ·  Emulator playtest",
                         f"ROM {identity[:8]}  ·  Local visual playtest")
    js = edition.asset("player.js")
    js = build.replace(js, "Cartridge checks ↗", "Historical cartridge checks ↗")
    js = build.replace(js, "<h3>Explore the records</h3>",
                       "<p>This local visual playtest was recorded again on the cartridge identified below. "
                       f"Binjgb matched all 1,017 live screens and all cartridge save records. {changed} native screens "
                       f"differ from the historical cartridge {OLD}. The original qualification records remain available.</p>"
                       "<h3>Explore the records</h3>")
    for marker, value in (
        ("ROM", identity),
        ("CSS", edition.asset("style.css") + "\n" + (edition.ART / "reader.css").read_text(encoding="utf-8")),
        ("JS", js + "\n" + (edition.ART / "reader.js").read_text(encoding="utf-8")),
        ("DATA", edition.payload(data)),
        ("IMAGES", edition.payload(images)),
        ("PLAYER", edition.payload(edition.player_with_replay(player, edition.asset))),
        ("BOOKS", edition.payload(books)),
    ):
        html = build.replace(html, "CHRONICLE_" + marker, value)
    require(not records.HOST_PATH.search(html) and str(repo) not in html,
            "A workstation path entered the offline journal")
    return html.encode()


def pack(repo, linked, evidence, out, guide_only):
    require(out.resolve().is_relative_to(SCRATCH), "Output must stay inside the scratch kit directory")
    require(not out.exists() and not out.is_symlink(), "Choose a fresh output directory")
    load_helpers(repo)
    rom = linked / baseline.ROM
    player_path = linked / baseline.PLAYER
    identity, visit_player, _ = build.load_player(rom)
    symbols = archive.digest((linked / baseline.SYMBOLS).read_bytes())
    files, index, traces, changed, changed_text = routes_and_references(evidence, identity, symbols)
    payload, expected = baseline.inputs(linked, evidence)
    require(expected == identity, "Cartridge identity changed during packaging")
    require(sum(name.startswith("journals/") for name in payload) == 16, "Missing portable journals")
    controls = (edition.HERE / "touch/controls.js").read_text(encoding="utf-8")
    touch_player = build.replace(visit_player, "start().catch(failure);", controls + "\nstart().catch(failure);")
    html = build.replace(payload.pop(baseline.GUIDE).decode(), build.script_json(visit_player),
                         build.script_json(touch_player))
    local_evidence = out.parent / (out.name + "-binjgb.json")
    summary = dict(rom_sha256=identity, symbols_sha256=symbols, changed_screens=changed,
                   native_routes=index["stage_count"], native_captures=index["capture_count"],
                   changed_screen_text=changed_text, portable_saves=16,
                   linked_player_sha256=archive.digest(payload[baseline.PLAYER]),
                   controller_archive_sha256=archive.digest(evidence.read_bytes()))
    if not guide_only:
        require(not local_evidence.exists() and not local_evidence.is_symlink(), "Replay report already exists")
        with tempfile.TemporaryDirectory() as temp:
            result = compare(files, traces, identity, player_path, Path(temp))
        with local_evidence.open("x", encoding="utf-8") as handle:
            json.dump(result, handle, indent=2)
        require(result["verdict"] == "pass", f"Binjgb replay mismatch. See {local_evidence}")
        summary.update(binjgb_screens=sum(len(r["lcd"]) for r in result["routes"].values()),
                       binjgb_exact_sram=sum(r["exact_sram"] for r in result["routes"].values()),
                       binjgb_adjusted=sum(abs(s["frame_offset"]) for r in result["routes"].values()
                                           for s in r["lcd"].values()))
        html = build.replace(
            html, "</style>",
            ".hero-links .book{color:var(--vellum);border-color:#d9bc8e;background:#1f1422ba}"
            ".hero-links .book:hover{background:#563245}"
            ".hero .journal-note{font-size:.86rem;margin:12px 0 0;color:#ffe7bd;max-width:45ch}\n"
            "</style>",
        )
        html = build.replace(
            html, '<a class="sample" href="#visit-depths">',
            '<a class="button book" href="./JOURNAL.html">Playtest journal <span aria-hidden="true">↗</span></a>\n'
            '          <a class="sample" href="#visit-depths">',
        )
        html = build.replace(
            html, "        </div>\n      </div>\n    </div>\n  </header>",
            '        </div>\n        <p class="journal-note">'
            'The journal lets you play from a recorded screen. It reveals decisions and endings.</p>\n'
            "      </div>\n    </div>\n  </header>",
        )
        payload["JOURNAL.html"] = journal(repo, touch_player, files, traces, result, identity, changed)
    payload["PLAY.html"] = html.encode()

    # Each candidate keeps its own browser house. The existing Import journal
    # workflow can open a copied .sav in the original way.
    if identity != edition.CARTRIDGE:
        campaign = payload[baseline.PLAYER].decode()
        campaign = build.replace(campaign, "'undertaking.hours.journal.'+version",
                                 "'undertaking.hours.visual." + identity + ".'+version")
        payload[baseline.PLAYER] = campaign.encode()
    summary["standalone_player_sha256"] = archive.digest(payload[baseline.PLAYER])

    original_start = payload["START-HERE.txt"].decode()
    instructions = original_start.replace("START-HERE.html", "PLAY.html")
    if not guide_only:
        instructions = instructions.replace("Keep both HTML files together.", "Keep all three HTML files together.")
    title = "Undertaking · House of Hours\nLocal visual playtest " + identity[:8]
    instructions = instructions[instructions.index("\n\n"):]
    instructions = title + instructions
    if not guide_only:
        instructions += "\nThe Playtest journal includes later decisions and endings.\n"
    instructions += ("\nThis local edition uses newly recorded cartridge captures and saves. "
                     "Physical Chromatic checks remain open.\n")
    payload["START-HERE.txt"] = instructions.encode()
    payload["REPLAY.json"] = (json.dumps(summary, indent=2) + "\n").encode()
    zip_name = f"Undertaking-Hours-Visual-{identity[:8]}.zip"
    packed_contents = dict(payload, SHA256SUMS=baseline.hashes(payload))
    payload[zip_name] = baseline.zip_content(packed_contents)
    payload["SHA256SUMS"] = baseline.hashes(payload)
    with tempfile.TemporaryDirectory(dir=out.parent) as stage:
        pending = Path(stage) / "kit"
        for path, content in payload.items():
            artifact = pending / path
            artifact.parent.mkdir(parents=True, exist_ok=True)
            artifact.write_bytes(content)
        with ZipFile(pending / zip_name) as bundle:
            require(sorted(bundle.namelist()) == sorted(packed_contents), "ZIP member list changed")
            for name, content in packed_contents.items():
                require(bundle.read(name) == content, f"ZIP content differs at {name}")
        for name, content in payload.items():
            require((pending / name).read_bytes() == content, f"Local content differs at {name}")
        pending.rename(out)
    print(json.dumps(summary, indent=2))
    print(out / zip_name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Ono Sendai source containing the historical release")
    parser.add_argument("--linked", type=Path, required=True, help="Folder with the ROM, linker symbols and packed player")
    parser.add_argument("--evidence", type=Path, required=True, help="ZIP created by the 100-route controller runner")
    parser.add_argument("--out", type=Path, required=True, help="Fresh output folder beneath this script")
    parser.add_argument("--guide-only", action="store_true", help="Bind PLAY and campaign without JOURNAL")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimizations to retain the upstream assertions")
    try:
        tempfile.tempdir = str(SCRATCH)
        pack(args.repo.resolve(), args.linked.resolve(), args.evidence.resolve(),
             args.out.absolute(), args.guide_only)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"Local kit refused: {exc}\n")


if __name__ == "__main__":
    main()
