#!/usr/bin/env python3
"""Replay House of Hours native controller traces in the packed offline player."""
from argparse import ArgumentParser
from base64 import b64decode, b64encode
import json
from pathlib import Path
import re
from shutil import which
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import Error as BrowserError, sync_playwright


sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "player"))
from browser import BACKUP, STORAGE, digest, get, lcd, open_file, signed_slots


ENDINGS = {"Warden", "Usurper", "Ascendant", "Empty Chair"}
PAD_KEYS = {"a", "b", "up", "down", "left", "right", "start", "select"}
AUDIO_PROBE = """
() => {
    window.pcm = {scheduled: 0, varying_left: 0, varying_right: 0, buffer_sample_rate: null};
    const start = AudioBufferSourceNode.prototype.start;
    AudioBufferSourceNode.prototype.start = function(...args) {
        const result = start.apply(this, args);
        if (this.buffer?.numberOfChannels === 2) {
            pcm.scheduled++;
            pcm.buffer_sample_rate = this.buffer.sampleRate;
            for (const [channel, counter] of ['varying_left', 'varying_right'].entries()) {
                const samples = this.buffer.getChannelData(channel);
                if (samples.some(value => value !== samples[0])) pcm[counter]++;
            }
        }
        return result;
    };
}
"""


def require(condition, message):
    if not condition:
        raise ValueError(message)


def rom_identity(rom, html):
    data = rom.read_bytes()
    require(len(data) == 2 * 1024 * 1024 and data[0x134:0x143].rstrip(b"\0") == b"UNDERTAKINGHRS"
            and data[0x143] == 0xc0 and data[0x147:0x14a] == b"\x1b\x06\x02",
            f"{rom} is not the 2 MiB House of Hours cartridge")
    page = html.read_bytes()
    embedded = re.search(rb"const rom=decode\('([A-Za-z0-9+/=]+)'\)", page)
    require(embedded and b64decode(embedded[1], validate=True) == data,
            f"{html} does not embed the selected ROM")
    return digest(data), digest(page)


def journal(data, label):
    if data is None:
        return {}
    require(len(data) == 8192, f"{label} must contain 8192 bytes")
    slots = {slot["start"]: slot for slot in signed_slots(data)}
    for start in (0, 4096):
        header = data[start+4080:start+4093]
        if header[:2] == b"UT":
            require(start in slots and slots[start]["version"] == 7,
                    f"{label} has an invalid v7 signature at {start}")
    return slots


def route_plan(root, selected, rom_hash, all_endings):
    paths = {p.parent.name: p for p in sorted(root.glob("*/trace.json"))}
    require(paths, f"No route directories in {root}")
    traces, books, order = {}, {}, []

    def visit(name, lineage):
        require(name in paths, f"Unknown route {name!r}")
        require(name not in lineage, f"Parent cycle in {' -> '.join((*lineage, name))}")
        if name in traces:
            return
        path = paths[name]
        trace = json.loads(path.read_text())
        require(trace["rom_sha256"] == rom_hash, f"{path} refers to a different ROM")
        parent = trace["parent"]
        require(parent is None or isinstance(parent, str), f"{path} has an invalid parent name")
        if parent is not None:
            visit(parent, (*lineage, name))
            require(journal(books[parent], parent), f"{name} needs a signed parent journal")
        if "source_sha256" in trace:
            require(trace["source_sha256"] == (digest(books[parent]) if parent is not None else None),
                    f"{path} was recorded from a different boot journal")
        book = path.with_name("book.sav").read_bytes()
        if "battery_sha256" in trace:
            require(trace["battery_sha256"] == digest(book), f"{path} has a different battery image")
        slots = journal(book, path.with_name("book.sav"))
        if "journal_records" in trace:
            recorded = [
                dict(number=start//4096, turn=slot["turn"],
                     size=int.from_bytes(book[start+4090:start+4092], "little"),
                     sha256=slot["record_sha256"], version=slot["version"])
                for start, slot in sorted(slots.items())
            ]
            require(trace["journal_records"] == recorded, f"{path} disagrees with book.sav")
        ending = trace.get("ending")
        if ending is not None:
            require(ending in ENDINGS and trace["captures"].get("ending", {}).get("page") == "END"
                    and trace["captures"].get("score", {}).get("page") == "SCORE",
                    f"{path} needs a known ending and native END and SCORE captures")
        traces[name], books[name] = trace, book
        order.append(name)

    for name in selected or paths:
        visit(name, ())
    requested = set(selected or paths)
    if all_endings:
        found = {traces[name].get("ending") for name in requested}
        require(ENDINGS <= found, f"Missing ending traces for {', '.join(sorted(ENDINGS - found))}")
    return [(name, traces[name], books[name], books.get(traces[name]["parent"]))
            for name in order if name in requested]


def verify_trace(trace, folder):
    require(type(trace["frames"]) is int and trace["frames"] > 0
            and type(trace["hold_frames"]) is int and trace["hold_frames"] > 0,
            f"{folder.name} has invalid duration")
    for at, key, *hold in trace["pad"]:
        require(type(at) is int and 0 <= at < trace["frames"] and key in PAD_KEYS
                and len(hold) <= 1 and all(type(frames) is int and frames > 0 for frames in hold),
                f"{folder.name} has an invalid pad event at frame {at}")
    require(trace["captures"], f"{folder.name} has no native captures")
    captures = {}
    for name, entry in trace["captures"].items():
        require(name == Path(name).name and 0 <= entry["frame"] <= trace["frames"],
                f"{folder.name} has an invalid capture {name!r}")
        png = (folder / f"{name}.png").read_bytes()
        require(digest(png) == entry["sha256"], f"{folder.name}/{name}.png changed after recording")
        captures[name] = lcd(png)
    return captures


def start_route(page, html, parent):
    encoded = b64encode(parent).decode("ascii") if parent is not None else None
    page.evaluate("""([current, backup, parent]) => {
        localStorage.removeItem(backup);
        if (parent === null) localStorage.removeItem(current);
        else localStorage.setItem(current, parent);
    }""", [STORAGE, BACKUP, encoded])
    page.reload()
    page.wait_for_function("!!window.draw")
    require(page.url == html.as_uri() and page.locator("#notice").text_content() == "",
            "The offline player failed to boot")
    require(get(page) == parent and get(page, BACKUP) is None
            and page.evaluate("Boolean(archive)") == (parent is not None),
            "The player did not open the expected start journal")
    page.evaluate(AUDIO_PROBE)
    page.locator("#sound").click()
    page.wait_for_function("audio?.state === 'running'")


def replay(page, trace, references, failures):
    probe_frames = {}
    for label, entry in trace["captures"].items():
        frame = entry["frame"]
        probe_frames[label] = {offset: frame + offset for offset in (0, -1, 1)
                               if 0 <= frame + offset <= trace["frames"]}
    eyes = {f"{label}@{offset}": {"frame": frame} for label, offsets in probe_frames.items()
            for offset, frame in offsets.items()}
    script = {key: trace[key] for key in ("pad", "hold_frames", "frames")}
    shots = page.evaluate("trace => replay(trace, trace.frames, true)", dict(script, captures=eyes))
    require(shots.keys() == eyes.keys(), "The browser omitted requested LCD frames")
    results = {}
    for label, expected in references.items():
        result = results[label] = dict(frame=trace["captures"][label]["frame"],
                                       rgb555_sha256=digest(expected))
        for offset in probe_frames[label]:
            png = b64decode(shots[f"{label}@{offset}"])
            if lcd(png) == expected:
                result.update(frame_offset=offset, verdict="match")
                break
        else:
            failures.mkdir(parents=True, exist_ok=True)
            png = b64decode(shots[f"{label}@0"])
            path = failures / f"{label}-browser.png"
            path.write_bytes(png)
            actual = lcd(png)
            pixels = sum(actual[i:i+3] != expected[i:i+3] for i in range(0, len(actual), 3))
            result.update(verdict="mismatch", differing_pixels=pixels,
                          browser_rgb555_sha256=digest(actual), browser_png=str(path))
    return results


def compare_journal(native, browser, parent):
    expected, actual = journal(native, "native book.sav"), journal(browser, "browser journal")
    if not expected:
        require(browser is None, "The browser stored a journal on an unsigned route")
        return dict(verdict="unsigned", matched_slots=0)
    require(expected == actual, f"Different signed records\n  Native {expected}\n  Browser {actual}")
    signed_bytes = 0
    for start in expected:
        header = slice(start+4080, start+4093)
        length = int.from_bytes(native[start+4090:start+4092], "little")
        body = slice(start, start+length)
        require(native[body] == browser[body] and native[header] == browser[header],
                f"Signed journal bytes differ at slot {start//4096}")
        signed_bytes += length+13
    return dict(verdict="match", matched_slots=len(expected), signed_bytes=signed_bytes,
                full_sram_byte_match=native == browser, native_sha256=digest(native),
                browser_sha256=digest(browser), records=list(actual.values()),
                sram_difference_bytes=sum(a != b for a, b in zip(native, browser)),
                updated=browser != parent)


def report(out, result):
    (out / "parity.json").write_text(json.dumps(result, indent=2) + "\n")


def qualify(args):
    rom = args.rom.resolve()
    html = rom.with_name("Undertaking.html")
    root, out = args.journeys.resolve(), args.out.resolve()
    rom_hash, html_hash = rom_identity(rom, html)
    plan = route_plan(root, args.select, rom_hash, args.all_endings)
    executable = args.chromium or which("chromium")
    if executable:
        executable = str(Path(executable).resolve(strict=True))
    out.mkdir(parents=True, exist_ok=True)
    result = dict(rom_sha256=rom_hash, html_sha256=html_hash, engine="Binjgb",
                  page_errors=[], external_requests=[], routes={}, verdict="incomplete")
    report(out, result)
    with TemporaryDirectory(prefix="undertaking-qualification-") as profile, sync_playwright() as pw:
        chrome_args = ["--disable-background-networking"]
        if sys.platform == "darwin":
            chrome_args += ["--single-process", "--in-process-gpu", "--no-zygote"]
        context = pw.chromium.launch_persistent_context(
            profile, executable_path=executable, headless=True, args=chrome_args,
            offline=True, viewport={"width": 1440, "height": 900},
        )
        try:
            context.route(re.compile(r"^(?!file:|blob:|data:)"), lambda route: route.abort())
            page = open_file(context, html, result)
            result["chromium"] = page.evaluate("navigator.userAgent")
            for name, trace, native, parent in plan:
                check = result["routes"][name] = dict(parent=trace["parent"], ending=trace.get("ending"),
                                                     frames=trace["frames"], inputs=len(trace["pad"]),
                                                     actions=len(trace["actions"]), verdict="fail")
                if parent is not None:
                    check["boot_journal_sha256"] = digest(parent)
                try:
                    references = verify_trace(trace, root / name)
                    start_route(page, html, parent)
                    check["lcd"] = replay(page, trace, references, out / "mismatches" / name)
                    audio = check["audio"] = page.evaluate(
                        "() => ({...pcm, state: audio.state, context_sample_rate: audio.sampleRate})"
                    )
                    check["journal"] = compare_journal(native, get(page), parent)
                    if (all(eye["verdict"] == "match" for eye in check["lcd"].values())
                            and audio["state"] == "running" and audio["varying_left"] > 0
                            and audio["varying_right"] > 0):
                        check["verdict"] = "pass"
                except (ValueError, AssertionError, BrowserError) as exc:
                    check["error"] = str(exc)
                finally:
                    report(out, result)
                    print(check["verdict"].upper(), name, len(check.get("lcd", {})), "captures",
                          check.get("error", ""), flush=True)
        finally:
            context.close()
    result["endings"] = sorted({route["ending"] for route in result["routes"].values()
                                if route["verdict"] == "pass" and route["ending"] is not None})
    routes = result["routes"].values()
    captures = [eye for route in routes for eye in route.get("lcd", {}).values()]
    result["totals"] = dict(
        boots=len(routes), frames=sum(route["frames"] for route in routes),
        inputs=sum(route["inputs"] for route in routes),
        same_frame=sum(eye.get("frame_offset") == 0 for eye in captures),
        adjacent_frame=sum(eye.get("frame_offset") in (-1, 1) for eye in captures),
        differing_frame=sum(eye["verdict"] == "mismatch" for eye in captures),
        signed_bytes=sum(route.get("journal", {}).get("signed_bytes", 0) for route in routes),
        exact_sram=sum(route.get("journal", {}).get("full_sram_byte_match", False) for route in routes),
    )
    passes = (not result["page_errors"] and not result["external_requests"]
              and all(route["verdict"] == "pass" for route in result["routes"].values()))
    result["verdict"] = "pass" if passes else "fail"
    report(out, result)
    return passes


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", required=True, type=Path, help="ROM alongside Undertaking.html")
    parser.add_argument("--journeys", required=True, type=Path, help="Parent of native journey directories")
    parser.add_argument("--out", required=True, type=Path, help="Scratch directory for the parity report")
    parser.add_argument("--chromium", help="Chromium executable or headless shell")
    parser.add_argument("--select", action="append", help="Route directory to replay. May be repeated.")
    parser.add_argument("--all-endings", action="store_true", help="Require all four named conclusions")
    try:
        return 0 if qualify(parser.parse_args()) else 1
    except (ValueError, OSError, KeyError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    sys.exit(main())
