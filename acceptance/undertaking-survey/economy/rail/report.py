"""Summarise the ONO-138 model output, using only observed columns."""
from collections import Counter, namedtuple
import csv
import gzip
import statistics
import sys

with gzip.open(sys.argv[1] if len(sys.argv) > 1 else "seedrail.csv.gz", "rt") as source:
    rows = csv.reader(source)
    Deed = namedtuple("Deed", next(rows))
    deeds = [Deed(*map(int, row)) for row in rows]
assert [d.seed for d in deeds] == list(range(65536))
assert all(d.best == min(d.direct, d.abbey, d.relay) and d.saved == d.direct - d.best
           and d.via == (8, 10, 4)[d.changes] for d in deeds)


def describe(group):
    saved = [d.saved for d in group]
    print(f"{len(group):5d} deeds ({len(group)/len(deeds):6.2%})"
          f"  saved {min(saved)}..{max(saved)}  median {statistics.median(saved):g}"
          f"  mean {statistics.mean(saved):.2f}  total {sum(saved)}")
    print("  actual trip shifts", sorted(Counter(d.trip for d in group).items()))
    print("  minimum-price ties", sum((d.direct,d.abbey,d.relay).count(d.best)>1 for d in group))
    print("  $41 buys only the cheaper option", sum(d.best<=41<d.direct for d in group))


for changes in range(3):
    group = [d for d in deeds if d.changes == changes]
    print("Changes", changes)
    describe(group)
    print("  first lowest and highest savings", *(f"{f(group,key=lambda d:d.saved).seed:04X}"
          for f in (min,max)))
print("Any saving")
describe([d for d in deeds if d.saved])
print("All")
describe(deeds)
print("At $41 neither / both", sum(d.best>41 for d in deeds), sum(d.direct<=41 for d in deeds))
print("Road faster than cheapest train", sum(d.trip<d.train8 for d in deeds))
for key in ("direct", "best"):
    prices = [getattr(d, key) for d in deeds]
    print(key, min(prices), max(prices))
print("Selected deeds")
for index in (0x51A7, 0x0045, 0x015C, 0x0060, 0x00E7, 0x006E, 0x0198, 0x66D5):
    print(f"{index:04X}", deeds[index])
