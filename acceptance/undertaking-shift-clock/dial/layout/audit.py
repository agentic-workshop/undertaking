#!/usr/bin/env python3
"""Run the earlier Hours traversal with the clock edition's layout checks."""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def splice_once(source, anchor, replacement):
    if source.count(anchor) != 1:
        raise ValueError(f"Hours traversal anchor changed: {anchor!r}")
    return source.replace(anchor, replacement)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    here = Path(__file__).resolve().parent
    parser.add_argument("--root", type=Path, default=here.parents[3])
    parser.add_argument("--work", type=Path)
    args = parser.parse_args()
    flow = args.root.resolve() / "acceptance" / "undertaking-hours" / "flow"
    fixture = (flow / "layout.c").read_text()
    fixture = splice_once(
        fixture,
        "static void inspect(void)",
        '#include "audit.inc"\n\nstatic void inspect_previous_edition(void)',
    )
    obsolete_metrics = '    printf("%u cards, %u lines, %u failures across %u page-row categories'
    start = fixture.index(obsolete_metrics)
    stop = fixture.index("    return failures!=0;", start) + len("    return failures!=0;")
    fixture = fixture[:start] + "    extra_cards();\n    return audit_finish();" + fixture[stop:]
    fixture = splice_once(
        fixture,
        "int main(void)",
        '#include "cases.inc"\n\nint main(void)',
    )
    fixture = splice_once(
        fixture,
        "            assert(U.leaves==leaf->pages && U.choices==leaf->choices);",
        "            audit_codex_track();\n"
        "            assert(U.leaves==leaf->pages && U.choices==leaf->choices);",
    )
    if args.work:
        args.work.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="ono-dial-layout-", dir=args.work) as build:
        path = Path(build)
        (path / "layout.c").write_text(fixture)
        for name in ("audit.inc", "cases.inc"):
            (path / name).write_bytes((here / name).read_bytes())
        env = {**os.environ, "TMPDIR": build}
        status = subprocess.run(
            ["sh", str(flow / "layout.sh"), str(path / "layout.c")],
            env=env,
            check=False,
        )
    return status.returncode


if __name__ == "__main__":
    raise SystemExit(main())
