"""ONO-063. Visit all 27 witnesses from the zero deed using the Game Boy pad.

Run with mine/campaign on PYTHONPATH after building the campaign cartridge.
Only the working cartridge's own save data passes between the two boots.
"""
from pathlib import Path

from playtest import BUILD, E, ROM, Run, digest


SURVEY = E["OP_ACTION"] + E["ACT_SURVEY"]
# This route tries each kind of offer once and files the other 19 reports.
# Costs are House expenses and rewards are gross receipts before the shift.
DEALS = {
    "Reuss Writ": (0, 0),
    "Reuss Terrace": (0, 26),
    "Vesna Bellows": (8, 0),
    "Vesna Baths": (5, 0),
    "Liv Crypt": (0, 22),
    "Strix Belfry": (7, 0),
    "Strix Dial": (0, 0),
    "Claret Barge": (10, 0),
}


def marked(t, field, h):
    return bool(t.r(field, h >> 3) & (1 << (h & 7)))


def survey(t, h, index):
    t.check("WILD")
    assert t.r("home") == h and not marked(t, "found", h)
    assert t.find(SURVEY, 0) is not None and t.find(SURVEY, 1) is not None
    title = " ".join(t.lines()[5].split())
    offer = int(title in DEALS)
    turn, owed = t.r("turn"), t.r("debt")
    quote = t.lines()[12 if offer else 11].strip()
    t.capture(f"visit-{index:02}")
    t.pick(SURVEY, offer, "NEWS")
    assert t.r("turn") == turn + 1 and marked(t, "found", h)
    assert marked(t, "bargain", h) == bool(offer)
    assert t.find(SURVEY) is None
    paid, received = t.r("act_cost"), t.r("act_value")
    if offer:
        assert DEALS[title] == (paid, received)
    else:
        assert not paid and received >= 6 and t.r("act_good") < E["RAW"]
        assert f"${received}" in quote
    if paid or received:
        assert f"${paid or received}" in t.lines()[10], t.dump()
    if title == "Reuss Writ":
        # The bank also collects its regular $4 instalment on the survey shift.
        assert owed > 28 and t.r("debt") == owed - 24 - 4
    if title == "Vesna Baths":
        assert t.r("inventory", E["TONIC"]) == 1
    if title == "Strix Dial":
        assert t.r("inventory", E["COIL"]) == 1
    t.capture(f"result-{index:02}")
    return dict(hex=h, title=title, private=bool(offer), choice=quote, shift=t.r("turn"),
                paid=paid, received=received, witness=t.lines()[7], omen=t.lines()[8],
                finding=t.lines()[9], leverage=t.r("leverage"))


def qualify(folder: Path):
    t = Run(folder / "deed")
    visited, hearings = {}, []
    boots = []
    try:
        t.launch(seed=0)
        t.shifts(earn=30)
        posts = {t.r("posts", i) for i in range(E["PLACES"])}
        wild = sorted(set(range(E["HEXES"])) - posts)
        assert len(wild) == 27
        for n in range(len(wild)):
            if n == 3:
                # Take a real loan just before the Reuss investigation.
                t.travel(E["CITY"])
                t.district(7)
                t.act("CREDIT", 1)
                assert t.r("debt") == 56
            if n % 3 == 0:
                h = next(h for h in wild if h not in visited)
                t.travel(E["NONE"], label=f"atlas-{n:02}", hex_id=h)
            else:
                lead = t.find("PG_RIDE")
                assert lead is not None, t.dump()
                h = t.options()[lead][1]
                assert h in wild and h not in visited
                t.nav("RIDE", h)
                t.act("TRAVEL", h)
            item = survey(t, h, n)
            visited[h] = item
            inquiry = item["title"].split()[0]
            if n % 3 == 0:
                assert inquiry not in hearings
                hearings.append(inquiry)
            else:
                assert inquiry == hearings[-1]
            if n == 4:
                # Restore an incomplete inquiry with one private and one public entry.
                t.back("WILD")
                assert t.find(SURVEY) is None
                t.save()
                turn = t.r("turn")
                record, battery = t.stop()
                boots.append(record)
                t = Run(folder / "resume", ram=battery)
                t.resume(turn)
                t.check("WILD")
                assert t.r("home") == h and t.find(SURVEY) is None
                assert t.lines()[7] == item["witness"]
                for address, entry in visited.items():
                    assert marked(t, "found", address)
                    assert marked(t, "bargain", address) == entry["private"]
        assert len(hearings) == 9
        assert len({d["title"] for d in visited.values()}) == 27
        assert len({d["omen"] for d in visited.values()}) == 27
        assert {d["title"] for d in visited.values() if d["private"]} == set(DEALS)
        assert all(marked(t, "found", h) == (h in visited) for h in range(E["HEXES"]))
        # Four complete open inquiries and one bribe.
        assert t.r("leverage") == 5
        t.travel(E["NONE"], "revisit", hex_id=wild[0])
        assert t.find(SURVEY) is None and t.find("PG_RIDE") is None
        assert t.lines()[7] == visited[wild[0]]["witness"]
        t.capture("closed")
    finally:
        record, _ = t.stop()
        boots.append(record)
    return dict(rom_sha256=digest(ROM), seed="0000", hearings=hearings,
                visits=list(visited.values()), restored_after=5, boots=boots)


if __name__ == "__main__":
    import json
    print(json.dumps(qualify(BUILD / "country-replay"), indent=2))
