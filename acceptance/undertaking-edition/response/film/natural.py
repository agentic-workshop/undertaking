#!/usr/bin/env python3
"""Record the pad-only Before the Fungus practice journal with its native sound."""

import argparse
from fractions import Fraction
from hashlib import sha256
from importlib.metadata import version
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from pyboy import PyBoy

sys.dont_write_bytecode = True
spec = spec_from_file_location(
    "practice_replay", Path(__file__).resolve().parents[1] / "practice/replay.py"
)
practice = module_from_spec(spec)
spec.loader.exec_module(practice)
import playtest

FPS = Fraction(4_194_304, 70_224)
SAMPLE_RATE = 48_000
NATIVE_SIZE = (160, 144)
VIDEO_SIZE = (960, 864)
FIRST_TICK = 442
INFO_HOLD = 144


def with_apu(*args, **kwargs):
    kwargs.update(sound_emulated=True, sound_sample_rate=SAMPLE_RATE)
    return PyBoy(*args, **kwargs)


class Movie(practice.Practice):
    def __init__(self, out, rom, battery):
        self.record = None
        # The qualification driver normally turns the APU off at construction.
        with patch.object(playtest, "PyBoy", with_apu):
            super().__init__(out, rom, battery)

    def advance(self, frames):
        if self.record is None:
            return super().advance(frames)
        for _ in range(frames):
            self.p.tick(1, True, True)
            self.min_sp = min(self.min_sp, self.p.register_file.SP)
            assert self.min_sp >= self.stack_floor and not self.m[self.s["_mine_zoom_failure"]]
            self.record()


def shoot(game, turn, lcd, apu):
    game.resume(turn)
    assert game.page == "MINE" and game.r("where") == 0
    opening = game.readiness()
    assert opening["field_tick"] == practice.SAVE_TICK and opening["seed"] == f"{practice.DEED:04X}"
    assert opening["hands"] == 1 and opening["assigned"] == 1 << practice.DRILL_SLOT and opening["labour"]
    game.enter()
    game.goto(*practice.DRILL)
    game.zoom()
    game.tick(FIRST_TICK)
    game.advance(1)
    view = game.lens.view()
    initial = game.sample()
    assert view["scale"] == 3 and view["reticle"] == list(practice.DRILL)
    assert view["hud"] == 128 and not view["fallback_reason"] and not initial["fungus_hp"]

    first_frame = game.p.frame_count + 1
    events, hits = {}, {}
    sample_counts = []
    samples = 0
    watching_field = True

    def record():
        nonlocal samples
        offset = len(sample_counts)
        assert game.p.frame_count == first_frame + offset
        image = game.p.screen.image.convert("RGB")
        sound = game.p.sound.ndarray
        assert image.size == NATIVE_SIZE and sound.dtype == np.int8 and sound.shape[1] == 2
        lcd.write(image.tobytes())
        apu.write(sound.tobytes())
        if watching_field:
            assert not game.m[game.ui + 5]
            current = game.sample()
            tick, phase = current["tick"], current["phase"]
            marker = dict(frame=offset, game_frame=game.p.frame_count, tick=tick, first_apu_sample=samples)
            for label, happened in (
                ("fungus_arrives", current["species"] == 1),
                ("hand_aims", phase == practice.AIM),
                ("close_sidearm_flash", current["response_hits"] and current["fungus_position"] == [8, 8]),
                ("drill_hit", current["drill_hp"] < initial["drill_hp"]),
                ("fungus_falls", current["fungus_phase"] == practice.DESTROYED),
                ("hand_returns", phase == practice.RETURN),
                ("drill_resumes", "hand_returns" in events and current["drill_phase"] == practice.RUNNING),
                ("new_ore", current["extracted"] > initial["extracted"] and "drill_resumes" in events
                 and current["extracted"] > events["drill_resumes"]["extracted"]),
            ):
                if happened:
                    events.setdefault(label, dict(marker, extracted=current["extracted"]))
            if current["response_hits"]:
                # The flag can remain set while the next tick starts drawing.
                hp = current["fungus_hp"]
                hits.setdefault(hp, dict(marker, fungus_hp=hp))
            speech = current["speech"]
            if speech and game.speech_drawn():
                events.setdefault(f"speech_{speech['group']}", dict(marker, words=speech["words"]))
        sample_counts.append(len(sound))
        samples += len(sound)

    game.record = record
    game.tick(practice.LAST_TICK)
    game.advance(1)
    final = game.sample()
    assert final["tick"] == practice.LAST_TICK and final["drill_hp"] == 4 and not final["fungus_hp"]
    assert len(hits) == 6
    assert {"speech_fungus", "speech_panic", "speech_after_fight", "close_sidearm_flash", "new_ore"} <= events.keys()
    watching_field = False
    assert game.pad("a") == practice.CONTEXT
    game.focus("INSPECT")
    assert game.pad("a") == practice.INFO
    game.advance(1)
    events["drill_info"] = dict(frame=len(sample_counts) - 1, game_frame=game.p.frame_count)
    game.advance(INFO_HOLD)
    game.record = None

    # LCD and APU must have accumulated the same duration at every frame.
    max_error = max(abs(int(sample) * FPS.numerator - i * SAMPLE_RATE * FPS.denominator)
                    for i, sample in enumerate(np.cumsum(sample_counts), 1)) / FPS.numerator
    assert max_error <= 1, (max_error, min(sample_counts), max(sample_counts))
    return dict(checkpoint=opening, initial=initial, final=final, field=view, events=events,
                hits=list(hits.values()), controller=game.buttons, first_game_frame=first_frame,
                frames=len(sample_counts), apu_sample_frames=samples, max_apu_clock_error_samples=max_error)


def encode(ffmpeg, ffprobe, lcd, apu, movie, capture):
    width, height = VIDEO_SIZE
    subprocess.run([
        ffmpeg, "-hide_banner", "-loglevel", "error", "-nostdin", "-y",
        "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", "160x144", "-framerate", str(FPS), "-i", lcd,
        "-f", "s8", "-ar", str(SAMPLE_RATE), "-ac", "2", "-i", apu,
        "-vf", f"scale={width}:{height}:flags=neighbor:out_color_matrix=bt709,format=yuv420p",
        "-c:v", "libx264", "-preset", "fast", "-tune", "animation", "-crf", "13",
        "-colorspace", "bt709", "-color_range", "tv", "-video_track_timescale", str(FPS.numerator),
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", movie,
    ], check=True)
    metadata = json.loads(subprocess.check_output([
        ffprobe, "-v", "error", "-show_streams", "-of", "json", movie,
    ]))
    video, audio = metadata["streams"]
    assert video["codec_name"] == "h264" and (video["width"], video["height"]) == VIDEO_SIZE
    assert audio["codec_name"] == "aac" and int(audio["sample_rate"]) == SAMPLE_RATE and audio["channels"] == 2
    assert int(video["start_pts"]) == int(audio["start_pts"]) == 0
    assert Fraction(video["avg_frame_rate"]) == FPS and int(video["nb_frames"]) == capture["frames"]
    assert abs(float(video["duration"]) - float(audio["duration"])) < 1 / FPS
    pts = json.loads(subprocess.check_output([
        ffprobe, "-v", "error", "-select_streams", "v:0", "-show_frames", "-show_entries", "frame=pts",
        "-of", "json", movie,
    ]))["frames"]
    assert Fraction(video["time_base"]) == 1 / Fraction(FPS.numerator)
    assert [frame["pts"] for frame in pts] == list(range(0, capture["frames"] * FPS.denominator, FPS.denominator))

    raw = np.fromfile(apu, dtype=np.int8)
    assert len(raw) == capture["apu_sample_frames"] * 2 and np.count_nonzero(raw) > SAMPLE_RATE
    decoded = np.frombuffer(subprocess.check_output([
        ffmpeg, "-v", "error", "-nostdin", "-i", movie, "-map", "0:a:0", "-f", "f32le", "-",
    ]), dtype="<f4")
    assert len(decoded) >= len(raw)
    correlation = float(np.corrcoef(raw, decoded[:len(raw)])[0, 1])
    assert correlation > 0.8, correlation
    return dict(size=VIDEO_SIZE, frame_rate=str(FPS), video_duration_seconds=float(video["duration"]),
                audio_duration_seconds=float(audio["duration"]), apu_format="stereo s8, 48000 Hz",
                apu_pcm_sha256=sha256(raw).hexdigest(), nonzero_apu_samples=int(np.count_nonzero(raw)),
                apu_peak=int(np.max(np.abs(raw.astype(np.int16)))), decoded_aac_correlation=correlation)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rom", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--save", type=Path, help="Before the Fungus save, or create one with the pad")
    args = parser.parse_args()
    rom = args.rom.resolve()
    symbols = rom.with_suffix(".noi")
    if not rom.is_file() or not symbols.is_file():
        parser.error("--rom requires a linked Undertaking ROM and adjacent .noi symbols")
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        parser.error("Recording requires ffmpeg and ffprobe with H.264 and AAC support")

    args.out.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="natural-", dir=args.out) as folder:
        temp = Path(folder)
        source = args.save.resolve() if args.save else temp / practice.SAVE_NAME
        if args.save is None:
            practice.sign(rom, temp, source)
        battery = source.read_bytes()
        [journal] = practice.journal_records(battery)
        assert len(battery) == 8192 and journal["version"] == 7

        lcd, apu, movie = (temp / name for name in ("lcd.rgb", "apu.s8", "before-the-fungus.mp4"))
        game = Movie(temp / "restored", rom, battery)
        try:
            with lcd.open("wb") as lcd_file, apu.open("wb") as apu_file:
                capture = shoot(game, journal["turn"], lcd_file, apu_file)
        finally:
            game.p.stop(save=False)
        assert source.read_bytes() == battery
        media = encode(ffmpeg, ffprobe, lcd, apu, movie, capture)
        destination = args.out / movie.name
        movie.replace(destination)
    report = dict(rom_sha256=practice.digest(rom), symbols_sha256=practice.digest(symbols),
                  source_save=source.name, source_save_sha256=sha256(battery).hexdigest(),
                  signed_slot=journal, movie_sha256=practice.digest(destination), pyboy=version("pyboy"),
                  capture=capture, media=media)
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{destination} ({VIDEO_SIZE[0]}×{VIDEO_SIZE[1]}, {media['video_duration_seconds']:.2f} s)")


if __name__ == "__main__":
    main()
