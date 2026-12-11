# UNDERTAKING detail-view repair

The local build and archive contain the same 128 KiB CGB cartridge, SHA-256 `bf573055ddc419e936ced9e4620ebae33ea2172a2ef222be44f3e7c70334524e`. A clean build reproduced the ROM and its symbols. The original Player 01 image was `18b33391…`. [Cartridge](cartridge/ono-sendai-mine.gbc) · [Source identity](source.json) · [ModRetro inspection](hardware/rom-inspection.json)

| Feature | Result on the corrected ROM |
| --- | --- |
| ONO-050, single silhouettes | All 1,155 observations of carts, cages, workers and threats showed one complete authored form. In crowded scenes their compact forms preserve the cargo and threat cues. [Matched LCD images](visual/frames/sprite-comparison.png) · [Compositor proof](sprites/README.md) |
| ONO-051, pan response | At the western site the screen used to go blank for 18 frames. Both emulators now show reticle feedback on frame 3 and the destination on frame 7. The five-route sweep recorded zero uniform frames and zero split scroll across 4,030 post-press LCD frames. [Western tap](visual/frames/west-pan-comparison.png) · [All five routes](visual/SURFACE-SWEEP.md) |
| ONO-052, equipment detail | The complete drill body comes from one foreground stamp. Both tiers passed on both sides of the shaft across bare gallery, standard track and fast track. The native replay checks running poses, exhaustion, compact fallback and panel occlusion. [Drill matrix and reviewed captures](equipment/README.md) |
| ONO-053, integrated retest | Native and browser checks passed. The programmer found no connected Chromatic at discovery. Physical boot, controller play and LCD review remain open. [Native qualification](integration/qualification.json) · [Browser qualification](browser/browser-qualification.json) · [Device discovery](hardware/player-01-discovery.json) |

On all 86 pans in the five-route test, the destination appeared within eight LCD frames. A separate test delivered taps at 24 offsets at each of five sites, including inputs during unfinished frames. All 120 gave visible feedback within four frames and completed within eight. The 3× surface ridge follows the foreground in whole 8 px steps and reaches its maximum 16 px offset after 32 px of descent. In the paid-town test the ridge could take up to 21 additional LCD frames to catch up. [Direct-phase timings](timing/direct-phases.json) · [Parallax captures](visual/parallax/README.md)

Deliberate 1× to 3× entry still has a loading interval. At the starter surface, uniform frames fell from 20 to 18 and the complete field appeared on frame 21. Ordinary panning and the explicit scale switch have separate measurements. [Native motion review](visual/README.md)

The exact build passed 28 overview checks and six zoom replays. Host coverage reached 5,456 of 5,579 executable lines (97.80%) and 3,552 of 3,936 branch outcomes (90.24%). The paid overview, detail and mixed-view routes each matched 957 simulation ticks, 55 checkpoints and 42 transactions. The browser matrix reconciled 110 ticks across all six live and stepped routes. [Native and host results](integration/qualification.json) · [Coverage gate](coverage/gate.json) · [Browser results](browser/README.md)

The Notespike cohort is `undertaking-zoom-fix@r1`. The source archive identifies the working tree used for the build on `main` above commit `b9fabd8`. The native scanout, equipment, direct-phase and parallax checks are emulator observations. Player 01 requires its own write and physical retest record. [Named build](../../dispatch/build-scopes.json)
