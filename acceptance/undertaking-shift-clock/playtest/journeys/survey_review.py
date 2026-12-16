#!/usr/bin/env python3
"""Open, cancel and sign a wild-country survey from the signed Hours deed."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import re
import sys
from zipfile import ZipFile

HOURS = Path(__file__).resolve().parents[3] / "undertaking-hours"
sys.path.insert(0, str(HOURS / "journeys"))
from play import E, Run
from playtest import SIZE, distance, journal_records

ARCHIVE = HOURS / "journeys" / "journals.zip"
ARCHIVE_SHA256 = "fda65760459c7f3450cca040876f7542ba2bea434a43ed19a8ca10909f17e031"
HOLD_FRAMES = 96


def approach(run):
    run.resume(0)
    assert run.r("seed") == 0x51A7
    occupied = {run.r("posts", place) for place in range(E["PLACES"])}
    site = min(set(range(E["HEXES"])) - occupied, key=lambda cell: (distance(run.r("home"), cell), cell))
    run.travel(E["NONE"], hex_id=site)
    run.check("WILD")
    return site


def ledger(run):
    state = {key: run.r(key) for key in ("turn", "cash", "insight", "receipts")}
    state["goods"] = [run.r("inventory", good) for good in range(E["GOODS"])]
    return state


def play(run):
    site = approach(run)
    byte, offset = divmod(site, 8)
    assert not run.r("found", byte) & (1 << offset)
    review = E["OP_REVIEW"] + E["ACT_SURVEY"]
    assert (review, 0) in run.options() and (review, 1) in run.options()
    run.highlight(review, 0)
    selected = tuple(run.u(key) for key in ("cursor", "ref", "depth"))
    address = run.s["_realm"]
    end = address + SIZE["Realm"]
    original_realm = bytes(run.m[2, address:end])
    run.capture("survey-offers")

    run.buttons.append((run.p.frame_count, "a", HOLD_FRAMES))
    run.p.button("a", delay=HOLD_FRAMES)
    run.advance(HOLD_FRAMES)
    run.check("CONFIRM")
    quote = [line.replace("\ufffd", "") for line in run.lines() if line]
    assert "File for the public inquiry" in quote and "The private offer will close." in quote
    assert "Time    1 shift" in quote and "Sign" in quote
    fee_line, = [line for line in quote if line.startswith("Fee to House")]
    sample_line, = [line for line in quote if line.startswith("Samples")]
    fee = int(re.fullmatch(r"Fee to House   \$(\d+)", fee_line)[1])
    samples, ware = re.fullmatch(r"Samples   (\d+) (\w+)(?:   1 note)?", sample_line).groups()
    good = E[ware.upper()]
    assert good < E["RAW"] and int(samples) > 0 and fee >= 6
    assert bytes(run.m[2, address:end]) == original_realm
    run.capture("survey-held-a")

    run.advance(4)
    run.key("b", "WILD")
    assert tuple(run.u(key) for key in ("cursor", "ref", "depth")) == selected
    assert bytes(run.m[2, address:end]) == original_realm
    run.capture("survey-cancelled")

    before = ledger(run)
    run.key("a", "CONFIRM")
    assert [line.replace("\ufffd", "") for line in run.lines() if line] == quote
    assert bytes(run.m[2, address:end]) == original_realm
    run.pick("OP_ACCEPT", target="NEWS")
    assert run.r("turn") == before["turn"] + 1
    assert run.r("act_cost") == 0 and run.r("act_value") == fee and run.r("act_good") == good
    assert run.r("insight") == before["insight"] + 1
    assert run.r("found", byte) & (1 << offset) and not run.r("bargain", byte) & (1 << offset)
    assert "Filed for public inquiry" in run.lines()
    run.capture("survey-filed")
    run.back("WILD")
    assert all(op != review for op, _ in run.options())
    return dict(
        site=site, quote=quote, before=before, after=ledger(run), selected_row_restored=selected,
        fee=fee, good=good, samples=int(samples),
    )


def wait_control(run, proof):
    assert approach(run) == proof["site"] and ledger(run) == proof["before"]
    run.desk()
    run.nav("SHIFT")
    run.act("WAIT", 1)
    waited = ledger(run)
    expected = dict(waited)
    expected["goods"] = waited["goods"].copy()
    expected["goods"][proof["good"]] += proof["samples"]
    expected["cash"] += proof["fee"]
    expected["receipts"] += proof["fee"]
    expected["insight"] += 1
    assert expected == proof["after"], (waited, expected, proof["after"])
    run.capture("survey-control-bell")
    return waited


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rom", type=Path, required=True)
    args = parser.parse_args()
    assert sha256(ARCHIVE.read_bytes()).hexdigest() == ARCHIVE_SHA256
    with ZipFile(ARCHIVE) as signed:
        ram = signed.read("deed/book.sav")
    records = journal_records(ram)
    assert records and all(item["version"] == 7 for item in records)
    args.output.mkdir()
    run = Run(args.output, ram, rom=args.rom)
    try:
        proof = play(run)
    except BaseException:
        run.p.stop(save=False)
        raise
    trace, battery = run.stop()
    assert battery == ram
    control = Run(args.output / "control", ram, rom=args.rom)
    try:
        waited = wait_control(control, proof)
    except BaseException:
        control.p.stop(save=False)
        raise
    control_trace, battery = control.stop()
    assert battery == ram
    proof.update(
        source_sha256=sha256(ram).hexdigest(),
        rom_sha256=sha256(args.rom.read_bytes()).hexdigest(),
        symbols_sha256=sha256(args.rom.with_suffix(".noi").read_bytes()).hexdigest(),
        signed_slots_unchanged=True,
        trace=trace,
        wait_control=waited,
        control_trace=control_trace,
    )
    (args.output / "survey.json").write_text(json.dumps(proof, indent=2) + "\n")
    print("PASS survey held-A review, B cancellation and fresh-A signature")


if __name__ == "__main__":
    main()
