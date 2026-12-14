"""Bind the offline Accounts edition to the recorded trial evidence."""
import argparse
import base64
import csv
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TRIAL = HERE.parents[1]
BALANCE = TRIAL.with_name("undertaking-balance")
JOURNEYS = TRIAL / "journeys"
OUT = HERE.parent / "Accounts.html"
CITY_CAPTURES = {
    "fourth-block-quote": "Fourth block",
    "ichor-lot-quote": "Ichor quote",
    "mature-estate-quote": "Mature estate",
    "chapel-2-quote": "Repeat Chapel",
    "chapel-2-first-offering": "After one offering",
    "city-before-election": "Full city",
    "council-quote": "Council bond",
    "score": "The Warden",
}
WARRANT_CAPTURES = {
    "survey": {"01-survey": "East survey", "02-signed": "Signed permit"},
    "trigger": {
        "02-remote-charge": "Permit built",
        "03-home-report-in-transit": "Home report in transit",
        "04-completed-works": "Completed mine works",
    },
    "revoked": {"02-no-build": "Permit revoked"},
}


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def table(path):
    with path.open(encoding="utf-8", newline="") as source:
        return list(csv.DictReader(source))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(path, proof, title):
    png = path.read_bytes()
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    assert png[16:24] == bytes([0, 0, 0, 160, 0, 0, 0, 144]), path
    assert hashlib.sha256(png).hexdigest() == proof["sha256"], path
    assert proof["seed"] == "51A7", path
    return dict(title=title, shift=proof["turn"], cash=proof["cash"],
                src="data:image/png;base64," + base64.b64encode(png).decode("ascii"))


def city(rom, arm, mask, finish, summary):
    folder = JOURNEYS / "city" / arm
    proof, rows = read(folder / "proof.json"), table(folder / "ledger.csv")
    assert proof["rom_sha256"] == rom and proof["rules"] == mask
    assert proof["initial_save_sha256"] == sha(BALANCE / "pad/visits/shift-11.sav")
    assert proof["chapel_trips"] == 4
    points = {}
    before = rows[0]
    for row in rows:
        shift, cash, receipts, expenses, owned, clock = (
            int(row[key]) for key in ("shift", "cash", "receipts", "expenses", "deeds", "clock")
        )
        assert cash == receipts - expenses
        assert int(row["before_shift"]) == int(before["shift"])
        assert int(row["before_expenses"]) == int(before["expenses"])
        # Later settlements replace earlier rows within the same recorded shift.
        points[shift] = dict(cash=cash, spent=expenses - int(rows[0]["expenses"]),
                             owned=owned, clock=clock)
        before = row

    def expense(row):
        return int(row["expenses"]) - int(row["before_expenses"])

    def receipts(row):
        return int(row["receipts"]) - int(row["before_receipts"])

    assert list(points) == list(range(11, 151))
    assert points[11] == dict(cash=277, spent=0, owned=0, clock=0)
    assert (points[150]["cash"], points[150]["owned"], points[150]["clock"]) == (finish, 126, 19)
    assert points[145]["owned"] == 126 and rows[-1]["label"] == "Warden ending"
    assert int(rows[-1]["resolve"]) == 4
    purchases = [r for r in rows if r["action"] == "BUY_GOOD" and r["argument"] == "4"]
    wards = [r for r in rows if r["action"] == "WARD"]
    upkeep = int(rows[-1]["ward_spent"]) - sum(
        int(r["quoted"]) for r in rows if r["action"] in ("BLOCK", "REPAIR")
    )
    totals = dict(
        raw=sum(receipts(r) for r in rows if r["action"] == "SELL_LOT"),
        wards=int(rows[-1]["gross"]) - upkeep - int(rows[-1]["ward_pending"]),
        upkeep=upkeep,
        tonic_cost=sum(expense(r) for r in purchases),
        tonic_used=sum(int(r["before_tonics"]) - int(r["tonics"]) for r in wards),
        min_cash=min(int(r["cash"]) for r in rows),
        offerings=len(wards),
    )
    assert tuple(totals.values()) == summary
    return dict(points=list(points.values()), totals=totals, captures={
        key: capture(folder / (key + ".png"), proof["captures"][key], title)
        for key, title in CITY_CAPTURES.items()
    })


def outcome(row):
    counts = ("deeds", "wardens", "full", "both", "map_majority", "devoured_clock", "study_cap")
    medians = ("owned", "cash", "final_shift", "work", "min_cash")
    values = {k: int(row[k]) for k in counts}
    values.update({k: float(row[k].split("/")[1]) for k in medians})
    assert values["both"] <= min(values["wardens"], values["full"])
    assert max(values[k] for k in ("wardens", "full", "map_majority")) <= values["deeds"]
    assert sum(int(row[k]) for k in ("both", "warden_only", "ownership_only", "neither")) == values["deeds"]
    return values


def councils():
    paths = TRIAL / "council"
    matrix, caps = {}, {}
    cohorts = {"sample": 1024, "holdout": 128}

    def select(path, masks, policies):
        for row in table(path):
            if row["group"] not in cohorts or row["gift"] != "0" or row["hold_raw"] != "0":
                continue
            if int(row["mask"]) not in masks or row["policy"] not in policies:
                continue
            assert int(row["deeds"]) == cohorts[row["group"]]
            cap = row["chapel_cap"] + "/" + row["upkeep_cap"]
            yield cap, row["group"], row["policy"], row["mask"], outcome(row)

    for cap, group, policy, mask, values in select(paths / "matrix.csv", range(32), ("warden", "estate")):
        policies = matrix.setdefault(cap, {}).setdefault(group, {}).setdefault(mask, {})
        assert policy not in policies
        policies[policy] = values
    for cap, group, policy, _, values in select(paths / "calibration.csv", (31,), ("warden", "estate", "guarded")):
        policies = caps.setdefault(cap, {}).setdefault(group, {})
        assert policy not in policies
        policies[policy] = values

    cap_ids = {"2/1", "2/2", "2/3", "3/1", "3/2", "3/3"}
    assert set(matrix) == {"2/2", "3/3"} and set(caps) == cap_ids
    for cap, groups in matrix.items():
        assert set(groups) == set(cohorts)
        for group, deeds in cohorts.items():
            masks = groups[group]
            assert set(masks) == {str(i) for i in range(32)}
            for mask in range(32):
                row = masks[str(mask)]
                assert set(row) == {"warden", "estate"}
                assert row["warden"]["wardens"] == deeds
                assert row == masks[str(mask ^ 16)]
            assert masks["31"]["estate"] == caps[cap][group]["estate"]
            assert masks["31"]["warden"] == caps[cap][group]["warden"]
    for groups in caps.values():
        assert set(groups) == set(cohorts)
        for group, deeds in cohorts.items():
            assert set(groups[group]) == {"warden", "estate", "guarded"}
            assert groups[group]["warden"]["wardens"] == deeds
    assert matrix["2/2"]["sample"]["31"]["estate"]["both"] == 626
    assert matrix["3/3"]["sample"]["31"]["estate"]["both"] == 86
    assert matrix["2/2"]["holdout"]["31"]["estate"]["both"] == 81
    assert matrix["3/3"]["holdout"]["31"]["estate"]["both"] == 11
    # The full census runs all six cap pairs for these two routes. Keep
    # the 32 independent masks on their original matched cohorts only.
    census = read(paths / "census/caps.json")
    ordinary = read(paths / "census/proof.json")["all_deeds"]
    assert census["study_cap"] == 210 and census["deeds"] == dict(all=65536, **cohorts)
    assert set(census["caps"]) == cap_ids
    for cap, groups in caps.items():
        groups["all"] = {}
        for option, name in (("estate", "estate"), ("guarded", "early_office")):
            data = census["caps"][cap][name]
            for group in cohorts:
                for field in ("wardens", "both", "full", "devoured_clock", "study_cap"):
                    assert data[group][field] == groups[group][option][field]
            row = data["all"]
            assert row["both"] + row["warden_only"] == row["wardens"]
            assert row["wardens"] + row["ownership_only"] + row["neither"] == 65536
            groups["all"][option] = dict(deeds=65536, **row)
    assert all(ordinary[k]["counts"]["wardens"] == 65536
               for k in ("classic_warden", "playable_warden", "first_trial_warden"))
    return matrix, caps


def workload():
    data = read(TRIAL / "workload/results.json")
    assert data["sample_deeds"] == 256
    groups = {
        "home": ("baseline", "longer", "combined", "combined_service"),
        "two": ("two_hold", "two_all_manual_hold", "two_all_hold"),
    }
    selected = {}
    for group, plans in groups.items():
        selected[group] = {}
        for plan in plans:
            selected[group][plan] = {}
            for shift in ("12", "24", "48", "72"):
                row = data["statistics"][plan][shift]
                selected[group][plan][shift] = {
                    **{k: row["deeds"][k] for k in ("commission", "cutoff_shippers",
                       "shaw_deaths", "service_deeds", "red_recovery", "first_return")},
                    **{k: row["median"][k] for k in ("cash", "net_of_note", "home_sold",
                       "last_ship", "owner_orders", "travel_bells")},
                }
    for plan, built, deaths, shipping, serviced in (
        ("combined", 183, 171, 69, 0), ("combined_service", 249, 43, 201, 175)
    ):
        row = selected["home"][plan]["48"]
        assert (row["commission"], row["shaw_deaths"], row["cutoff_shippers"],
                row["service_deeds"]) == (built, deaths, shipping, serviced)
    return selected


def exchange_and_warrant(rom):
    exchange, warrant = JOURNEYS / "exchange", JOURNEYS / "warrant"
    trade, permit = read(exchange / "trace.json"), read(warrant / "trace.json")
    assert trade["rom"] == permit["rom_sha256"] == rom, "Refresh the exchange and warrant evidence for the trial ROM"
    trade_arms = {}
    for arm, rules, proceeds in (("classic", 0, 399), ("all", 31, 208)):
        variant = trade["variants"][arm]
        sale = variant["sale"]
        assert variant["rules"] == rules
        assert sale["units"] == 21 and sale["proceeds"] == proceeds
        assert sale["before"] == trade["variants"]["classic"]["sale"]["before"]
        assert (sale["before"]["cash"], sale["before"]["shelf"], sale["before"]["held"]) == (323, 8, 21)
        assert (sale["after"]["cash"], sale["after"]["shelf"], sale["after"]["held"]) == (323 + proceeds, 29, 0)
        assert sale["before"]["turn"] == sale["after"]["turn"] == 22
        trade_arms[arm] = dict(proceeds=proceeds, before=sale["before"]["cash"], after=sale["after"]["cash"],
                               captures={key: capture(exchange / arm / "journey" / (key + ".png"),
                                                       variant["lcd"][key], title)
                                         for key, title in (("quote", "Ichor quote"), ("receipt", "Ichor receipt"))})

    asserts = {"signed": (195, 65, 2), "revoked": (218, 67, 1)}
    permit_shifts = {}
    for arm, expected in asserts.items():
        row = permit["trigger_shift"][arm]
        home = row["home_pit"]
        assert (row["house"], home["east"], len(home["drills"])) == expected
        assert (row["shift"], home["report_turn"], home["dispatch_turn"], home["dispatch_due"]) == (29, 27, 29, 2)
        permit_shifts[arm] = dict(cash=row["house"], east=home["east"], drills=len(home["drills"]))
    permit_frames = {
        name: capture(warrant / folder / (name + ".png"), permit[folder]["captures"][name], title)
        for folder, frames in WARRANT_CAPTURES.items() for name, title in frames.items()
    }
    return trade_arms, dict(rows=permit_shifts, captures=permit_frames)


def evidence():
    rom = read(JOURNEYS / "city/combined/proof.json")["rom_sha256"]
    assert len(rom) == 64 and all(c in "0123456789abcdef" for c in rom)
    accounts = {
        "combined": city(rom, "combined", 31, 396, (260, 2398, 716, 782, 28, 107, 16)),
        "control": city(rom, "control", 0, 1719, (479, 3100, 0, 438, 16, 121, 16)),
    }
    for key in CITY_CAPTURES:
        assert accounts["combined"]["captures"][key]["shift"] == accounts["control"]["captures"][key]["shift"]
    exchange, warrant = exchange_and_warrant(rom)
    matrix, caps = councils()
    return dict(rom=rom, city=accounts, matrix=matrix, caps=caps,
                mine=workload(), exchange=exchange, warrant=warrant)


def document():
    template = (HERE / "sheet.html").read_text(encoding="utf-8")
    code = (HERE / "trial.js").read_text(encoding="utf-8")
    style = (HERE / "trial.css").read_text(encoding="utf-8")
    data = json.dumps(evidence(), ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    for marker, content in (("TRIAL_STYLE", style), ("TRIAL_SCRIPT", code), ("DATA", data)):
        token = "/*" + marker + "*/"
        assert template.count(token) == 1
        template = template.replace(token, content)
    return template


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify evidence and the generated offline book")
    args = parser.parse_args()
    encoded = document().encode("utf-8")
    if args.check:
        if OUT.read_bytes() != encoded:
            parser.exit(1, "Accounts.html is stale. Run pack.py.\n")
        print("Accounts.html matches the verified trial evidence")
    else:
        OUT.write_bytes(encoded)
        print(OUT)


if __name__ == "__main__":
    main()
