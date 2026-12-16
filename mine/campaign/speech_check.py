"""Qualify the native speech object allocation against its generated atlas."""

from functools import cache
from pathlib import Path
import re
import struct
import subprocess
from tempfile import TemporaryDirectory


SPEECH_FIRST = 64
SPEECH_PLANE = 8
SPEECH_TAIL = 80
SPEECH_ATTR = 0x0C
SPEECH_FLIP_Y = 0x40
# The WRAM 1 cache declares its current line and plane in speech.c.
CAPTION_LINE = 0xDCA2


def body_patterns(masks):
    """Expand the generated five ink masks per tile into bordered 2bpp paper."""
    pixels = bytearray()
    for offset in range(0, len(masks), 5):
        edge = (0x80 if offset == 0 else 0) | (1 if offset + 5 == len(masks) else 0)
        accent = (edge >> 1 & 0x40) | (edge << 1 & 2)
        pixels.extend((edge ^ 0xFF, 0))
        for mask in masks[offset:offset + 5]:
            pixels.extend((0xFF, (mask | edge) ^ 0xFF))
        pixels.extend((accent ^ 0xFF, edge ^ 0xFF, edge ^ 0xFF, 0))
    return bytes(pixels)


@cache
def atlas(mine_source):
    with TemporaryDirectory(prefix="undertaking-speech-check-") as generated:
        path = Path(generated) / "speech.inc"
        subprocess.run(["node", "campaign/menu/speech.mjs", str(path)], cwd=mine_source, check=True)
        text = path.read_text()

    def numbers(name):
        table = re.search(rf"\b{name}\[[^]]*\]\s*=\s*\{{([^}}]+)\}}", text)[1]
        return [int(word, 0) for word in re.findall(r"0x[0-9a-fA-F]+|\b\d+\b", table)]

    tail = bytes(numbers("speech_tail"))
    offsets = numbers("speech_offsets")
    masks = bytes(numbers("speech_tiles"))
    assert len(tail) == 16 and offsets[0] == 0 and offsets[-1] * 5 == len(masks)
    assert all(1 <= end - start <= SPEECH_PLANE for start, end in zip(offsets, offsets[1:]))
    bodies = tuple(body_patterns(masks[start * 5:end * 5]) for start, end in zip(offsets, offsets[1:]))
    return (tail, struct.pack(f"<{len(offsets)}H", *offsets), masks), bodies


def dial_clear(top, right, bottom, scale):
    if right <= 136:
        return True
    if top < 28 and bottom > 4:
        return False
    if scale == 1:
        return bottom <= 104
    if right > 152 and top < 80 and bottom > 48:
        return False
    return bottom <= 72 or (right <= 152 and top >= 96)


class SpeechCheck:
    def __init__(self, symbols, rom, mine_source):
        address = symbols["_speech_draw"]
        bank = address >> 16
        assert bank and symbols[f"s__CODE_{bank}"] == (bank << 16) + 0x4000
        start = bank * 0x4000
        self.section = rom[start:start + symbols[f"l__CODE_{bank}"]]
        self.mine_source = mine_source.resolve()
        self.tail = None

    def check(self, memory, oam, scale, frame, *, settled=False):
        """Verify one complete bubble in latched OAM and return its reserved slots."""
        # Bank-zero overview objects can remain in OAM during a lens change.
        detail = settled and scale == 3
        slots = [i // 4 for i in range(0, 160, 4)
                 if oam[i] and oam[i + 2] >= SPEECH_FIRST and (detail or oam[i + 3] & 8)]
        if not slots:
            return ()
        assert scale in (1, 3), (frame, "speech scale", scale)
        capacity = 37 if scale == 1 else 40
        first, last = slots[0], slots[-1]
        assert 0 < first < last < capacity and last - first <= SPEECH_PLANE, (frame, "speech slots", slots)
        assert slots == list(range(first, last + 1)), (frame, "split speech slots", slots)
        assert oam[4 * (first - 1)] and not any(oam[4 * (last + 1):4 * capacity:4]), (frame, "speech stage", slots)

        y, x, tile, _ = oam[4 * first:4 * first + 4]
        width = 8 * (last - first)
        assert tile in (SPEECH_FIRST, SPEECH_FIRST + SPEECH_PLANE), (frame, "speech plane", tile)
        assert 16 <= y <= 136 and 9 <= x and x - 8 + width < 160, (frame, "speech body bounds", x, y, width)
        assert dial_clear(y - 16, x - 8 + width, y - 8, scale), (frame, "speech body over dial", x, y)
        for index, slot in enumerate(slots[:-1]):
            item = tuple(oam[4 * slot:4 * slot + 4])
            assert item == (y, x + 8 * index, tile + index, SPEECH_ATTR), (frame, "speech body OBJ", slot, item)

        ty, tx, tail, attr = oam[4 * last:4 * last + 4]
        assert tail == SPEECH_TAIL and attr in (SPEECH_ATTR, SPEECH_ATTR | SPEECH_FLIP_Y), (frame, "speech tail OBJ", last)
        flipped = bool(attr & SPEECH_FLIP_Y)
        assert ty == y + (-8 if flipped else 8) and 16 <= ty <= 136, (frame, "speech tail Y", ty, y)
        anchor = tx - 5
        assert x - 6 <= anchor < x - 10 + width, (frame, "speech tail X", tx, x, width)
        tail_top = ty - 16 + (3 if flipped else 0)
        assert dial_clear(tail_top, anchor + 3, tail_top + 5, scale), (frame, "speech tail over dial", tx, ty)

        if self.tail is None:
            tables, self.lines = atlas(self.mine_source)
            for table in tables:
                assert self.section.count(table) == 1, "Generated speech atlas differs from linked ROM"
            self.tail = tables[0]
            self.bodies = frozenset(self.lines)
        address = 0x8000 + tile * 16
        pattern = bytes(memory[1, address:address + 16 * (last - first)])
        # The old plane can still be latched while the renderer prepares a new line.
        # Match the full body as a single authored line in either hardware plane.
        assert pattern in self.bodies, (frame, "speech body VRAM", tile, width)
        line, plane = memory[1, CAPTION_LINE:CAPTION_LINE + 2]
        assert plane in (0, SPEECH_PLANE) and line <= len(self.lines), (frame, "speech cache", line, plane)
        if line and plane == tile - SPEECH_FIRST:
            assert pattern == self.lines[line - 1], (frame, "speech atlas line", line, tile, width)
        address = 0x8000 + SPEECH_TAIL * 16
        assert bytes(memory[1, address:address + 16]) == self.tail, (frame, "speech tail VRAM")
        return range(first, last + 1)
