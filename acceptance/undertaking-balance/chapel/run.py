"""Replay R8 Chapel and rent policies and compare the archived evidence."""
import argparse
import csv
from collections import defaultdict
import hashlib
import io
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
COMMIT = "f70fa077efb3a06794d846ba279b871b59012aa1"
ROM = "ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68"
SAVE = "f6877d2c282eaffdde4b33214db1aff7e9cb057f933deea3220e5e8e1c92e752"
SAVE_PATH = HERE.parent / "pad/visits/shift-11.sav"
COUNT = 1024
HOOK_FIELDS = {"mine_receipts", "ward_money_due", "ward_money_received"}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def invoke(*args, **kwargs):
    try:
        return subprocess.run(args, check=True, **kwargs)
    except subprocess.CalledProcessError as error:
        if error.stderr:
            print(error.stderr.strip(), file=sys.stderr)
        if error.stdout:
            print(error.stdout.splitlines()[-1], file=sys.stderr)
        raise


def build(work):
    result = invoke("git", "archive", COMMIT, "mine", cwd=ROOT, stdout=subprocess.PIPE)
    with tarfile.open(fileobj=io.BytesIO(result.stdout)) as archive:
        archive.extractall(work, filter="data")
    letters = (work / "mine/campaign/letters.c").read_text()
    needle = "    if (money) campaign_gain(money);"
    assert letters.count(needle) == 1
    hooked = letters.replace(needle, "    if (money) chapel_receipt(id,money);")
    (work / "letters.c").write_text(
        hooked.replace('#include <string.h>', '#include <string.h>\n\n'
                       'extern void chapel_receipt(uint8_t id,uint16_t amount);', 1)
    )
    invoke("make", "-s", "-C", work / "mine", "-f", "Makefile", "-f", HERE / "Makefile",
           f"chapel_work={work}", "campaign-chapel-native", "campaign-chapel-rent")


def measure(exe, count, *args):
    return invoke(exe, str(count), *args, capture_output=True, text=True).stdout


def normalized(row):
    return {field: value for field, value in row.items() if field not in HOOK_FIELDS}


def verify(native, receipts):
    native_rows = list(csv.DictReader(io.StringIO(native)))
    rows = list(csv.DictReader(io.StringIO(receipts)))
    full_rent = [row for row in rows if row["rent_percent"] == "100"]
    assert len(full_rent) == len(native_rows) == (COUNT + 8) * 8
    for a, b in zip(native_rows, full_rent, strict=True):
        assert normalized(a) == normalized(b), (a, b)
    for row in rows:
        assert int(row["ward_money_due"]) <= int(row["ward_earned"])
        assert int(row["ward_money_received"]) <= int(row["post_arrival_receipts"])
    return rows


def summarize(rows):
    bins = defaultdict(list)
    for row in rows:
        bins[(row["group"], row["gift"], row["rent_percent"], row["policy"])].append(row)

    fields = ("owned final_shift cash minimum_cash town_work chapel_gifts chapel_trips chapel_travel "
              "tonic_price tonic_used tonic_held land_price repairs repair_price canvass_price "
              "ward_money_received mine_receipts cash_refused tonic_cash_refused tonic_stock_refused "
              "wait_finance wait_stock wait_access orders post_arrival_outlay").split()
    report = []
    for (group, gift, rent, policy), items in sorted(bins.items()):
        wins = [row for row in items if row["ending"] == "1"]
        full = [row for row in items if row["full_shift"] != "0"]
        report.append({
            "group": group, "gift": int(gift), "rent_percent": int(rent), "policy": policy,
            "runs": len(items), "warden": len(wins), "full": len(full),
            "full_and_warden": sum(row["full_shift"] != "0" for row in wins),
            "full_before_or_at_wake": sum(int(row["full_shift"]) <= int(row["wake"]) for row in full),
            "latest_wake": max(int(row["wake"]) for row in items),
            "unfinished": sum(row["ending"] == "0" for row in items),
            "missed_summit": sum(row["stop"] == "missed_summit" for row in items),
            "median": {field: median(int(row[field]) for row in items) for field in fields},
        })
    return report


def persist(file, data, write):
    if write:
        file.write_text(data)
    assert file.read_text() == data, f"evidence differs in {file.name}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--write", action="store_true", help="refresh the committed evidence")
    group.add_argument("--trace", nargs=4, metavar=("DEED", "POLICY", "GIFT", "RENT"))
    args = parser.parse_args()
    assert digest(HERE.parents[1] / "undertaking-survey/release/ce9aaf07/undertaking.gbc") == ROM
    assert digest(SAVE_PATH) == SAVE
    with tempfile.TemporaryDirectory(prefix="undertaking-chapel-") as name:
        work = Path(name)
        build(work)
        if args.trace:
            if args.trace[0] == "signed":
                args.trace[0] = str(SAVE_PATH)
            invoke(work / "receipt", "--trace", *args.trace)
            return
        native_gates = invoke(work / "native", "--gates", SAVE_PATH, capture_output=True, text=True).stdout
        receipt_gates = invoke(work / "receipt", "--gates", SAVE_PATH, capture_output=True, text=True).stdout
        assert native_gates == receipt_gates
        native = measure(work / "native", COUNT, SAVE_PATH)
        receipts = measure(work / "receipt", COUNT, SAVE_PATH)
        rows = verify(native, receipts)
        data = io.StringIO()
        writer = csv.DictWriter(data, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(row for row in rows if row["group"] != "sample")
        persist(HERE / "representative.csv", data.getvalue(), args.write)
        persist(HERE / "gates.csv", native_gates, args.write)
        report = {
            "feature": "ONO-152", "commit": COMMIT, "rom_sha256": ROM, "signed_save_sha256": SAVE,
            "runs": len(rows), "matched_native_runs": (COUNT + 8) * 8,
            "sample_deeds": COUNT, "all_receipts_csv_sha256": hashlib.sha256(receipts.encode()).hexdigest(),
            "groups": summarize(rows),
        }
        persist(HERE / "results.json", json.dumps(report, indent=2) + "\n", args.write)
        print(f"Verified {len(rows):,} Chapel replays and {(COUNT + 8) * 8:,} unchanged matches.")


if __name__ == "__main__":
    main()
