#!/usr/bin/env python3
"""Verify the Clock campaign archive against the published Hours journeys."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HOURS = Path(__file__).resolve().parents[3] / "undertaking-hours"
sys.path.insert(0, str(HOURS / "journeys"))

from archive import verify

FIELD_JOURNALS = {"gallery", "gallery-check", "depths", "depths-check"}
# Live field simulation progresses with LCD polls. The original routes still
# assert the topology, quantities and machinery behavior at their checkpoints.
FIELD_READINGS = {
    "gallery-check": {"shift", "leader.loyalty", "leader.corruption"},
    "depths": {"leader.xp"},
    "depths-check": {"leader.xp", "extracted", "goods"},
}


def state_changes(old, new):
    assert old.keys() == new.keys()
    changes = {}
    for name, previous in old.items():
        current = new[name]
        if previous == current:
            continue
        if isinstance(previous, dict):
            changes.update({f"{name}.{key}": value
                            for key, value in state_changes(previous, current).items()})
        else:
            changes[name] = [previous, current]
    return changes


def read_trace(files, stage):
    return json.loads(files[f"{stage}/trace.json"])


def compare(signed, clock):
    old, before = verify(signed)
    new, after = verify(clock)
    assert before["stages"].keys() == after["stages"].keys()
    assert before["stage_count"] == after["stage_count"] == 100
    assert before["capture_count"] == after["capture_count"] == 1017

    timings = {}
    controls = []
    changed_screens, changed_text = [], []
    changed_saves = {}
    changed_state = {}
    endings = {}
    capture_pages = Counter()
    readonly = 0
    slots = 0
    for stage in before["stages"]:
        a = read_trace(old, stage)
        b = read_trace(new, stage)
        assert a["parent"] == b["parent"] and a["ending"] == b["ending"], stage
        assert [x[1:] for x in a["actions"]] == [x[1:] for x in b["actions"]], stage
        assert a["captures"].keys() == b["captures"].keys(), stage
        for name, earlier in a["captures"].items():
            current = b["captures"][name]
            assert earlier["page"] == current["page"], (stage, name)
            capture_pages[current["page"]] += 1
            if earlier["sha256"] != current["sha256"]:
                changed_screens.append(f"{stage}/{name}")
            if earlier.get("lines") != current.get("lines"):
                changed_text.append(f"{stage}/{name}")

        diff = state_changes(a["final"], b["final"])
        assert diff.keys() <= FIELD_READINGS.get(stage, set()), (stage, diff)
        if "goods" in diff:
            old_goods, new_goods = diff["goods"]
            assert old_goods[:2] == new_goods[:2] and old_goods[3:] == new_goods[3:], (stage, diff)
        if diff:
            changed_state[stage] = diff

        old_save, new_save = old[f"{stage}/book.sav"], new[f"{stage}/book.sav"]
        if old_save != new_save:
            assert stage in FIELD_JOURNALS, stage
            changed_saves[stage] = {
                "bytes_changed": sum(x != y for x, y in zip(old_save, new_save)),
                "signed_sha256": a["battery_sha256"],
                "clock_sha256": b["battery_sha256"],
            }
        if a["source_sha256"] == a["battery_sha256"]:
            assert b["source_sha256"] == b["battery_sha256"], stage
            readonly += 1
        slots += len(b["journal_records"])

        if [x[1:] for x in a["pad"]] != [x[1:] for x in b["pad"]]:
            controls.append(stage)
        if a["frames"] != b["frames"]:
            timings[stage] = [a["frames"], b["frames"]]
        if b["ending"]:
            endings[stage] = {"ending": b["ending"], **{
                key: b["final"][key] for key in ("cash", "shift", "quarter", "clock")
            }}

    assert readonly == 33
    assert len(endings) == 14
    return {
        "clock": {key: after[key] for key in
                  ("rom_sha256", "symbols_sha256", "stage_count", "capture_count",
                   "input_count", "frame_count")},
        "clock_archive_sha256": sha256(clock.read_bytes()).hexdigest(),
        "signed_archive_sha256": sha256(signed.read_bytes()).hexdigest(),
        "signed_input_count": before["input_count"],
        "signed_frame_count": before["frame_count"],
        "matching_action_streams": after["stage_count"],
        "matching_final_readings": after["stage_count"] - len(changed_state),
        "matching_batteries": after["stage_count"] - len(changed_saves),
        "valid_v7_slots": slots,
        "unchanged_parent_journals": readonly,
        "endings": endings,
        "capture_pages": capture_pages,
        "changed_images": changed_screens,
        "changed_text": changed_text,
        "changed_batteries": changed_saves,
        "changed_final_readings_signed_then_clock": changed_state,
        "changed_stage_frames_signed_then_clock": timings,
        "changed_pad_sequences": controls,
    }


def main():
    if not __debug__:
        raise SystemExit("Run without Python optimization.")
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("clock", type=Path)
    parser.add_argument("--signed", type=Path, default=HOURS / "journeys" / "journals.zip")
    args = parser.parse_args()
    print(json.dumps(compare(args.signed, args.clock), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
