# Undertaking for ChatGPT Sites

The Sites wrapper builds the existing Undertaking browser player and its Binjgb emulator around the same qualified ROM used by the cartridge. It serves the ROM and freight telemetry as static assets.

From the repository root, use Node.js 22.13 or later and Python 3:

```sh
cd site
npm ci
npm run build
npm start
```

The build stages the player from this checkout. The root opens `/play.html`. Use arrow keys to move, **Z** for A, **X** for B, **Shift** for Select, and **Enter** for Start. The first shipment sells six ore for $30 at tick 109.

`npm run build` produces the deployment in `site/dist/` with the Sites manifest at `dist/.openai/hosting.json`. The build requires the full checkout. The deployment contains all player assets and needs no Python server, database, or bucket. For a hosted release, use the Sites publishing workflow in the target Site's workspace.

For the hosted Undertaking Site, build with `VITE_UNDERTAKING_TRACK_MAIN=1 npm run build`. GitHub Actions stages the player on each push to `main` and updates `undertaking-site-builds` after a successful build. Opening the Site root selects the latest successful release. A versioned player URL keeps the same cartridge and telemetry for that session. If the release is unavailable, the Site serves the bundled build.

The default build uses `mine/build/ono-sendai-mine.gbc` and looks up acceptance evidence by ROM digest. To try a different cartridge from `site/`:

```sh
npm run stage:player -- --rom /path/to/ono-sendai-mine.gbc --evidence /path/to/evidence
npm run build --ignore-scripts
npm start
```

Keep the matching `.noi` beside the ROM and supply an evidence directory containing `integration/native-replay.json` and `model/manifest.json`. The packager checks their identities before staging the player. Fresh native replay evidence can come from the [cartridge playtest](../mine/README.md).
