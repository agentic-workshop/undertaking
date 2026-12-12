#!/usr/bin/env python3
"""Listen to the campaign ROM using pad input, PyBoy PCM and APU status.

Run with the replay Python after building the campaign.
    python mine/campaign/audio_test.py /tmp/undertaking-audio
"""
import io
import json
import math
import wave
from argparse import ArgumentParser
from collections import deque
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
from unittest.mock import patch

import numpy as np
from pyboy import PyBoy

spec = spec_from_file_location("campaign_replay", Path(__file__).with_name("playtest.py"))
game = module_from_spec(spec)
spec.loader.exec_module(game)

RATE = 48000
# A little pre-roll retains note attacks during page drawing.
EXCERPTS = {
    "inez": ("road", 224),
    "accident": ("alarm", 128),
    "creditor": ("debt", 240),
    "overview": ("shaft", 172),
    "house": ("desk", 272),
    "town": ("streets", 320),
    "awakening": ("beneath", 304),
    "loss": ("loss", 336),
    "win": ("crown", 352),
}


def emulator(*args, **options):
    options.update(sound_sample_rate=RATE, sound_emulated=True)
    return PyBoy(*args, **options)


def sample(p):
    p.tick(1, True, True)
    # PyBoy replaces the buffer on the next frame. Both outputs are centered.
    return p.sound.ndarray.copy(), p.memory[0xff26]


def measure(frames):
    stereo = np.concatenate([pcm for pcm, _ in frames])
    assert np.array_equal(stereo[:, 0], stereo[:, 1])
    raw = stereo[:, 0]
    # PyBoy sums four unsigned 4-bit channels on each side, before any
    # analog volume curve. Keep this measurement separate from WAV gain.
    assert 0 <= int(raw.min()) <= int(raw.max()) <= 20
    active = rest = silence = 0
    for pcm, status in frames:
        active |= status & 15
        rest = 0 if pcm.any() else rest + 1
        silence = max(silence, rest)
    return raw, dict(frames=len(frames), samples=len(raw), peak=int(raw.max()),
                     ac_rms=round(float(raw.std()), 3), longest_silence_frames=silence,
                     channels=[i+1 for i in range(4) if active & (1 << i)])


def title(clips):
    p = emulator(io.BytesIO(game.ROM.read_bytes()), window="null")
    p.set_emulation_speed(0)
    try:
        for _ in range(200):
            first = sample(p)
            if p.memory[0xff24] == 0x66 and p.memory[0xff25] == 0xff:
                break
        assert p.memory[game.SYMBOLS["_ui"]+4] == 6 and first[1] & 5 == 5
        clips["winding"] = [first] + [sample(p) for _ in range(383)]
        raw, stats = measure(clips["winding"])
        assert stats["channels"] == [1, 2, 3, 4]
        # The first pulse plays D5 above a sustained D2. Locate its actual
        # fundamental in the pulse register using the first 160 ms of PCM.
        window = raw[:RATE * 16 // 100]
        spectrum = abs(np.fft.rfft((window-window.mean()) * np.hanning(len(window)), n=RATE))
        pitch = int(spectrum[400:800].argmax())+400
        assert abs(pitch-587) < 8, pitch
        p.button("up", delay=4)
        cursor = [sample(p) for _ in range(8)]
        assert p.memory[0xff17] == 0x31 and any(s & 2 for _, s in cursor)
        assert not cursor[-1][1] & 2
        # In the field guide there is no sequencer clock. All four
        # voices must release on their hardware length counters alone.
        p.button("a", delay=4)
        tail = [sample(p) for _ in range(110)]
        assert p.memory[game.SYMBOLS["_ui"]+4] == 7
        assert all(not status & 15 and not pcm.any() for pcm, status in tail[50:])
        return dict(first_note_hz=pitch, cursor_channel_frames=sum(bool(s & 2) for _, s in cursor),
                    guide_last_active_frame=max((i for i, (_, s) in enumerate(tail, 1) if s & 15), default=0),
                    guide_silent_frames=60)
    finally:
        p.stop(save=False)


class ListeningRun(game.Run):
    def __init__(self, folder, clips=None):
        # The campaign route normally disables sound to speed up its sweeps.
        with patch.object(game, "PyBoy", emulator):
            super().__init__(folder)
        self.clips = clips
        self.history = deque(maxlen=5)
        self.muted_frames = 0
        self.expect_silence = False

    def advance(self, frames):
        for _ in range(frames):
            pcm, status = sample(self.p)
            if self.expect_silence:
                assert not status & 128 and not pcm.any(), self.p.frame_count
                self.muted_frames += 1
            self.history.append((pcm, status))

    def capture(self, name):
        self.captures[name] = self.p.frame_count
        if name == "ending":
            name = "loss" if self.r("ending") == game.E["DEVOURED"] else "win"
        if self.clips is None or name not in EXCERPTS:
            return
        cue, length = EXCERPTS[name]
        assert cue not in self.clips
        self.clips[cue] = list(self.history) + [sample(self.p) for _ in range(length-len(self.history))]
        if name in ("loss", "win"):
            # Stay on the result beyond the full cadence and its release.
            self.advance((21 if name == "loss" else 11)*64 + 72-length)
            tail = [sample(self.p) for _ in range(120)]
            assert all(not status & 15 and not pcm.any() for pcm, status in tail)


def switches(folder):
    r = ListeningRun(folder)
    try:
        r.launch()
        r.key("start", "GUIDE")
        r.pick("OP_SOUND")
        assert r.r("muted") and not r.m[0xff26] & 128
        r.expect_silence = True
        r.advance(120)
        r.back("MINE")
        r.pick("OP_ENTER", target="field")
        r.advance(150)
        r.key("b", "MINE")
        r.key("start", "GUIDE")
        r.expect_silence = False
        r.pick("OP_SOUND")
        assert not r.r("muted") and r.m[0xff26] & 128
        _, restored = measure([sample(r.p) for _ in range(160)])
        assert 2 in restored["channels"] and restored["peak"] >= 4
        return dict(muted_menu_and_field_frames=r.muted_frames, muted_peak=0, sound_on=restored)
    finally:
        r.p.stop(save=False)


def listen(folder, clips):
    r = ListeningRun(folder, clips)
    try:
        r.spread()
        r.city()
        r.election(1)
        # Both branches start at the exact same election, reached by pad.
        checkpoint = io.BytesIO()
        r.p.save_state(checkpoint)
        r.finale(1, lose=True)
        checkpoint.seek(0)
        r.p.load_state(checkpoint)
        r.finale(1)
    finally:
        r.p.stop(save=False)


def monitor(raw):
    """Remove the unsigned mixer's DC offset with a 20 Hz high-pass filter."""
    dc = 0.
    k = 1 - math.exp(-2*math.pi*20/RATE)
    pcm = np.empty(len(raw))
    for i, value in enumerate(raw.tolist()):
        dc += k*(value-dc)
        pcm[i] = value-dc
    for side, n in ((pcm, RATE//100), (pcm[::-1], RATE//16)):
        side[:n] *= np.linspace(0., 1., n)
    return pcm


def qualify(folder: Path) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    clips, levels, audio = {}, {}, []
    transitions = title(clips)
    transitions.update(switches(folder))
    listen(folder, clips)
    assert len(clips) == len(EXCERPTS)+1
    offset = 0
    gap = np.zeros(RATE//8)
    for cue, frames in clips.items():
        raw, stats = measure(frames)
        assert stats["ac_rms"] > 0.1 and stats["peak"] >= 2, (cue, stats)
        levels[cue] = dict(start_seconds=round(offset/RATE, 3), **stats)
        audio.extend([monitor(raw), gap])
        offset += len(raw)+len(gap)
    assert levels["desk"]["longest_silence_frames"] >= 48
    signal = np.concatenate(audio)
    pcm = np.rint(signal * (28000/np.max(abs(signal)))).astype("<i2")
    path = folder / "six-tolls.wav"
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, RATE, 0, "NONE", ""))
        out.writeframes(pcm.tobytes())
    return dict(rom_sha256=game.digest(game.ROM), pyboy=version("pyboy"), sample_rate=RATE,
                transitions=transitions, endings_silent_frames_after_cadence=120,
                levels="PyBoy unsigned sum per side, 0 to 60. RMS excludes DC. Left and right match.",
                excerpts=levels,
                medley=dict(file=path.name, sha256=game.digest(path), seconds=round(len(pcm)/RATE, 3),
                            mix="One side of the native mix, 20 Hz high-pass, one gain, faded joins."))


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(qualify(parser.parse_args().folder), indent=2))
