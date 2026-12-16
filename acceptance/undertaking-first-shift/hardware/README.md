# Player 01 · 15 December 2026

JC requested the cartridge from the existing guide and a fresh start. The [write record](player-01.json) covers the earlier qualified [House of Hours release](../../undertaking-hours/release/README.md) at `1ae353b`. The later portrait work has a separate identity.

The ModRetro inspector reported a valid 2 MiB CGB game with MBC5, 8 KiB battery memory and the expected title. Discovery returned only Player 01 and no diagnostics. The one write ended at 05:31:07 UTC. Its vendor process closed with code zero. The local display script first looked for the digest at the wrong nesting level. We checked the saved response at `result.vendorResult.romSha256` against the file, inspector and device. No write was repeated.

After the write, JC authorised the separate save erase. Cart Clinic displayed “Your game save has been erased!” No backup was made. The updater did not change system firmware. This confirms the vendor operations. There was no cartridge readback, physical gameplay, sound or power-cycle test.
