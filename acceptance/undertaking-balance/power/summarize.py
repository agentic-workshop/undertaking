"""Summarize ONO-144 and test parity with the untouched R8 translation unit."""
import argparse
import csv
import io
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median

METERS = {"pre_city_mine", "mine_money", "mine_cut_amount", "city_rent_received"}
KEY = ("seed", "group", "policy", "route", "windfall", "mine_cut")
METRICS = (
    "arrival", "arrival_cash", "pre_city_mine", "legal", "reachable", "turn", "wake",
    "owned", "owned_legal_pct", "owned_city_pct", "at24", "at48", "at72",
    "support", "seats", "votes_lost", "works_cost", "lot_cost", "poll_cost", "repair_cost",
    "goods_cost", "research_cost", "street_rent_peak", "city_rent_received", "mine_money",
    "mine_cut_amount", "receipts", "expenses", "work", "stock_wait", "rent_wait", "cash",
    "office", "office_clock", "bond", "idle_reports", "ascent", "route_minimum_gift",
)


def rows(path):
    with path.open(newline="") as source:
        reader = csv.DictReader(source)
        result = list(reader)
        assert all(row.keys() == dict.fromkeys(reader.fieldnames).keys() for row in result)
        assert all(None not in row.values() for row in result)
        return reader.fieldnames, result


def key(row):
    return tuple(row[name] for name in KEY)


def stats(row):
    values = {name: int(value) for name, value in row.items()
              if name not in ("seed", "group", "policy")}
    owned = values["works"] + values["lots"]
    values.update(owned=owned, owned_legal_pct=100 * owned / values["legal"],
                  owned_city_pct=100 * owned / 143)
    return values


def csv_text(fields, data):
    result = io.StringIO()
    writer = csv.DictWriter(result, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(data)
    return result.getvalue()


def aggregate(group):
    for variant, sample in group.items():
        policy, route, cash, cut = variant
        count = len(sample)
        endings = Counter(row["ending"] for row in sample)
        result = dict(zip(KEY[2:], variant, strict=True))
        result.update(deeds=count, cash_constrained=sum(row["cash_refusals"] > 0 for row in sample),
                      majority_city=sum(row["majority_all"] > 0 for row in sample),
                      majority_legal=sum(row["majority_legal"] > 0 for row in sample),
                      majority_city_and_ending=sum(row["majority_all"] > 0 and 0 < row["ending"] < 4
                                                   for row in sample),
                      majority_legal_and_ending=sum(row["majority_legal"] > 0 and 0 < row["ending"] < 4
                                                    for row in sample),
                      elected=sum(row["office"] > 0 for row in sample), sealed=endings[1],
                      usurped=endings[2], ascended=endings[3], timed_out=endings[4],
                      unfinished=endings[0])
        opposite = group.get((policy, route, cash, "0" if cut == "1" else "1"))
        result["matched_mine_cut_orders"] = ""
        if opposite is not None:
            result["matched_mine_cut_orders"] = sum(
                clean["order_hash"] == cut_run["order_hash"]
                for clean, cut_run in zip(sample, opposite, strict=True)
            )
        for field in METRICS:
            values = [row[field] for row in sample]
            if field in ("office", "office_clock", "bond", "idle_reports", "ascent"):
                values = [row[field] for row in sample if row["office"]]
            if field == "route_minimum_gift" and (policy, cash) != ("land", "256"):
                values = []
            result[field + "_low"] = min(values) if values else ""
            result[field + "_median"] = round(median(values), 2) if values else ""
            result[field + "_high"] = max(values) if values else ""
        yield result


def compare(instrumented, native, sample_count):
    by_key = {key(row): row for row in instrumented}
    assert len(by_key) == len(instrumented)
    assert len({row["seed"] for row in instrumented if row["group"] == "sample"}) == sample_count
    assert {key(row) for row in native} == {key(row) for row in instrumented if row["mine_cut"] == "0"}
    for clean in native:
        observed = by_key[key(clean)]
        for field in clean.keys() - METERS:
            assert observed[field] == clean[field], (key(clean), field)
    for row in instrumented:
        policy, route, cash = row["policy"], row["route"], row["windfall"]
        if (policy, route, cash) in (("land", "0", "256"), ("office", "1", "256"), ("joint", "1", "256")):
            pair = by_key[(*key(row)[:-1], "1")]
            usual = by_key[(*key(row)[:-1], "0")]
            if usual["cash_refusals"] == pair["cash_refusals"] == "0":
                assert usual["order_hash"] == pair["order_hash"], key(row)
                assert int(usual["cash"]) - int(pair["cash"]) == int(pair["mine_cut_amount"]), key(row)
                assert int(usual["mine_money"]) == int(pair["mine_cut_amount"]), key(row)
        if policy == "land" and int(cash) >= 256 and row["mine_cut"] == "0":
            assert row["order_hash"] == by_key[(*key(row)[:4], "256", "0")]["order_hash"], key(row)
    return len(native)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("temporary_data", type=Path)
    parser.add_argument("--capture", action="store_true",
                        help="replace the committed evidence tables with verified replay results")
    options = parser.parse_args()
    generated = options.temporary_data
    destination = Path(__file__).parent

    fields, instrumented = rows(generated / "replays.csv")
    _, native = rows(generated / "native.csv")
    matched = compare(instrumented, native, 1024)
    gates = (generated / "gates.csv").read_text()
    assert gates == (generated / "native-gates.csv").read_text()

    groups = defaultdict(list)
    for row in instrumented:
        if row["group"] == "sample":
            groups[tuple(row[name] for name in KEY[2:])].append(stats(row))
    summary = list(aggregate(groups))
    datasets = {
        "summary.csv": csv_text(list(summary[0]), summary),
        "representative.csv": csv_text(fields, (row for row in instrumented if row["group"] == "reference")),
        "gates.csv": gates,
    }
    for name, content in datasets.items():
        path = destination / name
        if options.capture:
            path.write_text(content)
        else:
            assert path.read_text() == content, path
    print(f"PASS {len(instrumented):,} town runs, {matched:,} runs matched against native R8, seven refusal and rite checks")


if __name__ == "__main__":
    main()
