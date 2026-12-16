#!/usr/bin/env python3
"""Qualify a numbered Undertaking cartridge and player in a fresh scratch folder. Use the repo's Hours build."""

from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
POWER = HERE.parent / "undertaking-navigation"
ROOT = HERE.parents[1]
MINE = ROOT / "mine"
BUILD = MINE / "build/campaign-hours"
SAVE = HERE.parent / "undertaking-first-shift/lessons/checkpoints/four-ore-sold.sav"
TARGETS = [("early", "civic"), ("civic", "growth"), ("staff", "court")]
PROTECTION = ["shift-choose-three", "shift-cancel-three", "protect-shift-signature",
              "protect-journal-save", "protect-journal-save-chord"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def inspect_report(label, path, expected):
    data = json.loads(path.read_text())
    if data.get("rom_sha256") != expected:
        raise ValueError(f"{label} recorded a different ROM")
    for key in ("faults", "issues", "pending", "failures", "mismatches", "timing_or_display_exceptions"):
        if data.get(key):
            raise ValueError(f"{label} {key} = {str(data[key])[:250]}")
    if data.get("passed") is False or data.get("verdict") in ("fail", "failed"):
        raise ValueError(f"{label} did not pass")
    if label.startswith("sweep-"):
        assert data["states"] and data["forms"] and data["pending"] == 0
        assert not any(row["faults"] for row in data["forms"])
    if label == "witness":
        taps = data["timing"]["right_presses"]
        assert len(taps) == 75 and all(row["reached_work"] for row in taps)
    if label == "player":
        assert data["html_sha256"] == digest(path.parents[1] / "Undertaking.html")
        assert len(data["screens"]) >= 24 and not data["external_requests"] and not data["page_errors"]
    if label == "practice":
        assert data["verdict"] == "pass" and len(data["manifest"]) == 8
        assert data["html_sha256"] == digest(path.parents[1] / "Undertaking.html")
    if label == "cross":
        assert data["verdict"] == "pass" and data["captures"] == 22 and data["routes"]
        assert data["binjgb"]["player_sha256"] == digest(path.parents[1] / "Undertaking.html")
    return digest(path)


def jobs(out, chromium=None):
    rom = out / "undertaking.gbc"
    html = out / "Undertaking.html"
    py = [sys.executable, "-B"]
    tasks = {}

    def add(label, script, report="report.json", *flags):
        tasks[label] = (py + [(HERE if (HERE / script).is_file() else POWER) / script, "--rom", rom, "--out", out / label, *flags],
                        [out / label / report])

    for journal, fixture in TARGETS:
        for group, tool, check, args in [
                ("sweep", "sweep", journal, []),
                ("layout", "layout_probe", fixture, [])]:
            name = f"{group}-{check}"
            tasks[name] = (py + [HERE / f"audit/routes/{tool}.py", "--rom", rom,
                                 "--output", out / name, "--checkpoint", check,
                                 *args], [out / name / "report.json"])
    for group, offsets, cases in [("input", [2, 4, 8, 12, 18, 20, 24, 28, 36, 40, 46, 48, 60], []),
                                  ("sign", range(2, 43), PROTECTION)]:
        add(group, "audit/responsiveness/replay.py", "report.json", "--require-pass", "--offsets",
            *offsets, *(flag for case in cases for flag in ("--case", case)))
    add("title", "title/replay.py")
    for label, path in [
            ("story", "opening/story"), ("arrival", "opening/arrival"),
            ("keeper", "well/keeper"), ("station", "station"),
            ("machine", "context/pit"), ("places", "context/places"),
            ("stations", "context/stations"), ("patrol", "context/patrol"),
            ("case-travel", "well/travel"), ("rail-links", "station/links"),
            ("core", "context/core"), ("copy", "copy")]:
        add(label, f"{path}/replay.py")
    if "_hours_plan_receipt" in (out / "undertaking.noi").read_text():
        # Build 002 offers a patrol directly on the forecast. The signed
        # Build 001 comparison still exercises the former service detour.
        add("patrol", "../undertaking-stewards/navigation/patrol/replay.py")
    for label, path in [("well-map", "well/map"), ("clock", "clock")]:
        add(label, f"{path}/replay.py", "report.json", "--baseline", POWER / "release/undertaking.gbc")
    tasks["palette"] = (py + [HERE / "style/field/replay.py", "--rom", rom,
                              "--out", out / "palette.json"], [out / "palette.json"])
    add("diagrams", "audit/diagrams/replay.py")
    add("pacing", "warnings/pacing.py", "results.json", "--mine-source", MINE,
        "--suite", "all", "--strict")
    add("pictures", "audit/pictures/replay.py")
    add("early", "field/early-core.py", "observations.json")
    add("field", "field/input/replay.py", "observations.json", "--integrated")
    add("live", "field/input/replay.py", "observations.json", "--integrated", "--save", SAVE)
    add("meter", "meter/replay.py", "observations.json")
    add("economy", "cash/flows.py")
    add("crew", "cash/crew_guard.py")
    add("lease", "after/house/revisit/replay.py", "report.json", "--expect-fix")
    add("second-mine", "after/house/revisit/replay.py", "direct/report.json", "--expect-fix",
        "--only", "lease")
    add("lending", "cash/lease.py")
    add("status", "cash/status.py")
    add("bestiary", "otherworld/plates/replay.py")
    add("quay", "after/trade/bell/trace.py")
    add("response", "response/simulation/cartridge.py")
    add("discipline", "response/research/replay.py")
    add("first-training", "response/research/lesson.py")
    add("encounter", "response/integration/replay.py")
    add("audio", "response/audio/replay.py")
    add("film", "response/film/capture.py")
    add("natural", "response/film/natural.py")
    add("first-intrusion", "response/practice/replay.py")
    add("away", "response/away/replay.py")
    for label, path, report in [
            ("actors", "otherworld/actors", "actors.json"),
            ("poses", "response/animation", "results.json")]:
        tasks[label] = (py + [POWER / path / "replay.py", "--mine", MINE, "--out", out / label],
                        [out / label / report])
    add("speech", "voices/render/replay.py", "results.json", "--mine", MINE)
    for scale in (1, 3):
        for pair in (False, True):
            label = ("pair" if pair else "shift") + f"-{scale}x"
            tasks[label] = (py + [POWER / "voices/lines/natural.py", rom, out / label,
                                  "--scale", str(scale), "--pair" if pair else "--round-trip"],
                            [out / label / "calm-shift.json"])
    tasks["response-host"] = (py + [POWER / "response/host.py"], [])
    add("opening", "opening/replay.py", "opening.json")
    for test in ("journal", "warnings", "combined"):
        add(test, f"{test}/replay.py")
    for path, name in [("mine", "replay.json"), ("house", "controller.json"),
                       ("trade", "observed.json"), ("civic", "live/trace.json")]:
        add("after-" + path, f"after/{path}/replay.py", name)
    tasks["after-civic"][1].extend(out / "after-civic" / path / "trace.json"
                                   for path in ("nested", "objective", "remote"))
    tasks["witness"] = (py + [HERE / "audit/routes/witness.py", "--rom", rom, "--output",
                              out / "witness", "--scripted", "--tab-timing", "--rail-reversal"],
                        [out / "witness/witnesses.json"])
    tasks["camera"] = (py + [MINE / "campaign/camera_test.py", out / "camera"],
                       [out / "camera/qualification.json"])
    tasks["raster"] = (py + [POWER / "audit/raster/probe.py", out / "raster", "--check"],
                       [out / "raster/raster.json"])
    tasks["plant"] = (py + [POWER / "plant/replay.py", "--mine", MINE, "--out", out / "plant"],
                      [out / "plant/results.json"])
    tasks["reader"] = (py + [POWER / "audit/reader/replay.py", "--build", BUILD,
                              "--out", out / "reader"], [out / "reader/report.json"])
    for label in ("tech", "detours"):
        add(label, f"audit/{label}/replay.py")
    add("cross", "audit/cross-core/replay.py", "report.json", "--player", html)
    add("player", "player/smoke.py", "smoke.json", "--html", html,
        *(["--chromium", chromium] if chromium else []))
    add("practice", "player/practice.py", "report.json", "--html", html,
        *(["--chromium", chromium] if chromium else []))
    tasks["cash-host"] = (["sh", POWER / "cash/host.sh"], [])
    tasks["beasts-host"] = (["sh", HERE.parent / "undertaking-hours/beasts/run.sh"], [])
    tasks["zoom-host"] = (["make", "-C", MINE, "zoom-render-check"], [])
    return tasks


def stage(out):
    (out / "menu").mkdir(parents=True, exist_ok=True)
    for leaf in ("undertaking.gbc", "undertaking.noi", "link.json", "codex.json",
                 "face.h", "menu/reader.json"):
        src, dest = BUILD / leaf, out / leaf
        if dest.exists():
            if digest(src) != digest(dest):
                raise RuntimeError(f"Different build at {dest}. Start with a fresh output folder.")
        else:
            shutil.copyfile(src, dest)
    html = out / "Undertaking.html"
    if not html.exists():
        subprocess.run(["node", "house/pack.mjs", "--campaign", "--hours",
                        "--input", out / "undertaking.gbc", "--output", html],
                       cwd=MINE, check=True)
    link = json.loads((out / "link.json").read_text())
    assert link["rom_sha256"] == digest(out / "undertaking.gbc")
    assert link["symbols_sha256"] == digest(out / "undertaking.noi")
    assert link["verdict"] == "pass"
    return link


def main(argv=None, *, job_factory=jobs, inspect=inspect_report):
    if not __debug__:
        raise SystemExit("Enable assertions to run the cartridge checks.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="Fresh scratch folder outside mine/build")
    parser.add_argument("--jobs", type=int, default=4, choices=range(1, 9))
    parser.add_argument("--chromium", type=Path, help="Optional headless browser executable")
    parser.add_argument("--only", nargs="+", help="Run a subset of named checks")
    parser.add_argument("--except-for", nargs="+", default=[], help="Run named checks separately")
    parser.add_argument("--collect", action="store_true", help="Verify existing reports and run host checks")
    args = parser.parse_args(argv)
    out = args.out.resolve()
    if out == BUILD or BUILD in out.parents:
        parser.error("Keep the verification folder outside the game build.")
    link = stage(out)
    checks = job_factory(out, args.chromium)
    unknown = (set(args.only or []) | set(args.except_for)) - checks.keys()
    if unknown:
        parser.error("Unknown checks " + ", ".join(sorted(unknown)))
    wanted = [key for key in checks if (not args.only or key in args.only) and key not in args.except_for]
    if not wanted:
        parser.error("No checks selected.")
    env = dict(os.environ, UNDERTAKING_HOURS="1", PYTHONDONTWRITEBYTECODE="1",
               PYTHONPATH=os.pathsep.join(map(str, (MINE / "campaign", MINE / "tools/replay"))),
               VECLIB_MAXIMUM_THREADS="1", OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    env.pop("UNDERTAKING_TRIAL", None)
    (out / "logs").mkdir(exist_ok=True)

    def run(key):
        argv, reports = checks[key]
        logfile = out / "logs" / (key + ".log")
        if not args.collect or not reports:
            with logfile.open("w") as log:
                process = subprocess.run(list(map(str, argv)), cwd=ROOT, env=env, stdout=log,
                                         stderr=subprocess.STDOUT)
            if process.returncode:
                raise ValueError(logfile.read_text()[-760:])
        return {str(p.relative_to(out)): inspect(key, p, link["rom_sha256"])
                for p in reports} if reports else {str(logfile.relative_to(out)): digest(logfile)}

    results = {}
    failures = []
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        tasks = {pool.submit(run, key): key for key in wanted}
        for task in as_completed(tasks):
            key = tasks[task]
            try:
                results[key] = task.result()
                print("PASS", key, flush=True)
            except Exception as exc:
                failures.append(key)
                print("FAIL", key, repr(exc), flush=True)
    assert link["rom_sha256"] == digest(BUILD / "undertaking.gbc") == digest(out / "undertaking.gbc")
    assert link["symbols_sha256"] == digest(BUILD / "undertaking.noi") == digest(out / "undertaking.noi")
    if failures:
        raise SystemExit(f"{len(failures)} failed checks: {sorted(failures)}")
    if set(wanted) == checks.keys():
        assert (out / "first-intrusion/before-the-fungus.sav").read_bytes() == (
            out / "practice/Practice/06-Before-the-Fungus.sav").read_bytes()
        movie = json.loads((out / "natural/report.json").read_text())
        assert movie["source_save_sha256"] == digest(out / "first-intrusion/before-the-fungus.sav")
        assert movie["movie_sha256"] == digest(out / "natural/before-the-fungus.mp4")
        assert json.loads((out / "film/report.json").read_text())["gif_sha256"] == digest(
            out / "film/encounter.gif")
        manifest = dict(verdict="pass", rom_sha256=link["rom_sha256"], symbols_sha256=link["symbols_sha256"],
                        html_sha256=digest(out / "Undertaking.html"), pyboy=version("pyboy"),
                        checks={k: results[k] for k in sorted(results)})
        (out / "verification.json").write_text(json.dumps(manifest, indent=2) + "\n")
    print(f"{len(results)}/{len(checks)} suites verified for {link['rom_sha256']}")


if __name__ == "__main__":
    main()
