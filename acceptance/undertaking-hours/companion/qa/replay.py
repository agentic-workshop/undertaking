"""Rebuild the journal, extract it and replay the offline checks in temporary profiles."""

import argparse
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
COMPANION = HERE.parent
HOURS = COMPANION.parent
ROOT = HOURS.parents[1]
RELEASE = HOURS / "release"


def browser_path(explicit):
    if explicit is not None:
        return explicit.resolve(strict=True)
    from playwright.sync_api import sync_playwright

    with sync_playwright() as browser:
        return Path(browser.chromium.executable_path).resolve(strict=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="A new scratch folder")
    parser.add_argument(
        "--chromium",
        type=Path,
        help="Local Chromium executable. Defaults to Playwright Chromium.",
    )
    parser.add_argument(
        "--workers",
        type=int,
        choices=range(1, 7),
        default=4,
        help="Maximum simultaneous browser profiles",
    )
    parser.add_argument(
        "--sample",
        action="store_true",
        help="Check selected replay boundaries and all interactive controls",
    )
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without -O so the test assertions are active.")
    chromium = browser_path(args.chromium)
    work = args.out.resolve()
    if work.exists() or args.out.is_symlink():
        parser.error("Choose a new directory for the recorded playtest.")
    work.mkdir(parents=True)
    package = work / "kit"
    game = work / "extracted"
    records = work / "records"
    env = {
        **os.environ,
        "CHROMIUM": str(chromium),
        "UTH": str(work),
        "JOURNAL": str(game / "JOURNAL.html"),
        "UNDERTAKING_HOURS": "1",
    }
    env.pop("UNDERTAKING_TRIAL", None)
    env.pop("PYTHONPATH", None)
    env.pop("PYTHONOPTIMIZE", None)

    def run(name, script, *arguments):
        log = work / (name + ".log")
        with log.open("x") as report:
            process = subprocess.run(
                [sys.executable, "-B", "-u", script, *map(str, arguments)],
                cwd=ROOT,
                env=env,
                stdout=report,
                stderr=subprocess.STDOUT,
                check=False,
            )
        if process.returncode:
            raise RuntimeError(f"{name} failed. See {log}.\n{log.read_text()[-1000:]}")
        print("Passed", name, flush=True)

    run("build", COMPANION / "kit.py", "--out", package)
    for member in package.iterdir():
        if member.read_bytes() != (RELEASE / member.name).read_bytes():
            raise ValueError(f"Rebuild changed {member.name}")
    (archive,) = package.glob("*.zip")
    # Extract only a fresh, verified archive built here from known release members.
    with ZipFile(archive) as z:
        if len(z.namelist()) != 24 or z.testzip():
            raise ValueError("The journal kit failed its inventory or CRC check")
        z.extractall(game)
    run(
        "restore",
        HOURS / "journeys/archive.py",
        "restore",
        HOURS / "journeys/journals.zip",
        records,
    )
    run("manifest", HOURS / "journeys/visits.py", records)
    # Run real-time input first to avoid timing the handheld tests under load.
    run("takeover", HERE / "check_takeover.py", "altered")
    jobs = [
        (
            "touch",
            COMPANION / "touch/check.py",
            "--chromium",
            chromium,
            "--before",
            RELEASE / "START-HERE.html",
            "--after",
            game / "PLAY.html",
            "--out",
            work / "touch",
        ),
        (
            "fieldbook",
            HOURS / "fieldbook/check.py",
            work / "fieldbook",
            "--html",
            game / "PLAY.html",
            "--rom",
            game / "undertaking.gbc",
            "--visits",
            records / "manifest.json",
            "--chromium",
            chromium,
        ),
        ("decisions", HERE / "check_decisions.py"),
        ("sources", HERE / "check_sources.py"),
        ("visits", HERE / "check_journals.py", "books", "--all"),
    ]
    for index in range(args.workers):
        command = (
            f"screens-{index}",
            HERE / "verify_frames.py",
            "sample" if args.sample else "every",
            "--count",
            args.workers,
            "--shard",
            index,
        )
        jobs.append((*command, "--smoke") if args.sample else command)
    failures = []
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        running = [pool.submit(run, *job) for job in jobs]
        for task in as_completed(running):
            try:
                task.result()
            except (RuntimeError, OSError) as exc:
                failures.append(str(exc))
    if failures:
        parser.exit(1, "\n".join(failures) + "\n")
    if args.sample:
        print(
            "Sample passed. Run without --sample to check all 1,017 recorded screens."
        )
    else:
        run("verification", HERE / "verify.py", "--run", work)
        print((work / "verification.log").read_text())


if __name__ == "__main__":
    main()
