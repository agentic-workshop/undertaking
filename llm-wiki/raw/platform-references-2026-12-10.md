# Source note · Cartridge development references

Primary references consulted during the December 2026 research session. These are original annotations.

| Source | What it supports |
| --- | --- |
| [OpenAI Codex Cartridge specifications](https://openai.com/supply/product/modretro-codex-cartridge/) | The programmable Codex Cartridge is advertised as 4 MB. Other cartridges can have different capacities and mapper features |
| [GBDK ROM and SRAM banking](https://gbdk.org/docs/api/docs_rombanking_mbcs.html) | 16 KiB ROM banks, fixed-bank pressure, switchable banks and controller-specific constraints |
| [Pan Docs rendering](https://github.com/gbdev/pandocs/blob/master/src/Rendering.md) and [OAM](https://github.com/gbdev/pandocs/blob/master/src/OAM.md) | Display timing, VRAM access windows and hardware object selection by scanline |
| [GB Studio scene limits](https://www.gbstudio.dev/docs/project-editor/scenes/limits/) | Engine allocations depend on compatibility mode and tile usage. A 384-tile background limit applies to Color Only |
| [GB Studio extensions](https://www.gbstudio.dev/docs/extending-gbstudio/plugins/) and [OpenAI's development guide](https://developers.openai.com/blog/build-a-game-with-modretro-chromatic) | Native editable scenes, visual event extensions, engine C, standalone GBDK C and separately built assembly ROMs |
| [PyBoy](https://docs.pyboy.dk/) and [Emulicious](https://emulicious.net/) | Controlled emulator inputs, debugging, profiling and coverage inspection. Tool web documentation evolves separately from locally installed versions |
