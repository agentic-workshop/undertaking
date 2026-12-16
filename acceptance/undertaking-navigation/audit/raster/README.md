# Hours pit Window timing

The dial, cash meter and footer share the Game Boy Color Window. The LCD interrupt schedules each edge with LYC. It writes WX, and WY when the Window opens, during the preceding scanline's HBlank.

On ROM `b752d670`, the 1× camera route reached frame 3757 with the dial still visible at scanline 28. The handler waited for HBlank and then went through the opening and closing branches before writing WX. A close-only first pass moved the failure to a meter opening. WY still held 4 on scanline 48.

The cartridge now prepares the Window coordinates, the following Window edge and any coincident sky colour when it arms LYC. The interrupt loads the prepared values into CPU registers before polling STAT. It publishes WX and any required WY in HBlank, then writes any due colour bytes in the same HBlank and restores the palette index.

## Replay

Build the Hours cartridge before running the probe. Use the replay Python environment with PyBoy and Pillow. The linked ROM, symbols and GBDK listing must come from the same build.

```sh
make -C mine campaign-hours-rom
python3 acceptance/undertaking-navigation/audit/raster/probe.py /tmp/undertaking-raster --check
```

The probe runs the 1×, 3× and mixed controller routes from cold boot. It uses the camera replay's assertions and observes the LCD mode and scanline immediately after each executed Window and sky palette store. It records the ROM, listing and replay hashes in `raster.json`. Strict mode requires each raster write to finish in HBlank on its scheduled scanline. It checks that the scheduler arms future lines on time and that every armed footer edge receives both Window writes at scanline 127. The separate camera qualification compares the simulation histories at equal ticks across routes.

Use `--mine` to select an isolated source tree and build. Use `--route 1x` to reproduce the original failure. Leaving out `--check` writes a diagnostic report for a failing baseline and allows the command to finish successfully.

## Observed results

PyBoy 2.9.0 passed all three routes on `b347bc16`. All 75,872 Window writes and all 139,512 raster palette-byte writes completed on their scheduled HBlank. The handler serviced all 12,163 armed footer edges across the three routes. The failing 1× baseline prefix recorded 5,016 palette-byte writes in mode 3 and 2,413 Window closes outside their scheduled HBlank. The intermediate build `a432f5d7` met every Window deadline, with 121 palette-byte writes finishing in the following HBlank.
