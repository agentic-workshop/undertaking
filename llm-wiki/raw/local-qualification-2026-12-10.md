# Local qualification, 2026-12-10

This is an archival note of supplied local qualification observations. It describes a prior experiment, not a specification, current project direction, or hardware certification. See [toolchain](../wiki/toolchain.md), [cartridges and budgets](../wiki/cartridges-and-budgets.md), [testing](../wiki/testing.md), and the [wiki index](../wiki/index.md).

## Host and starter

The reported macOS arm64 environment had ModRetro Chromatic plugin 1.0.35, GB Studio CLI 4.3.2, GBDK 4.5.0, Node 25.9.0, and PyBoy 2.7 with Python 3.13 and Pillow 12.3.0. The exact starter build and tests succeeded in that environment. This record does not preserve commands or full output, so it should not be treated as an independently reproducible test transcript.

## Earlier experiment

The prior Signal Lost: Moonmoss Station experiment is preserved in the [project README](../../SignalLostResearchStation/README.md), [project file](../../SignalLostResearchStation/project.gbsproj), and [recorded playtest metadata](../../SignalLostResearchStation/artifacts/playtests/session-4f42ff20-fd42-49a4-8a35-6cc92d1b2760/recording.json). The [native ROM](../../SignalLostResearchStation/build/signal-lost-moonmoss-station.gbc) was independently checked at 131,072 bytes with SHA-256 `6455358664feb7d04a951bd96f1510ffc1d76643bd74852aa5a84edeb0eaf387`. The [web ROM](../../SignalLostResearchStation/build/web/rom/signal-lost-moonmoss-station.gbc) was also 131,072 bytes but had SHA-256 `9415ba74bf23c67bd917cbb86675225846c0839ee30f7a8d6a632be70cb3f118`, so the two identities were distinct. The hash identifies the reported artifact only; it does not establish the identity of a later rebuild.

The playtests used ordinary controller input and matching debug symbols. The three observed flags were west pickup, east pickup and relay restored. The relay stayed locked at (0,0,0), (1,0,0) and (0,1,0). Both pickup orders reached Starfall Beacon at (1,1,1). The archived recording covers the west-first run. A separate east-first run produced its verdict in the session. A checked-in regression runner, hardware cold boot, audio, save persistence and physical performance remained open.

The reported scene measurements were 192 tiles reduced to 175 with flip deduplication, three background palettes, and six of the ten scanline object slots used on the busiest line of one spawn frame. The scene had ten visible hardware objects; the machine has 40 total OAM entries. The cited 384 tile budget applies to the color-only GB Studio workflow, not a blanket statement of all Game Boy Color VRAM capacity. These are measurements for one scene and frame, not a worst-case proof.
