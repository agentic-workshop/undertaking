#!/usr/bin/env python3
"""Check native shift strikes, receipts, mute and ending decay with the pad."""

from argparse import ArgumentParser
from importlib.metadata import version
import json
import os
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from pyboy import PyBoy

ROOT = Path(__file__).resolve().parents[4]
os.environ["UNDERTAKING_HOURS"] = "1"
sys.path.insert(0, str(ROOT / "mine/campaign"))
from playtest import E, ROM, TABLE, Run, digest

ACCEPTANCE = ROOT / "acceptance"
FIRST_SHIFT = ACCEPTANCE / "undertaking-first-shift/lessons"
MARKET = ACCEPTANCE / "undertaking-exchange/visits/1d7fb4c5/journals/lamps.sav"
PIT = FIRST_SHIFT / "checkpoints/two-quiet-watches.sav"
SUMMIT = FIRST_SHIFT / "verdicts/checkpoints/coin-mount-orra-shift-32.sav"
RATE = 48000
CINDER = E["CINDER"]
BELL = 0x51


def emulator(*args, **options):
    options.update(sound_sample_rate=RATE, sound_emulated=True)
    return PyBoy(*args, **options)


class SoundRun(Run):
    def __init__(self, folder, rom, journal):
        with patch("playtest.PyBoy", emulator):
            super().__init__(folder, rom=rom, ram=journal)
        self.audio = []

    def advance(self, frames):
        for _ in range(frames):
            self.p.tick(1, True, True)
            status = self.m[0xff26]
            envelope = self.m[0xff17] if status & 2 else 0
            pcm = self.p.sound.ndarray
            peak = int(pcm.max())
            signal = pcm[:, 0].copy() if envelope == BELL else None
            if signal is not None:
                assert (self.m[0xff16] & 0xc0) == 0
                assert np.array_equal(signal, pcm[:, 1])
            self.audio.append((self.p.frame_count, status, envelope, peak, signal))

    def clock(self):
        base = self.s["_realm"] + TABLE["Realm"]["hours"][0]
        return self.r("turn"), self.read("Hours", base, "quarter")

    def strike(self, start):
        frames = [row for row in self.audio[start:] if row[2] == BELL]
        assert 4 <= len(frames) <= 7, ([(row[0], row[2]) for row in frames], self.dump())
        onset = frames[0][0]
        assert [row[0] for row in frames] == list(range(onset, onset + len(frames)))
        samples = np.concatenate([row[4] for row in frames]).astype(float)
        spectrum = abs(np.fft.rfft((samples - samples.mean()) * np.hanning(len(samples)), n=RATE))
        fundamental = int(spectrum[1100:1230].argmax()) + 1100
        assert abs(fundamental - 1170) <= 5, fundamental
        assert spectrum[fundamental] > np.median(spectrum[1100:1230]) * 5
        return dict(onset=onset, pulse_frames=len(frames), fundamental_hz=fundamental,
                    mixed_pcm_peak=int(samples.max()), mixed_pcm_ac_rms=round(float(samples.std()), 3))

    def no_strike(self, start):
        assert not any(row[2] == BELL for row in self.audio[start:]), self.dump()


def quote(run, buy, good=CINDER):
    action = E["ACT_BUY_GOOD" if buy else "ACT_SELL_GOOD"]
    run.highlight(E["OP_ACTION"] + action, good)
    run.key("a", "GOOD")


def market(run, muted=False):
    run.resume(22)
    if muted:
        toggle_sound(run)
        assert run.r("muted")
    else:
        run.advance(100)
        run.no_strike(0)
    run.district(4)
    run.nav("GOOD", CINDER)
    start = len(run.audio)
    for index, buy in enumerate((True, False, True), 1):
        quote(run, buy)
        assert run.u("mark") == 1
        run.key("a", "GOOD")
        assert run.u("mark") == 129 and run.clock() == (22, index)
        run.advance(30)
        run.back("GOOD")
        if index == 2:
            good = next(good for good in range(7) if not run.r("inventory", good))
            run.back("MARKET")
            run.nav("GOOD", good)
            refusal = len(run.audio)
            quote(run, False, good)
            assert run.u("result") and run.clock() == (22, 2)
            run.advance(30)
            if not muted:
                assert 0x42 in [row[2] for row in run.audio[refusal:]]
                assert 0x43 in [row[2] for row in run.audio[refusal:]]
            run.back("GOOD")
            run.back("MARKET")
            run.nav("GOOD", CINDER)
    quote(run, False)
    run.back("GOOD")
    assert run.clock() == (22, 3)
    run.advance(40)
    run.no_strike(start)
    quote(run, False)
    sign = len(run.audio)
    signed_at = run.p.frame_count
    run.key("a", "GOOD")
    assert run.u("mark") == 129 and run.clock() == (23, 0)
    run.advance(100)
    if muted:
        run.no_strike(sign)
        run.back("GOOD")
        muted_end = len(run.audio)
        assert all(not status & 0x80 and not peak for _, status, _, peak, _ in run.audio[start:muted_end])
        toggle_sound(run)
        assert not run.r("muted")
        enabled = len(run.audio)
        run.advance(100)
        run.no_strike(enabled)
        assert any(row[3] for row in run.audio[enabled:])
        return {"muted_frames": muted_end - start, "clock": run.clock()}

    strike = run.strike(sign)
    result = dict(strike)
    before_strike = [row for row in run.audio[sign:] if row[0] < result["onset"]]
    envelope_order = [row[2] for row in before_strike]
    assert envelope_order.index(0x42) < envelope_order.index(0x43)
    result["frames_after_sign"] = result["onset"] - signed_at
    result["clock"] = run.clock()
    run.key("a", "GOOD")
    run.back("GOOD")
    run.back("MARKET")
    run.save()
    run.key("start", "GUIDE")
    run.nav("RESTORE")
    run.pick("OP_LOAD")
    run.advance(100)
    assert run.clock() == (23, 0)
    assert run.strike(sign) == strike
    return result


def toggle_sound(run):
    run.key("start", "GUIDE")
    run.pick("OP_SOUND")
    run.back()


def field(run):
    run.resume(16)
    before = run.clock()
    assert before == (16, 2)
    run.pick("OP_ENTER", target="field")
    run.wait(lambda: run.r("field_timer") == 63, 1100)
    start = len(run.audio)
    run.no_strike(0)
    assert run.clock() == before
    run.wait(lambda: run.r("turn") == before[0] + 1, 30)
    close = run.p.frame_count
    assert run.r("field_timer") == 0 and run.clock() == (17, 2)
    run.advance(90)
    result = run.strike(start)
    result.update(frames_after_tick_64=result["onset"] - close, clock=run.clock())
    run.key("b", "MINE")
    run.desk()
    run.nav("SHIFT")
    batch = len(run.audio)
    run.act("WAIT", 3)
    run.advance(100)
    assert run.clock() == (20, 2)
    result["three_shift_batch"] = dict(run.strike(batch), clock=run.clock())
    return result


def ending(run):
    run.resume(32)
    run.desk()
    run.nav("SHIFT")
    while run.r("clock") > 1:
        warning_start = len(run.audio)
        run.act("WAIT", 3 if run.r("clock") >= 4 else 1)
    alarms = set()
    for _ in range(180):
        run.advance(1)
        if run.audio[-1][1] & 8:
            alarms.add(run.m[0xff22])
    assert {0x29, 0x35, 0x4c} <= alarms, alarms
    warning = run.strike(warning_start)
    run.here()
    run.highlight(E["OP_ACTION"] + E["ACT_RITE"], E["SEALED"])
    run.p.button("a", delay=4)
    run.advance(60)
    if not run.settled():
        run.key("a", "CLASH")
    run.check("CLASH")
    start = len(run.audio)
    run.key("a", "END")
    assert run.r("ending") == E["DEVOURED"]
    run.advance(21 * 64 + 240)
    run.no_strike(start)
    tail = run.audio[-120:]
    assert any(row[3] for row in run.audio[start:-120])
    assert not any(status & 15 or peak for _, status, _, peak, _ in tail)
    return {"warning_noise_registers": sorted(alarms), "last_ordinary_bell": warning,
            "ending": "DEVOURED", "silent_tail_frames": len(tail)}


def check_case(output, rom, name, journal, test):
    run = SoundRun(output / name, rom, journal)
    try:
        result = test(run)
        _, battery = run.stop()
    except BaseException:
        run.p.stop(save=False)
        raise
    return result, battery


def cold_resume(run):
    run.resume(23)
    run.advance(120)
    run.no_strike(0)
    assert run.clock() == (23, 0)
    return {"clock": run.clock(), "frames": len(run.audio)}


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, default=ROM)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    result = dict(rom_sha256=digest(args.rom), pyboy=version("pyboy"), sample_rate=RATE)
    result["market"], saved = check_case(args.output, args.rom, "market", MARKET.read_bytes(), market)
    result["cold_resume"], _ = check_case(args.output, args.rom, "cold", saved, cold_resume)
    result["mute"], _ = check_case(args.output, args.rom, "mute", MARKET.read_bytes(), lambda run: market(run, True))
    result["field"], _ = check_case(args.output, args.rom, "field", PIT.read_bytes(), field)
    result["ending"], _ = check_case(args.output, args.rom, "ending", SUMMIT.read_bytes(), ending)
    report = json.dumps(result, indent=2) + "\n"
    (args.output / "observed.json").write_text(report)
    print(report, end="")


if __name__ == "__main__":
    main()
