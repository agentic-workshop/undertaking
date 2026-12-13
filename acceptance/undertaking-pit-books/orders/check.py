"""Compare the final receipts with R8, the first readout and an optional fresh run."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
PIT = HERE.parent
CHANGES = {"one-mine":14, "dry-mine":14, "red-abbey-one-mine":14, "three-orders":8}


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def compare(folder=None):
    assert __debug__, "Run without Python optimisation"
    original = read(PIT/"shifts/receipt.json")
    final = read(HERE/"receipt.json")
    old, new = original["candidate"], final["candidate"]
    assert original["r8"] == final["r8"]
    q = read(PIT/"release/checks/qualification.json")
    assert (new["rom_sha256"], new["symbols_sha256"]) == (q["rom_sha256"], q["symbols_sha256"])
    assert q["album_bytes"] == 1600 and q["realm_bytes"] == 1008 and q["fixed_wram_free"] == 39
    assert new["opening"] == old["opening"]
    assert new["journal_sha256"] == old["journal_sha256"] == digest(PIT/"shifts/nine-bells-shift-0.sav")
    assert len(new["checkpoints"]) == 27 and new["checkpoints"].keys() == old["checkpoints"].keys()
    changes = {}
    for name, row in new["checkpoints"].items():
        for baseline in (old,final["r8"]):
            before = baseline["checkpoints"][name]
            assert before["accounts"] == row["accounts"] and before["page"] == row["page"], name
        previous = old["checkpoints"][name]["lines"]
        for i, (a,b) in enumerate(zip(previous,row["lines"],strict=True)):
            if a != b:
                assert name not in changes
                changes[name] = i
    assert changes == CHANGES
    for group in ("pad","actions"):
        expected = [x[1:] for x in new["route"][group]]
        for baseline in (old,final["r8"]):
            assert [x[1:] for x in baseline["route"][group]] == expected
    for name, record in new["route"]["captures"].items():
        path = HERE/"lcd" if name in CHANGES else PIT/"shifts/candidate"
        assert digest(path/(name+".png")) == record["sha256"], name
        if folder:
            assert digest(folder/"candidate"/(name+".png")) == record["sha256"], name
    if folder:
        assert digest(folder/"receipt.json")==digest(HERE/"receipt.json")
        assert digest(folder/"nine-bells-shift-0.sav")==new["journal_sha256"]
    evidence = read(HERE/"tonic/evidence.json")
    assert evidence["rom_sha256"] == q["rom_sha256"]
    assert evidence["symbols_sha256"] == q["symbols_sha256"]
    for directory, run in (("prepare",evidence["preparation"]),("appoint",evidence["appointment"]),
                           *((k,v["run"]) for k,v in evidence["visits"].items())):
        for name,picture in run["captures"].items():
            assert digest(HERE/"tonic"/directory/(name+".png")) == picture["sha256"]
    for branch, n in (("staffed",4),("unstaffed",0)):
        records = evidence["visits"][branch]["observations"]
        for name, used in (("before",0),("after-one",int(n>0)),("after-three",n)):
            a = records[name]["accounts"]
            assert a["ichor"] == a["salt"] == 5-used
            assert a["tonic"]+a["tonic_in_letter"]+a["tonic_pending"] == used
            assert a["ore_at_drills"] == a["ore_sold_last_shift"] == 0
    print("PASS 27 dated readings, native order totals, both Tonic branches and original battery")


if __name__ == "__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("fresh",type=Path,nargs="?")
    compare(parser.parse_args().fresh)
