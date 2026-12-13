"""ONO-091. Compare the same native pages with no journal and three distinct awakenings."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path
from subprocess import check_output
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "mine/campaign"))
sys.path.insert(0, str(HERE.parent / "replay"))
from playtest import BUILD, JOURNAL_VERSION, ROM, ROUTES, Run, digest

# All three journeys have already been tested through the campaign finale.
# Stop shortly after the public election notice, before the last trial.
JOURNEYS = ("sealed", "usurped", "ascended")


def election(t, journey=JOURNEYS[0], inspect=None):
    route = ROUTES[journey]
    t.spread(note=route["note"], seed=route["seed"])
    t.city()
    assert not t.r("crisis")
    if inspect:
        inspect(t, "before", False)
    t.election(route["path"])
    assert "awakening" in t.captures and t.r("victory") and t.r("crisis")
    assert t.r("clock") and not t.r("ending")
    if inspect:
        inspect(t, "awake", True)


def awakened(folder, journey=JOURNEYS[0], inspect=None, rom=ROM):
    """A signed journal from the selected build for a second, independent cartridge run."""
    t = Run(Path(folder), rom=rom)
    try:
        election(t, journey, inspect)
        turn = t.r("turn")
        t.save()
    finally:
        report, ram = t.stop()
    header = b"UT" + bytes([JOURNAL_VERSION if t.reach else 4])
    assert len(ram) == 8192 and any(ram[n:n+3] == header for n in (4080, 8176))
    (t.out / "journey.json").write_text(json.dumps(report, indent=2) + "\n")
    (t.out / "awake.sav").write_bytes(ram)
    return ram, turn


def mine_pause(folder, ram, turn, known):
    """Cold load a signed post-election shift, ride to pit 1 and pause."""
    from crawl import Reader, realm_record
    t = Run(folder, ram=ram)
    try:
        t.resume(turn)
        t.travel(0)
        t.pick("OP_ENTER", target="field")
        t.tap("start", duration=32)
        t.tap("up", duration=24)
        assert t.m[t.ui+4] == 2 and t.r("crisis") and t.r("clock")
        t.capture("pause")
        r = Reader(t, known=True)
        r.title = False
        caller = t.p.screen.image.convert("RGB").tobytes()
        before = r.snapshot()
        realm = bytes(realm_record(t))
        r.press("a", opening=True)
        for target, expected in known.items():
            key, page = target.split(".")
            r.seek(key, int(page)-1)
            screen = t.p.screen.image.convert("RGB")
            assert sha256(screen.tobytes()).hexdigest() == expected, ("mine pause", target)
            screen.save(folder / (target + ".png"))
        while r.history:
            r.press("b")
        assert r.key == "contents"
        frame = t.p.frame_count
        r.send("b")
        t.wait(lambda: t.m[t.ui+4] == 2 and t.p.screen.image.convert("RGB").tobytes() == caller, 480)
        elapsed = t.p.frame_count - frame
        t.advance(6)
        t.capture("returned")
        assert t.p.screen.image.convert("RGB").tobytes() == caller
        assert r.snapshot() == before and realm == bytes(realm_record(t))
    finally:
        report, after = t.stop()
    assert after == ram
    (folder / "journey.json").write_text(json.dumps(report, indent=2) + "\n")
    return dict(shift=before["turn"], clock=before["clock"], pages=len(known),
                return_frames=elapsed, pause_rgb_sha256=sha256(caller).hexdigest())


def qualify(folder):
    from crawl import Reader
    folder = Path(folder)
    manifest = BUILD / "codex.json"
    audit = json.loads(check_output(["node", HERE / "guard.mjs", manifest]))
    records = json.loads(manifest.read_text())["records"]
    summit = [r for r in records if r.get("home") == "summit" and r["kind"] == "article"]
    assert len(summit) == audit["subjects"]
    ids = {r["id"] for r in summit}
    index = [(r["key"], i) for r in records if r["kind"] == "index"
             for i, p in enumerate(r["pages"]) if ids.intersection(p["targets"])]
    assert index
    marked = set(audit["marked"])
    control = {}
    samples = []
    known_pages = {}
    titles = []
    selected = []
    journals = []

    def read(t, tag, known=False, title=False):
        if title:
            screen = t.p.screen.image.convert("RGB")
            screen.save(t.out / "title.png")
            titles.append(sha256(screen.tobytes()).hexdigest())
            assert titles[-1] == titles[0], "boot title depends on journal"
        else:
            assert bool(t.r("crisis")) == known
            t.key("start", "GUIDE")
        reader = Reader(t, known=known)
        reader.open()
        assert reader.title == title
        if title:
            selected.append(sha256(reader.caller).hexdigest())
            assert selected[-1] == selected[0], "Read Codex title option depends on journal"
        snapshots = {}
        out = t.out / tag
        out.mkdir(exist_ok=True)

        def compare():
            key = f"{reader.key}.{reader.at[1]+1}"
            first = t.p.screen.image.convert("RGB")
            if reader.leaf["plate"] == "THREATS":
                # The silhouettes animate. Check both real phases independent of order.
                for _ in range(16):
                    reader.tick()
                reader.verify()
                second = t.p.screen.image.convert("RGB")
                assert first.tobytes() != second.tobytes()
                first, second = sorted((first, second), key=lambda im: im.tobytes())
                record(key + ".other", second)
            record(key, first)

        def record(key, image):
            assert image.size == (160, 144)
            image.save(out / (key + ".png"))
            raw = image.tobytes()
            # These six engraved pages can change only in body rows 7 through 14.
            stride = image.width * 3
            surround = raw[:56*stride] + raw[120*stride:]
            pair = (sha256(raw).hexdigest(), sha256(surround).hexdigest())
            assert not samples or key in control
            full, fixed = control.setdefault(key, pair)
            assert (pair[0] != full) == (known and key in marked), (tag, key, known)
            if key in marked:
                if known:
                    assert known_pages.setdefault(key, pair[0]) == pair[0]
                assert fixed == pair[1], ("outside disclosed body", tag, key)
            snapshots[key] = pair[0]

        for subject in ("contents", "summit", "ranges"):
            reader.seek(subject)
            for i in range(len(reader.record["pages"])):
                reader.turn(i)
                compare()
        for key, page in index:
            if reader.key != key:
                reader.seek(key)
            reader.turn(page)
            compare()
        reader.seek("summit")
        for article in summit:
            reader.choose(article["key"])
            for i in range(len(article["pages"])):
                reader.turn(i)
                compare()
            reader.press("b")
        reader.exit()
        assert snapshots.keys() == control.keys()
        assert marked <= snapshots.keys()
        stamp = sha256(json.dumps(snapshots, sort_keys=True).encode()).hexdigest()
        samples.append(dict(route=str(out.relative_to(folder)), known=known, screens=len(snapshots),
                            frames_sha256=stamp, lettering=reader.checked, inputs=len(reader.moves)))
        (out / "screens.json").write_text(json.dumps(snapshots, indent=2) + "\n")
        if not title:
            t.key("b")

    blank = Run(folder / "clean")
    try:
        read(blank, "public", title=True)
    finally:
        report, _ = blank.stop()
    (blank.out / "journey.json").write_text(json.dumps(report, indent=2) + "\n")

    distinct = set()
    for i, journey in enumerate(JOURNEYS, 1):
        base = folder / f"deed-{i}"
        ram, turn = awakened(base / "live", journey, read)
        t = Run(base / "cold", ram=ram)
        try:
            read(t, "public", title=True)
            # Restore the title cursor before selecting the saved journal.
            t.tap("up", duration=8)
            assert not t.m[t.ui+9]
            t.resume(turn)
            assert t.r("seed") == ROUTES[journey]["seed"] and t.r("crisis")
            distinct.add(t.r("sleeper"))
            read(t, "resumed", True)
            if i == 1:
                t.key("start", "GUIDE")
                t.nav("RESTART")
                t.nav("ORIGIN")
                seed = ROUTES[JOURNEYS[1]]["seed"]
                t.pick_seed(seed)
                t.launch(fresh=False)
                assert t.r("seed") == seed and not t.r("turn") and not t.r("crisis")
                read(t, "replacement")
        finally:
            capture, after = t.stop()
        assert after == ram, "reader changed the cartridge journal"
        (t.out / "journey.json").write_text(json.dumps(capture, indent=2) + "\n")
        journals.append(dict(shift=turn, sha256=sha256(ram).hexdigest(), bytes=len(ram)))

        if i == 1:
            assert known_pages.keys() == marked
            pause = mine_pause(base / "pause", ram, turn, known_pages)

    assert distinct == {0, 1, 2}
    # All revealed bodies must also be identical across the three hidden powers.
    for known in (False, True):
        assert len({s["frames_sha256"] for s in samples if s["known"] == known}) == 1
    evidence = dict(rom_sha256=digest(ROM), symbols_sha256=digest(ROM.with_suffix(".noi")),
                    manifest_sha256=digest(manifest), pyboy=version("pyboy"), audit=audit,
                    journals=journals, distinct_powers=len(distinct), boot_frames=len(titles),
                    title_rgb_sha256=titles[0], selected_rgb_sha256=selected[0],
                    index_pages=len(index), mine_pause=pause, samples=samples)
    (folder / "disclosure.json").write_text(json.dumps(evidence, indent=2) + "\n")
    return evidence


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Scratch directory for native captures and pad logs")
    print(json.dumps(qualify(parser.parse_args().folder), indent=2))
