#!/usr/bin/env python3
"""Check every packaged save in the standalone offline Undertaking player."""

import argparse
from importlib.metadata import version
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

from playwright.sync_api import expect, sync_playwright

from verify_saves import (
    CAMPAIGN_EXPORT, HTML_FILES, battery_from_browser, digest, enter_game,
    export_game, import_game, rollback_backup, save_game,
)

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
SAVE_GROUPS = ("examples/coal", "examples/house", "journals", "lessons/checkpoints")
SAVE_COUNTS = (3, 7, 16, 10)


def kit_fingerprints(kit, expected):
    found = {}
    for group, count in zip(SAVE_GROUPS, SAVE_COUNTS, strict=True):
        saves = sorted((kit / group).glob("*.sav"))
        assert len(saves) == count, (group, len(saves), count)
        for save in saves:
            assert save.stat().st_size == 8192, save.name
            found[save.relative_to(kit).as_posix()] = digest(save.read_bytes())
    for name in sorted(HTML_FILES | {"undertaking.gbc", "undertaking.noi"}):
        found[name] = digest((kit / name).read_bytes())
    for name, actual in found.items():
        assert (kit / name).resolve() == kit / name, name
        assert actual == expected.get(name), (name, expected.get(name), actual)
    return found


def check_examples(page, kit, names, native_work):
    from check import capture_native, compare, winning_slot

    page.goto((kit / "Undertaking.html").as_uri())
    page.bring_to_front()
    page.wait_for_function("!!window.draw")
    assert battery_from_browser(page) is None
    starter = kit / "journals/undertaking-deed.sav"
    import_game(page, starter)
    enter_game(page, page)
    save_game(page, page)
    assert not page.evaluate("trial")
    live = battery_from_browser(page)
    backup = rollback_backup(page)
    assert live and live != starter.read_bytes()
    assert export_game(page, page, CAMPAIGN_EXPORT) == ("undertaking-hours.sav", live)

    results = {}
    rom = kit / "undertaking.gbc"
    for name in names:
        save = kit / name
        original = save.read_bytes()
        assert live != original, name
        _, save_version, shift, seed = winning_slot(original)
        assert save_version == 7, name

        import_game(page, save)
        assert battery_from_browser(page) == live and rollback_backup(page) == backup, name
        expect(page.locator("#save-status")).to_have_text(f"Open copy · Shift {shift}")
        assert export_game(page, page, CAMPAIGN_EXPORT) == ("undertaking-hours.sav", original), name

        with TemporaryDirectory(dir=native_work, prefix=f"{save.stem}-") as temporary:
            native = Path(temporary)
            trace, _, _ = capture_native(rom, {"shift": shift}, original, native)
            assert trace["hold_frames"] == 4 and [button for _, button in trace["pad"]] == ["a", "a"], name
            restored = trace["captures"]["restored"]
            matched = compare(page, native, dict(trace, captures={"restored": restored}))["restored"]

        assert matched["frame_offset"] == 0, (name, matched)
        assert page.evaluate("trial"), name
        assert battery_from_browser(page) == live and rollback_backup(page) == backup, name
        filename, exported = export_game(page, page, CAMPAIGN_EXPORT)
        assert filename == "undertaking-hours.sav" and exported == original, name

        page.reload()
        page.wait_for_function("!!window.draw")
        assert not page.evaluate("trial"), name
        assert battery_from_browser(page) == live and rollback_backup(page) == backup, name
        assert export_game(page, page, CAMPAIGN_EXPORT) == ("undertaking-hours.sav", live), name
        results[name] = {
            "save_sha256": digest(exported),
            "seed": f"{seed:04X}",
            "shift": shift,
            "cartridge_page": restored["page"],
            "cartridge_location": restored["where"],
            "cartridge_frame": restored["frame"],
            "resume_a_press_frames": [frame for frame, _ in trace["pad"]],
            "rgb555_sha256": matched["lcd_sha256"],
            "browser_frame_offset": matched["frame_offset"],
        }
        print(f"PASS {name} · shift {shift} · {restored['page']} · LCD {matched['frame_offset']:+d}", flush=True)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kit", required=True, type=Path, help="Extracted First Shift kit")
    parser.add_argument("--out", required=True, type=Path, help="New or empty evidence directory outside the kit")
    parser.add_argument("--chromium", required=True, type=Path, help="Playwright Chromium executable")
    args = parser.parse_args()
    kit, out, chromium = (path.resolve() for path in (args.kit, args.out, args.chromium))
    if not __debug__:
        parser.error("Run without Python optimization so verification assertions execute")
    if out.is_relative_to(kit) or (out.exists() and (not out.is_dir() or any(out.iterdir()))):
        parser.error("Use a new or empty output directory outside the extracted kit")
    if not chromium.is_file():
        parser.error("Chromium executable was not found")

    sys.path[:0] = [
        str(HERE.parent.parent / "release"),
        str(REPO / "acceptance/undertaking-hours/fieldbook"),
    ]
    from bundle import fingerprints
    from check import CLOCK

    expected = fingerprints()
    before = kit_fingerprints(kit, expected)
    names = [name for name in before if name.endswith(".sav")]
    out.mkdir(parents=True, exist_ok=True)
    flags = ["--disable-background-networking"]
    if sys.platform == "darwin":
        flags += ["--single-process", "--in-process-gpu", "--no-zygote"]
    requests, errors = [], []
    player_url = (kit / "Undertaking.html").as_uri()
    with TemporaryDirectory(dir=out, prefix="profile-") as profile, sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            profile, executable_path=str(chromium), headless=True, offline=True,
            accept_downloads=True, downloads_path=str(Path(profile) / "downloads"),
            viewport={"width": 1050, "height": 850}, args=flags,
        )
        try:
            context.add_init_script(CLOCK)
            context.route(re.compile(r"^https?://"), lambda route: route.abort())
            page = context.new_page()
            page.set_default_timeout(12000)
            page.on("pageerror", lambda error: errors.append(str(error)))

            def record_request(request):
                url = request.url
                if url != player_url and not url.startswith(("blob:", "data:", "about:")):
                    requests.append(url)

            page.on("request", record_request)
            results = check_examples(page, kit, names, Path(profile))
            assert not requests and not errors, (requests, errors)
        finally:
            context.close()

    assert not Path(profile).exists()
    assert kit_fingerprints(kit, expected) == before
    report = {
        "verdict": "pass",
        "kit_html_sha256": {name: before[name] for name in sorted(HTML_FILES)},
        "rom_sha256": before["undertaking.gbc"],
        "symbols_sha256": before["undertaking.noi"],
        "pyboy_version": version("pyboy"),
        "save_count": len(results),
        "groups": dict(zip(SAVE_GROUPS, SAVE_COUNTS, strict=True)),
        "each_save_opened_as_copy_via_file_chooser": True,
        "each_copy_exported_byte_for_byte_before_and_after_resume": True,
        "existing_campaign_preserved_after_each_reload": True,
        "cartridge_button_hold_frames": 4,
        "verified_kit_files_unchanged": True,
        "disposable_profile_removed": True,
        "external_requests": requests,
        "page_errors": errors,
        "saves": results,
    }
    with (out / "verified-examples.json").open("x", encoding="utf-8") as receipt:
        json.dump(report, receipt, indent=2)
        receipt.write("\n")


if __name__ == "__main__":
    main()
