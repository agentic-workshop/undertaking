#!/usr/bin/env python3
"""Run independent House of Hours cartridge replays against the linked build."""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
from importlib.metadata import PackageNotFoundError, version
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys


HERE = Path(__file__).resolve().parent
HOURS = HERE.parents[1]
ROOT = HERE.parents[3]
MINE = ROOT / "mine"
ROM = MINE / "build/campaign-hours/undertaking.gbc"

# The shared replay modules load symbols and generated headers from MINE.
SUITES = {
    "navigation": ("navigation/replay.py", "{out}"),
    "house": ("house/replay.py", "{out}"),
    "field": ("field/replay.py", "{out}"),
    "guide": ("guide/replay.py", "{out}", "--rom", "{rom}"),
    "sheets": ("sheets/replay.py", "{out}", "--rom", "{rom}"),
    "science": ("science/replay.py", "{out}", "--rom", "{rom}"),
    "glyphs": ("glyphs/replay.py", "{rom}", "--out", "{out}"),
    "mandates": ("mandates/replay.py", "{out}"),
    "survey_trials": ("survey_trials/replay.py", "{out}", "--rom", "{rom}"),
    "engineering": ("engineering/replay.py", "--rom", "{rom}", "--out", "{out}"),
    "music": ("music/cartridge.py", "{rom}", "{out}"),
    "memory": ("memory/audit.py", "--rom", "{rom}", "--lcc", "{lcc}", "--out", "{out}"),
    "actors": ("actors/replay.py", "--mine", "{mine}", "--rom", "{rom}", "--out", "{out}"),
    "machines": ("machines/replay.py", "--mine", "{mine}", "--out", "{out}"),
    "density": ("density/replay.py", "--mine", "{mine}", "--out", "{out}"),
    "beasts": ("beasts/controller.py", "--rom", "{rom}", "--out", "{out}"),
    "strata": ("strata/replay.py", "--rom", "{rom}", "--out", "{out}"),
    "crews": ("crews/replay.py", "--rom", "{rom}", "--out", "{out}"),
    "clock": ("clock/tickets.py", "{out}"),
    "opening": ("opening/replay.py", "{out}", "--rom", "{rom}"),
    "opening/recovery_links": ("opening/recovery_links.py", "{out}", "--rom", "{rom}"),
    "opening/focus": ("opening/focus/replay_focus.py", "{out}", "--rom", "{rom}"),
    "colliery": ("colliery/replay.py", "--rom", "{rom}", "--out", "{out}"),
    "last_bell": ("last_bell/replay.py", "{out}", "--rom", "{rom}"),
    "settlement": ("settlement/replay.py", "{out}", "--rom", "{rom}", "--require-corrected-receipts"),
    "operation": ("operation/replay.py", "--rom", "{rom}", "--out", "{out}"),
    "geology": ("geology/replay.py", "{out}"),
    "flow/reader": ("flow/reader/replay.py", "--mine", "{mine}", "--baseline", "{baseline}", "{out}"),
}


def run_suite(name, output, paths, environment):
    slug = name.replace("/", "-")
    directory = output / slug
    script, *arguments = SUITES[name]
    variables = dict(paths, out=directory)
    command = [sys.executable, "-B", str(HOURS / script)]
    command.extend(arg.format_map(variables) for arg in arguments)
    log = output / "logs" / f"{slug}.log"
    with log.open("w") as handle:
        handle.write(shlex.join(["env", "-u", "PYTHONOPTIMIZE", "UNDERTAKING_HOURS=1",
                                 "UNDERTAKING_TRIAL=0", *command]) + "\n\n")
        handle.flush()
        try:
            result = subprocess.run(command, cwd=ROOT, env=environment, stdout=handle,
                                    stderr=subprocess.STDOUT, check=False)
            exit_code = result.returncode
        except OSError as error:
            handle.write(f"{error}\n")
            exit_code = 1
    return dict(suite=name, verdict="pass" if exit_code == 0 else "fail", exit_code=exit_code,
                command=command, log=str(log.relative_to(output)), evidence=slug)


def linked_inputs(baseline):
    paths = (ROM, ROM.with_suffix(".noi"), ROM.with_suffix(".map"),
             ROM.with_name("undertaking-volatile.gbc"))
    inputs = {path.name: sha256(path.read_bytes()).hexdigest() for path in paths if path.is_file()}
    if baseline:
        inputs.update({f"baseline/{path.name}": sha256(path.read_bytes()).hexdigest()
                       for path in (baseline, baseline.with_suffix(".noi")) if path.is_file()})
    return inputs


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="print suite names and exit")
    parser.add_argument("--out", type=Path, help="new or empty evidence directory")
    parser.add_argument("--jobs", type=int, default=1, help="maximum parallel replays (default 1)")
    parser.add_argument("--baseline", type=Path, help="original Hours ROM with .noi for flow/reader")
    parser.add_argument("--lcc", type=Path, help="GBDK lcc for memory (default GBDK_HOME/bin/lcc or PATH)")
    parser.add_argument("suites", nargs="*", metavar="SUITE", help="suite names (default all available)")
    args = parser.parse_args()
    if args.list:
        print("\n".join(SUITES))
        return 0
    if not args.out or args.jobs < 1:
        parser.error("use --out with a new or empty directory and --jobs of at least 1")
    unknown = set(args.suites) - SUITES.keys()
    if unknown:
        parser.error(f"unknown suite(s): {', '.join(sorted(unknown))}. Run --list for available suites")

    selected = dict.fromkeys(args.suites or SUITES)
    skipped = {}
    baseline = args.baseline.resolve() if args.baseline else None
    if "flow/reader" in selected:
        if baseline is None and not args.suites:
            skipped["flow/reader"] = "requires --baseline"
        elif (not baseline or baseline == ROM or not baseline.is_file()
              or not baseline.with_suffix(".noi").is_file()):
            parser.error("flow/reader needs --baseline with a separate Hours ROM and its .noi sidecar")
    else:
        baseline = None

    lcc = args.lcc or (Path(os.environ["GBDK_HOME"]) / "bin/lcc" if os.environ.get("GBDK_HOME")
                       else shutil.which("lcc"))
    if "memory" in selected and (not lcc or not os.access(lcc, os.X_OK)):
        parser.error("memory needs an executable GBDK lcc. Set GBDK_HOME or pass --lcc")
    inputs = linked_inputs(baseline)
    required = {ROM.name, ROM.with_suffix(".noi").name}
    if "memory" in selected:
        required.update(("undertaking.map", "undertaking-volatile.gbc"))
    if required - inputs.keys():
        parser.error(f"missing build files in {ROM.parent}: {', '.join(sorted(required - inputs.keys()))}")
    if ROM.read_bytes()[0x134:0x143].rstrip(b"\0") != b"UNDERTAKINGHRS":
        parser.error(f"not a House of Hours ROM: {ROM}")
    if baseline and inputs[f"baseline/{baseline.name}"] == inputs[ROM.name]:
        parser.error("flow/reader needs a baseline ROM with different bytes from the candidate")
    try:
        pyboy = version("pyboy")
    except PackageNotFoundError:
        parser.error("use a Python environment with PyBoy installed")

    output = args.out.resolve()
    if output.exists() and (not output.is_dir() or any(output.iterdir())):
        parser.error(f"output directory already contains evidence: {output}")
    (output / "logs").mkdir(parents=True)
    paths = dict(mine=MINE, rom=ROM, lcc=Path(lcc).resolve() if lcc else None, baseline=baseline)
    environment = dict(os.environ, UNDERTAKING_HOURS="1", UNDERTAKING_TRIAL="0")
    environment.pop("PYTHONOPTIMIZE", None)
    print(f"House of Hours ROM {inputs[ROM.name]}\nEvidence {output}", flush=True)
    results = {name: dict(suite=name, verdict="skip", reason=reason) for name, reason in skipped.items()}
    for name, reason in skipped.items():
        print(f"SKIP {name} ({reason})", flush=True)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        pending = {pool.submit(run_suite, name, output, paths, environment): name
                   for name in selected if name not in skipped}
        for future in as_completed(pending):
            result = future.result()
            name = pending[future]
            results[name] = result
            print(f"{result['verdict'].upper()} {name} ({result['log']})", flush=True)

    unchanged = inputs == linked_inputs(baseline)
    summary = dict(rom=str(ROM), inputs_sha256=inputs, build_unchanged=unchanged,
                   cwd=str(ROOT), environment={"UNDERTAKING_HOURS": "1", "UNDERTAKING_TRIAL": "0"},
                   python=sys.version.split()[0], pyboy=pyboy,
                   suites=[results[name] for name in selected])
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    counts = {status: sum(row["verdict"] == status for row in results.values())
              for status in ("pass", "fail", "skip")}
    print("{pass} passed, {fail} failed, {skip} skipped".format_map(counts))
    if not unchanged:
        print("Build files changed during the run. Replay results cannot qualify one cartridge.", file=sys.stderr)
    return int(bool(counts["fail"]) or not unchanged)


if __name__ == "__main__":
    sys.exit(main())
