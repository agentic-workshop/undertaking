# Undertaking Build 001 release files

- [Play kit](Undertaking-Build-001-7ff2f4da.zip?raw=1) contains the game, offline player, guide, eight practice files, filmed encounter with cartridge sound, quick start and checksums.
- [Cartridge](undertaking.gbc?raw=1) and [standalone player](Undertaking.html?raw=1) contain the same 2,097,152 game bytes. The title shows Build 001.
- [Controller & Field Guide](Undertaking-Build-001.pdf) starts with a new deed and uses the practice files for later lessons.
- [Source](Undertaking-Build-001-7ff2f4da-source.zip?raw=1) and [rebuild notes](source.md) include the build tool and its input list.
- [Qualification archive](Undertaking-Build-001-7ff2f4da-checks.zip?raw=1) contains the suite records, illustrated guide inputs and link report. See [summary](summary.json), [packaged player](kit-qa.json), [guide](guide-check.json) and [verification notes](../qualification/README.md).

Run `shasum -a 256 -c SHA256SUMS` in this folder to check the release payloads. The source ZIP and the play kit each have an internal manifest too. The two post-packaging reports are separate so the checks can identify the exact ZIP being tested.

The desktop player retains the previous Power Menu browser storage key. Export existing saves before importing practice files or replacing a cartridge.
