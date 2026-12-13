#!/usr/bin/env python3
"""Collect one paired audit's totals and a selection of native LCDs."""

from argparse import ArgumentParser
import json
from pathlib import Path
from shutil import copyfile

import audit


PLATES = {
    "rail": ("first/branch-detail", "third/whole-system"),
    "services": ("outward/lacuna-running", "return/next-loads"),
    "panorama": ("bridge", "bridge-plan"),
    "pans": (),
    "freight": ("contracts/all-orders", "dispatch/panorama", "dispatch/review-chart",
                "dispatch/review-detail", "dispatch/review-quote"),
    "saturation": ("build/complete", "verify/panorama"),
}
WRITES = ("vram_writes palette_writes direct_oam dma blocked_vram blocked_palette "
          "blocked_oam active_dma active_scroll active_lcdc empty_obj_switches clipped").split()


def read(path):
    return json.loads(path.read_text())


def records(case, route):
    if case == "services":
        return {"outward": route["outward"], "return": route["return_to_orra"]}
    if case == "panorama":
        return {"": route["replay"]}
    if case == "pans":
        return {"": route}
    return {row["name"]: row for row in route["boots"]}


def totals(samples):
    return dict(
        boots=len(samples), frames=sum(s["frames"] for s in samples),
        observed_lcd_frames=sum(s["monitored_scanouts"] for s in samples),
        lowest_sp=hex(min(s["counters"]["lowest_sp"] for s in samples)),
        stack_floor=hex(audit.GUARD), stack_reserve=min(s["reserve"] for s in samples),
        objects=max(s["max_visible_objects"] for s in samples),
        objects_per_line=max(s["max_per_line"] for s in samples),
        uniform_before_entry=sum(len(s["uniform"]) for s in samples),
        uniform_after_entry=sum(sum(n >= s["entered"] for n in s["uniform"]) for s in samples),
        counters={k: sum(s["counters"][k] for s in samples) for k in WRITES},
    )


def network(route):
    def reading(state):
        goods = "cinder salt ichor glass tonic coil seal".split()
        return dict(turn=state["turn"], cash=state["cash"], receipts=state["receipts"],
                    lines=state["rail"].bit_count(), charters=state["contracts"].bit_count(),
                    orders=state["freight"].bit_count(), stock=dict(zip(goods, state["stock"])),
                    insight=state["insight"], agitation=state["agitation"])
    final = route["boots"][-1]["closing"]
    return dict(loaded=reading(route["loaded"]), delivered=reading(route["delivered"]),
                after_lift=dict(turn=final["turn"], lines=final["lines"],
                                orders=final["orders"].bit_count()))


def collect(root, dest):
    manifest = read(root / "audit.json")
    result = {k: v for k, v in manifest.items() if k != "cases"}
    cases, images, observations = {}, [], []
    (dest / "screens").mkdir(parents=True, exist_ok=True)
    for case, selected in PLATES.items():
        source = root / case
        native, other = source / "sameboy", source / "pyboy"
        a, b = (read(f / "route.json") for f in (native, other))
        assert a["rom_sha256"] == b["rom_sha256"] == result["rom_sha256"]
        samples = read(native / "monitor.json")
        oam = read(other / "shots.json")
        left, right = records(case, a), records(case, b)
        assert list(left) == list(right) and len(left) == len(samples)
        journals, steps, paired, presses = [], {}, 0, 0
        for name, sample in zip(left, samples):
            x, y = left[name], right[name]
            opening = "welcome" if "welcome" in x["captures"] else "restored"
            sample["entered"] = x["captures"][opening]["frame"]
            assert sample["frames"] == x["frames"]
            audit.check(sample)
            assert [p[1:] for p in x["pad"]] == [p[1:] for p in y["pad"]]
            assert x["journal_records"] == y["journal_records"]
            journals.extend(x["journal_records"])
            presses += len(x["pad"])
            assert x["captures"].keys() == y["captures"].keys()
            for stem, frame in x["captures"].items():
                if frame["page"] not in audit.PAGES:
                    continue
                matched = y["captures"][stem]
                assert frame["page"] == matched["page"] and frame["turn"] == matched["turn"]
                key = Path(name) / (stem + ".png")
                for path, item in ((native / key, frame), (other / key, matched)):
                    assert audit.playtest.digest(path) == item["sha256"]
                comparison = audit.compare_lcd(source, key, oam[key.as_posix()])
                if comparison["changed"]:
                    steps[key.as_posix()] = comparison
                else:
                    paired += 1
                if key.with_suffix("").as_posix() in selected:
                    assert not comparison["changed"]
                    target = Path("screens") / f"{case}-{stem}.png"
                    copyfile(native / key, dest / target)
                    images.append(dict(path=target.as_posix(), case=case, page=frame["page"],
                                       shift=frame["turn"], source=key.as_posix(),
                                       sha256=frame["sha256"]))
        observations.extend(samples)
        row = cases[case] = dict(**totals(samples), presses=presses, matched_rgb555=paired,
                                 sameboy_pad_sha256=audit.playtest.digest(native / "pad.json"),
                                 pyboy_pad_sha256=audit.playtest.digest(other / "pad.json"))
        row["sp_by_boot"] = {name or case: s["lowest_sp"] for name, s in zip(left, samples)}
        if journals:
            row["journals"] = list({record["sha256"]: record for record in journals}.values())
        if steps:
            row["train_steps"] = steps
        if case == "panorama":
            row.update(region=a["region"], town=a["town"])
        if case == "pans":
            row.update(moves=a["movements"], sameboy_pan_frames=a["observed_lcd_frames"],
                       pyboy_pan_frames=b["observed_lcd_frames"])
        if case == "freight":
            assert network(a) == network(b)
            row.update(network(a))
        if case == "saturation":
            row["lines_by_boot"] = [r["closing"]["lines"] for r in a["boots"]]
    assert len(images) == sum(map(len, PLATES.values()))
    overall = totals(observations)
    overall["matched_rgb555"] = sum(c["matched_rgb555"] for c in cases.values())
    overall["train_steps"] = sum(len(c.get("train_steps", {})) for c in cases.values())
    result.update(seed="51A7", totals=overall, cases=cases, screens=images)
    (dest / "summary.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS", overall["frames"], "SameBoy frames,", overall["matched_rgb555"],
          "matching captures,", overall["stack_reserve"], "stack bytes spare")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions to check the evidence")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("dest", type=Path)
    args = parser.parse_args()
    collect(args.root, args.dest)
