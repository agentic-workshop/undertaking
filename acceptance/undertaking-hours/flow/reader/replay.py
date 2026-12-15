"""Walk the Hours illustrated Codex and compare the contextual [i] Manual."""
import argparse
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[4]
TOPIC = ("page", "ref", "tab", "leaf", "cursor")


def audit(mine, baseline, output):
    os.environ["UNDERTAKING_HOURS"] = "1"
    sys.path[:0] = [str(mine / "campaign"), str(mine / "tools/replay")]
    from playtest import BUILD, ROM, Run, TABLE, digest
    from pages_test import BRASS

    codex = ROOT / "acceptance/undertaking-codex"
    sys.path[:0] = [str(codex / path) for path in ("replay", "specimens")]
    from crawl import Reader, realm_record
    from validation import Atlas

    manifest = json.loads((BUILD / "codex.json").read_text())
    atlas = Atlas()
    output.mkdir(parents=True, exist_ok=True)

    class HoursReader(Reader):
        def expect(self, button):
            if button not in ("up", "down", "left", "right"):
                return super().expect(button)
            ident, leaf, cursor = self.at
            if button == "down":
                if cursor + 1 < len(self.targets):
                    self.at = (ident, leaf, cursor + 1)
                elif leaf + 1 < len(self.record["pages"]):
                    self.at = (ident, leaf + 1, 0)
            elif button == "up":
                if cursor:
                    self.at = (ident, leaf, cursor - 1)
                elif leaf:
                    previous = self.record["pages"][leaf - 1]["targets"]
                    self.at = (ident, leaf - 1, max(0, len(previous) - 1))

        def turn(self, leaf):
            while self.at[1] != leaf:
                self.press("down" if self.at[1] < leaf else "up")

        def focus(self, index):
            while self.at[2] != index:
                self.press("down" if self.at[2] < index else "up")

        def verify(self, art=False):
            result = super().verify(art=art)
            t = self.t
            count = len(self.record["pages"])
            assert t.u("bar") == int(count > 1), self.at
            start = 96 if self.leaf["template"] == "specimen" else 8 * (self.leaf["start"] + 2)
            end = 136
            if count > 1:
                height = end - start
                leaf = self.at[1]
                head = start + height * leaf // count
                foot = start + height * (leaf + 1) // count
                assert (t.u("first_row"), t.u("scroll"), t.u("marker")) == (start, head, foot)
                for run in self.runs:
                    if start <= run["row"] * 8 < end:
                        assert run["x"] + run["width"] <= 156, (self.key, run)
                triplets = []
                for y in range(start, end):
                    if head <= y < foot:
                        edge = 2 if head < y < foot - 1 else 0
                        triplets.extend((edge, 3, edge))
                    else:
                        edge = int(y in (start, end - 1))
                        triplets.extend((edge, 1, edge))
                expected = b"".join(BRASS[pixel] for pixel in triplets)
                actual = t.p.screen.image.convert("RGB").crop((156, start, 159, end)).tobytes()
                assert actual == expected, (self.key, self.at, start, head, foot)
            else:
                assert not any(t.u(field) for field in ("first_row", "scroll", "marker"))
                actual = t.p.screen.image.convert("RGB").crop((156, start, 159, end)).tobytes()
                assert actual == BRASS[0] * 3 * (end - start), (self.key, "stale rail")
            return result

        def walk_hours(self):
            # Catalogue links visit every record. Each article stays open
            # long enough to verify all its leaves, then returns to its link.
            visited = set()
            arts, plates, templates = set(), set(), set()
            examples = {("contents", 0), ("contents", 1), ("crew", 0), ("bank", 0)}

            def visit():
                ident = self.at[0]
                visited.add(ident)
                for i, page in enumerate(self.record["pages"]):
                    self.turn(i)
                    self.focus(0)
                    assert self.at == (ident, i, 0)
                    art = self.verify(art=True)
                    arts.add(art["art"])
                    plates.add(art["plate"])
                    templates.add(page["template"])
                    if page["plate"] in ("THREATS", "DRILL"):
                        for _ in range(16):
                            self.tick()
                        assert self.verify(art=True)["phase"] != art["phase"]
                    if (self.key, i) in examples:
                        self.t.capture(f"{self.key}-{i+1}")
                    if self.record["kind"] in ("contents", "ranges", "section"):
                        for cursor, target in enumerate(self.targets):
                            if target not in visited:
                                self.focus(cursor)
                                self.press("a")
                                visit()
                                self.press("b")
                                assert self.at == (ident, i, cursor)

            visit()
            leaves = {(r["id"], i) for r in self.records for i in range(len(r["pages"]))}
            assert visited == set(range(len(self.records))) and self.opened == leaves, leaves - self.opened
            return dict(records=len(visited), leaves=len(leaves), plate_keys=sorted(plates),
                        illustrations=sorted(arts), templates=sorted(templates))

    public = Run(output / "public")
    reader = HoursReader(public, manifest, atlas=atlas)
    try:
        reader.open()
        reader.press("left")
        reader.press("right")
        assert reader.at == (0, 0, 0)
        reader.turn(1)
        reader.press("up")
        assert reader.at == (0, 0, 7)
        coverage = reader.walk_hours()
        reader.seek("ore_route")
        reader.rapid_back()
        reader.exit()
        coverage.update(reader.finish())
    finally:
        public.p.stop(save=False)

    def manual(run):
        run.highlight("PG_MANUAL")
        guide = tuple(run.u(f) for f in TOPIC)
        run.key("a", "MANUAL")
        assert run.u("leaves") > 1 and run.u("bar") and not run.u("leaf"), run.dump()
        checks = []
        for leaf in (0, 1):
            run.leaf(leaf)
            head = run.u("scroll")
            assert run.u("first_row") <= head < run.u("marker"), run.dump()
            image = run.p.screen.image.convert("RGB")
            assert bytes(image.getpixel((157, head))) == BRASS[3], run.dump()
            checks.append(sha256(image.tobytes()).hexdigest())
            image.save(run.out / f"manual-{leaf+1}.png")
        run.key("b", "GUIDE")
        assert tuple(run.u(f) for f in TOPIC) == guide, run.dump()
        return checks

    saved = ROOT / "acceptance/undertaking-hours/player/candidate01/current.sav"
    known = []
    reference = None
    for label, rom in (("baseline", baseline), ("candidate", ROM)):
        run = Run(output / label, rom=rom, ram=saved.read_bytes())
        try:
            run.key("a", "RESUME")
            run.pick("OP_LOAD")
            assert run.r("ready")
            run.key("start", "GUIDE")
            checks = manual(run)
            if label == "baseline":
                reference = checks
                continue
            assert checks == reference
            # Use a single fixture flag to expose the earned text. The
            # reader still opens, navigates and returns via real pad input.
            off = run.s["_realm"] + TABLE["Realm"]["crisis"][0]
            run.m[2, off] = 1
            before = bytes(realm_record(run))
            reader = HoursReader(run, manifest, known=True, atlas=atlas)
            reader.open()
            for record in reader.records:
                for leaf, page in enumerate(record["pages"]):
                    if page.get("known"):
                        reader.seek(record["key"], leaf)
                        assert reader.runs != page["runs"]
                        reader.verify(art=True)
                        known.append([record["key"], leaf])
            assert len(known) == manifest["variants"] > 0
            reader.exit()
            assert bytes(realm_record(run)) == before
            assert manual(run) == reference
            run.p.screen.image.save(output / "journal-return.png")
        finally:
            run.p.stop(save=False)

    result = dict(edition="House of Hours", pyboy=version("pyboy"),
                  rom_sha256=digest(ROM), baseline_sha256=digest(baseline),
                  manifest_sha256=digest(BUILD / "codex.json"), public=coverage,
                  revealed=known, manual_rgb_sha256=reference, verdict="pass")
    (output / "replay.json").write_text(json.dumps(result, indent=2) + "\n")
    print(f"PASS {coverage['leaves']} leaves, {len(known)} revealed leaves, and the [i] Manual")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mine", type=Path, required=True, help="Scratch copy with an Hours build")
    parser.add_argument("--baseline", type=Path, required=True, help="Original Hours ROM and matching symbols")
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    audit(args.mine.resolve(), args.baseline.resolve(), args.output.resolve())
