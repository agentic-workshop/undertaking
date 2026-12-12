# Undertaking for ChatGPT Sites

Choose the player before building. Both targets run an actual Game Boy Color ROM in Binjgb. Use the full checkout, Node.js 22.13 or later and Python 3. Each command below produces a local build only.

## House campaign and Field Codex

To stage the [reviewed 49da9ceb campaign](../acceptance/undertaking-codex/README.md), run these commands from the project root.

```sh
cd site
npm ci
npm run build:campaign
npm start
```

The `build:campaign` script uses the committed cartridge and the same [packer](../mine/house/pack.mjs) as the offline player. It verifies the ROM and finished HTML against [the kit](../acceptance/undertaking-codex/release/49da9ceb/checks/kit.json) before replacing the staged player. It needs no GBDK installation. A newer cartridge needs fresh release evidence before being selected here.

Use **Z** and **X** for A and B, together for mine zoom. **Shift** is Select and **Enter** is Start. Choose Read Codex at the title or Enter for a deed. A House journal stays in this browser at this origin. After saving in the game, use **Export .sav** to take a copy with you. Import a copy to move between the offline player and another browser.

The production worker opens the bundled `/play.html` even if the surrounding shell normally enables tracking of main. Wrangler may then shorten that path to `/play`. The output at `site/dist/` includes `.openai/hosting.json`. Keep the whole directory for the Sites workflow, including hidden files. The [local worker test](../acceptance/undertaking-campaign/site/README.md) covers the deployed file layout. No publication or audience change is part of this command.

## Standalone mine and freight telemetry

The default build retains the single-mine player. The existing publication workflow uses this target.

```sh
cd site
npm ci
npm run build
npm start
```

The build stages the player from this checkout. The root opens `/play.html`. Use arrow keys to move, **Z** for A, **X** for B, **Shift** for Select, and **Enter** for Start. The first shipment sells six ore for $30 at tick 109.

`npm run build` produces the deployment in `site/dist/` with the Sites manifest at `dist/.openai/hosting.json`. The build requires the full checkout. The deployment contains all player assets and needs no Python server, database, or bucket. For a hosted release, use the Sites publishing workflow in the target Site's workspace.

For the hosted Undertaking Site, build with `VITE_UNDERTAKING_TRACK_MAIN=1 npm run build`. GitHub Actions stages the player on each push to `main` and updates `undertaking-site-builds` after a successful build. Opening the Site root selects the latest successful release. A versioned player URL keeps the same cartridge and telemetry for that session. If the release is unavailable, the Site serves the bundled build.

The default build uses `mine/build/ono-sendai-mine.gbc` and looks up acceptance evidence by ROM digest. To try another single-mine image, run the following from `site/`.

```sh
npm run stage:player -- --rom /path/to/ono-sendai-mine.gbc --evidence /path/to/evidence
npm run build --ignore-scripts
npm start
```

Keep the matching `.noi` beside the ROM and supply an evidence directory containing `integration/native-replay.json` and `model/manifest.json`. The packager checks their identities before staging the player. Fresh native replay evidence can come from the [cartridge playtest](../mine/README.md).
