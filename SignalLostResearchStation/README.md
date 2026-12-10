# Signal Lost: Moonmoss Station

The crew evacuated Moonmoss Station. Its service unit still answers, but the
station relay is offline. Search the west and east wings for power cells and
restart the relay to reach Starfall Beacon.

This editable GB Studio remix is based on the bundled ModRetro Chromatic
**Signal Lost** sample by Codex Game Development. It includes new title and
station backgrounds. The supplied license and upstream sample manifest travel
with the source copy.

## Rooms and controls

- **Title:** Press **A** or **Start**.
- **Moonmoss Station:** Move with the **D-pad**. Face Moss, a cell, or the relay
  and press **A**. Collect both cells before using the relay.
- **Starfall Beacon:** Advance the ending dialogue with **A**. The D-pad still
  controls movement after the dialogue.

In the Chromatic browser player, use the **arrow keys**, **Z** for A, and
**Enter** for Start.

## Project structure

The game remains a normal editable distributed native game project:

- `project/scenes/` contains the title, Moonmoss Station, and Starfall Beacon.
- `project/scenes/codex_landing/actors/` contains Moss, both collectible
  cells, and the station relay.
- `project/variables.gbsres` declares the two pickup flags and restored-signal
  victory flag.
- `assets/backgrounds/` and `assets/sprites/` contain the title and room art,
  the sample sprites, and their native resource metadata.
- Arrival and victory sequences use standard native `EVENT_TEXT`
  dialogue, so the project does not require a particular custom event.
- `plugins/modretro-chromatic/` contains an optional example hardware-profile
  event; removing it does not prevent this game from compiling.
