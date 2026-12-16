# The closing bell

A completed shift schedules one short D6 strike on the cartridge’s second pulse channel. When one command closes several shifts before the next frame, the command gets one strike. The pulse waits for a rest in the score. A signed receipt or a refusal keeps both of its notes. The strike uses the spare bit in the score’s existing frame counter. The journal stores no cue state.

Run the pad replay from the repository root with PyBoy 2.9 and NumPy after building the Hours ROM.

```sh
python3 -B acceptance/undertaking-shift-clock/controls/sound/replay.py /tmp/undertaking-bell
```

| Route | Cartridge observation |
| --- | --- |
| Saint Orra Exchange | The first three signatures, a refused sale and a cancelled quote leave the bell idle. The fourth signature runs shift 23 at 0/4. Its two receipt tones precede one bell. Extra A presses, page turns and in-session restore leave it quiet. |
| Cold restore | A new emulator process resumes shift 23 at 0/4 from cartridge SRAM without replaying the bell. |
| Sound off | The same closing sale reaches shift 23 at 0/4 in silence. Sound returns when enabled without playing a delayed bell. |
| Red Abbey | Field tick 64 closes shift 16 with 2/4 preserved. Three shifts run from the desk in one batch and retain the same fraction. Each action produces one bell. |
| Orra’s deadline | The ordinary bell and the warning percussion remain audible with one shift left. The fatal choice plays the ending cadence and leaves 120 consecutive silent frames. |

The replay reads APU registers and 48 kHz stereo output from the emulated Game Boy Color. The checked cartridge produced a centered tone at 1170–1171 Hz and held the pulse for five to seven sampled LCD frames. The measurement includes the concurrent score. Physical speaker quality awaits a hardware review. [Measured output](observed.json)
