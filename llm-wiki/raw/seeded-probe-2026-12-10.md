# Seeded axial hex probe, 2026-12-10

A standalone research experiment on macOS arm64 with GBDK 4.5.0, Python 3.13.12 and PyBoy 2.7.0. The ROM evaluates one terrain value and six directed edge lookups per visit. An undirected edge is keyed by one endpoint and one of three axes, so neighboring cells use the same key. The Python reference identifies that key independently by starting with the unordered endpoint pair.

The schedules interleave two seeds and revisit their coordinates in reverse order. The test covers the six neighbors of the origin, a mixed-sign point, and a shared edge across the chosen signed 16-bit wrap. The two seeds produce different records for all ten sampled coordinates. Each visit writes seven little-endian 16-bit words to the test capture buffer.

## Build and run

Save the two source blocks as `probe.c` and `check.py` in a scratch directory and run these commands there with the installed GBDK and PyBoy tools.

```sh
probe_root="$HOME/Library/Application Support/modretro-chromatic/toolchain/.local"
"$probe_root/gbdk/bin/lcc" -Wm-yC -Wl-m -o seeded-hex.gbc probe.c
"$probe_root/pyboy-venv/bin/python" check.py seeded-hex.gbc
```

## Observed output

```text
PyBoy 2.7.0
ROM 32768 bytes; SHA-256 e4457687bc35474a821f2316c313b0b942ee6f0ea47924082031c689c657f0b5
Verified 40 visits, 20 revisits, 26 shared edges, and 10 two-seed comparisons
Captured 560 bytes; data SHA-256 91dfd473774a3e07c79171498641660f18a4db01ca143bbff4f65147cb3f1e5e
seed 0000 at (0, 0): eafd f24e 67cf 2b85 2656 2be2 4b5b
seed beef at (0, 0): a3df 1334 cc64 2785 20cf e68e 5030
```

The ROM header marks the image CGB-only at offset `0x0143` and has zeroes for cartridge type, ROM size code and cartridge RAM size code. The linker map reports 572 bytes in `_CODE` and 62 bytes in `_HOME` for the linked probe, including its test code and runtime contributions. The 560-byte capture buffer at `0xC400` and the completion byte at `0xC3FF` are harness storage. The ROM image size is the full cartridge image, including padding.

The captured samples establish reproducibility for these inputs in the emulator. Timing, peak RAM, visual streaming, connectivity, persistence, hash quality and physical-device behavior remain unmeasured.

## ROM source

```c
#include <gb/gb.h>
#include <stdint.h>

#define POINT_COUNT 10u
#define DONE (*(volatile uint8_t *)0xc3ffu)

typedef struct {
    int16_t q;
    int16_t r;
} Point;

static const Point points[POINT_COUNT] = {
    {0, 0}, {1, 0}, {0, 1}, {1, -1}, {-1, 0}, {0, -1}, {-1, 1},
    {127, -128}, {-32768, 32767}, {32767, -32768}
};
static const uint16_t seeds[] = {0, 0xbeefu};
static const uint16_t edge_salts[] = {0x3c6du, 0x7f4au, 0x1b87u};
static const int8_t dq[] = {1, 0, 1};
static const int8_t dr[] = {0, 1, -1};
static volatile uint8_t *output = (volatile uint8_t *)0xc400u;

static uint16_t value(uint16_t seed, uint16_t q, uint16_t r, uint16_t salt) {
    uint16_t bits = seed ^ (q * 0x9e37u) ^ (r * 0x85ebu) ^ salt;
    bits ^= bits >> 7;
    bits *= 0x2c1bu;
    bits ^= bits >> 9;
    return bits;
}

static void write_value(uint16_t bits) {
    *output++ = (uint8_t)bits;
    *output++ = (uint8_t)(bits >> 8);
}

static void visit(uint8_t seed_index, uint8_t point_index) {
    uint8_t axis;
    uint16_t seed = seeds[seed_index];
    uint16_t q = (uint16_t)points[point_index].q;
    uint16_t r = (uint16_t)points[point_index].r;
    write_value(value(seed, q, r, 0xd9abu));
    for (axis = 0; axis < 3; ++axis) {
        write_value(value(seed, q, r, edge_salts[axis]));
    }
    for (axis = 0; axis < 3; ++axis) {
        write_value(value(seed, q - dq[axis], r - dr[axis], edge_salts[axis]));
    }
}

void main(void) {
    uint8_t index;
    DONE = 0;
    for (index = 0; index < POINT_COUNT; ++index) {
        visit(0, index);
        visit(1, POINT_COUNT - 1u - index);
    }
    for (index = 0; index < POINT_COUNT; ++index) {
        visit(1, index);
        visit(0, POINT_COUNT - 1u - index);
    }
    DONE = 0xa5u;
    while (1) {
        wait_vbl_done();
    }
}
```

## Host reference and emulator check

```python
from hashlib import sha256
from importlib.metadata import version
from pathlib import Path
from struct import iter_unpack
from sys import argv

from pyboy import PyBoy

POINTS = [
    (0, 0), (1, 0), (0, 1), (1, -1), (-1, 0), (0, -1), (-1, 1),
    (127, -128), (-32768, 32767), (32767, -32768),
]
SEEDS = (0, 0xBEEF)
MASK = 0xFFFF
DIRECTIONS = [(1, 0), (0, 1), (1, -1), (-1, 0), (0, -1), (-1, 1)]
EDGE_SALTS = [0x3C6D, 0x7F4A, 0x1B87]

def hash_value(seed, point, salt):
    q, r = point
    mixed = (seed ^ (q * 0x9E37) ^ (r * 0x85EB) ^ salt) & MASK
    mixed = ((mixed ^ (mixed >> 7)) * 0x2C1B) & MASK
    return mixed ^ (mixed >> 9)

def endpoint(point, direction):
    return tuple((coordinate + delta) & MASK for coordinate, delta in zip(point, direction))

def vector(seed, point):
    here = endpoint(point, (0, 0))
    values = [hash_value(seed, here, 0xD9AB)]
    for direction in DIRECTIONS:
        there = endpoint(point, direction)
        first, second = sorted((here, there))
        # Use the listed positive direction from either endpoint to name the edge.
        axis, origin = next(
            (axis, origin)
            for axis, positive in enumerate(DIRECTIONS[:3])
            for origin, destination in ((first, second), (second, first))
            if endpoint(origin, positive) == destination
        )
        values.append(hash_value(seed, origin, EDGE_SALTS[axis]))
    return tuple(values)

rom_path = Path(argv[1])
rom = rom_path.read_bytes()
assert len(rom) == 32768
assert rom[0x143] == 0xC0 and rom[0x147:0x14A] == bytes(3)

schedule = [
    (seed, point)
    for first_seed, second_seed in (SEEDS, tuple(reversed(SEEDS)))
    for forward, reverse in zip(POINTS, reversed(POINTS))
    for seed, point in ((first_seed, forward), (second_seed, reverse))
]
console = PyBoy(str(rom_path), window="null", sound_emulated=False)
try:
    console.set_emulation_speed(0)
    for frame in range(1, 181):
        console.tick(1, False, False)
        if console.memory[0xC3FF] == 0xA5:
            break
    else:
        raise AssertionError("SM83 completion byte was not written")
    data = bytes(console.memory[0xC400:0xC400 + 14 * len(schedule)])
finally:
    console.stop(save=False)

visits = list(iter_unpack("<7H", data))
assert visits == [vector(seed, point) for seed, point in schedule]
seen = {}
revisits = 0
for key, observed in zip(schedule, visits):
    if key in seen:
        assert observed == seen[key]
        revisits += 1
    seen[key] = observed
assert revisits == len(SEEDS) * len(POINTS)
assert all(seen[SEEDS[0], point] != seen[SEEDS[1], point] for point in POINTS)

edges = 0
for seed in SEEDS:
    for point in POINTS:
        for axis, direction in enumerate(DIRECTIONS[:3]):
            neighbor = endpoint(point, direction)
            other = tuple(value if value < 0x8000 else value - 0x10000 for value in neighbor)
            if (seed, other) in seen:
                assert seen[seed, point][1 + axis] == seen[seed, other][4 + axis]
                edges += 1
assert edges == 26

print(f"PyBoy {version('pyboy')}")
print(f"ROM {len(rom)} bytes; SHA-256 {sha256(rom).hexdigest()}")
print(f"Verified {len(visits)} visits, {revisits} revisits, {edges} shared edges, and {len(POINTS)} two-seed comparisons")
print(f"Captured {len(data)} bytes; data SHA-256 {sha256(data).hexdigest()}")
for seed in SEEDS:
    print(f"seed {seed:04x} at (0, 0): " + " ".join(f"{value:04x}" for value in seen[seed, (0, 0)]))
```
