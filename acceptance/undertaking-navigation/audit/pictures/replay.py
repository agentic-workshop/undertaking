#!/usr/bin/env python3
"""Replay Hours menus and compare the native LCD across all three layouts."""

from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys

from PIL import Image, ImageChops, ImageDraw

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[4]
MINE = ROOT / "mine"
sys.path[:0] = [str(MINE / "campaign"), str(MINE / "tools/replay")]
os.environ["UNDERTAKING_HOURS"] = "1"
os.environ.pop("UNDERTAKING_TRIAL", None)

from playtest import E, Run, TABLE, intro

JOURNAL = ROOT / "acceptance/undertaking-first-shift/lessons/checkpoints/a-house-patent.sav"
PROFILES = {"quarter": (0, 5), "half": (1, 10), "full": (2, 0)}
# Packed MenuState and MenuCanvas from menu/layout.h.
STATE = {"offset": 136, "details": 137, "paint": 138, "turn": 139, "wave": 140}
CANVAS = {"focus": 72, "width": 96, "title": 108, "tab_label": 188, "slots": 308,
          "positions": 314, "tabs_y": 320, "top": 321, "visible": 324}
CLOCK = (136, 0, 160, 24)
FACE = {"quarter": (64, 0, 96, 40), "half": (48, 0, 112, 80)}
BRASS, GILT, PLUM, DARK = (232, 160, 80), (248, 224, 176), (104, 64, 80), (16, 8, 32)
FOUNDERS = ("Inez Shaw", "Mlle. Voss", "Herr Kurz", "Dame Aster",
            "Abbe Rill", "Miss Cato", "Lord Fenn")


def digest(data):
    return sha256(data).hexdigest()


def menu_address(g, key):
    return g.s["_menu_state"] + STATE[key]


def menu(g, key):
    return g.m[2, menu_address(g, key)]


def canvas_address(g, key, index):
    return g.s["_album"] + TABLE["Album"]["printed"][0] + CANVAS[key] + index


def canvas(g, key, index=0):
    return g.m[2, canvas_address(g, key, index)]


def canvas_text(g, key, index=0, length=40):
    offset = canvas_address(g, key, index * length)
    return bytes(g.m[2, offset:offset + length]).split(b"\0")[0].decode("ascii")


def lcd(g):
    image = g.p.screen.image.convert("RGB")
    assert image.size == (160, 144)
    return image


def save(g, name, image=None):
    if image is None:
        image = lcd(g)
    path = g.out / f"{name}.png"
    image.save(path)
    return path.name


def press(g, button, page=None):
    g.key(button, page)
    for _ in range(50):
        if not menu(g, "wave"):
            break
        g.advance(1)
    assert not menu(g, "wave"), g.dump()
    g.advance(3)
    g.check(page)


def choose(g, opcode, ref=None, page=None):
    target = g.find(opcode, ref)
    assert target is not None, (opcode, ref, g.dump())
    while g.u("cursor") != target:
        old = (g.u("leaf"), g.u("cursor"))
        press(g, "down" if old[1] < target else "up", g.page)
        assert g.u("leaf") == old[0] and g.u("cursor") != old[1], g.dump()
    press(g, "a", page)


def boot(g, profile):
    press(g, "start", "RESUME")
    press(g, "a", "TOWN")
    assert not g.r("tutor"), g.dump()
    press(g, "start", "GUIDE")
    choose(g, "PG_TERMS", page="TERMS")
    choose(g, "OP_RULE", PROFILES[profile][0], "TERMS")
    assert g.m[g.s["_menu_view"]] == PROFILES[profile][0], g.dump()
    save(g, f"pad-{profile}-setting")
    press(g, "b", "GUIDE")
    press(g, "b", "TOWN")


def balance(g):
    offset, _ = TABLE["Realm"]["hours"]
    quarter = g.read("Hours", g.s["_realm"] + offset, "quarter")
    return dict(turn=g.r("turn"), quarter=quarter, cash=g.r("cash"), where=g.r("where"),
                clock=g.state(intro.CLOCK), inventory=[g.r("inventory", i) for i in range(7)])


def orders(g):
    return [(op, arg, g.lines()[g.u("row", i)]) for i, (op, arg) in enumerate(g.options())]


def geometry(g, profile):
    start = PROFILES[profile][1]
    assert g.u("start") == g.u("last_start") == start, g.dump()
    assert bool(g.u("art")) == bool(start), g.dump()
    assert g.u("art") == g.u("last_art"), g.dump()
    return dict(first_tile_row=start, art=g.u("art"))


def control_sample(g, profile, name):
    g.check()
    layout = geometry(g, profile)
    assert menu(g, "paint") == 1, g.dump()
    image = lcd(g)
    top, visible = canvas(g, "top"), canvas(g, "visible")
    cursor, offset, choices = g.u("cursor"), menu(g, "offset"), g.u("choices")
    last = min(choices, offset + visible)
    assert offset <= cursor < last and top * 8 >= max(24, layout["first_tile_row"] * 8), g.dump()
    assert g.u("bar") == (g.u("leaves") > 1 or choices > visible), g.dump()
    choices_on_page = orders(g)
    for i in range(choices):
        row = canvas(g, "focus", i)
        if not offset <= i < last:
            assert row == 255, g.dump()
            continue
        assert row == top + 2 * (i - offset) and row < 16, g.dump()
        width = canvas(g, "width", i)
        left = 19 if width <= 131 else 11 if width <= 140 else 5
        assert width and left + width <= 153 and choices_on_page[i][2].strip(), g.dump()
        # The quiet column beside the label keeps the selected fill separate.
        colours = image.crop((146, row * 8 + 3, 151, row * 8 + 9)).getcolors()
        assert (BRASS if i == cursor else DARK) in {c for _, c in colours}, (profile, name, i, colours)
    if g.u("bar"):
        track, thumb, stop = (g.u(field) for field in ("first_row", "scroll", "marker"))
        assert track == top * 8 <= thumb < stop <= 136, g.dump()
        rail = [image.getpixel((157, y)) == GILT for y in range(track, 136)]
        assert rail == [thumb <= y < stop for y in range(track, 136)], (profile, name, track, thumb, stop, rail)
    else:
        thumb = stop = None
    focus = canvas(g, "focus", cursor) * 8
    icon = image.crop((8, focus + 4, 16, focus + 12))
    assert len(icon.getcolors()) > 1, (profile, name, "missing button glyph")
    return dict(**layout, image=save(g, name, image), cursor=cursor, offset=offset,
                visible=visible, focus_y=focus, icon_sha256=digest(icon.tobytes()), thumb=[thumb, stop])


def tab_shape(g, image, y, tab):
    left, width = canvas(g, "positions", tab), canvas(g, "slots", tab)
    edge = left + width - 1
    assert image.getpixel((left + 2, y)) != GILT
    assert image.getpixel((left + 3, y)) == GILT
    assert image.getpixel((edge - 4, y)) == GILT
    assert image.getpixel((edge - 3, y)) != GILT
    assert image.getpixel((left, y + 2)) == BRASS
    assert image.getpixel((left, y + 12)) == BRASS
    for other in range(g.u("tabs")):
        if other != tab:
            x = canvas(g, "positions", other)
            assert image.getpixel((x, y + 4)) == PLUM
    return left, edge


def animated_tabs(g, profile):
    assert g.u("tab") == 0 and g.u("tabs") == 4, g.dump()
    tab_y = 8 * canvas(g, "tabs_y")
    box = (0, tab_y, 160, tab_y + 16)
    before = lcd(g)
    tab_shape(g, before, tab_y, 0)
    start = g.p.frame_count
    g.p.button("right", delay=3)
    frames = []
    settled_frame = None
    for elapsed in range(1, 100):
        g.advance(1)
        wave = menu(g, "wave")
        if g.u("tab") == 1 and wave and g.settled():
            frames.append((elapsed, wave, lcd(g)))
        if g.u("tab") == 1 and not wave and g.settled():
            settled_frame = elapsed
            break
    assert settled_frame and frames, (profile, g.dump())
    g.advance(3)
    settled = lcd(g)
    left, edge = tab_shape(g, settled, tab_y, 1)
    moving = []
    for elapsed, wave, image in frames:
        changes = ImageChops.difference(image.crop(box), settled.crop(box)).getbbox()
        if not changes or not left <= changes[0] < changes[2] <= edge:
            continue
        top = next((dy for dy in range(3) if image.getpixel((left + 4, tab_y + dy)) == GILT), None)
        point = all(image.getpixel((x, tab_y + 13)) == GILT for x in (left + 3, left + 4))
        confined = (changes[0], tab_y + changes[1], changes[2], tab_y + changes[3])
        if top in (1, 2) and point and ImageChops.difference(image, settled).getbbox() == confined:
            moving.append((elapsed, wave, top, changes, image))
    assert {item[2] for item in moving} == {1, 2}, (profile, [item[:4] for item in moving])
    prefix = f"pad-{profile}-tab"
    witnesses = [dict(frame=start, image=save(g, f"{prefix}-before", before))]
    for inset in (2, 1):
        elapsed, wave, _, changes, image = next(item for item in moving if item[2] == inset)
        witnesses.append(dict(frame=start + elapsed, wave=wave, top_inset=inset, strip_delta=changes,
                              image=save(g, f"{prefix}-rise-{inset}px", image)))
    witnesses.append(dict(frame=g.p.frame_count, wave=0, top_inset=0, image=save(g, f"{prefix}-settled", settled)))
    assert canvas_text(g, "tab_label", 1, 20) == "Rail", g.dump()

    # Follow the first new ready frame during each active animation.
    press(g, "left", "CANDIDATES")
    queued_at = []
    for key, tab in (("right", 1), ("left", 0)):
        g.p.button(key, delay=3)
        for _ in range(100):
            g.advance(1)
            if g.settled() and g.u("tab") == tab and menu(g, "wave"):
                queued_at.append(dict(tab=tab, wave=menu(g, "wave"), frame=g.p.frame_count))
                break
        else:
            raise AssertionError((key, tab, g.dump()))
    press(g, "down", "CANDIDATES")
    assert (g.u("tab"), g.u("leaf"), g.u("cursor")) == (0, 0, 1), g.dump()
    press(g, "up", "CANDIDATES")
    assert (g.u("tab"), g.u("leaf"), g.u("cursor")) == (0, 0, 0), g.dump()
    return dict(witnesses=witnesses, rapid_right_left_down=queued_at, strip_y=tab_y)


def pad_replay(g, profile):
    boot(g, profile)
    before = balance(g)
    dial = lcd(g).crop(CLOCK)
    city = g.u("city")
    press(g, "right", "TOWN")
    assert g.u("city") != city, g.dump()
    moved = g.u("city")
    press(g, "left", "TOWN")
    assert g.u("city") == city, g.dump()
    save(g, f"pad-{profile}-map")
    press(g, "select", "DESK")
    press(g, "right", "DESK")
    choose(g, "PG_OFFICERS", 0, "OFFICERS")
    roster = orders(g)
    roster_sample = control_sample(g, profile, f"pad-{profile}-roster")
    choose(g, "PG_OFFICER", 0, "OFFICER")
    officer_orders = orders(g)
    officer_image = lcd(g)
    officer_start = control_sample(g, profile, f"pad-{profile}-officer-top")
    samples = [officer_start]
    for i in range(1, len(officer_orders)):
        press(g, "down", "OFFICER")
        assert g.u("cursor") == i and g.u("tab") == 0 and g.u("leaf") == 0, g.dump()
        assert orders(g) == officer_orders, g.dump()
        if i in (len(officer_orders) // 2, len(officer_orders) - 1):
            label = "bottom" if i == len(officer_orders) - 1 else "middle"
            samples.append(control_sample(g, profile, f"pad-{profile}-officer-{label}"))
    assert len({sample["icon_sha256"] for sample in samples}) > 1, samples
    for _ in range(len(officer_orders) - 1):
        press(g, "up", "OFFICER")
    assert g.u("cursor") == 0 and menu(g, "offset") == 0, g.dump()
    assert lcd(g).crop((0, officer_start["focus_y"], 153, officer_start["focus_y"] + 16)).tobytes() == (
        officer_image.crop((0, officer_start["focus_y"], 153, officer_start["focus_y"] + 16)).tobytes()), g.dump()
    choose(g, "OP_READ", page="OFFICER")
    assert menu(g, "paint") == 2 and g.u("start") == 0 and g.u("art") == 0, g.dump()
    reader = dict(image=save(g, f"pad-{profile}-reader"), orders=orders(g))
    press(g, "b", "OFFICER")
    assert menu(g, "paint") == 1 and g.u("cursor") == 0, g.dump()
    press(g, "b", "OFFICERS")
    choose(g, "PG_CANDIDATES", 0, "CANDIDATES")
    hall = orders(g)
    animation = animated_tabs(g, profile)
    choose(g, "PG_CANDIDATE", 0, "CANDIDATE")
    candidate = dict(**geometry(g, profile), orders=orders(g), image=save(g, f"pad-{profile}-candidate"))
    press(g, "b", "CANDIDATES")
    for tab in (1, 2, 3):
        press(g, "right", "CANDIDATES")
        assert g.u("tab") == tab and g.u("cursor") == 0 and g.u("leaf") == 0, g.dump()
    gallery = []
    gallery_faces = set()
    for i, founder in enumerate(FOUNDERS):
        assert (g.u("tab"), g.u("leaf"), g.u("leaves")) == (3, i, len(FOUNDERS)), g.dump()
        assert canvas_text(g, "tab_label", 3, 20) == "Portraits"
        assert canvas_text(g, "title") == founder, g.dump()
        assert (E["PG_CANDIDATE"], i) in g.options(), g.dump()
        layout = geometry(g, profile)
        image = lcd(g)
        assert image.crop(CLOCK).tobytes() == dial.tobytes(), (profile, founder, "clock")
        art_box = (0, 24, 160, 8 * layout["first_tile_row"])
        art_hash = digest(image.crop(art_box).tobytes()) if layout["art"] else None
        gallery_faces.add(art_hash)
        gallery.append(dict(**layout, founder=founder, orders=orders(g), scene_sha256=art_hash,
                            image=save(g, f"pad-{profile}-founder-{i}", image)))
        choose(g, "PG_CANDIDATE", i, "CANDIDATE")
        assert g.u("ref") == i and canvas_text(g, "title") == founder, g.dump()
        press(g, "b", "CANDIDATES")
        assert g.u("tab") == 3 and g.u("leaf") == i, g.dump()
        if i < len(FOUNDERS) - 1:
            press(g, "down", "CANDIDATES")
    if profile == "half":
        assert len(gallery_faces) == len(FOUNDERS), gallery
    assert balance(g) == before, (profile, before, balance(g))
    return dict(gameplay=before, map_focus=[city, moved, city], roster=roster, roster_sample=roster_sample,
                officer_orders=officer_orders, officer=samples, reader=reader, hiring_hall=hall,
                candidate=candidate, gallery=gallery, animation=animation,
                max_oam=g.objects, max_oam_per_line=g.scanline)


def controlled_page(g, page, ref, profile):
    mode, start = PROFILES[profile]
    for key in ("offset", "details", "paint", "turn", "wave"):
        g.m[2, menu_address(g, key)] = 0
    g.m[g.s["_menu_view"]] = mode
    fields = dict(page=E[f"PG_{page}"], ref=ref, tab=0, leaf=0, cursor=0, mark=0, ready=0, first=1)
    for key, value in fields.items():
        offset, size = TABLE["Album"][key]
        assert size == 1, key
        g.m[2, g.s["_album"] + offset] = value
    for elapsed in range(1, 100):
        g.advance(1)
        if elapsed >= 4 and g.settled() and not g.u("first") and g.u("last_start") == start:
            break
    else:
        raise AssertionError((page, ref, profile, g.dump()))
    g.advance(3)
    g.check(page)
    return dict(**geometry(g, profile), settle_frames=elapsed, orders=orders(g)), lcd(g)


def portrait_replay(g):
    boot(g, "quarter")
    before = balance(g)
    dial = lcd(g).crop(CLOCK).tobytes()
    report = {}
    faces = set()
    for page, count in (("CANDIDATE", 48), ("OFFICER", 1)):
        for ref in range(count):
            key = f"{page.lower()}-{ref:02}"
            row = {}
            images = {}
            for profile in PROFILES:
                state, image = controlled_page(g, page, ref, profile)
                assert image.crop(CLOCK).tobytes() == dial, (key, profile, "clock")
                state["image"] = save(g, f"controlled-{key}-{profile}", image)
                images[profile], row[profile] = image, state
            assert row["quarter"]["orders"] == row["half"]["orders"] == row["full"]["orders"], key
            small = images["quarter"].crop(FACE["quarter"])
            large = images["half"].crop(FACE["half"])
            assert len(small.getcolors()) > 2, (key, "missing strip portrait")
            assert large.tobytes() == small.resize((64, 80), Image.Resampling.NEAREST).tobytes(), (key, "Half bust differs")
            row["quarter_bust_sha256"] = face = digest(small.tobytes())
            row["half_bust_sha256"] = digest(large.tobytes())
            report[key] = row
            if page == "CANDIDATE":
                faces.add(face)
    assert len(faces) == 48 and balance(g) == before, (len(faces), g.dump())
    assert report["candidate-00"]["quarter_bust_sha256"] == report["officer-00"]["quarter_bust_sha256"]
    return dict(pages=report, distinct_candidate_busts=len(faces), dial_sha256=digest(dial), gameplay=before,
                min_stack=f"{g.min_sp:04x}", max_oam=g.objects, max_oam_per_line=g.scanline)


def contact(out, filename, rows, scale=2):
    columns = max(len(row) for row in rows)
    width, height = 164 * scale, 144 * scale + 22
    image = Image.new("RGB", (width * columns, height * len(rows)), "#352739")
    draw = ImageDraw.Draw(image)
    for y, row in enumerate(rows):
        for x, (label, filename_in) in enumerate(row):
            with Image.open(out / filename_in) as frame:
                image.paste(frame.resize((160 * scale, 144 * scale), Image.Resampling.NEAREST),
                            (x * width + 2, y * height))
            draw.text((x * width + 5, y * height + 144 * scale + 3), label, fill="white")
    image.save(out / filename)


def contacts(out, pad, controlled):
    layout_rows = []
    for index, label in enumerate(("top", "middle", "bottom")):
        layout_rows.append([(f"{profile.title()} officer {label}", row["officer"][index]["image"])
                            for profile, row in pad.items()])
    layout_rows.append([(f"{profile.title()} candidate", row["candidate"]["image"])
                        for profile, row in pad.items()])
    contact(out, "layouts-contact.png", layout_rows)
    contact(out, "tabs-contact.png",
            [[(f"{profile.title()} {label}", stage["image"]) for label, stage in
              zip(("Mine", "Rail rising 2 px", "Rail rising 1 px", "Rail settled"),
                  pad[profile]["animation"]["witnesses"])] for profile in PROFILES])
    contact(out, "founders-contact.png",
            [[(founder["founder"], founder["image"]) for founder in pad["half"]["gallery"][:4]],
             [(founder["founder"], founder["image"]) for founder in pad["half"]["gallery"][4:]]])
    if controlled:
        contact(out, "candidates-contact.png",
                [[(f"Candidate {i:02} {profile.title()}", controlled["pages"][f"candidate-{i:02}"][profile]["image"])
                  for profile in PROFILES] for i in (0, 7, 21, 22, 37, 47)])
        grid = Image.new("RGB", (6 * 136, 8 * 98), "#352739")
        pen = ImageDraw.Draw(grid)
        for i in range(48):
            x, y = i % 6 * 136, i // 6 * 98
            entry = controlled["pages"][f"candidate-{i:02}"]
            with Image.open(out / entry["quarter"]["image"]) as frame:
                thumb = frame.crop(FACE["quarter"]).resize((64, 80), Image.Resampling.NEAREST)
                grid.paste(thumb, (x + 2, y))
            with Image.open(out / entry["half"]["image"]) as frame:
                grid.paste(frame.crop(FACE["half"]), (x + 70, y))
            pen.text((x + 2, y + 81), f"{i:02} Quarter 2x", fill="white")
            pen.text((x + 73, y + 81), "Half", fill="white")
        grid.save(out / "all-candidate-busts.png")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True, help="Linked Hours ROM with adjacent .noi")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pad-only", action="store_true", help="Skip the controlled 48-portrait matrix")
    args = parser.parse_args()
    args.rom = args.rom.resolve()
    inputs = [args.rom, args.rom.with_suffix(".noi"), JOURNAL]
    originals = [digest(path.read_bytes()) for path in inputs]
    args.out.mkdir(parents=True, exist_ok=True)
    ram = JOURNAL.read_bytes()
    pad = {}
    for profile in PROFILES:
        g = Run(args.out, ram, rom=args.rom)
        try:
            pad[profile] = pad_replay(g, profile)
        finally:
            g.p.stop(save=False)
    for profile in ("half", "full"):
        for key in ("gameplay", "map_focus", "roster", "officer_orders", "hiring_hall"):
            assert pad["quarter"][key] == pad[profile][key], (profile, key)
        for key in ("reader", "candidate"):
            assert pad["quarter"][key]["orders"] == pad[profile][key]["orders"], (profile, key)
        assert [x["orders"] for x in pad["quarter"]["gallery"]] == [x["orders"] for x in pad[profile]["gallery"]]
    controlled = None
    if not args.pad_only:
        g = Run(args.out, ram, rom=args.rom)
        try:
            controlled = portrait_replay(g)
        finally:
            g.p.stop(save=False)
    contacts(args.out, pad, controlled)
    assert originals == [digest(path.read_bytes()) for path in inputs]
    report = dict(rom_sha256=originals[0], symbols_sha256=originals[1],
                  journal=str(JOURNAL.relative_to(ROOT)), journal_sha256=originals[2],
                  pyboy=version("pyboy"), pad=pad, controlled=controlled)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"Verified {len(pad)} layouts, {len(FOUNDERS)} founders per layout, "
          f"{controlled['distinct_candidate_busts'] if controlled else 0} controlled candidate busts.")


if __name__ == "__main__":
    main()
