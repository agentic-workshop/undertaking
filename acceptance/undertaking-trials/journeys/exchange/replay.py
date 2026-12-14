"""Play the pre-sale Pit Books journal under the original and trial charters."""
import argparse
import csv
import json
import os
import sys
from importlib.metadata import version
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
SIGNED = ROOT / "acceptance/undertaking-pit-books/release/6de07564/undertaking.gbc"
TAPE = ROOT / "acceptance/undertaking-balance/pad/pad.tsv"

os.environ["UNDERTAKING_TRIAL"] = "1"
sys.path.insert(0, str(ROOT / "mine/campaign"))
from playtest import E, ROM, SIZE, TABLE, Run, digest, journal_records

ICHOR = 2
PAIRED = {
    "classic": (0, 399, [729, 626, 601, 618], 1205),
    "market": (E["T_MARKET"], 208, [538, 435, 410, 427], 1014),
    "all": (E["T_ALL"], 208, [535, 432, 407, 422], 1009),
}


def accounts(run):
    row = {field: run.r(field) for field in (
        "seed", "turn", "where", "cash", "receipts", "expenses", "rng", "clock",
        "research", "victory", "ending", "strength", "extracted", "crafted"
    )}
    row["held"] = run.r("inventory", ICHOR)
    row["shelf"] = run.r("supply", ICHOR)
    assert row["cash"] == row["receipts"] - row["expenses"]
    return row


def cold_report(result):
    # A compact raw-pad replay suitable for another LCD core. The initial
    # wait is implicit in the first event's frame. Every hold is four frames.
    return dict(
        frames=result["frames"],
        pad=" ".join(f"{frame}:{key}" for frame, key in result["pad"]),
        lcd=result["captures"],
        journal=result["journal_records"],
        min_sp=result["min_sp"],
        timings=result["timings"],
    )


def prefix(out):
    assert digest(SIGNED) == "6de07564ae20804f8bd833fcb6365c115cd89cf8a468b8da2c53501bc9b44c74"
    assert digest(SIGNED.with_suffix(".noi")) == "1e5781a828e57d074a42523161ec4cb0e2e14549a5954dc61cada7c1f965a65d"
    run = Run(out / "source", rom=SIGNED)
    gestures = 0
    try:
        with TAPE.open(newline="") as file:
            for line in csv.DictReader(file, delimiter="\t"):
                gap = int(line["frame"]) - run.p.frame_count
                assert gap >= 0
                if gap:
                    run.p.tick(gap, True, False)
                event = line["event"]
                if event == "@exchange":
                    break
                if not event.startswith("@"):
                    for key in event.split("+"):
                        run.p.button(key, delay=4)
                    gestures += 1
            else:
                raise AssertionError("Exchange marker missing")
        run.check("MARKET")
        before = accounts(run)
        assert (before["seed"], before["turn"], before["cash"]) == (0x51A7, 22, 323)
        assert (before["held"], before["shelf"]) == (21, 8)
        run.capture("exchange")
        run.save("signed-shift-22")
        assert accounts(run) == before
    finally:
        result, ram = run.stop()
    assert len(ram) == 8192
    assert [(item["version"], item["turn"]) for item in journal_records(ram)] == [(5, 11), (5, 22)]
    (out / "source-v5.sav").write_bytes(ram)
    return ram, before, dict(tape_frames=27921, tape_gestures=gestures, tape_sha256=digest(TAPE),
                             **cold_report(result))


def promote(out, rom, ram, before, name, rules):
    run = Run(out / name / "import", rom=rom, ram=ram, rules=rules)
    try:
        run.resume(22)
        assert accounts(run) == before and run.r("trial_rules") == rules
        assert "TERMS" in run.pages
        # Save twice by pad so both genuine journal slots have the signed mask.
        run.save("first-seal")
        run.save("second-seal")
    finally:
        result, kit = run.stop()
    records = journal_records(kit)
    assert len(kit) == 8192
    assert [(item["version"], item["turn"]) for item in records] == [(6, 22), (6, 22)]
    # Confirm that both new payloads retain the complete old Realm and mine
    # data. The only new data are the five appended trial bytes.
    old_size = journal_records(ram)[1]["size"]
    old_payload = ram[4096:4096 + old_size]
    mask_offset = TABLE["Realm"]["trial_rules"][0]
    for slot in records:
        start = slot["number"] * 4096
        payload = kit[start:start + slot["size"]]
        assert payload[:mask_offset] == old_payload[:mask_offset]
        assert payload[mask_offset:SIZE["Realm"]] == bytes([rules, 0, 0, 0, 0])
        assert payload[SIZE["Realm"]:] == old_payload[mask_offset:]
    (out / f"{name}-v6.sav").write_bytes(kit)
    return kit, cold_report(result)


def counter(run, from_town=False):
    if from_town:
        run.key("a", "MARKET")
    run.nav("GOOD", ICHOR)
    run.key("down", "GOOD")
    assert run.u("cursor") == 1 and run.u("ref") == ICHOR


def signed_lot(run, name, units, proceeds, bids):
    before = accounts(run)
    quote = run.lines()
    assert run.u("mark") == units
    assert quote[5] == "SELL   Ichor" and quote[6] == bids and quote[10] == f"House earns    ${proceeds}"
    if name == "full":
        run.capture("quote")
    run.key("a", "GOOD")
    after = accounts(run)
    assert after == dict(before, cash=before["cash"] + proceeds, receipts=before["receipts"] + proceeds,
                         held=before["held"] - units, shelf=before["shelf"] + units)
    lines = run.lines()
    assert lines[5] == "SOLD   Ichor" and lines[6] == bids and lines[8] == f"Units traded    {units}"
    assert lines[10] == quote[10] and lines[11] == quote[11] and lines[12] == quote[12]
    assert lines[14] == "Entered in the ledger."
    run.capture("receipt" if name == "full" else name)
    run.key("a", "GOOD")
    assert accounts(run) == after and run.lines() == lines  # a signed receipt is inert
    run.back("GOOD")
    return dict(units=units, proceeds=proceeds, before=before, after=after, quote=quote, receipt=lines)


def warden(run, milestones, receipts):
    # Use the Journal preference to avoid opening a new tutorial card when
    # these witnesses reach the College. Keep the saved visits as played.
    run.key("start", "GUIDE")
    run.leaf(1)
    run.nav("TUTOR", 0)
    run.pick("OP_TUTOR", 0, "TUTOR")
    assert not run.r("tutor")
    run.back("GUIDE")
    run.back("GOOD")

    run.district(6)
    run.act("STUDY")
    run.act("STUDY")
    studied = accounts(run)
    assert (studied["turn"], studied["cash"], studied["research"]) == (24, milestones[0], 2)
    for good in [6, 3, 5]:
        run.district(4)
        run.nav("GOOD", good)
        run.act("BUY_GOOD", good)
        assert run.r("inventory", good) == 1
    bought = accounts(run)
    assert bought["cash"] == milestones[1] and bought["expenses"] - studied["expenses"] == 103
    assert [run.lease(i, "fault") for i in range(5, 9)] == [E["RUIN"], 0, 0, 0]
    run.district(0)
    cash = run.r("cash")
    run.fix(5)
    assert cash - run.r("cash") == 7
    run.district(5)
    run.act("STAND")
    run.check("WOKE")
    elected = accounts(run)
    assert (elected["victory"], elected["clock"], elected["cash"]) == (1, 28, milestones[2])
    assert elected["cash"] == bought["cash"] - 7 - 18

    run.travel(7)
    run.act("RITE", 1)
    for round_number in range(3):
        run.check("CLASH")
        assert run.r("round") == round_number
        run.act("ADVANCE")
    run.check("END")
    run.nav("SCORE")
    run.capture("warden")
    final = accounts(run)
    assert (final["turn"], final["cash"], final["receipts"], final["expenses"]) == (27, milestones[3], receipts, 587)
    assert (final["ending"], final["strength"], final["extracted"], final["crafted"]) == (E["SEALED"], 4, 160, 0)
    assert run.lines()[0] == "THE WARDEN"
    return dict(studies=studied, provisions=bought, election=elected, score=final, lcd=run.lines())


def play(out, rom, kit, before, name, rules, proceeds, milestones, receipts):
    run = Run(out / name / "journey", rom=rom, ram=kit, rules=rules)
    try:
        run.resume(22)
        assert "TERMS" not in run.pages
        assert accounts(run) == before and run.r("trial_rules") == rules
        counter(run, from_town=True)
        run.capture("counter")
        run.key("right", "GOOD")
        assert run.u("mark") == 1 and run.lines()[10] == "House earns    $19"
        assert accounts(run) == before
        run.back("GOOD")
        assert run.u("mark") == 0 and accounts(run) == before
        run.key("left", "GOOD")
        bids = "First   $19   Last   $4" if rules & E["T_MARKET"] else "Each   $19"
        sale = signed_lot(run, "full", 21, proceeds, bids)
        ending = warden(run, milestones, receipts)
    finally:
        result, battery = run.stop()
    assert kit == battery
    return dict(rules=rules, cancel=before, sale=sale, warden=ending, **cold_report(result))


def split(out, rom, kit, before, expected):
    run = Run(out / "split", rom=rom, ram=kit)
    try:
        run.resume(22)
        assert run.r("trial_rules") == E["T_ALL"] and accounts(run) == before
        counter(run, from_town=True)
        run.key("right", "GOOD")
        run.key("up", "GOOD")
        first = signed_lot(run, "receipt-11", 11, 163, "First   $19   Last   $9")
        run.key("left", "GOOD")
        second = signed_lot(run, "receipt-10", 10, 45, "First   $9   Last   $4")
        assert accounts(run) == expected
        run.key("start", "GUIDE")
        run.leaf(1)
        run.nav("RESTORE")
        run.pick("OP_LOAD", target="TOWN")
        assert "TERMS" not in run.pages
        assert accounts(run) == before and run.r("trial_rules") == E["T_ALL"]
        counter(run, from_town=True)
        run.key("left", "GOOD")
        assert run.u("mark") == 21 and run.lines()[10] == "House earns    $208"
        run.capture("quote-after-restore")
    finally:
        result, battery = run.stop()
    assert kit == battery
    return dict(lots=[first, second], restored=before, **cold_report(result))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=HERE)
    parser.add_argument("--trial", type=Path, default=ROM, help="trial ROM with matching .noi")
    args = parser.parse_args()
    assert __debug__ and version("pyboy") == "2.9.0"
    out, rom = args.out.resolve(), args.trial.resolve()
    source, before, origin = prefix(out)
    trials = {}
    for name, (rules, proceeds, milestones, receipts) in PAIRED.items():
        kit, imported = promote(out, rom, source, before, name, rules)
        trials[name] = dict(imported=imported, **play(out, rom, kit, before, name, rules, proceeds, milestones, receipts))
    combined = (out / "all-v6.sav").read_bytes()
    divided = split(out, rom, combined, before, trials["all"]["sale"]["after"])
    result = dict(pyboy=version("pyboy"), hold_frames=4, rom=digest(rom), symbols=digest(rom.with_suffix(".noi")),
                  source_rom=digest(SIGNED), source=origin, source_save=digest(out / "source-v5.sav"),
                  saves={name: digest(out / f"{name}-v6.sav") for name in PAIRED},
                  variants=trials, split=divided)
    (out / "trace.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS: 21 Ichor pays $399 or $208, splits to $163 + $45, and all three charters reach the Warden.")


if __name__ == "__main__":
    main()
