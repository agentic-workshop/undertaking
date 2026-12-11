#!/usr/bin/env python3
"""Archive a passing, source-bound host coverage run and its negative checks."""

import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

from verify import REQUIRED_CHECKS, source_hashes

MINE = Path(__file__).resolve().parents[2]
PROJECT = MINE.parent
DEFAULT = PROJECT / "acceptance/undertaking-opening/coverage"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def archive(destination):
    source = MINE / "build/coverage"
    checks = MINE / "build/coverage-checks"
    if destination.exists():
        raise ValueError(f"archive already exists: {destination}")
    gate = json.loads((source / "gate.json").read_text())
    if not gate.get("passed"):
        raise ValueError("coverage gate did not pass")
    inputs = json.loads((source / "inputs.json").read_text())["sha256"]
    changed = [name for name, expected in inputs.items()
               if not (MINE / name).is_file() or digest(MINE / name) != expected]
    if changed:
        raise ValueError(f"coverage inputs changed since run: {changed}")
    programs = json.loads((source / "executables.json").read_text())
    expected_programs = sorted(path.relative_to(MINE).as_posix()
                               for path in (MINE / "tests").rglob("*_test.c"))
    if sorted(record["source"] for record in programs.values()) != expected_programs:
        raise ValueError("coverage executables differ from the complete host suite")
    for name, record in programs.items():
        binary = source / "executables" / name
        if digest(binary) != record["executable_sha256"]:
            raise ValueError(f"coverage executable changed since run: {name}")
    results = json.loads((checks / "results.json").read_text())
    if not REQUIRED_CHECKS.issubset(results):
        raise ValueError("negative checks are incomplete")
    verified = results.get("input_sha256", {})
    if not verified or verified != source_hashes():
        raise ValueError("negative-check inputs changed since verification")
    if any(verified.get(name) != expected for name, expected in inputs.items()
           if name in verified):
        raise ValueError("coverage and negative checks used different inputs")
    destination.mkdir(parents=True)
    try:
        for path in source.iterdir():
            if path.name in {"objects", "executables"}:
                continue
            if path.is_dir():
                shutil.copytree(path, destination / path.name)
            else:
                shutil.copy2(path, destination / path.name)
        shutil.copytree(checks, destination / "gate-verification")
        totals = gate["totals"]
        lines, branches = totals["lines"], totals["branches"]
        tests = len(programs)
        (destination / "README.md").write_text(
            "# Mine production coverage\n\n"
            f"All {tests} instrumented host tests passed. LLVM measured "
            f"{lines['covered']:,} of {lines['count']:,} executable lines "
            f"({100 * lines['covered'] / lines['count']:.2f}%) and "
            f"{branches['covered']:,} of {branches['count']:,} branch outcomes "
            f"({100 * branches['covered'] / branches['count']:.2f}%). "
            "Both exceed the 90% gate. [Summary](summary.txt) · [Gate](gate.json) · "
            "[Inputs](inputs.json) · [Archive hashes](archive.json)\n\n"
            "The negative checks rejected low coverage, missing and unlisted sources, "
            "disabled steam distribution, a missing shaft debit, and a skipped panel "
            "unfold phase. The tunnel and defence fixtures also caught omitted roof "
            "support and shortened shot travel. The opening fixture caught a cold boot that bypassed the title. "
            "[Negative checks](gate-verification/results.json) · "
            "[Harness documentation](../../../mine/tools/coverage/README.md)\n"
        )
        hashes = {str(path.relative_to(destination)): digest(path)
                  for path in sorted(destination.rglob("*")) if path.is_file()}
        manifest = {"source_inputs": "inputs.json", "verification_script_sha256": digest(Path(__file__).with_name("verify.py")),
                    "sha256": hashes}
        (destination / "archive.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
    except Exception:
        shutil.rmtree(destination)
        raise
    print(f"Archived passing coverage to {destination}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT)
    args = parser.parse_args()
    try:
        archive(args.out.resolve())
    except (OSError, ValueError, KeyError) as error:
        print(f"FAIL {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
