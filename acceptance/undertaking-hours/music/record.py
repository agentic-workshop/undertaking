#!/usr/bin/env python3
"""Record and check PCM from the native Hours score in a banked fixture."""

import io
import json
import math
import re
import shlex
import subprocess
import wave
from argparse import ArgumentParser
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path

import numpy as np
from pyboy import PyBoy


ROOT = Path(__file__).resolve().parents[3]
SOURCE = ROOT / "mine"
RATE = 48000
LEGACY_REF = "3902f10043fa7409f666064af6b754d1652be435"

HOUSE, STREETS, CASEBOOK, SHRINE, WOKE = range(2, 7)
FIELD_SURFACE, FIELD_GALLERY, FIELD_THREAT, SOUND_OFF, SOUND_ON, FINISH = range(7, 13)
CONTRACT, REFUSAL, CASE_EVIDENCE, CONTRACT_THEN_CURSOR = range(13, 17)


def build(lcc, out):
    options = [
        str(lcc), "-DMINE_BANKED_ROM", "-DMINE_HOUSE", "-DMINE_CAMPAIGN",
        f"-I{SOURCE / 'src'}", f"-I{SOURCE / 'campaign'}", f"-I{SOURCE / 'house'}",
    ]
    hours = options + ["-DMINE_TRIAL", "-DMINE_HOURS"]
    fixture = Path(__file__).with_name("fixture.c")
    commands = [
        hours + ["-DFIXTURE_SCORE", "-Wf-bo120", "-c", "-o", "music.o", str(fixture)],
        hours + ["-c", "-o", "driver.o", str(fixture)],
        [str(lcc), "-Wl-m", "-Wl-j", "-Wm-yC", "-Wm-ynHOURSAUDIO", "-Wm-yt0x1B",
         "-Wm-yo128", "-Wm-ya1", "-o", "hours-audio.gbc", "driver.o", "music.o"],
        hours + ["-Wf-bo120", "-c", "-o", "score.o", str(SOURCE / "campaign/score.c")],
    ]
    for command in commands:
        subprocess.run(command, cwd=out, check=True)
    obj = (out / "score.o").read_text()
    sizes = dict(re.findall(r"^A (\S+) size (\w+) flags ", obj, re.M))
    assert int(sizes["_DATA"], 16) == 3
    assert int(sizes["_CODE_120"], 16) <= 16384
    prior = out / "prior"
    prior.mkdir(exist_ok=True)
    baseline = subprocess.check_output(["git", "show", f"{LEGACY_REF}:mine/campaign/score.c"], cwd=ROOT)
    (prior / "score.c").write_bytes(baseline)
    legacy = {}
    for edition, defines in (("v5", []), ("v6", ["-DMINE_TRIAL"])):
        flags = options + defines + ["-Wf-bo4", "-c"]
        for tag, source in (("prior", prior / "score.c"), ("current", SOURCE / "campaign/score.c")):
            command = flags + ["-o", f"{edition}-{tag}.o", str(source)]
            commands.append(command)
            subprocess.run(command, cwd=out, check=True)
        before = (out / f"{edition}-prior.o").read_bytes()
        after = (out / f"{edition}-current.o").read_bytes()
        assert after == before, edition
        legacy[edition] = sha256(after).hexdigest()
    return dict(
        bank=120, bank_bytes=int(sizes["_CODE_120"], 16), fixed_wram_bytes=3,
        legacy_reference=LEGACY_REF, legacy_objects_byte_equal=legacy,
        commands=[shlex.join(c).replace(str(ROOT), ".").replace(str(lcc), "lcc") for c in commands],
    )


def pcm_stats(frames):
    stereo = np.concatenate([pcm for pcm, _ in frames])
    assert np.array_equal(stereo[:, 0], stereo[:, 1])
    pcm = stereo[:, 0]
    peak = int(pcm.max())
    assert 0 <= int(pcm.min()) <= peak <= 24
    active = 0
    for _, status in frames:
        active |= status & 15
    return pcm, dict(
        frames=len(frames), samples=len(pcm), peak=peak,
        ac_rms=round(float(pcm.std()), 3), pcm_sha256=sha256(pcm.tobytes()).hexdigest(),
        channels=[i + 1 for i in range(4) if active & (1 << i)],
    )


class Fixture:
    def __init__(self, rom):
        self.p = PyBoy(io.BytesIO(rom), window="null", sound_sample_rate=RATE, sound_emulated=True)
        self.p.set_emulation_speed(0)
        self.m = self.p.memory
        self.p.tick(200, False, False)

    def collect(self, frames):
        samples = []
        for _ in range(frames):
            self.p.tick(1, False, True)
            samples.append((self.p.sound.ndarray.copy(), self.m[0xff26]))
        return samples

    def select(self, mode, variant=0, frames=1):
        self.m[0xc7a1] = variant
        self.m[0xc7a0] = mode
        samples = self.collect(frames)
        if self.m[0xc7a2] != mode:
            samples += self.collect(1)
        assert self.m[0xc7a2] == mode, (mode, self.m[0xc7a2])
        return samples

    @property
    def score(self):
        part, step, wait = self.m[0xc7a3:0xc7a6]
        return part, step, wait & 31

    def close(self):
        self.p.stop(save=False)


def capture(rom, mode, variant, frames):
    fixture = Fixture(rom)
    try:
        samples = fixture.select(mode, variant, frames)
        _, stats = pcm_stats(samples)
        assert stats["channels"] == [1, 2, 3, 4] and stats["peak"] >= 4, stats
        return samples
    finally:
        fixture.close()


def assert_silent(samples, powered_off=False):
    for pcm, status in samples:
        assert not pcm.any() and not (status & (0x8f if powered_off else 15))


def transitions(rom):
    fixture = Fixture(rom)
    try:
        fixture.select(STREETS, frames=4)
        before, step, wait = fixture.score
        fixture.select(STREETS, 1)
        after, new_step, new_wait = fixture.score
        assert before != after and (new_step, new_wait) == (step, wait - 1)
        for frames in range(1, wait + 2):
            fixture.collect(1)
            if fixture.score[1] == step + 1:
                break
        assert frames in (wait - 1, wait), (frames, fixture.score)
        city = dict(step_at_growth=step, frames_until_next_step=frames, wait_frames_before_growth=wait)

        fixture.select(FIELD_SURFACE, frames=4)
        shaft, step, wait = fixture.score
        assert fixture.m[0xff1c] & 96 == 0x60
        fixture.select(FIELD_GALLERY)
        assert fixture.score == (shaft, step, wait)
        fixture.collect(70)
        assert fixture.score[0] == shaft and fixture.score[1] == step + 4
        assert fixture.m[0xff1c] & 96 == 0x40
        field = dict(simulation_ticks_apart=15, stable_part=shaft, step_before_descent=step,
                     step_after_descent=fixture.score[1], surface_wave_level=0x60, gallery_wave_level=0x40)
        fixture.select(FIELD_THREAT)
        fixture.collect(15)
        assert fixture.score[0] != shaft
        fixture.select(FIELD_GALLERY, frames=16)
        assert fixture.score[0] == shaft
        fixture.select(WOKE, 2, frames=45)
        revealed, step, wait = fixture.score
        fixture.select(FIELD_GALLERY, frames=15)
        assert fixture.score[0] == revealed and fixture.score[1] > step
        field.update(resumed_after_breach=True, revealed_part_in_field=revealed)

        quiet = fixture.select(SOUND_OFF, frames=95)
        quiet += fixture.select(FIELD_SURFACE, frames=80)
        quiet += fixture.select(FIELD_GALLERY, frames=80)
        quiet += fixture.select(FINISH, 128 + 1, frames=130)
        assert_silent(quiet[2:], powered_off=True)
        _, returned = pcm_stats(fixture.select(SOUND_ON, frames=140))
        assert 2 in returned["channels"] and returned["peak"] >= 4

        return dict(city=city, field=field, powered_off_frames=len(quiet)-2, sound_on=returned)
    finally:
        fixture.close()


def verify_endings(rom):
    tails = {}
    for route, name in enumerate(("sealed", "usurped", "ascended", "devoured"), 1):
        fixture = Fixture(rom)
        try:
            tempo = 21 if route == 4 else 11
            _, stats = pcm_stats(fixture.select(FINISH, route, frames=64 * tempo + 70))
            assert stats["channels"] == [1, 2, 3, 4]
            tail = fixture.collect(120)
            assert_silent(tail)
            tails[name] = dict(peak=stats["peak"], silent_tail_frames=len(tail))
        finally:
            fixture.close()
    return tails


def verify_reveals(rom):
    shrine = [pcm_stats(capture(rom, SHRINE, power, 270))[1]["pcm_sha256"] for power in range(3)]
    assert len(set(shrine)) == 1
    cues = []
    for power in range(3):
        parts, recordings = [], []
        for mode, variant in ((WOKE, power), (CASE_EVIDENCE, power * 6)):
            fixture = Fixture(rom)
            try:
                _, stats = pcm_stats(fixture.select(mode, variant, 350))
                assert stats["channels"] == [1, 2, 3, 4]
                parts.append(fixture.score[0])
                recordings.append(stats)
            finally:
                fixture.close()
        assert parts[0] == parts[1]
        assert abs(recordings[0]["ac_rms"] - recordings[1]["ac_rms"]) < 0.15
        cues.append(dict(part=parts[0], awakening=recordings[0], public_case=recordings[1]))
    assert len({cue["part"] for cue in cues}) == 3
    return dict(unrevealed_shrine=shrine[0], revealed_power_matches_public_case=cues)


def verify_receipts(rom):
    clips = []
    envelopes = []
    for mode in (CONTRACT, REFUSAL, CONTRACT_THEN_CURSOR):
        fixture = Fixture(rom)
        try:
            frames = fixture.select(mode)
            trace = []
            for _ in range(22):
                envelope = fixture.m[0xff17]
                if not trace or trace[-1] != envelope:
                    trace.append(envelope)
                frames.extend(fixture.collect(1))
            active = sum(bool(status & 2) for _, status in frames)
            assert active >= 9, active
            clips.append(pcm_stats(frames)[1])
            envelopes.append(trace)
        finally:
            fixture.close()
    assert clips[0]["pcm_sha256"] != clips[1]["pcm_sha256"]
    assert envelopes[0] == envelopes[2] == [0x42, 0x43], envelopes
    assert abs(clips[0]["ac_rms"] - clips[2]["ac_rms"]) < 0.15
    return dict(signed=clips[0], refused=clips[1], cursor_preserves_signed_receipt=True,
                signed_pulse_envelopes=envelopes[0])


def write_excerpt(out, clips):
    audio = []
    seconds = 0
    excerpts = {}
    for label, samples in clips.items():
        unsigned, stats = pcm_stats(samples)
        filtered = np.empty(len(unsigned))
        dc = 0.
        k = 1 - math.exp(-2 * math.pi * 20 / RATE)
        for i, value in enumerate(unsigned.tolist()):
            dc += k * (value - dc)
            filtered[i] = value - dc
        for side, length in ((filtered, RATE // 100), (filtered[::-1], RATE // 16)):
            side[:length] *= np.linspace(0., 1., length)
        excerpts[label] = dict(start_seconds=round(seconds, 3), **stats)
        audio.extend((filtered, np.zeros(RATE // 4)))
        seconds += len(filtered) / RATE + 0.25
    signal = np.concatenate(audio)
    with wave.open(str(out), "wb") as file:
        file.setparams((1, 2, RATE, 0, "NONE", ""))
        file.writeframes(np.rint(signal * (26000 / np.max(abs(signal)))).astype("<i2").tobytes())
    return excerpts


def run(args):
    args.out.mkdir(parents=True, exist_ok=True)
    link = build(args.lcc, args.out)
    rom = (args.out / "hours-audio.gbc").read_bytes()
    selections = {
        "house": (HOUSE, 0, 390), "municipal": (STREETS, 0, 260),
        "workshops": (STREETS, 1, 260), "metropolis": (STREETS, 2, 260),
        "casebook": (CASEBOOK, 0, 390), "bell": (WOKE, 0, 390),
        "stag": (WOKE, 1, 390), "moth": (WOKE, 2, 390),
        "shaft": (FIELD_SURFACE, 0, 270), "gallery": (FIELD_GALLERY, 0, 270),
        "breach": (FIELD_THREAT, 0, 270),
    }
    clips = {label: capture(rom, *selector) for label, selector in selections.items()}
    passages = transitions(rom)
    reveals = verify_reveals(rom)
    receipts = verify_receipts(rom)
    endings = verify_endings(rom)
    excerpts = write_excerpt(args.out / "hours-score.wav", clips)
    assert len({notes["pcm_sha256"] for notes in excerpts.values()}) == len(excerpts)
    return dict(
        edition="House of Hours, isolated native APU fixture", pyboy=version("pyboy"),
        sample_rate=RATE, rom_sha256=sha256(rom).hexdigest(), link=link, excerpts=excerpts,
        transitions=passages, reveals=reveals, receipts=receipts, endings=endings,
    )


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    parser.add_argument("--lcc", type=Path, required=True)
    print(json.dumps(run(parser.parse_args()), indent=2))
