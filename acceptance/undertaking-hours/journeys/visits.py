#!/usr/bin/env python3
"""Bind the field book to real controller decisions and their native LCDs."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

VISITS = (
    (
        "Mines",
        "deed",
        "founding-pit",
        "First steam",
        "The lift at Nine Bells has a new drum. The Bank holds a Growth Note. There is $58 in the pit till and nothing in the House purse.",
        "Draw cash to hire a steward or take command and prepare a second drill before the inspection.",
        "Mine works → Draw surplus · Select → Staff → Search the hiring hall",
        "The first lease after fitting the drum.",
        "Nine Bells at shift zero. The first drills can reach 69 ore. The House holds no Ichor.",
    ),
    (
        "Mines",
        "commission",
        "forecast",
        "Shaw’s brief",
        "Inez Shaw has a second hand and a signed order to find coal. The House has $39. A lease at Red Abbey would give it a second source of ore.",
        "Let Shaw survey the ground, change her instructions or keep cash for the lease. Check the four local risks before you leave.",
        "Select → Works → Mine plan & budget · Danger forecast",
        "Nine Bells before Shaw received her instructions.",
        "The forecast lists Darkness, Wilds, Politics and Crime. A patrol has yet to be hired.",
    ),
    (
        "Mines",
        "gallery",
        "working-gallery",
        "Below the lift",
        "Shaw struck coal on the western face. Four hands now run two ore drills, a coal rig and a watch tower. The bunker holds 31 sacks.",
        "Follow coal from the drill to the bunker. Relieve one hand on the Stations tab, then return to the field and see what stops.",
        "Nine Bells → Take command · Move left once, down six, then Select → Zoom to 3×",
        "Nine Bells at 3×. Ore at depth 8, coal and a staffed tower at depth 12.",
        "Two working galleries share a lift. The deeper gallery has a drill west of the shaft and a tower at its approach.",
    ),
    (
        "Mines",
        "depths",
        "depths-check/cavern-watch",
        "The cavern watch",
        "Inez Shaw’s heavy drill has reached a copper cavern. Three waves have passed. A repaired sentry guards the shaft.",
        "Wait about 20 seconds for the giant fungus. To drain the western face instead, move three cells left to column 8 and choose Tunnel for $4.",
        "Nine Bells → Take command · Right once, hold Down to depth 24 · Select → Zoom to 3×",
        "The fourth wave reaches the gallery shortly after you resume.",
        "A giant pink fungus crowds the shaft. The sentry stands to its left and a lit copper gallery runs to its right.",
    ),
    (
        "House",
        "public-office",
        "appointment",
        "A House patent",
        "The Blue Tally paid down $20 of debt. Shaw is Master of Works. The House has Metallurgy I, Binding I and $39 to spend.",
        "Follow Lamp Round to its missing studies. Drainage I and Ventilation I cost exactly $39 together. Or keep the cash for a Seal.",
        "Select → Staff → Works, Inez Shaw → Choose tactical kit · Trade → Patents & research",
        "Shaw holds the first of four offices.",
        "Master of Works improves mine and railway authority. The Purse, Envoy and Lanterns posts are vacant.",
    ),
    (
        "House",
        "protection-patrol",
        "red-abbey-installed",
        "Two quiet watches",
        "Miss Cato is in charge of Red Abbey. A shaft lamp rail protects the pit from Darkness. Two patrol checks remain.",
        "Read the local forecast, then compare the guard with the last report from town. What survives when both watches have passed?",
        "Red Abbey → Mine sheet → Risk → Compare chances and cover · Right for Defences",
        "Red Abbey after the $12 patrol and $22 lamp rail.",
        "The Risk tab shows 16 permanent Darkness guard and two patrols left. Other permanent guards are zero.",
    ),
    (
        "House",
        "vacancy",
        "vacancy",
        "The empty office",
        "The Foundry Article paid for iron shutters. Now Mlle. Voss has given up the Purse, and neither provision is in force.",
        "Reappoint Voss and watch two hazards change at Nine Bells. Would you accept more political pressure to protect the galleries?",
        "Select → Staff → Company register → Mlle. Voss → Choose a House office · Staff → Articles of the House",
        "The shutters await a second sponsor.",
        "Without both sponsors, Darkness stays at 16 in 64 and Politics at 4 in 64.",
    ),
    (
        "House",
        "chamber",
        "veteran",
        "A veteran’s post",
        "Lieutenant Shaw spent her formative years in the pit. A term as city regent has made her a Chamber hand.",
        "Read the Work tab. Promote her to Captain and send her back to the mine, or keep her new advantage at the Council.",
        "Select → Staff → Company register → Inez Shaw → Read complete sheet → Work",
        "One appointment changed two of Shaw’s ratings.",
        "At 49 XP, Chamber hand adds one Regency authority and costs one Mine authority.",
    ),
    (
        "City",
        "petition",
        "filed-18-2",
        "Bread on the Tally",
        "A dead stoker’s scrip turned up in this week’s wages. You have compared the debt books at Saint Orra. His widow is waiting.",
        "Demand coin for the workers or guarantee the bakehouse. Read who gains, who pays and which family will remember.",
        "Select → Deed → Casebook & relics → Petitions → Bread on the Tally",
        "One proposed verdict. Scroll down to compare the other.",
        "Redeeming the scrip costs $5. The Union gains seven standing and Eberl loses four.",
    ),
    (
        "City",
        "public-evidence",
        "witness",
        "The Baker’s Warrant",
        "The House demanded wages in coin. A ferryman has since given evidence from the crossing. Now a bakehouse hand writes from Inkwell Gaol.",
        "Read Nella’s testimony. Compare both rulings and the terms offered by the Union and the Exchange Bank.",
        "Select → Deed → Court of Appeal → The Baker’s Warrant",
        "A witness recalled by the first verdict.",
        "Nella Venn kept the widow’s slips. The baker accuses her of theft.",
    ),
    (
        "City",
        "market-visit",
        "express-offer",
        "Glass for White Stair",
        "The House has three panes of Glass, $32 and a paid line to White Stair. Eberl’s order for the Signal Office closes in four shifts.",
        "Sell two panes locally or book the Express. Compare the booking fee, time and Glass forecast. Either order leaves you one pane.",
        "Select → Trade → Exchange and College → Trade at the Exchange → Glass · Works → Rail and roads → Consignment Office → Eberl",
        "Eberl’s terms before you sign.",
        "Two panes to White Stair. The Express pays $38 gross, costs $3 and one shift, and adds one point of Eberl standing.",
    ),
    (
        "City",
        "public-council",
        "council",
        "Three votes",
        "Three wards support the House. You have a Seal, $120 and two pits in arrears. The crisis clock has started.",
        "Stand for Lord Provost now, appoint a regent or help the pits first. Watch how much time each choice leaves.",
        "Select → Deed → City Council · Works → Titles & signed reports",
        "The Council just before the election.",
        "The Council shows three live votes, two leases and one Seal. Signing costs $36 and a quarter shift.",
    ),
    (
        "Old Gods",
        "bell-chapel",
        "road-without-relief",
        "The Bell’s hour",
        "The names of six drowned passengers are back on the roll. At Ash Chapel you have Glass, Coil and a Seal, with four shifts to save Saint Orra.",
        "Compare the Warden route with the time left on the clock. A relic in the Treasury can give you one more chance.",
        "Select → Deed → The three paths → Warden · Trade → Heirloom Treasury → The Bell → Still Clock",
        "Two shifts on the road and two in the trials.",
        "The planner warns that the last trial must finish before the fourth bell.",
    ),
    (
        "Old Gods",
        "stag-bond",
        "the-bond-is-ready",
        "The Stag’s road",
        "The milestone has walked back into town. The Board wants tolls, the Union wants an open road and the herd remembers a time before either.",
        "Give up a Seal to record the right of passage or buy a private truce. Take the Passing Ring to the mountain and listen for the difference.",
        "Select → Deed → Casebook & relics → Stag → The Road as Witness",
        "Reuss and the Board await your decision.",
        "The Road as Witness offers the right of passage or a winter truce. The heirloom is the Passing Ring.",
    ),
    (
        "Old Gods",
        "moth-evidence",
        "ada-two-verdicts",
        "The Queen’s lamp",
        "Someone has kept a lamp alight for the first spinner. Ada’s face is still moving between a hundred women at the mill.",
        "Let her keep her own lamp at Ash Chapel or take a Seal to the mill’s masters in Saint Orra. What belongs in the Pearl Locket?",
        "Select → Deed → Casebook & relics → Moth → Ada’s Winter Face",
        "Both verdicts are still available.",
        "Ada can have a lamp of her own, or her face can belong to the mill.",
    ),
    (
        "Old Gods",
        "stag-oath-private",
        "stag-crown-tribute/resolve-before-ascent",
        "One last Seal",
        "The House kept its tolls and bought the herd a winter lane. You have sworn to crown the Hollow Stag. There is one Seal left.",
        "Follow the Passing Ring to the summit. Compare the price of defiance with what the mountain asks of you.",
        "Select → Deed → The three paths → Usurper · Scroll down for the forecast, then visit Mount Orra",
        "The forecast at Ash Chapel before the final ascent.",
        "The private truce contributes two resolve to the Usurper route. The right of passage would have brought three.",
    ),
)


def make_manifest(folder):
    visits = []
    identity = None
    for group, name, shot, title, story, choice, route, caption, alt in VISITS:
        base = folder / name
        report = json.loads((base / "trace.json").read_text())
        identity = identity or report["rom_sha256"]
        assert report["rom_sha256"] == identity
        assert report["battery_sha256"] == sha256((base / "book.sav").read_bytes()).hexdigest()
        # A later scene may illustrate the choice only if its cold boot
        # consumed this exact journal. Never borrow an unrelated screenshot.
        scene, _, frame = shot.rpartition("/")
        source = report
        if scene:
            source = json.loads((folder / scene / "trace.json").read_text())
            assert source["parent"] == name and source["source_sha256"] == report["battery_sha256"]
            assert source["rom_sha256"] == identity
        image = (scene or name) + "/" + frame + ".png"
        assert source["captures"][frame]["sha256"] == sha256((folder / image).read_bytes()).hexdigest()
        state = report["final"]
        assert not state["ending"]
        visits.append(
            dict(
                id=name,
                group=group,
                title=title,
                shift=state["shift"],
                quarter=state["quarter"],
                preceding=story,
                choice=choice,
                route=route,
                caption=caption,
                alt=alt,
                save=name + "/book.sav",
                image=image,
            )
        )
    manifest = {"rom_sha256": identity, "visits": visits}
    output = folder / "manifest.json"
    output.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return output


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    args = parser.parse_args()
    make_manifest(args.folder)


if __name__ == "__main__":
    main()
