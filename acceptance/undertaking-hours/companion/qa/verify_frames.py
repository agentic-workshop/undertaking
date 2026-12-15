"""Check journal seeks in disposable offline Chromium profiles."""

import fcntl
import json
import os
import re
import sys
from argparse import ArgumentParser
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
from time import monotonic

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

ROOT = Path.cwd()
ACCEPTANCE = ROOT / "acceptance/undertaking-hours"
JOURNAL = Path(os.environ.get("JOURNAL", ACCEPTANCE / "release/JOURNAL.html"))
sys.dont_write_bytecode = True
sys.path.insert(0, str(ACCEPTANCE / "fieldbook"))
from check import SENTINELS, STORAGE_PROBE
from player_test import lcd


def options():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("tag", help="Output directory suffix under UTH")
    parser.add_argument("--shard", type=int, default=0, help="Zero-based shard index")
    parser.add_argument("--count", type=int, default=1, help="Number of shards")
    parser.add_argument(
        "--smoke", action="store_true", help="Check representative captures"
    )
    parser.add_argument("--slug", help="Limit the run to a route or route/capture")
    parser.add_argument("--html", type=Path, default=JOURNAL)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", args.tag):
        parser.error("Use letters, digits, dots, underscores, or hyphens in the tag")
    if not 0 <= args.shard < args.count:
        parser.error("The shard index must be between zero and count minus one")
    return args


def digest(data):
    return sha256(data).hexdigest()


def choose_cases(page, parity, args):
    inventory = page.evaluate("""() => ({
        routes: Object.entries(routes).map(([route, r]) =>
            [route, r.captures.map(c => [c.id, c.frame])]),
        choice: [choices[0].a, choices[0].b].map(c => [c.stage, c.frame])
    })""")
    cases = [
        (route, name, index, frame)
        for route, captures in inventory["routes"]
        for index, (name, frame) in enumerate(captures)
    ]
    expected = {
        (route, name) for route, result in parity.items() for name in result["lcd"]
    }
    assert len(inventory["routes"]) == 100 and len(cases) == 1017
    assert {(route, name) for route, name, _, _ in cases} == expected
    if args.smoke:
        selected = {tuple(choice) for choice in inventory["choice"]}
        selected.update(
            (route, name)
            for route, name, _, _ in cases
            if parity[route]["lcd"][name]["frame_offset"]
        )
        selected.update(
            {
                ("deed", "title"),
                ("deed", "deed"),
                ("depths-check", "cavern-watch"),
                ("depths-check", "giant-repelled"),
                max(cases, key=lambda case: case[3])[:2],
            }
        )
        longest = max(parity, key=lambda route: parity[route]["frames"])
        selected.add(
            max(
                (case for case in cases if case[0] == longest), key=lambda case: case[3]
            )[:2]
        )
        assert selected <= expected, selected - expected
        cases = [case for case in cases if case[:2] in selected]
    if args.slug:
        cases = [case for case in cases if args.slug in (case[0], "/".join(case[:2]))]
        if not cases:
            raise ValueError(f"No selected captures for {args.slug}")
    return cases[args.shard :: args.count]


def load_results(log, journal_hash, checker_hash):
    log.seek(0)
    done = set()
    while line := log.readline():
        if not line.endswith("\n"):
            # A killed worker may leave a partial last record.
            log.seek(log.tell() - len(line.encode("utf-8")))
            log.truncate()
            break
        result = json.loads(line)
        if (
            result["journal_sha256"] == journal_hash
            and result["checker_sha256"] == checker_hash
        ):
            key = (result["slug"], result.get("png_sha256"))
            if result["verdict"] == "pass":
                done.add(key)
            else:
                done.discard(key)
    return done


def record(log, result):
    log.write(json.dumps(result, ensure_ascii=True) + "\n")
    log.flush()
    os.fsync(log.fileno())


def check_parent_storage(page):
    assert page.evaluate("window.storageTouches") == [], (
        "Parent accessed browser storage"
    )
    assert page.evaluate("testStorageSnapshot()") == SENTINELS, "Parent storage changed"


def seek(page, route, index, target, result, timeout):
    page.evaluate('([n,i])=>{open("journey",n);showFrame(i)}', [route, index])
    page.locator("#jump").click()
    iframe = page.locator("#game iframe")
    assert iframe.get_attribute("sandbox") == "allow-scripts allow-downloads", (
        "Unexpected iframe sandbox"
    )
    child = iframe.element_handle().content_frame()
    assert child is not None, "Seek iframe has no child document"
    state = child.wait_for_function(
        """() => {
            const state = document.querySelector('#approach')?.dataset.state;
            return state === 'ready' || state === 'error' ? state : false;
        }""",
        timeout=timeout,
    ).json_value()
    if state == "error":
        raise AssertionError(
            "Seek reported an error: " + child.locator("#approach").inner_text()
        )
    child.locator("#handover").wait_for(state="visible")
    png = child.locator("canvas").evaluate(
        "canvas => canvas.toDataURL('image/png').split(',')[1]"
    )
    actual_lcd = lcd(b64decode(png))
    result["actual_lcd_sha256"] = digest(actual_lcd)
    assert actual_lcd == target, "Canvas differs from the native LCD"
    assert child.evaluate("window.storageTouches") == [], (
        "Seek iframe accessed browser storage"
    )


def check_all(page, cases, work, parity, log, done, hashes, errors, network):
    failures = skipped = passed = 0
    check_parent_storage(page)
    assert not errors and not network, (errors, network)
    modal = page.locator("#session")
    iframe = page.locator("#game iframe")
    for route, name, index, frame in cases:
        slug = f"{route}/{name}"
        result = dict(hashes, slug=slug, route=route, capture=name, native_frame=frame)
        started = monotonic()
        problems = []
        try:
            native = (work / "records" / route / f"{name}.png").read_bytes()
            result["png_sha256"] = digest(native)
            if (slug, result["png_sha256"]) in done:
                skipped += 1
                continue
            reference = parity[route]["lcd"][name]
            target = lcd(native)
            result["expected_lcd_sha256"] = digest(target)
            result["frame_offset"] = reference["frame_offset"]
            assert frame == reference["frame"], (
                "Native frame differs from parity evidence"
            )
            assert result["expected_lcd_sha256"] == reference["rgb555_sha256"], (
                "Native LCD differs from parity evidence"
            )
            assert iframe.count() == 0, "Previous seek iframe still exists"
            seek(page, route, index, target, result, timeout=120000)
        except (PlaywrightError, AssertionError, KeyError, ValueError, OSError) as exc:
            problems.append(f"{type(exc).__name__}: {exc}")
        cleanup_ok = True
        try:
            if modal.evaluate("dialog => dialog.open"):
                page.locator("#session form button").click()
            iframe.wait_for(state="detached")
            check_parent_storage(page)
        except (PlaywrightError, AssertionError, KeyError, ValueError, OSError) as exc:
            problems.append(
                f"Closing or checking the seek: {type(exc).__name__}: {exc}"
            )
            cleanup_ok = False
        if errors or network:
            if errors:
                problems.append(f"Page errors: {errors}")
            if network:
                problems.append(f"Unexpected network requests: {network}")
            errors.clear()
            network.clear()
        result["elapsed_seconds"] = round(monotonic() - started, 3)
        result["verdict"] = "fail" if problems else "pass"
        if problems:
            result["errors"] = problems
            failures += 1
            print(f"FAIL {slug} | {' | '.join(problems)}", flush=True)
        else:
            passed += 1
        record(log, result)
        if not cleanup_ok:
            break
        if passed and passed % 25 == 0:
            print(f"{passed} passed, {skipped} resumed, {failures} failed", flush=True)
    print(
        f"{passed} passed, {skipped} resumed, {failures} failed out of {len(cases)} selected",
        flush=True,
    )
    return int(failures != 0)


def main():
    args = options()
    work = Path(os.environ["UTH"]).resolve()
    output = work / f"jump-{args.tag}"
    output.mkdir(exist_ok=True)
    log_path = output / f"shard-{args.shard}-of-{args.count}.jsonl"
    html = args.html.resolve()
    hashes = {
        "journal_sha256": digest(html.read_bytes()),
        "checker_sha256": digest(Path(__file__).read_bytes()),
    }
    parity = json.loads(
        (ACCEPTANCE / "qualification/player/parity11.json").read_text()
    )["routes"]
    with log_path.open("a+", encoding="utf-8") as log:
        fcntl.flock(log, fcntl.LOCK_EX | fcntl.LOCK_NB)
        done = load_results(
            log,
            journal_hash=hashes["journal_sha256"],
            checker_hash=hashes["checker_sha256"],
        )
        with TemporaryDirectory(dir=work) as profile, sync_playwright() as pw:
            context = pw.chromium.launch_persistent_context(
                profile,
                executable_path=os.environ["CHROMIUM"],
                headless=True,
                offline=True,
                viewport={"width": 1440, "height": 930},
                has_touch=True,
                args=[
                    "--single-process",
                    "--in-process-gpu",
                    "--no-zygote",
                    "--disable-background-networking",
                ],
            )
            try:
                context.add_init_script(
                    STORAGE_PROBE.replace("SENTINELS", json.dumps(SENTINELS))
                )
                context.route(
                    re.compile(r"^https?://"), lambda request: request.abort()
                )
                page = context.new_page()
                page.set_default_timeout(6000)
                errors, network = [], []
                page.on("pageerror", lambda exc: errors.append(str(exc)))

                def watch(req):
                    if not req.url.startswith(("file:", "blob:", "data:", "about:")):
                        network.append(req.url[:160])

                page.on("request", watch)
                page.goto(html.as_uri())
                page.bring_to_front()
                cases = choose_cases(page, parity, args)
                print(
                    f"Shard {args.shard}/{args.count} | {len(cases)} captures | {log_path}",
                    flush=True,
                )
                return check_all(
                    page, cases, work, parity, log, done, hashes, errors, network
                )
            finally:
                context.close()


if __name__ == "__main__":
    sys.exit(main())
