"""Let five native 3x mine views run hands-off for 480 more LCD frames."""
import hashlib
import io
import json
import statistics
import sys
from pathlib import Path
from struct import unpack

import numpy as np
from pyboy import PyBoy

if __package__:
    from .playtest import BUILD, ROM, SYMBOLS, digest, intro
else:
    from playtest import BUILD, ROM, SYMBOLS, digest, intro


ANCHORS = ("east", "west", "impact", "gem-hoist", "gem-crane")
FRAMES = 480


def boot(rom):
    machine = PyBoy(io.BytesIO(rom), window="null", sound_emulated=False)
    machine.set_emulation_speed(0)
    return machine


def snapshot(machine):
    buffer = io.BytesIO()
    machine.save_state(buffer)
    return buffer.getvalue()


def lcd_hash(machine):
    buffer = io.BytesIO()
    machine.screen.image.save(buffer, format="PNG")
    return hashlib.sha256(buffer.getvalue()).hexdigest()


def sprites(memory, cursor):
    """Count even a sprite clipped along X against the hardware line budget."""
    ram = memory[0xfe00:0xfea0]
    objects = [(ram[i + 1] - 8, ram[i] - 16) for i in range(0, 160, 4)
               if 8 < ram[i] < 160]
    counts = [0] * 144
    for _, y in objects:
        for line in range(max(0, y), min(144, y + 8)):
            counts[line] += 1
    return len(objects), max(counts), objects[:4] == cursor


def watch(machine, folder, name, cap, view):
    # Branch frame numbers begin at zero in a separate emulator. All times
    # below are relative to the exact screenshot that precedes this wait.
    m, screen = machine.memory, machine.screen
    clock = SYMBOLS["_mine_sim"] + intro.CLOCK
    z = SYMBOLS["_mine_zoom_telemetry"]
    ui = SYMBOLS["_ui"]
    sx, sy = view["scx"], view["scy"]
    x, y = cap["origin"]
    u, v = view["reticle"]
    cursor = [(u * 24 - x + dx, v * 24 - y + dy)
              for dx, dy in ((0, 0), (16, 0), (0, 16), (16, 16))]
    assert cap["page"] == "FIELD" and view["scale"] == cap["scale"] == 3
    assert cap["tick"] == m[clock] + 256 * m[clock + 1]
    assert [sx, sy] == [x % 256, y % 256]

    # The original art includes solid rows of rock and sky. The surface
    # palette follows the time of day. A detailed row must retain detail.
    anchor = screen.ndarray.view(np.uint32)[:, :, 0].copy()
    assert anchor.shape == (144, 160)
    flat = (anchor[:, 1:] == anchor[:, :-1]).all(axis=1)
    scroll = [[sx, sy, 0, 128]] * 144
    previous = anchor[:128].copy()
    presented = set()
    display = hashlib.sha256()
    ticks, changes, faults = [], [], {}
    old_tick = cap["tick"]
    peak_total = peak_line = settled = largest = 0
    low = 160 * 128
    example = None

    def issue(problem):
        if problem not in faults:
            faults[problem] = dict(first=offset, tick=tick, count=0)
            screen.image.save(folder / f"{name}-{problem}.png")
        faults[problem]["count"] += 1
        faults[problem]["last"] = offset

    for offset in range(1, FRAMES + 1):
        machine.tick(1, True, False)
        tick = m[clock] + 256 * m[clock + 1]
        if tick != old_tick:
            if tick != old_tick + 1:
                issue("tick-jump")
            ticks.append(offset)
            old_tick = tick

        # Registers are latched at VBlank. The scanout can still show the
        # preceding field. Check both on every frame, even during redraws.
        if m[0xff40] != 0xe3:
            issue("hidden-map")
        if m[0xff42:0xff44] != [sy, sx] or m[0xff4a:0xff4c] != [128, 7]:
            issue("camera")
        if screen.tilemap_position_list != scroll:
            issue("raster")
        pixels = screen.ndarray.view(np.uint32)[:, :, 0]
        display.update(pixels.tobytes())
        field = pixels[:128]
        colors = len(np.unique(field))
        low = min(low, colors)
        if colors <= 3:
            issue("flat-field")
        solid = (pixels[:, 1:] == pixels[:, :-1]).all(axis=1)
        if np.any(solid & ~flat):
            issue("lost-row")
        total, per_line, aimed = sprites(m, cursor)
        peak_total = max(peak_total, total)
        peak_line = max(peak_line, per_line)
        if total > 40 or per_line > 10:
            issue("sprite-overload")
        if not aimed:
            issue("cursor")
        if m[ui:ui+2] != [u, v] or m[ui+4:ui+6] != [1, 0] or m[SYMBOLS["_mine_zoom_request"]] != 3:
            issue("left-detail")
        if m[SYMBOLS["_mine_frame_settled"]]:
            settled += 1
            presented.add(tick)
            data = unpack("<BBHH6BH3B", bytes(m[z:z+17]))
            if data != (1, 3, x, y, sx, sy, u, v, 128, 0, tick, view["generation"], 0, 1):
                issue("telemetry")
        changed = np.count_nonzero(field != previous)
        if changed:
            changes.append(offset)
            previous[:] = field
            if changed > largest and colors > 3:
                largest = int(changed)
                example = (offset, screen.image.copy())

    if not changes or example is None or len(ticks) < 2 or not settled:
        issue("stalled")
    # The final simulation tick may still be rendering at the cutoff.
    missing = sorted(set(range(cap["tick"] + 1, old_tick)) - presented)
    if missing:
        faults["unpresented"] = missing
    intervals = [b - a for a, b in zip(ticks, ticks[1:])]
    info = dict(frame=cap["frame"], anchor_sha256=cap["sha256"], frames=FRAMES,
                first_tick=cap["tick"], last_tick=old_tick, tick_offsets=ticks,
                settled_frames=settled, settled_ticks=len(presented), min_field_colors=low, changed_frames=len(changes),
                max_changed_pixels=largest, peak_sprites=peak_total, peak_per_line=peak_line,
                solid_anchor_rows=np.flatnonzero(flat).tolist(), scanlines=144 * FRAMES,
                lcd_sha256=display.hexdigest(), faults=faults)
    if intervals:
        info["frames_per_tick"] = dict(median=statistics.median(intervals),
                                        p95=sorted(intervals)[(95 * len(intervals) - 1) // 100],
                                        maximum=max(intervals))
    if example:
        picture = folder / f"{name}-motion.png"
        example[1].save(picture)
        info["motion"] = dict(offset=example[0], sha256=digest(picture))
    return info


def qualify(folder: Path, deep: Path):
    folder.mkdir(parents=True, exist_ok=True)
    tape = deep / "pad.json"
    data = json.loads(tape.read_text())
    assert data["passed"] and data["rom_sha256"] == digest(ROM)
    assert data["symbols_sha256"] == digest(ROM.with_suffix(".noi"))
    pad, hold = data["pad"], data["hold_frames"]
    rom = ROM.read_bytes()
    source = boot(rom)
    cursor, results = 0, {}
    try:
        for name in ANCHORS:
            cap = data["captures"][name]
            target = cap["frame"]
            # The next button may be recorded at exactly this frame. Leave
            # it unsent until the unattended branch has been taken.
            while cursor < len(pad) and pad[cursor][0] < target:
                when, button = pad[cursor]
                assert when >= source.frame_count
                if when > source.frame_count:
                    source.tick(when - source.frame_count, False, False)
                source.button(button, delay=hold)
                cursor += 1
            assert cursor and pad[cursor - 1][0] + hold < target
            source.tick(target - source.frame_count, True, False)
            assert source.frame_count == target
            assert digest(deep / f"{name}.png") == cap["sha256"] == lcd_hash(source), name

            state = snapshot(source)
            branch = boot(rom)
            try:
                branch.load_state(io.BytesIO(state))
                assert snapshot(branch) == state and lcd_hash(branch) == cap["sha256"], name
                entry = watch(branch, folder, name, cap, data["mine_views"][name]["view"])
                entry["pad_inputs"] = cursor
                entry["snapshot_sha256"] = hashlib.sha256(state).hexdigest()
            finally:
                branch.stop(save=False)
            assert snapshot(source) == state
            if entry["faults"]:
                (folder / f"{name}-failure.json").write_text(json.dumps(entry, indent=2) + "\n")
                raise AssertionError((name, entry["faults"]))
            results[name] = entry
    finally:
        source.stop(save=False)
    return dict(rom_sha256=data["rom_sha256"], tape_sha256=digest(tape),
                method="One cold pad replay. Each verified in-memory copy runs without input.",
                frames=FRAMES * len(results), scanlines=144 * FRAMES * len(results), anchors=results)


if __name__ == "__main__":
    assert __debug__, "Continuity checks require Python assertions"
    deep = Path(sys.argv[1]) if len(sys.argv) > 1 else BUILD / "deep"
    out = Path(sys.argv[2]) if len(sys.argv) > 2 else BUILD / "continuity"
    results = qualify(out, deep)
    (out / "continuity.json").write_text(json.dumps(results, indent=2) + "\n")
    print("PASS", results["frames"], "hands-off frames,", results["scanlines"], "scanlines")
