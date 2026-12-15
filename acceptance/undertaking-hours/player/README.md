# House of Hours offline player

[ONO-201](../../../FEATURES/ONO-201-give-the-expanded-cartridge-its-own-offline-player.md) covers the portable player. The packer embeds the native 2 MiB CGB-only MBC5 cartridge with 8 KiB SRAM and records its SHA-256. The HTML carries the emulator and skyline. Opening it directly from disk requires no live service.

The current journal uses `undertaking.hours.journal.7`. The browser preserves a replaced deed at `undertaking.hours.journal.7.previous`. Imports from versions 4 through 7 open as copies. A new version 7 record signed by the game can replace the current journal. Exported native journals use `undertaking-hours.sav`. An older open copy carries its actual format in the filename.

## Reproduce

Once the integrated `mine/build/campaign-hours/undertaking.gbc` and its `.noi` file exist, run from the repository root with PyBoy, Playwright, Pillow and headless Chromium installed.

```sh
python3 -B acceptance/undertaking-hours/player/browser.py /tmp/hours-player-check
```

Pass `--rom /path/to/undertaking.gbc` to test a retained candidate with its symbol file and `--chromium /path/to/chromium` to select a local executable. The runner creates a disposable browser profile, opens the packed HTML under `file:`, and blocks HTTP and HTTPS. It drives the actual native pad and browser controls, compares LCD frames and signed records with PyBoy, and saves captures, both exports and `browser.json` in the chosen directory.

The inputs are the [v4 Codex lending journal](source-v4.sav) from `mine/build/campaign/playtest/lending/codex/journal.sav` with SHA-256 `5981a85dc9f6ee15f3e564079f53cf26ee40d191d50ecee38eb638eb560d13c5`, the trials [v5 source](../../undertaking-trials/journeys/exchange/source-v5.sav), and the [v6 all-rules journal](../../undertaking-trials/journeys/exchange/all-v6.sav).

## Initial integrated candidate `9487d057`

Chromium 151 opened the packaged cartridge directly from disk with zero page errors and zero external requests. Its 20 LCD captures matched PyBoy at the same frame. Touch opened the first deed and the keyboard chose the same seed. The controls fit at integer scale across all seven tested viewports from desktop to 320×568 and 568×320. The packer refused an altered cartridge and a Balance Trials cartridge. [Browser results](candidate01/browser.json) · [Desktop](candidate01/desktop.png) · [Narrow touch](candidate01/narrow.png) · [Guide and journal](candidate01/guide.png)

The cartridge signed a v7 record after loading each v4, v5 and v6 input. Each record matched the native reference. Three invalid files and three cancelled imports left the current journal intact. A torn slot recovered through its older valid page. A new Chromium session resumed the saved deed, exposed the previous copy and retained all earlier edition keys. [Current journal](candidate01/current.sav) · [Previous journal](candidate01/previous.sav)

The existing House, campaign v5 and Balance Trials v6 players each produced byte-identical HTML for the same ROM before and after the packer change.
