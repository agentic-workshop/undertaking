"""ONO-090. Read signed prices and verify the worked examples by pad alone."""
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

mine = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[3] / "mine"
sys.path.insert(0, str(mine / "campaign"))
from playtest import E, ROM, Run, digest


def begin(folder, seed):
    t = Run(folder)
    t.launch(note=2, seed=seed)
    t.nav("WORKS")
    t.act("WITHDRAW")
    return t


def guest(folder, seed, family, cinder, salt):
    t = begin(folder, seed)
    try:
        t.travel(E["CITY"])
        t.district(7)
        assert t.r("cash") == 32
        t.pick(E["OP_REVIEW"] + E["ACT_CREDIT"], 1, "CONFIRM")
        assert "$48" in t.lines()[9] and "$56" in t.lines()[9]
        t.pick("OP_ACCEPT", target="NEWS")
        t.back("BANK")
        assert t.r("cash") == 80 and t.r("debt") == 56
        t.nav("LOANS")
        t.leaf(1)
        t.nav("NOTEBOOK", 0)
        t.pick(E["OP_REVIEW"] + E["ACT_LEND"], 0, "CONFIRM")
        assert "$26" in t.lines()[9] and t.lines()[9].endswith(f"${family}")
        t.pick("OP_ACCEPT", target="NEWS")
        t.back("NOTEBOOK")
        assert t.r("cash") == 54 and t.r("maturity", 0) == 4 and t.r("claim", 0) == family
        for good, price in ((E["CINDER"], cinder), (E["SALT"], salt)):
            t.district(4)
            t.nav("GOOD", good)
            assert any("Buy one" in s and s.endswith(f"${price}") for s in t.lines())
            t.act("BUY_GOOD", good)
            if good == E["CINDER"]:
                t.district(0)
                t.nav("MILL", 0)
                t.act("MAKE", 0, error="NEED_GOODS")
                assert t.r("inventory", good) == 1 and t.r("cash") == 54 - cinder
        t.district(0)
        t.nav("MILL", 0)
        before = t.r("cash")
        assert before == 54 - cinder - salt
        assert any("Make one" in s and "$4" in s for s in t.lines()), t.dump()
        t.act("MAKE", 0)
        assert t.r("cash") == before - 4 and t.r("turn") == 1
        assert [t.r("inventory", E[g]) for g in ("CINDER", "SALT", "GLASS")] == [0, 0, 1]
        receipts = t.r("receipts")
        t.shifts(4)
        assert t.r("receipts") >= receipts + family
        assert t.r("debt") == 40 and t.r("leverage") == 1
        assert not t.r("maturity", 0) and not t.r("claim", 0)
        return dict(deed=f"{seed:04X}", family=family, cinder=cinder, salt=salt,
                    glass_cost=cinder + salt + 4, left=before - 4, debt_after_four=t.r("debt"))
    finally:
        t.stop()


def council(folder):
    t = begin(folder, 0x51A7)
    try:
        t.shifts(earn=125)
        for pit in (E["RED_PIT"], E["DEEP_PIT"]):
            t.travel(pit)
            t.commission(pit)
        t.travel(E["CITY"])
        t.district(5)
        assert all(t.lease(i, "owned") for i in range(3))
        rows = []
        for wait, working, bond in ((0, 2, 0), (8, 1, 18), (5, 0, 36)):
            t.shifts(wait)
            assert sum(not t.lease(i, "fault", "known") for i in range(3)) == working
            t.pick(E["OP_REVIEW"] + E["ACT_STAND"], 0, "CONFIRM")
            assert t.lines()[12].endswith(f"${bond}")
            t.pick("OP_BACK", target="COUNCIL")
            rows.append(dict(shift=t.r("turn"), open=working, quoted=bond))
        return rows
    finally:
        t.stop()


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        print(json.dumps(dict(rom=digest(ROM), guests=[
            guest(path / "a", 0x51A7, 37, 11, 9), guest(path / "b", 0x51A6, 34, 10, 15)],
            three_pits=council(path / "c")), indent=2))
