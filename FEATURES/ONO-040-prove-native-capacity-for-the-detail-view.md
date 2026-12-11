# ONO-040 Prove native capacity for the detail view

Status: completed
Priority: P2
Program: project-ono-sendai
Pillar: undertaking-zoom
Lane: zoom-capacity
Satisfies Gates: MINE-ZOOM
Owner Surface: zoom-capacity
Delegation Class: worker

## Summary

Measure a bounded 3× projection prototype and define the hardware, art and controller interfaces for later implementation.

## Why This Exists

Nine hardware tiles per world cell change the resident pattern count, transfer load, memory budget and object pressure.

## Dependency Notes

Depends on: ONO-035

## Read Scope

- references/undertaking/zoom.md
- gates/MINE-ZOOM.md
- ARCHITECTURE.md
- mine/Makefile
- mine/src/
- mine/build/
- acceptance/mine-field-guide/

## Write Scope

- references/undertaking-zoom/capacity/
- acceptance/undertaking-zoom/capacity/

## Acceptance Criteria

- Use the exact 64 KiB ONO-035 cartridge as a comparison baseline and project measured costs into the Undertaking 128 KiB bank plan, including space reserved for opening and reading. Record candidate and symbol hashes, toolchain, bank occupancy, fixed WRAM, stack and VRAM margins, CGB palette use, per-frame safe writes, pending backlog and OAM totals and scanline peaks.
- With a 160 × 128 field, retain the fixed HUD, canonical reticle and shared 20 × 64 mine. Demonstrate 24 × 24 metatiles, bounded entry in either axis, partial rows and columns, diagonal ring wrap, fast reversals, a large reposition, dirty cells, panel overlap and coherent VBlank publication.
- Stress loaded moving freight, shared track and plant, all three hostile slots, defence, reticle and overlapping art. Measure at most six LCD frames to first response and a steady tick p95 at most 24 LCD frames. Propose and prove separate bounded pan and mode-switch completion, memory, staging and art-residency budgets.
- Demonstrate shedding decorative objects, preserving meaningful cues through compaction or composition, and safe fallback to 1× at the same logical site. Record the accepted interface across geometry, tile residency, compositing, session state and presentation telemetry, and obtain JC’s capacity decision.

## Validation Notes

Archive a reproducible scratch build, original basis and stress command lines, native frame and register captures, LCD-safe transfer instrumentation, object and memory measurements and an independent review under acceptance/undertaking-zoom/capacity/.
Record a hold with the measured limit if the profile fails admission. Keep production branches behind this gate until a viable profile is reviewed.

## Execution Evidence

- acceptance/undertaking-zoom/capacity/identity.json
