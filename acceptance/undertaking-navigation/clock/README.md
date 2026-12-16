# Live mine dial

At both scales, the brass face fills at field ticks 16, 32, 48 and 64. At the bell it shows four filled quarters and the new shift number. The face clears on the next live tick. Pause holds the face. Switching scales preserves it, including at the bell.

The crops below show ticks 1, 16, 32, 48 and 64. The top row is the 1× lens. The lower row is 3×. Each row follows its own full shift.

![Both native dials through a full live shift](quarters-4x.png)

The [native replay](report.json) checks the Window patterns and LCD crops against the field timer and the canonical shift. A signed surplus withdrawal advanced the order clock to one quarter. That quarter carried through both live sweeps, Pause, the return to the books and the next visit to the pit. A controlled initial turn exercised 9→10, 99→100 and 65535→0 in both lenses. The ordinary shift sweeps used controller input.

The private candidate `d783d81e` and the released Clock Edition `546c5bca` took 1,023 LCD frames at 1× and 1,042 at 3× for the same measured shifts. Every sampled tick interval and account value matched. Bell lens changes took 21 and 15 LCD frames in both ROMs. The 40 strict pacing cases on PyBoy 2.9.0 had the same frame counts, tick intervals and object counts. Their limits reached 24 LCD frames per tick, 33 objects in one frame and 10 on one scanline. The candidate linked with the same 16,145 fixed ROM bytes and fixed WRAM end address `$CFEF`.

Integrated candidate RC1 `90a67c82` passed the dial replay with the cash meter and Core installed. The two measured shifts used 1,024 and 1,048 LCD frames. The slowest sampled ticks were 17 frames at 1× and 20 at 3×. The signed spare-cash withdrawal advanced the order clock by one quarter, and that quarter persisted through the live route. [RC1 report](report-rc1.json) [RC1 dial crops](quarters-rc1-4x.png)

Run from the repository root with Python, PyBoy and Pillow. Use a built Hours ROM with its adjacent `.noi` file.

```sh
make -C mine PYTHON="$PYTHON" campaign-hours-check
ROM=mine/build/campaign-hours/undertaking.gbc
"$PYTHON" -B acceptance/undertaking-navigation/clock/replay.py \
  --rom "$ROM" --out "$CLOCK_OUT"
"$PYTHON" -B acceptance/undertaking-navigation/warnings/pacing.py \
  --rom "$ROM" --out "$PACING_OUT" --suite all --strict
```

The original comparison used `--baseline acceptance/undertaking-shift-clock/release/undertaking.gbc` with candidate `d783d81e`.
