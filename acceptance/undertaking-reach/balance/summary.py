"""Read a completed run from stdin. All comparisons use the same deeds."""
import csv
from statistics import mean
import sys

rows = list(csv.DictReader(sys.stdin))
plans = ("road", "ore", "pair", "timber", "spa", "loop")
assert len(rows) == 1024 * 2 * len(plans)
assert len({(r["map"], r["sleeper"]) for r in rows}) == 48
keys = ("capital", "turn", "jobs", "cash", "residual", "exports", "units", "pre", "post")
for horizon in ("0", "64"):
    deeds = {p: {r["seed"]: {key: int(r[key]) for key in keys}
                 for r in rows if r["plan"] == p and r["horizon"] == horizon}
             for p in plans}
    seeds = deeds["road"].keys()
    assert len(seeds) == 1024 and all(d.keys() == seeds for d in deeds.values())
    print("Immediate election" if horizon == "0" else "Operate until shift 64")
    print("plan", *keys, "fastest_including_ties")
    for p, scores in deeds.items():
        fastest = sum(scores[s]["turn"] == min(d[s]["turn"] for d in deeds.values()) for s in seeds)
        print(p, *(f"{mean(r[k] for r in scores.values()):.1f}" for k in keys), fastest)
    for first, second in (("loop", "spa"), ("loop", "pair"), ("ore", "road")):
        for key in ("turn", "cash", "residual", "pre", "post"):
            diff = [deeds[first][s][key] - deeds[second][s][key] for s in seeds]
            print(first, "minus", second, key, f"mean {mean(diff):.1f}",
                  "lower", sum(v < 0 for v in diff), "higher", sum(v > 0 for v in diff))
