#!/usr/bin/env python3
"""Run all 28 native Hours suites against the linked shift-clock edition."""

import sys

from archive import HERE, load


def main():
    suite_map = {
        "opening": "opening",
        "science": "science",
        "opening/recovery_links": "recovery",
        "flow/reader": "reader",
        "settlement": "settlement",
        "colliery": "colliery",
    }
    runner = load("qualification/native/run.py", (
        ('            skipped["flow/reader"] = "requires --baseline"',
         '            parser.error("the complete replay requires --baseline")'),
    ))
    for suite, adapter in suite_map.items():
        _, *arguments = runner["SUITES"][suite]
        runner["SUITES"][suite] = (str(HERE / "replay.py"), adapter, *arguments)
    if not sys.flags.optimize:
        return runner["main"]()
    raise SystemExit("Use Python with assertions enabled.")


if __name__ == "__main__":
    sys.exit(main())
