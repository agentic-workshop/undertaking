#!/usr/bin/env python3
"""Check all native campaign sky ramps, then observe them in both lenses.

Run after a campaign build with the replay Python.
    python mine/campaign/weather_test.py /tmp/undertaking-skies
"""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
import json
from pathlib import Path

import numpy as np

if __package__:
    from .camera_test import Camera, ROM, intro
else:
    from camera_test import Camera, ROM, intro


SKIES = ("scarlet", "aurora", "violet", "copper")
PHASES = ("noon", "sunset", "night", "dawn")
ORIGINAL = "0aff8507a717889e9952f15882785e6a68176aee6ec6b699456a60153ef3dd6e"


def tables(symbols):
    rom = ROM.read_bytes()

    def read(name, size):
        address = symbols[name]
        offset = (address >> 16)*16384 + (address & 0x3fff)
        assert (address & 0x3fff)+size <= 16384
        return rom[offset:offset+size]

    stock = read("_settlement_sky_colors", 192*13*2)
    assert sha256(stock).hexdigest() == ORIGINAL
    assert symbols["_weather_light"] >> 16 == symbols["_weather_colors"] >> 16 == 58
    assert symbols["l__CODE_58"] <= 16384
    data = stock + read("_weather_colors", 3*192*13*2)
    words = np.frombuffer(data, "<u2").reshape((4, 192, 13))
    assert words.max() < 32768
    # Expand to the RGB levels rendered by PyBoy. Include dawn to noon.
    rgb = ((words[..., None] >> np.arange(0, 15, 5)) & 31)*8
    assert np.max(abs(rgb-np.roll(rgb, 1, axis=1))) == 8
    luma = rgb @ [.299, .587, .114]
    assert np.all(np.diff(luma[:, :, 3:], axis=2) > 0)
    assert np.min(luma[:, :, 1]-luma[:, :, 0]) >= 32
    assert np.min(luma[:, :, 2]-luma[:, :, 1]) >= 85
    delta = abs(luma-luma[0])
    assert np.max(delta) < 10 and np.max(delta.mean(axis=(1, 2))) < 3
    return rgb, dict(stock_sha256=ORIGINAL, bank_58_bytes=symbols["l__CODE_58"],
                     rgb555_entries=words.size, steps_per_day=192, largest_channel_step=1,
                     mean_absolute_luma_delta={key: round(float(value), 3)
                        for key, value in zip(SKIES, delta.mean(axis=(1, 2)))})


def observe(r, colors, district, phase):
    r.advance(4)
    scale = r.m[r.z+1]
    tick = r.state(intro.CLOCK)
    assert scale in (1, 3) and r.p.screen.tilemap_position_list[0][1] == 0
    assert tick % 256 // 64 == phase
    image = r.p.screen.image
    # The first three raster bands are mostly clear sky. At higher zoom
    # they occupy twelve lines each. Clouds, roofs and the disc occlude
    # some pixels. Compare the actual scanout against every district.
    bands = np.asarray(image)[:12*scale, :, :3].reshape(3, -1, 3)
    step = (tick % 256)*3//4
    scores = []
    for sky in colors:
        # Tick resolution omits the subframe and the last palette latch.
        hits = [np.all(bands == sky[i % 192, 3:6, None], axis=2).sum()
                for i in range(step-1, step+2)]
        scores.append(int(max(hits)))
    total = 160*12*scale
    assert scores[district] > total*.70, (district, phase, scale, tick, scores)
    assert max(n for i, n in enumerate(scores) if i != district) < total*.45, scores
    path = r.out / f"{SKIES[district]}-{PHASES[phase]}-{scale}x.png"
    image.save(path)
    return dict(file=path.name, sha256=intro.digest(path), tick=tick, matching_pixels=scores[district],
                pixels=total, scale=scale)


def cycle(r, colors, pit):
    r.pick("OP_ENTER", target="field")
    seed = r.state(intro.SEED)
    assert seed == r.r("seed") ^ (0, 0x759b, 0xbd37)[pit]
    district = (seed >> 14) ^ 1
    frames = []
    for mark in (64, 128, 192, 256):
        r.wait(lambda: r.state(intro.CLOCK) >= mark, 2100)
        r.wait(r.ready)
        phase = (mark // 64) % 4
        frames.append(observe(r, colors, district, phase))
        r.zoom()
        frames.append(observe(r, colors, district, phase))
        assert {f["scale"] for f in frames[-2:]} == {1, 3}
    r.key("b", "MINE")
    return dict(seed=f"{r.r('seed'):04X}", pit=pit, seam=f"{seed:04X}",
                sky=SKIES[district], frames=frames)


def qualify(folder: Path) -> dict:
    if not __debug__:
        raise RuntimeError("Weather qualification requires Python assertions")
    routes = []
    for seed in (0x51a7, 0x91a7):
        r = Camera(folder)
        try:
            colors, measures = tables(r.s)
            if seed == 0x51a7:
                r.spread()
                r.travel(2)
                r.commission(2)
                for pit in (2, 1, 0):
                    if pit != 2:
                        r.travel(pit)
                    routes.append(cycle(r, colors, pit))
            else:
                r.launch(seed=seed)
                routes.append(cycle(r, colors, 0))
        finally:
            r.p.stop(save=False)
    assert {entry["sky"] for entry in routes} == set(SKIES)
    return dict(rom_sha256=intro.digest(ROM), pyboy=version("pyboy"), palettes=measures, visits=routes)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(qualify(parser.parse_args().folder), indent=2))
