# Toolchain

[Wiki index](index.md) · [Cartridges and budgets](cartridges-and-budgets.md) · [Testing](testing.md)

GB Studio owns the editable `.gbsproj`, assets and scene resources. Its CLI produces both native ROMs and web exports. Carry the returned absolute path into the next tool, since the selected project can be a subdirectory of the authorized workspace. [GB Studio build guide](https://www.gbstudio.dev/docs/build/)

GBDK-2020 supplies a C toolchain and libraries for banked code and data. RGBDS supplies an assembler and linker for separately built SM83 programs. [GBDK toolchain](https://gbdk.org/docs/api/docs_toolchain.html) · [ROM banking](https://gbdk.org/docs/api/docs_rombanking_mbcs.html) · [RGBDS](https://rgbds.gbdev.io/)

The local macOS arm64 qualification used ModRetro 1.0.35, GB Studio CLI 4.3.2, GBDK 4.5.0, Node 25.9.0 and PyBoy 2.7.0. It produced a working native ROM and a separate browser export. [Local qualification](../raw/local-qualification-2026-12-10.md)

PyBoy supports frame-stepped controller input, state inspection and frame capture. Check API signatures against the installed version. [PyBoy documentation](https://docs.pyboy.dk/)

## Languages by task

| Task | Suitable layer |
| --- | --- |
| Author levels, dialogue and state transitions in an editor | GB Studio visual events stored in native resources and compiled to GBVM scripts |
| Give designers a reusable visual command | JavaScript event plugin that emits game instructions at build time |
| Implement a time-sensitive mechanic | A project-local engine extension in C, or standalone GBDK C when the game needs its own loop |
| Control cycle timing and data layout directly | SM83 assembly in measured hot paths or a separate engine built with RGBDS |
| Test the ROM and process source artwork | Host-side Python, PyBoy and Pillow |

## Bring-up sequence

1. Read `session_status` and `toolchain_doctor`. Prepare the missing `build` or `emulator` components with `toolchain_prepare`. A successful executable probe qualifies the tools. A real project build and a controlled ROM run qualify the workflow.
2. Select the exact editable `.gbsproj`. An unconfigured plugin session becomes scoped to its first authorized project. For sibling projects, set `GB_STUDIO_WORKSPACE_ROOT` to the intended common parent before starting the server. Switching selections can close the previous preview. Preserve an active player's tab.
3. Build with `rom_build`; request `captureDebugArtifacts: true` for source-aware tests. Pass the returned absolute cartridge path to `rom_inspect` and `emulator_run`. Open the official `web_preview` in the in-app browser for human play. Keep its tab and listener alive for the player. If the preview reports an unresolved close, inspect the existing listener and player state before acting.

The macOS per-user toolchain lives under `~/Library/Application Support/modretro-chromatic/toolchain` in the observed setup. Scope commands to the installed package and qualified toolchain. [Platform references](../raw/platform-references-2026-12-10.md) · [ModRetro developer guide](https://developers.openai.com/blog/build-a-game-with-modretro-chromatic)
