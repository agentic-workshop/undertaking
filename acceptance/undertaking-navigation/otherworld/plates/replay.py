#!/usr/bin/env python3
"""Compare 28 native INFO views with the CGB tile data and check two returns."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import runpy

NAV = Path(__file__).resolve().parents[2]
base = runpy.run_path(str(NAV / "field/input/replay.py"))
InputRun, switch, intro = (base[k] for k in ("InputRun", "switch", "intro"))
decode = runpy.run_path(str(NAV / "creatures/verify_art.py"))["check"]
HP = (6, 5, 12, 4, 9, 13, 19)
HITS = (2, 1, 4, 1, 3, 3, 5)


def plate(game, scale, record):
    index, form = record["kind"] - 1, record["form"]
    seed = game.lens.snapshot().mine["seed"]
    slot = (seed >> 3 & 1) ^ int(form == "Chasm")
    health = HP[index] - 1
    name = f"{scale}x-{form.lower()}-{record['name'].replace(' ', '-').lower()}"
    # Two otherwise identical save states, with one advancing adversary in
    # either encounter slot. Portrait, choices and order come from the ROM.
    game.beast(slot, index + 1, health, dy=int(index >= 5))
    assert game.pad("a") == base["CONTEXT"]
    game.focus("INFO")
    site = game.field_identity()
    game.book("a", "MANUAL")
    assert game.u("ref") == base["FIRST_CREATURE_REF"] + index
    now = game.state(intro.CLOCK)
    game.capture_lcd(name)
    text = " ".join(game.lines())
    assert f"Health {health}/{HP[index]}" in text and f"Hit strength {HITS[index]}" in text, text
    card = game.p.screen.image.convert("RGB")
    portrait = card.crop((8, 8, 56, 56))
    # PyBoy left-aligns 5-bit colours. Expand the same way as the independent
    # tile decoder; require exact agreement across all 2,304 pixels.
    rgb = bytes((v & 248) | (v >> 5) for v in portrait.tobytes())
    actual = sha256(rgb).hexdigest()
    assert actual == record["decoded_sha256"], (name, slot, actual)
    assert game.u("cursor") == 2 and game.u("leaf") == 0, game.dump()
    link = game.options()[2]
    game.key("a", "MANUAL")
    game.advance(18)
    assert game.u("ref") == link[1] != base["FIRST_CREATURE_REF"] + index
    game.key("b", "MANUAL")
    game.advance(18)
    assert game.u("cursor") == 2 and game.options()[2] == link and game.u("leaf") == 0
    assert game.p.screen.image.convert("RGB").tobytes() == card.tobytes(), name
    assert game.state(intro.CLOCK) == now
    game.resume()
    after = game.field_identity()
    assert all(after[k] == site[k] for k in ("site", "lens", "origin", "pit"))
    return dict(capture=name + ".png", kind=record["name"], form=form, seed=seed, slot=slot,
                lens=scale, hp=health, rgb_sha256=actual, exact_back=True, same_square=True)


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rom = args.rom.resolve()
    art = decode(write=False)
    game = InputRun(args.out, rom)
    records = []
    try:
        game.cold_opening()
        game.take_command()
        for scale in (1, 3):
            if scale == 3:
                switch(game, 3)
            game.goto(8, 1)
            state = BytesIO()
            game.p.save_state(state)
            for record in art:
                game.p.load_state(BytesIO(state.getvalue()))
                records.append(plate(game, scale, record))
            game.p.load_state(BytesIO(state.getvalue()))
    finally:
        game.p.stop(save=False)
    assert len(records) == 28 and len({r["rgb_sha256"] for r in records}) == 14
    (args.out / "report.json").write_text(json.dumps({
        "rom_sha256": sha256(rom.read_bytes()).hexdigest(), "verdict": "pass",
        "native_cards": records, "pixels_compared": len(records)*48*48,
    }, indent=2) + "\n")


if __name__ == "__main__":
    main()
