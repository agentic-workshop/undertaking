"""Build the R8 model in a temporary directory and verify the paired city evidence."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
ROM = "ce9aaf07efed81a9b4362e77c9c06b5f5b2396a8bd9aff733fdc33cd663c1d68"
COUNT = 65536


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def analyze(control, stress):
    statuses = [Counter(), Counter()]
    counts = Counter()
    by_length = defaultdict(Counter)
    premiums = []
    at_risk = Counter()
    with control.open() as a, stress.open() as b:
        pairs = zip(range(COUNT), csv.DictReader(a), csv.DictReader(b), strict=True)
        for seed, row, risk in pairs:
            assert int(row["seed"]) == int(risk["seed"]) == seed
            n = int(row["steps"])
            assert int(risk["steps"]) == n
            for i, sample in enumerate([row, risk]):
                statuses[i][sample["status"] + "/" + sample["altstatus"]] += 1
                for prefix in ("", "alt"):
                    done = int(sample[prefix + "done"])
                    assert 0 <= done <= n
                    assert (done == n) == (sample[prefix + "status"] == "ok")
                    if i:
                        at_risk[prefix + "purchases"] += done
            assert row["status"] == row["altstatus"] == "ok"
            for prefix in ("", "alt"):
                path = list(map(int, row[prefix + "path"].split(".")))
                prices = list(map(int, row[prefix + "prices"].split(".")))
                assert len(path) == len(set(path)) == len(prices) == n
                assert min(prices) > 0 and sum(prices) == int(row[prefix + "cost"])
                assert min(path) >= 0 and max(path) < 143 and int(row["base"]) not in path
                if prefix:
                    counts["local_reaches_goal"] += int(row["goal"]) in path
                else:
                    assert path[-1] == int(row["goal"])
            premium = int(row["cost"]) - int(row["altcost"])
            premiums.append(premium)
            assert int(row["altcash"]) - int(row["cash"]) == premium
            for c in (counts, by_length[n]):
                c["seeds"] += 1
                c["purchases_per_policy"] += n
                c["higher"] += premium > 0
                c["equal"] += premium == 0
                c["lower"] += premium < 0
                for field in ("cost", "altcost", "offices", "altoffices", "bids", "altbids",
                              "discounts", "altdiscounts", "income", "rent", "support"):
                    c[field] += int(row[field])
                for field in ("income", "rent", "support"):
                    c[field + "_differs"] += row[field] != row["alt" + field]
                c["cash_shortfalls_in_stress"] += risk["status"] == "cash"
                c["support_failures_in_stress"] += risk["status"] == "support"
    ordered = sorted(premiums)
    return {
        "feature": "ONO-139", "rom_sha256": ROM,
        "control_csv_sha256": digest(control), "stress_csv_sha256": digest(stress),
        "control_joint_status": statuses[0], "stress_joint_status": statuses[1],
        "stress_totals": at_risk, "control_totals": counts, "by_steps": by_length,
        "premium": {
            "mean": sum(premiums) / COUNT,
            "first_min_seed": premiums.index(min(premiums)),
            "first_max_seed": premiums.index(max(premiums)),
            "min": ordered[0], "max": ordered[-1],
            "nearest_rank": {p: ordered[(p * COUNT - 1) // 100] for p in (5, 25, 50, 75, 95)}
        }
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="replace the archived results")
    args = parser.parse_args()
    assert digest(HERE.parents[1] / "release" / ROM[:8] / "undertaking.gbc") == ROM
    with tempfile.TemporaryDirectory() as work:
        exe = Path(work) / "city"
        control = Path(work) / "control.csv"
        stress = Path(work) / "stress.csv"
        subprocess.run(["make", "-s", "-C", ROOT / "mine", "-f", "Makefile",
                        "-f", HERE / "Makefile", "campaign-survey-city", f"city_bin={exe}"],
                       check=True)
        with control.open("wb") as out:
            subprocess.run([exe, stress], stdout=out, check=True)
        results = analyze(control, stress)
        report = json.dumps(results, indent=2, sort_keys=True) + "\n"
        for path in (control, stress):
            dest = HERE / (path.name + ".gz")
            if args.write:
                dest.write_bytes(gzip.compress(path.read_bytes(), compresslevel=9, mtime=0))
            assert gzip.decompress(dest.read_bytes()) == path.read_bytes(), f"mismatch in {dest}"
        dest = HERE / "results.json"
        if args.write:
            dest.write_text(report)
        assert dest.read_text() == report, f"mismatch in {dest}"
        print("Verified both city sweeps, 65,536 seeds each.")
        print("Control", dict(results["control_joint_status"]))
        print("Stress", dict(results["stress_joint_status"]))


if __name__ == "__main__":
    main()
