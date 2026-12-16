#!/usr/bin/env python3
"""Verify the actual local Worker and move a practice House between browser editions."""
from argparse import ArgumentParser
from base64 import b64encode, b64decode
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "site/scripts"), str(ROOT / "acceptance/undertaking-edition/player")]
from campaign_release import BUILD, ROM_SHA256, PLAYER_SHA256, campaign_assets
from smoke import CLOCK, FIXTURE, LEGACY_KEY, SAVE_KEY, Letterpress, Pilot, check_title, resume


def sha(data):
    return sha256(data).hexdigest()


def check_mine(api, target, entry):
    response = api.get(target + entry)
    assert response.ok, (entry, response.status)
    actual = urlsplit(response.url)
    assert actual.netloc == urlsplit(target).netloc, response.url
    folder = actual.path.rsplit("/", 1)[0]
    expected = entry.rsplit("/", 1)[0]
    assert folder in {expected, "/mine-player"}, (entry, actual.path)
    assert actual.path in {folder + "/play", folder + "/play.html"}, actual.path
    files = {}
    for item in ("current.gbc", "telemetry.json", "state-model.json", "js/binjgb.js", "js/binjgb.wasm"):
        result = api.get(target + folder + "/" + item)
        assert result.ok and result.body(), (folder, item, result.status)
        assert urlsplit(result.url).path == folder + "/" + item, result.url
        files[item] = result.body()
    telemetry = json.loads(files["telemetry.json"])
    model = json.loads(files["state-model.json"])
    assert telemetry["rom_sha256"] == sha(files["current.gbc"]) != ROM_SHA256
    assert telemetry["rom_bytes"] == len(files["current.gbc"])
    assert telemetry["model_sha256"] == sha(files["state-model.json"])
    assert telemetry["fsm_sha256"] == model["definition_sha256"]
    assert files["js/binjgb.wasm"][:4] == b"\x00asm"
    return dict(source="bundled" if folder == "/mine-player" else "versioned",
                rom_sha256=telemetry["rom_sha256"], model_sha256=telemetry["model_sha256"])


def inspect_http(api, target, report, source):
    pages = campaign_assets(ROOT)
    paths = report["assets"] = {}
    for key, data in pages.items():
        response = api.get(target + "/" + key)
        assert response.ok, (key, response.status)
        if key == "build.json":
            metadata = json.loads(data)
            metadata["source_sha"] = source
            assert response.json() == metadata, response.json()
        else:
            assert response.body() == data, key
        paths[key] = sha(response.body())
    for route in ("/", "/play", "/play.html", "/?mode=check"):
        response = api.get(target + route)
        assert response.ok and sha(response.body()) == PLAYER_SHA256, route
        if "?" in route:
            assert urlsplit(response.url).query == "mode=check", response.url
    assert sha(api.get(target + "/guide.pdf").body()) == paths["guide.pdf"]
    assert sha(api.get(target + "/journeys").body()) == paths["journeys.html"]
    assert sha(api.get(target + "/atlas").body()) == paths["atlas.html"]
    report["mine_fallback"] = check_mine(api, target, "/mine-player/play.html")
    response = api.get(target + "/mine?view=check", max_redirects=0)
    assert response.status == 307 and "no-store" in response.headers["cache-control"]
    path = response.headers["location"]
    assert re.fullmatch(r"/(?:releases/[0-9a-f]{40}|mine-player)/play.html\?view=check", path), path
    report["mine_target"] = check_mine(api, target, path)
    if path.startswith("/releases/") and report["mine_target"]["source"] == "versioned":
        report["asset_commit"] = path.split("/")[2]
    assert api.get(target + "/releases/invalid/play.html").status == 404
    assert api.get(target + "/releases/" + "0" * 40 + "/invalid-name.exe").status == 404


def migrate(page, target, out, face, report):
    original = FIXTURE.read_bytes()
    assert len(original) == 8192
    prior = {LEGACY_KEY: b64encode(original).decode(), LEGACY_KEY + ".previous": b64encode(original).decode()}
    old = target + "/playtests/undertaking-7ff2f4da.html"
    page.goto(old)
    # This browser profile is created for the test. No real player storage is opened.
    page.evaluate("data => Object.entries(data).forEach(([k, v]) => localStorage.setItem(k,v))", prior)
    page.reload()
    pilot = Pilot(page, out, Letterpress(face), report)
    pilot.boot()
    check_title(pilot, "old-title", "Build 001")
    pilot.open_guide()
    with page.expect_download() as export:
        pilot.control("export").click()
    exported = Path(export.value.path())
    assert exported.read_bytes() == original
    report["exported_save_sha256"] = sha(original)
    page.goto(target + "/play")
    pilot.boot()
    check_title(pilot, "new-title", f"Build {BUILD}")
    expect(page.locator("meta[name=rom-sha256]")).to_have_attribute("content", ROM_SHA256)
    assert pilot.storage() == prior
    page.locator("main").screenshot(path=out / "player.png")
    pilot.open_guide()
    help_text = page.locator("dialog")
    expect(help_text).to_contain_text("Safer mining")
    expect(help_text).to_contain_text("Hire patrol $12")
    expect(help_text).to_contain_text("The family repays you automatically")
    expect(pilot.control("save-status")).to_have_text("No saved shift yet")
    pilot.choose_file(exported)
    pilot.control("replace").click()
    expect(help_text).to_be_hidden()
    pilot.advance(200)
    assert pilot.storage() == prior
    resume(pilot, "resume-copy")
    assert pilot.storage() == prior
    pilot.keyboard_activate(page.get_by_role("button", name="Start", exact=True))
    pilot.advance(80)
    pilot.snap("journal", "Save to cartridge")
    pilot.key("z", settle=150)
    pilot.snap("saved", "SIGNED AND SEALED")
    stored = pilot.storage()
    assert {k: v for k, v in stored.items() if k != SAVE_KEY} == prior
    newer = b64decode(stored[SAVE_KEY], validate=True)
    assert len(newer) == 8192 and original != newer
    page.reload()
    pilot.boot()
    expect(pilot.control("save-status")).to_have_text("Saved at shift 16")
    resume(pilot, "resume-saved")
    page.goto(old)
    pilot.boot()
    assert pilot.storage() == stored
    pilot.open_guide()
    with page.expect_download() as after:
        pilot.control("export").click()
    assert Path(after.value.path()).read_bytes() == original
    report.update(build001_unchanged=True, import_does_not_save=True, save_reloaded=True,
                  build002_save_sha256=sha(newer), shift=16)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--origin", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--source", help="Expected GitHub source on the staged Worker")
    parser.add_argument("--face", type=Path, default=ROOT / "mine/build/campaign-hours/face.h")
    parser.add_argument("--chromium", type=Path)
    args = parser.parse_args()
    if not __debug__ or not re.fullmatch(r"http://(?:127\.0\.0\.1|localhost):\d+", args.origin):
        parser.error("Use a local Worker and enable Python assertions")
    args.out.mkdir(parents=True, exist_ok=True)
    report = dict(build=BUILD, rom_sha256=ROM_SHA256, source_sha=args.source, screens={},
                  verdict="fail", page_errors=[], external_requests=[])
    with sync_playwright() as runner:
        browser = runner.chromium.launch(executable_path=args.chromium,
            args=["--disable-background-networking", "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1"])
        try:
            context = browser.new_context(accept_downloads=True, service_workers="block")
            context.add_init_script(CLOCK)
            inspect_http(context.request, args.origin, report, args.source)
            page = context.new_page()
            page.on("pageerror", lambda e: report["page_errors"].append(str(e)))
            page.on("request", lambda r: report["external_requests"].append(r.url)
                    if r.url.startswith(("https:", "http:")) and not r.url.startswith(args.origin + "/") else None)
            migrate(page, args.origin, args.out, args.face, report)
            assert not report["page_errors"] and not report["external_requests"]
            report.update(verdict="pass", chromium=browser.version)
            print("PASS Build 002 Worker, release bytes, mine routes and Build 001 save transfer")
        finally:
            browser.close()
            (args.out / "verification.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
