"""Exercise every interview on the compiled campaign with ordinary pad inputs."""
from pathlib import Path
import json

from playtest import E, BUILD, Run, intro


def qualify(folder: Path):
    portraits = {}
    results = []
    for seed in (0x51a7, 0xcafe):
        t = Run(folder)
        t.out = folder / f"{seed:04x}"
        t.out.mkdir(exist_ok=True)
        t.launch(seed=seed)
        t.desk()
        t.nav("OFFICERS")
        t.capture("roster")
        seen = set()
        for i in range(E["STAFF"]):
            name = t.agent(i, "name")
            expected = E["I_FACE0"] + ((name-1) % 6) if i else E["I_RIDER"]
            assert expected not in seen
            seen.add(expected)
            if expected in portraits:
                continue
            t.nav("OFFICER", i)
            tag = "inez" if not i else "face" + str(expected - E["I_FACE0"])
            assert t.u("art") == expected and t.u("start") == 10
            patches = t.m[t.v+intro.PATCHES]
            assert 0 < patches <= 24
            # Hold still until successive cels have been on the LCD for
            # at least two full frames. Only examine the portrait area.
            pictures = {}
            for mark, when in [("at-rest", 6), ("voice", 14), ("glint", 21), ("eyes", 96)]:
                t.wait(lambda: when <= t.u("frame") <= when + 1, 70 if when < 30 else 95)
                t.check("OFFICER")
                t.capture(f"{tag}-{mark}")
                pictures[mark] = t.p.screen.image.crop((0,0,160,80)).tobytes()
            assert len(set(pictures.values())) >= (4 if i else 3), (tag, t.u('frame'))
            portraits[expected] = {"portrait": tag, "name_id": name, "seed": f"{seed:04x}",
                                   "patches": patches, "different_frames": len(set(pictures.values()))}
            t.back("OFFICERS")
        results.append(t.stop()[0])
    assert len(portraits) == 7
    return {"portraits": list(portraits.values()), "runs": results}


if __name__ == "__main__":
    out = BUILD / "playtest" / "portraits"
    report = qualify(out)
    (out / "portraits.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", len(report["portraits"]), "animated officer portraits")
