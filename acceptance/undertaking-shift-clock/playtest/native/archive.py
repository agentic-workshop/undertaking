"""Load a repository acceptance script with explicit edition changes in memory."""

import linecache
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
HOURS = ROOT / "acceptance/undertaking-hours"


def load(relative, replacements=(), **bindings):
    path = HOURS / relative
    source = path.read_text()
    for before, after in replacements:
        if source.count(before) != 1:
            raise RuntimeError(f"{relative} witness has changed near {before!r}")
        source = source.replace(before, after, 1)
    filename = f"{path} (clock edition)" if replacements else str(path)
    if replacements:
        linecache.cache[filename] = (len(source), None, source.splitlines(keepends=True), filename)
    scope = {"__file__": str(path), "__name__": "_hours_archive", **bindings}
    exec(compile(source, filename, "exec"), scope)
    return scope
