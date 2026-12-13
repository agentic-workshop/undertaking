"""Check the size optimisation and all fresh shift observations."""
import json
from runpy import run_path
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
BUILD = HERE.parents[2] / "mine/build/campaign"


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(folder):
    report = json.loads((HERE / "link.json").read_text())
    links = report["links"]
    old, first, new = (links[key]["banks"] for key in ("mac_r8", "first", "scoped"))
    assert len(old) == len(first) == len(new) == 64
    assert sum(first) - sum(new) == 16 * 126
    assert {i for i in range(64) if old[i] != new[i]} == {22, 23, 27, 59}
    assert new[0] == 16364 and max(new) <= 16384
    proof = json.loads((BUILD / "playtest/qualification.json").read_text())
    source = HERE.parent / "shifts"
    assert digest(source / "receipt.json") == report["initial_shift_receipt"]
    baseline = json.loads((source / "receipt.json").read_text())
    for name, ext in (("rom", "gbc"), ("symbols", "noi")):
        key = name + "_sha256"
        assert baseline["candidate"][key] == links["first"][name]
        assert digest(BUILD / ("undertaking." + ext)) == proof[key]
        baseline["candidate"][key] = links["scoped"][name]
    assert sha256((json.dumps(baseline,indent=2)+"\n").encode()).hexdigest()==report["final_shift_receipt"]
    assert proof["fixed_wram_free"] == 39 and proof["used_bytes"] == sum(proof["bank_bytes"])
    if proof["rom_sha256"] != links["scoped"]["rom"]:
        # ONO-155 follows the measured bank reduction with a separate
        # change to the displayed receipts. Keep both baselines strict.
        assert len(proof["bank_bytes"])==64
        assert {i:n-new[i] for i,n in enumerate(proof["bank_bytes"]) if n!=new[i]} == {
            21:222, 22:306, 23:268, 59:2}
        assert proof==json.loads((HERE.parent/"release/checks/qualification.json").read_text())
        run_path(str(HERE.parent/"orders/check.py"))["compare"](folder)
        print("PASS scoped readout saved 2,016 bytes, subsequent order receipts added 798")
        return
    assert proof["bank_bytes"] == new and proof["symbols_sha256"]==links["scoped"]["symbols"]
    assert digest(folder / "receipt.json") == report["final_shift_receipt"]
    assert baseline == json.loads((folder / "receipt.json").read_text())
    for recorded in [source / "nine-bells-shift-0.sav", *source.glob("*/*.png")]:
        assert digest(recorded) == digest(folder / recorded.relative_to(source))
    print("PASS 2,016 bytes saved, native shifts, LCDs and battery unchanged")


if __name__ == "__main__":
    assert __debug__
    check(Path(sys.argv[1]))
