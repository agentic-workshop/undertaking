#!/usr/bin/env python3
"""Bind the campaign gates to the exact builds and recorded visits."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent
TRIALS=HERE.parent
ROOT=TRIALS.parents[1]
BUILDS=ROOT/"mine/build"
TRIAL=BUILDS/"campaign-trial"
CLASSIC=BUILDS/"campaign"
SUITES={
    "campaign":"campaign.json", "camera":"camera/qualification.json",
    "chord":"chord/qualification.json", "sprites":"sprites/qualification.json",
    "deep":"deep/pad.json", "playback":"deep/reproduction.json",
    "passages":"passages/passages.json", "tutorial":"tutorial/tutorial.json",
    "mishap":"mishap/mishap.json", "opening":"opening/prompts.json",
    "industrial":"industrial/industrial.json", "weather":"weather/weather.json",
    "portraits":"portraits/portraits.json", "score":"score/score.json"
}


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text())


def verify_control():
    build=read(TRIALS/"control/rebuild.json")
    for key,place in (("default",CLASSIC),("trial",TRIAL)):
        for name,entry in build[key].items():
            assert digest(place/name)==entry["sha256"] and (place/name).stat().st_size==entry["bytes"], name
    rom=digest(CLASSIC/"undertaking.gbc")
    assert rom==build["signed"]["undertaking.gbc"]["sha256"]
    tests=read(CLASSIC/"playtest/qualification.json")
    article=read(CLASSIC/"codex-proof/qualification.json")
    assert tests["rom_sha256"]==article["build"]["undertaking.gbc"]==rom
    assert len(tests["suites"])==38 and len(article["checks"])==19
    for index,folder,key in ((tests["suites"],"playtest","report"),(article["checks"],"codex-proof","log")):
        for test in index.values():
            assert digest(ROOT/test["source"])==test["source_sha256"],test["source"]
            assert digest(CLASSIC/folder/test[key])==test["sha256"],test[key]
    for name,expected in article["reports"].items():
        assert digest(CLASSIC/"codex-proof"/name)==expected,name
    html=read(CLASSIC/"playtest/offline.json")
    album=read(CLASSIC/"playtest/album-qa.json")
    assert html["rom_sha256"]==rom and html["html_sha256"]==digest(CLASSIC/"Undertaking.html")
    assert not html["external_requests"] and not html["page_errors"] and album["passed"]
    return dict(rom=rom,campaign=sorted(tests["suites"]),codex=sorted(article["checks"]),
                used=tests["used_bytes"],offline=html["totals"],album=album["passed"])


def actors(result):
    assert result["passed"] and result["paired_bodies"]==41
    scenes={item["scene"]:item for item in result["comparisons"]}
    assert len(scenes)==9
    for item in scenes.values():
        assert item["overview"]["tick"]==item["detail"]["tick"]
        assert len(item["overview"]["bodies"])==len(item["detail"]["bodies"])
    assert len(scenes["dense"]["detail"]["bodies"])==8
    assert len(scenes["arrival"]["detail"]["bodies"])==9
    stack=result["crowd"]["samples"]["stack"]
    assert len(stack["bodies"])==3 and stack["max_per_line"]<=10
    return dict(scenes=len(scenes),paired_bodies=result["paired_bodies"],
                dense_tick=scenes["dense"]["detail"]["tick"],
                arrival=scenes["arrival"]["detail"],crowd=stack)


def receipt():
    control=verify_control()
    rom=digest(TRIAL/"undertaking.gbc")
    assert rom==read(HERE/"host.json")["rom"]
    reports={}
    fingerprints={}
    for key,name in SUITES.items():
        p=TRIAL/"playtest"/name
        row=read(p)
        assert row["rom_sha256"]==rom and row.get("passed",True), key
        if "symbols_sha256" in row:
            assert row["symbols_sha256"]==digest(TRIAL/"undertaking.noi")
        fingerprints[key]=digest(p)
        reports[key]=row
    campaign=reports["campaign"]
    assert campaign["primary_repeat_equal"] and len(campaign["routes"])==4
    assert {r["ending"] for r in campaign["routes"].values()}=={1,2,3,4}
    assert campaign["header"]=="CGB only, MBC5 + RAM + battery"
    assert max(campaign["bank_bytes"])<=16384 and campaign["sram_bytes"]==8192
    assert campaign["realm_bytes"]==1013 and campaign["album_bytes"]==1600
    book=read(TRIAL/"compiler.json")
    assert book["rom_sha256"]==rom and book["manifest_sha256"]==digest(TRIAL/"codex.json")
    assert (book["records"],book["leaves"],book["variants"])==(131,294,6)
    lens=read(TRIAL/"control-sprites/qualification.json")
    assert lens["rom_sha256"]==rom and lens["rules"]==0 and reports["sprites"]["rules"]==31
    chords=reports["chord"]
    assert chords["stats"]["settled_frames"]["peak"]<=29
    assert chords["stats"]["uniform_frames"]["total"]==0
    close=reports["deep"]["mine_views"]["payday"]
    assert close["depth"]==56 and close["mine"]["machine_count"]==24
    assert reports["playback"]["pad_sha256"]==fingerprints["deep"]
    assert reports["tutorial"]["contextual_lessons"]==40
    assert reports["mishap"]["deadline"]==32
    player=read(TRIALS/"player/browser.json")
    loops=read(TRIALS/"player/endings.json")
    for report in (player,loops):
        assert report["rom_sha256"]==rom and report["html_sha256"]==digest(TRIAL/"Undertaking.html")
        assert not report["external_requests"] and not report["page_errors"]
    assert len(loops["runs"])==4 and sum(loops["totals"].values())==136
    assert all("score" in r["rgb555_sha256"] and "ending" in r["rgb555_sha256"] for r in loops["runs"].values())
    visits=read(TRIALS/"release/visits/browser.json")
    base=read(TRIALS/"release/visits/native.json")
    assert visits["rom"]==base["rom"]==rom and visits["storage_unchanged"]
    assert not any(visits[k] for k in ("external_requests","page_errors","console_errors"))
    assert visits["player"]==digest(TRIALS/"release/Saved-shifts.html")
    assert len(base["visits"])==len(visits["visits"])==16
    comparisons=0
    for slug,run in base["visits"].items():
        browser=visits["visits"][slug]
        assert browser["initial"]==run["source_sha256"]==digest(TRIALS/run["path"])
        assert browser["exported"]==run["final_sha256"]
        assert set(browser["lcd"])==set(run["captures"])
        assert browser["touch"]==browser["lcd"]["restored"]["rgb555_sha256"]
        assert all(v["offset"]==0 for v in browser["lcd"].values())
        comparisons+=len(browser["lcd"])
    assert comparisons==85
    return dict(control=control,trial=campaign,trial_reports=fingerprints,
                reference_actor_check=actors(lens),actors=actors(reports["sprites"]),
                field=dict(depth=close["depth"],machines=close["mine"]["machine_count"],
                           sold=close["mine"]["sold"],tick=close["mine"]["tick"],
                           replay=reports["playback"],chords=len(chords["cases"]),
                           shutter=chords["stats"],camera=reports["camera"]["comparison"]),
                codex=dict(records=book["records"],leaves=book["leaves"],variants=book["variants"],
                           negative_tests=len(book["negative_cases"]),sha256=digest(TRIAL/"compiler.json")),
                ordinary_browser_screens=len(player["lcd"]),trial_browser_endings=loops["totals"],
                signed_visits=len(base["visits"]),visit_screens=comparisons)


if __name__=="__main__":
    assert __debug__
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("--write",action="store_true")
    args=cli.parse_args()
    result=receipt()
    dest=HERE/"verified.json"
    if args.write:
        dest.write_text(json.dumps(result,indent=2)+"\n")
    else:
        assert read(dest)==result
    print("PASS branch control, trial gates, Codex, cold saves, endings and side-by-side visits")
