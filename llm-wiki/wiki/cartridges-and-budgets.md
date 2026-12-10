# Cartridges and budgets

[Wiki index](index.md) · [Toolchain](toolchain.md) · [Testing](testing.md)

## Cartridge and ROM

The Codex Cartridge provides 4 MB of reprogrammable storage. The Game Boy selects cartridge data in 16 KiB ROM banks. Bank zero holds fixed code and data on common mappers. Check fixed-bank usage as well as total image size, then record the header, mapper and hash alongside the test result. [Cartridge specifications](https://openai.com/supply/product/modretro-codex-cartridge/) · [GBDK banking](https://gbdk.org/docs/api/docs_rombanking_mbcs.html)

A web export and a native cartridge build can contain different ROM bytes. Calculate the SHA-256 digest of each artifact and attach the appropriate digest to each playtest. [Measured example](../raw/local-qualification-2026-12-10.md)

## Graphics budgets

Object attribute memory has 40 entries, and the hardware can select at most 10 objects on one scanline. One game actor can consume several entries. Inspect scanline counts while actors move past each other. [Pan Docs on OAM](https://github.com/gbdev/pandocs/blob/master/src/OAM.md)

Tile patterns are 8×8 pixels at two bits per pixel. Game Boy Color has two VRAM banks. GB Studio assigns tile space among backgrounds, sprites and UI, with up to 384 unique background tiles in Color Only mode or 192 in monochrome-compatible mode. [Tile data](https://gbdev.io/pandocs/Tile_Data.html) · [GB Studio scene limits](https://www.gbstudio.dev/docs/project-editor/scenes/limits/)

The previous station scene had 192 unique tile patterns before flip reuse and 175 after. Its three background palettes colored 360 tile positions. At the sampled spawn frame, six hardware objects overlapped the busiest scanline. [Historical measurement](../raw/local-qualification-2026-12-10.md)

At approximately 59.7 Hz, the hardware displays a frame every 16.74 ms. CPU work, object updates and VRAM transfers have different timing constraints. In a moving scene, profile the busiest transfer frame and the most crowded scanline as well as steady-state behavior. A large unused part of a cartridge can hold additional content while work in a single frame is already over budget. [Rendering timing](https://github.com/gbdev/pandocs/blob/master/src/Rendering.md) · [Platform source notes](../raw/platform-references-2026-12-10.md)
