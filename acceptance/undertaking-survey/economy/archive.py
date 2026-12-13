"""Package the verified one-file reader with a stable member name and timestamp."""
from pathlib import Path
from sys import argv
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

if __name__ == "__main__":
    source, destination = map(Path, argv[1:])
    member = ZipInfo("Survey-Book-ce9aaf07.html", (2026, 12, 13, 0, 0, 0))
    member.external_attr = 0o100644 << 16
    with ZipFile(destination, "w") as z:
        z.writestr(member, source.read_bytes(), ZIP_DEFLATED, 6)
    with ZipFile(destination) as z:
        assert source.read_bytes() == z.read(member.filename)
