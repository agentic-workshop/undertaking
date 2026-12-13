#!/usr/bin/env python3
"""Build the unchanged R8 host model and two temporary sale-price variants."""

import argparse
import binascii
import csv
import hashlib
import io
import json
from pathlib import Path
import statistics
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
REFERENCE = ("51A7", "EC1C", "FD10", "0045", "66D5", "0000", "FFFF")
CURVES = {"r8": (0, 0), "bands_8": (3, 3), "bands_4": (2, 2), "raw_4_made_16": (2, 4)}


def substitute(source, old, new):
    if source.count(old) != 1:
        raise ValueError(f"Expected a single native anchor for {old!r}")
    return source.replace(old, new, 1)


def altered_trade(source):
    source = substitute(source, "typedef struct {\n    uint8_t unit, limit;\n} Lot;",
                        '#include "depth.inc"\n\ntypedef struct {\n    uint8_t unit, limit;\n} Lot;')
    source = substitute(source, "    if ((uint16_t)q->limit*q->unit>funds) {",
                        """    if (!buy) {
        uint8_t filled,last;
        market_depth(q->unit,held,market_anchor(ware),market_width_shift(ware),q->limit,funds,&filled,&last);
        if (filled<q->limit) {
            q->limit=filled;
            why=FULL;
        }
        return why;
    }
    if ((uint16_t)q->limit*q->unit>funds) {""")
    return substitute(source, """    } else {
        campaign_gain(total);
        R.inventory[ware]-=count;
        R.supply[ware]+=count;
        R.act_value=q.unit;""", """    } else {
        uint8_t filled,last;
        total=market_depth(q.unit,R.supply[ware],market_anchor(ware),market_width_shift(ware),count,
            UINT16_MAX,&filled,&last);
        campaign_gain(total);
        R.inventory[ware]-=count;
        R.supply[ware]+=count;
        R.act_value=last;""")


def build(directory, key, flags):
    binary = directory / key
    args = ["make", "-s", "-C", str(ROOT / "mine"), "-f", "Makefile", "-f",
            str(HERE / "market.mk"), "campaign-market-audit",
            f"MARKET_SHIFT={flags[0]}", f"MARKET_MADE_SHIFT={flags[1]}", f"MARKET_BINARY={binary}"]
    if flags[0]:
        args.append(f"MARKET_TRADE={directory / 'trade.c'}")
    subprocess.run(args, check=True)
    return binary


def read_rows(binary, mode, sample):
    data = subprocess.check_output([binary, mode, str(sample)])
    rows = list(csv.DictReader(io.StringIO(data.decode())))
    return [{k: v if k in {"seed", "policy", "good", "case"} else int(v)
             for k, v in row.items()} for row in rows]


def median(rows, field):
    return statistics.median(row[field] for row in rows)


def summarize(curves, sample):
    reference = {curve: {} for curve in curves}
    summaries = {}
    for curve, suite in curves.items():
        campaigns, freight, probes = (suite[m] for m in ("campaigns", "freight", "probes"))
        summaries[curve] = {
            "spot_checks": probes,
            "campaigns": {},
            "freight": {},
        }
        refs = reference[curve]
        refs["campaigns"] = [row for row in campaigns if row["seed"] in REFERENCE]
        refs["freight"] = [row for row in freight if row["seed"] in REFERENCE]
        wage = {row["seed"]: row["cash_42"] for row in campaigns if row["policy"] == "wage"}
        spot = {row["seed"]: row["cash_42"] for row in campaigns if row["policy"] == "liquidate"}

        for policy in dict.fromkeys(row["policy"] for row in campaigns):
            group = [row for row in campaigns if row["policy"] == policy]
            assert len(group) == len(REFERENCE) + sample
            paired = zip(group, (row for row in campaigns if row["policy"] == "hold"), strict=True)
            diff = [a["cash_42"] - b["cash_42"] for a, b in paired if a["seed"] == b["seed"]]
            assert len(diff) == len(group)
            summaries[curve]["campaigns"][policy] = {
                **{field: median(group, field) for field in group[0] if field not in {"seed", "policy"}},
                "paired_gain_over_hold_42": statistics.median(diff),
                "seeds_ahead_of_hold_42": sum(d > 0 for d in diff),
                "seeds_ahead_of_wage_42": sum(row["cash_42"] > wage[row["seed"]] for row in group),
                "seeds_ahead_of_spot_42": sum(row["cash_42"] > spot[row["seed"]] for row in group),
                "seeds_with_batch": sum(row["batches"] > 0 for row in group),
            }
        for shelf in (3, 19):
            group = [row for row in freight if row["shelf"] == shelf]
            assert len(group) == len(REFERENCE) + sample
            summaries[curve]["freight"][shelf] = {
                **{field: median(group, field) for field in group[0] if field not in {"seed", "shelf"}},
                "invoice_beats_retail_and_wage": sum(row["invoice"] > row["retail"] + 9 for row in group),
                "sponsor_beats_retail": sum(row["sponsor"] > row["retail"] for row in group),
            }
    return {"reference_deeds": REFERENCE, "additional_distinct_deeds": sample,
            "medians_include_reference_deeds": True, "results": summaries, "references": reference}


def check_published_baseline(curves):
    paths = HERE.parent / "returns" / "reference.csv", HERE.parent / "pad" / "ledger.json"
    with paths[0].open() as stream:
        published = {(row["seed"], row["policy"]): row for row in csv.DictReader(stream)
                     if int(row["shift"]) == 24}
    held = [row for row in curves["r8"]["campaigns"]
            if row["seed"] in REFERENCE and row["policy"] in {"hold", "bare_work"}]
    for row in held:
        policy = "two_wait" if row["policy"] == "hold" else row["policy"]
        assert row["cash_24"] == int(published[row["seed"], policy]["house_cash"]), row
    signed = json.loads(paths[1].read_text())["checkpoints"]
    before, after = signed["exchange"], signed["post-sale"]
    replay, *_ = curves["r8"]["probes"]
    assert before["shift"] == after["shift"] == replay["shift"]
    assert (before["cash"], before["ichor"], after["cash"], after["ichor"]) == (
        replay["before"], replay["sold"], replay["after"], 0)
    assert after["cash"] - before["cash"] == replay["proceeds"]
    saved = HERE.parent / "pad" / "visits" / "shift-22.sav"
    payload = saved.read_bytes()
    assert hashlib.sha256(payload).hexdigest() == json.loads(paths[1].read_text())["visits"]["journal-22"]
    slots = [payload[i:i + 4096] for i in (0, 4096)]
    slot, = [page for page in slots if page[4087:4089] == b"\x16\x00"]
    header = slot[4080:]
    assert header[:3] == b"UT\x05" and header[3] ^ header[4] == 255
    length = int.from_bytes(header[10:12], "little")
    crc = binascii.crc_hqx(slot[:length], 65535)
    assert binascii.crc_hqx(header[7:13], crc ^ header[3] ^ header[2]) == int.from_bytes(header[5:7], "little")
    # R8 packed Realm starts the signed slot. Ichor is good number 2.
    assert slot[:2] == b"\xa7\x51" and int.from_bytes(slot[4:6], "little") == after["cash"]
    assert (slot[75], slot[82], slot[89]) == (21, replay["shelf_after"], 0)
    assert slot[82] - replay["sold"] == 8

    for curve in tuple(curves)[1:]:
        actual, baseline = curves[curve], curves["r8"]
        control = {"hold", "wage", "bare_work"}
        assert [r for r in actual["campaigns"] if r["policy"] in control] == [
            r for r in baseline["campaigns"] if r["policy"] in control]
        for a, b in zip(actual["freight"], baseline["freight"], strict=True):
            assert {k: v for k, v in a.items() if k not in {"retail", "retail_work"}} == {
                k: v for k, v in b.items() if k not in {"retail", "retail_work"}}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sample", type=int, default=256)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if not 0 <= args.sample <= 1024 or (args.write and args.sample != 256):
        parser.error("Use 0 to 1024 additional deeds and the default sample when writing evidence.")
    source = ROOT / "mine" / "campaign" / "trade.c"
    native = source.read_text()
    with tempfile.TemporaryDirectory(prefix="ono-market-") as scratch:
        directory = Path(scratch)
        (directory / "trade.c").write_text(altered_trade(native))
        curves = {}
        for curve, flags in CURVES.items():
            binary = build(directory, curve, flags)
            curves[curve] = {mode: read_rows(binary, mode, args.sample)
                             for mode in ("probes", "campaigns", "freight")}
    assert source.read_text() == native
    check_published_baseline(curves)
    result = summarize(curves, args.sample)
    result["unchanged_trade_source_sha256"] = hashlib.sha256(native.encode()).hexdigest()
    out = HERE / "results.json"
    blob = json.dumps(result, indent=2) + "\n"
    if args.write:
        out.write_text(blob)
    elif args.sample == 256:
        assert out.read_text() == blob, "The regenerated market evidence differs."
    for curve, values in result["results"].items():
        proceeds = values["spot_checks"][0]["proceeds"]
        policy = values["campaigns"]
        print(f"{curve}  51A7 proceeds ${proceeds}, matched shift 42 median cash",
              ", ".join(f"{key} ${row['cash_42']:g}" for key, row in policy.items()))
    print(f"PASS {len(REFERENCE) + args.sample} deeds per quote, native control and signed R8 replay match.")


if __name__ == "__main__":
    assert __debug__
    main()
