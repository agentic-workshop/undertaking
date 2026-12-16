#!/usr/bin/env python3
"""Read every native Clock Edition journey screen against the captured Realm clock."""

from argparse import ArgumentParser
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "sequence"))
from verify import RGB, FIELD_RGB, Run, TABLE, reference

LOCATIONS = {"book": (136, 0), "map-left": (0, 0), "pit": (136, 4), "pit-lower": (136, 104)}


@lru_cache(maxsize=1024)
def face(turn, quarter, pit):
    colors = FIELD_RGB if pit else RGB
    return bytes(c for row in reference(turn, quarter) for shade in row for c in colors[shade])


def recover_readings(z, route, trace, cartridge):
    """Some live scenes have an LCD record without a House ledger reading."""
    missing = set(trace["captures"]) - set(trace["readings"])
    if not missing:
        return {}
    parent = trace["parent"]
    ram = z.read(f"{parent}/book.sav") if parent else None
    if ram:
        assert sha256(ram).hexdigest() == trace["source_sha256"]
    pad = dict(trace["pad"])
    stops = {trace["captures"][key]["frame"]: key for key in missing}
    assert len(pad) == len(trace["pad"]) and len(stops) == len(missing)
    found = {}
    with TemporaryDirectory() as work:
        run = Run(Path(work), ram=ram, rom=cartridge)
        p = run.p
        try:
            hours = run.s["_realm"] + TABLE["Realm"]["hours"][0]
            for frame in sorted(pad.keys() | stops.keys()):
                if frame > max(stops):
                    break
                if frame > p.frame_count:
                    p.tick(frame - p.frame_count, True, False)
                assert frame == p.frame_count
                if frame in stops:
                    key = stops[frame]
                    expected = Image.open(BytesIO(z.read(f"{route}/{key}.png")))
                    assert expected.convert("RGB").tobytes() == p.screen.image.convert("RGB").tobytes(), key
                    found[key] = {"shift": run.r("turn"), "quarter": run.read("Hours", hours, "quarter")}
                if frame in pad:
                    p.button(pad[frame], delay=trace["hold_frames"])
        finally:
            p.stop(save=False)
    return found


def verify(archive):
    if not __debug__:
        raise ValueError("Run with Python assertions enabled.")
    cartridge = HERE.parent / "release/undertaking.gbc"
    rom = sha256(cartridge.read_bytes()).hexdigest()
    recovered = {}
    positions, excluded, quarters, turns, pages = (Counter() for _ in range(5))
    captures = 0
    with ZipFile(archive) as z:
        routes = sorted(name for name in z.namelist() if name.endswith("/trace.json"))
        for name in routes:
            route = name.split("/")[0]
            trace = json.loads(z.read(name))
            assert trace["rom_sha256"] == rom, name
            extra = recover_readings(z, route, trace, cartridge)
            if extra:
                recovered[route] = extra
            readings = trace["readings"] | extra
            for key, capture in trace["captures"].items():
                captures += 1
                path = f"{route}/{key}.png"
                png = z.read(path)
                assert sha256(png).hexdigest() == capture["sha256"], path
                lcd = Image.open(BytesIO(png)).convert("RGB")
                assert lcd.size == (160, 144)
                state = readings[key]
                turn, quarter = state["shift"], state["quarter"]
                assert turn == capture["turn"] and 0 <= quarter <= 3, path
                matches = [loc for loc, (x, y) in LOCATIONS.items()
                           if lcd.crop((x, y, x + 24, y + 24)).tobytes() == face(turn, quarter, bool(y))]
                # There is no running House at the title, deed selector or resume ticket.
                if path in ("deed/title.png", "deed/deed.png") or capture["page"] == "RESUME":
                    assert not matches, (path, "clock before selecting a House")
                    excluded[path if route == "deed" else "return tickets"] += 1
                    continue
                assert len(matches) == 1, (path, turn, quarter, matches)
                positions[matches[0]] += 1
                quarters[quarter] += 1
                turns[turn] += 1
                pages[capture["page"]] += 1
    assert (len(routes), captures, sum(positions.values())) == (100, 1017, 916)
    assert excluded == {"deed/title.png": 1, "deed/deed.png": 1, "return tickets": 99}
    return dict(rom_sha256=rom, archive_sha256=sha256(archive.read_bytes()).hexdigest(),
                routes=len(routes), captures=captures, before_play=excluded,
                active_screens=sum(positions.values()), positions=positions,
                pixels_compared=576 * sum(positions.values()), quarters=quarters,
                shift_range=[min(turns), max(turns)], by_page=pages,
                additional_pad_readings=recovered, verdict="pass")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path,
                        default=HERE.parent / "playtest/journeys/clock-recordings.zip")
    print(json.dumps(verify(parser.parse_args().archive), indent=2, sort_keys=True))
