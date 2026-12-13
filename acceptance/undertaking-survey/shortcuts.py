"""Exercise the two short routes printed on the quick-start card."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "mine/campaign"))
from tenders_test import boot, sample, ROM, digest

def press(t, buttons):
    for key in buttons.split():
        t.key(key)

def missing(t):
    t.resume(18)
    press(t, "select up up up up a right right a right")
    sample(t, "comparison", "Direct $35 Save $15", "Changes 2")
    press(t, "a right right")
    sample(t, "hospice", "Vein Abbey", "Coal Hospice", "Leg 3/3")
    press(t, "b down a")
    sample(t, "petition", "New track $20", "Restarts 1 freight order")
    assert t.r("turn") == 18 and t.r("cash") == 41
    t.key("a","LINK")
    sample(t, "joined", "Existing route $0")
    assert t.r("turn") == 19 and t.r("cash") == 22
    return {"new_lines": 1}

def avenue(t):
    t.resume(22)
    press(t, "left left left left left left up up up a down a")
    sample(t, "approach", "C3 > C2 > C1", "First deed C3")
    press(t, "down a")
    t.overlay()
    sample(t, "plan", "Survey to C1")
    press(t, "b up")
    assert t.r("turn") == 22 and t.r("cash") == 61
    for n in (3, 2, 1):
        press(t, "a a a b")
        t.check("APPROACH")
        assert t.r("turn") == 26-n
    sample(t, "owned", "Goal held C1")
    assert t.r("cash") == 51 and t.r("votes") == 3
    return {"new_deeds":3}

def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--journals", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args=parser.parse_args()
    results={"rom_sha256":digest(ROM)}
    for name, play in (("junction",missing), ("lamps",avenue)):
        branch=boot(args.out / name, args.journals / (name + ".sav"), play)
        print("PASS", name, len(branch["replay"]["pad"]), "presses")
        results[name]=branch
    (args.out/"directions.json").write_text(json.dumps(results,indent=2)+"\n")

if __name__=="__main__":
    main()
