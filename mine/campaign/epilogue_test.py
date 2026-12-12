"""Read the mountain bargains and their consequences on the running cartridge.

All decisions use the Game Boy pad. Each branch begins with the actual battery
image saved by its city visit. No emulator snapshots or edits to the ledger.
"""
import json
from pathlib import Path

from playtest import BUILD, E, ROM, Run, digest


class RecallShaw(Run):
    def recruit(self, i, station):
        super().recruit(i, station)
        if i == 0 and station == E["HOME_PIT"]:
            # The first severe incident can move when freight improves.
            # Recall Shaw in the branches that require a clear death roll.
            self.act("ASSIGN", 0)
            assert not self.lease(E["HOME_PIT"], "officer")
            self.capture("recalled")


def city(folder, seed, note, recall):
    t = RecallShaw(folder) if recall else Run(folder)
    try:
        t.spread(note, seed)
        t.city()
        # Freight and the cost of repairs affect the remaining term. Pay only
        # what is still due so an unrelated loan cannot mask a later choice.
        t.shifts(earn=t.r("debt"))
        if t.r("debt"):
            t.district(7)
            t.nav("LOANS")
            t.act("SETTLE")
        assert t.r("where") == E["CITY"] and not t.r("debt")
        assert not t.r("victory") and not t.r("crisis")
        t.save()
        shift = t.r("turn")
    finally:
        evidence, ram = t.stop()
    return shift, evidence, ram


def choice(t, case, path):
    if case == "broken-oath":
        # Keep a spare Tonic for the chapel when binding consumes one.
        t.obtain(E["TONIC"], 2)
    t.election(path)
    if case == "memorial":
        assert t.agent(0, "dead") == E["DEAD"]
        t.desk()
        t.nav("OFFICERS")
        assert "In memoriam" in t.lines()[4]
        t.capture("death-roll")
    elif case == "theft":
        t.district(8)
        t.capture("warehouse")
        t.act("TRADE")
        assert t.r("strikes") and t.r("heat")
    elif case == "mill":
        t.recruit(2, E["DISTRICT"])
        t.district(0)
        t.nav("MILL", 0)
        t.act("AUTOMATE", 0)
        assert t.lease(E["DISTRICT"], "autonomous")
        t.capture("standing-order")
    elif case == "broken-oath":
        t.travel(E["CHAPEL"])
        t.nav("OATH")
        t.capture("promise")
        t.act("PACT", 0)
        assert t.r("pact") and t.r("patron") == 0
        t.nav("PATHS")
        assert "The Bell Below" in t.lines()[8]
        t.capture("three-paths")
    elif case in ("invoice", "bank"):
        if t.r("where") != E["CITY"]:
            t.travel(E["CITY"])
        t.district(7)
        t.act("CREDIT", 1)
        t.nav("LOANS")
        t.capture("creditor")
    elif case == "late":
        t.desk()
        t.nav("SHIFT")
        # The final wait is cut short by the clock, even from a menu.
        for _ in range(12):
            if t.r("clock") <= 3:
                t.capture("last-shift")
            t.act("WAIT", 3)
            if t.r("ending"):
                break
        assert t.r("victory") and not t.r("clock")


def trials(t, path):
    t.travel(E["PEAK"], "ascent")
    t.check("MOUNT")
    t.capture("summit")
    t.act("RITE", path)
    spoken = []
    for i in range(3):
        t.check("CLASH")
        assert t.r("route") == path and t.r("round") == i
        lines = t.lines()
        assert lines[12] and lines[13].startswith("Give ")
        spoken.append(dict(power=lines[10], words=lines[12], offer=lines[13]))
        t.capture(f"trial-{i + 1}")
        t.act("ADVANCE", 0)
    assert len({line["words"] for line in spoken}) == 3
    return spoken


def branch(folder, seed, shift, ram, case, path, expected):
    t = Run(folder, ram=ram)
    try:
        t.resume(shift)
        assert t.r("seed") == seed and not t.r("debt")
        choice(t, case, path)
        conversation = [] if case == "late" else trials(t, path)
        t.check("END")
        assert t.r("ending") == (E["DEVOURED"] if case == "late" else path)
        assert bool(t.r("debt")) == (case in ("invoice", "bank"))
        if path == E["USURPED"]:
            assert t.r("pact") and t.r("patron") == 1 and t.r("sleeper") == 0
        lines = t.lines()
        text = " ".join(lines[11:15])
        assert expected in text, (case, text, t.dump())
        t.capture("ending")
        t.nav("SCORE")
        t.capture("score")
        t.back("END")
        assert t.lines()[10:15] == lines[10:15]
        state = {k: t.r(k) for k in ("ending", "turn", "clock", "strength", "sleeper",
                                     "pact", "patron", "strikes", "creditor", "debt")}
        state["reported_deaths"] = sum(t.agent(i, "dead") == E["DEAD"] for i in range(E["STAFF"]))
        state["standing_orders"] = sum(t.lease(i, "autonomous") for i in range(E["DISTRICT"], E["TITLES"]))
    finally:
        evidence = t.stop()[0]
    return dict(seed=f"{seed:04X}", saved_shift=shift, trials=conversation,
                title=lines[10], epilogue=text, state=state, replay=evidence)


def qualify(folder: Path):
    cases = (
        (0x19E2, 2, False, (("memorial", E["SEALED"], "Inez Shaw answers from below"),)),
        (0x51A7, 2, True, (
            ("theft", E["SEALED"], "paying back the money you took"),
            ("mill", E["SEALED"], "Each night you bury it"),
            ("broken-oath", E["ASCENDED"], "price of bread"),
            ("bank", E["ASCENDED"], "Vale's side of the desk"),
            ("late", E["SEALED"], "The snow comes in"),
        )),
        (0xCAFE, 3, False, (
            ("rival", E["USURPED"], "The Stag signs with a hoof"),
            ("invoice", E["USURPED"], "No date. No sum."),
        )),
    )
    anchors, endings = {}, {}
    for seed, note, recall, variations in cases:
        key = f"{seed:04X}"
        shift, anchors[key], ram = city(folder / key, seed, note, recall)
        for name, path, words in variations:
            endings[name] = branch(folder / name, seed, shift, ram, name, path, words)
    assert len({entry["epilogue"] for entry in endings.values()}) == len(endings)
    assert endings["rival"]["trials"][1]["words"] == endings["invoice"]["trials"][1]["words"]
    return dict(rom_sha256=digest(ROM), city_visits=anchors, endings=endings)


if __name__ == "__main__":
    out = BUILD / "playtest" / "epilogues"
    report = qualify(out)
    (out / "epilogues.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS", len(report["endings"]), "different endings by pad")
