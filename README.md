# UNDERTAKING

**Chromatic campaign test** · [Download the full game checkpoint](acceptance/undertaking-campaign/cartridge/undertaking.gbc?raw=1) · [Controls, checksums and hardware notes](acceptance/undertaking-campaign/README.md)

A Game Boy Color mining simulator for the ModRetro Chromatic. Run a Victorian steam mine from the surface camp down. Sink the shaft, lay track and keep drills powered while creatures advance from below. Ore earns its keep when a cart, lift and crane deliver it to the surface truck.

[Download the playable ROM](mine/build/ono-sendai-mine.gbc?raw=1) · [Controls and build instructions](mine/README.md) · [Latest cartridge QA](acceptance/undertaking-zoom-fix/README.md)

Choose **New Game** to start a shift. Move the reticle with the D-pad and press **A** for orders at the selected site. Press **Select** for the Mine Office, where **Zoom to 3×** takes you into the detailed view. Press **Start** for the Codex.

The local browser preview runs the cartridge alongside a graph that follows a load of ore through the mine. To launch it from a checkout, run `python3 mine/tools/preview/serve.py` and open `http://127.0.0.1:8773/`.

The [ChatGPT Sites build](site/README.md) packages the same cartridge and browser player for hosting.

[Game design](PRD.md) · [Architecture](ARCHITECTURE.md) · [Notespike backlog](FEATURE_DECOMPOSITION.md)
