#!/usr/bin/env python3
"""Compare two verified Hours controller archives and the fresh deed's SRAM."""
from argparse import ArgumentParser
import base64
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory


HERE = Path(__file__).resolve().parent
HOURS = Path("acceptance/undertaking-hours")


def read_traces(files, index):
    return {name: json.loads(files[f"{name}/trace.json"]) for name in index["stages"]}


def compare_traces(signed, illustrated, signed_index, illustrated_index):
    old, new = read_traces(signed, signed_index), read_traces(illustrated, illustrated_index)
    assert old.keys() == new.keys(), "The campaign stage names differ"
    changed_screens, changed_text, changed_batteries, changed_buttons, changed_state = [], [], [], [], []
    changed_frames, shifted_inputs, capture_deltas = {}, {}, Counter()
    for stage, trace in sorted(new.items()):
        prior = old[stage]
        assert prior["captures"].keys() == trace["captures"].keys(), stage
        for label, shot in trace["captures"].items():
            former = prior["captures"][label]
            assert shot.get("page") == former.get("page"), (stage, label)
            name = f"{stage}/{label}"
            if illustrated[f"{name}.png"] != signed[f"{name}.png"]:
                changed_screens.append(name)
            if shot.get("lines") != former.get("lines"):
                changed_text.append(name)
            capture_deltas[shot["frame"] - former["frame"]] += 1
        if illustrated[f"{stage}/book.sav"] != signed[f"{stage}/book.sav"]:
            changed_batteries.append(stage)
        if [edge[1:] for edge in trace["pad"]] != [edge[1:] for edge in prior["pad"]]:
            changed_buttons.append(stage)
        for field in ("final", "parent", "ending", "hold_frames", "source_sha256", "journal_records"):
            if trace[field] != prior[field]:
                changed_state.append([stage, field])
        if trace["frames"] != prior["frames"]:
            changed_frames[stage] = [prior["frames"], trace["frames"]]
        if trace["pad"] != prior["pad"]:
            shifted_inputs[stage] = sum(a[0] != b[0] for a, b in zip(trace["pad"], prior["pad"]))
    return {
        "stages": illustrated_index["stage_count"],
        "captures": illustrated_index["capture_count"],
        "pad_presses": illustrated_index["input_count"],
        "illustrated_frames": illustrated_index["frame_count"],
        "signed_frames": signed_index["frame_count"],
        "changed_lcd_png": changed_screens,
        "changed_screen_text": changed_text,
        "changed_full_batteries": changed_batteries,
        "changed_pad_button_sequences": changed_buttons,
        "changed_final_states": changed_state,
        "changed_stage_frames_signed_then_illustrated": changed_frames,
        "shifted_pad_event_counts": shifted_inputs,
        "capture_frame_deltas": capture_deltas,
    }


def deed_sram(files, player, journal_records):
    trace = json.loads(files["deed/trace.json"])
    native = files["deed/book.sav"]
    plan = {
        "rom": trace["rom_sha256"], "html": sha256(player.read_bytes()).hexdigest(), "books": {},
        "routes": [{"name": "deed", "parent": None, "frames": trace["frames"], "pad": trace["pad"],
                    "eyes": {}, "handoverOnly": {}}],
    }
    with TemporaryDirectory(prefix="hours-deed-") as temporary:
        path = Path(temporary) / "plan.json"
        path.write_text(json.dumps(plan))
        log = subprocess.check_output(["node", str(HERE / "replay.cjs"), str(player), str(path)], text=True)
    result, = (json.loads(line.removeprefix("BINJGB_RESULT ")) for line in log.splitlines()
               if line.startswith("BINJGB_RESULT "))
    binjgb = base64.b64decode(result["finalRam"], validate=True)
    exported = base64.b64decode(result["saved"], validate=True)
    records = journal_records(native, "deed")
    assert records == journal_records(binjgb, "deed")
    assert binjgb == exported
    changed = [i for i, (a, b) in enumerate(zip(native, binjgb)) if a != b]
    return {
        "unsigned_bytes_different": len(changed),
        "signed_bytes_equal": sum(record["size"] + 13 for record in records),
        "native_sha256": sha256(native).hexdigest(),
        "binjgb_sha256": sha256(binjgb).hexdigest(),
    }


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("illustrated", type=Path, help="Verified journey ZIP from the illustrated ROM")
    parser.add_argument("--signed", type=Path, default=HOURS / "journeys/journals.zip")
    parser.add_argument("--illustrated-player", type=Path, help="Linked player for the optional fresh-deed check")
    parser.add_argument("--signed-player", type=Path, default=HOURS / "release/Undertaking.html")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run without Python optimization to retain the checks")
    sys.path.insert(0, str(HOURS / "journeys"))
    from archive import journal_records, verify

    old, old_index = verify(args.signed)
    new, new_index = verify(args.illustrated)
    report = compare_traces(old, new, old_index, new_index)
    report["signed_archive_sha256"] = sha256(args.signed.read_bytes()).hexdigest()
    report["illustrated_archive_sha256"] = sha256(args.illustrated.read_bytes()).hexdigest()
    if args.illustrated_player:
        signed = deed_sram(old, args.signed_player, journal_records)
        illustrated = deed_sram(new, args.illustrated_player, journal_records)
        assert signed == illustrated, "The fresh deed's power-on SRAM difference changed"
        report["fresh_deed_sram"] = illustrated
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
