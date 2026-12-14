#!/usr/bin/env python3
"""Build each native economic probe from sources, keeping all objects private."""
from argparse import ArgumentParser
from pathlib import Path
from tempfile import TemporaryDirectory
from hashlib import sha256
import json
import os
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TRIALS = HERE.parent
ROOT = TRIALS.parents[1]
BUILD = ROOT / "mine/build/campaign-trial"


def run(folder):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1", UNDERTAKING_TRIAL="1")
    checks = {}

    def command(key, *args):
        output = subprocess.run(args, env=env, cwd=ROOT, stdout=subprocess.PIPE,
                                stderr=subprocess.STDOUT, text=True)
        if output.returncode:
            raise RuntimeError(key + "\n" + output.stdout[-3000:])
        lines = [line for line in output.stdout.splitlines()
                 if line.startswith(("PASS ", "Journal v", "Trial ROMs "))]
        if not lines:
            raise AssertionError((key,output.stdout[-800:]))
        checks[key] = lines
        print("PASS", key, len(lines), "checks", flush=True)

    def make(key, include, target):
        command(key, "make", "-s", "-j2", "-C", "mine", "-f", "Makefile", "-f",
                TRIALS / key / include, "COUT=" + str(folder), "TRIAL_TMP=" + str(folder), target)

    command("market", sys.executable, "-B", TRIALS / "market/run.py")
    command("estate", "sh", TRIALS / "estate/check.sh")
    make("chapel", "chapel.mk", "campaign-chapel-trial-test")
    make("seams", "seams.mk", "campaign-seams")
    make("steward", "checks.mk", "campaign-steward-checks")
    command("journal", "sh", TRIALS / "journal/host.sh", folder)
    command("power", sys.executable, "-B", TRIALS / "journal/native.py",
            "--rom", BUILD / "undertaking.gbc", "--volatile", BUILD / "undertaking-volatile.gbc",
            "--fixtures", folder)
    command("layout", BUILD / "layout")
    assert any("32 charters" in row for row in checks["layout"])
    assert len(checks["estate"]) == 3 and len(checks["chapel"]) == 2
    return dict(rom=sha256((BUILD/"undertaking.gbc").read_bytes()).hexdigest(), checks=checks)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    assert __debug__
    with TemporaryDirectory(prefix="undertaking-probes-") as tmp:
        passed = run(Path(tmp))
    path = HERE / "host.json"
    if args.write:
        path.write_text(json.dumps(passed, indent=2) + "\n")
    else:
        assert json.loads(path.read_text()) == passed, "Probe verdicts changed"
