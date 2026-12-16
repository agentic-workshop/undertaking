# Undertaking for ChatGPT Sites

Choose the player before building. Both targets run an actual Game Boy Color ROM in Binjgb. Use the full checkout, Node.js 22.13 or later and Python 3. Each command below produces a local build only.

## House of Hours campaign

[Play Build 002](https://undertaking.johnbernardcosgrove.chatgpt.site/play) · [Controller & Field Guide](https://undertaking.johnbernardcosgrove.chatgpt.site/guide.pdf) · [Try a player goal](https://undertaking.johnbernardcosgrove.chatgpt.site/journeys#playtest) · [Menu atlas](https://undertaking.johnbernardcosgrove.chatgpt.site/atlas)

Use arrow keys to move. **Z** is A. **X** is B. **Shift** is Select and **Enter** is Start. In the mine and on maps, press **Z** and **X** together to change the view. Check that both the web page and cartridge title show **Build 002**.

To move an existing House, open [Build 001](https://undertaking.johnbernardcosgrove.chatgpt.site/playtests/undertaking-7ff2f4da.html) in the same browser and choose **Guide & journal → Export .sav**. In Build 002 choose **Guide & journal → Import .sav → Open copy & restart**. Resume the House and check the shift. Saving writes to a separate Build 002 slot. An older game cannot read a standing work order.

From a clean checkout with the released standalone mine files, run

```sh
cd site
npm ci
npm run build:campaign
npm start -- --local --ip 127.0.0.1 --persist-to "$PWD/.wrangler/state"
```

The [campaign packager](scripts/campaign_release.py) verifies the [released player, ROM and guides](../acceptance/undertaking-stewards/release/) before staging any assets. Inspect the build number and checksums at `/build.json`. On localhost, `source_sha` is null until the approved GitHub commit is staged in the Sites checkout. The live player and offline HTML have identical bytes. The player runs the cartridge locally.

In the campaign build, the root opens `/play.html`. Wrangler may shorten it to `/play`. The introductory `/mine` route follows the GitHub release pointer, with a bundled copy under `/mine-player` for service interruptions. Earlier saved campaigns can be opened at `/playtests/undertaking-7ff2f4da.html`, `/playtests/undertaking-1d7fb4c5.html`, `/playtests/undertaking-49da9ceb.html` and `/playtests/undertaking-0e8d9167.html`.

Keep Wrangler state outside `site/dist/`. For a local archive after a campaign build, run `python3 -B scripts/archive-campaign.py /tmp/undertaking-sites`. The [Site release checks](../acceptance/undertaking-stewards/publication/) cover the Worker, earlier saves and commit identity.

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

For a local standalone build that follows the pointer, use `VITE_UNDERTAKING_TRACK_MAIN=1 npm run build`. GitHub Actions stages the player on each push to `main` and updates `undertaking-site-builds` after a successful build. Opening the standalone root or the campaign’s `/mine` route selects the latest successful mine release. A versioned player URL keeps the same cartridge and telemetry for that session. If the release is unavailable, the Site serves the bundled build.

The default build uses `mine/build/ono-sendai-mine.gbc` and looks up acceptance evidence by ROM digest. To try another single-mine image, run the following from `site/`.

```sh
npm run stage:player -- --rom /path/to/ono-sendai-mine.gbc --evidence /path/to/evidence
npm run build --ignore-scripts
npm start
```

Keep the matching `.noi` beside the ROM and supply an evidence directory containing `integration/native-replay.json` and `model/manifest.json`. The packager checks their identities before staging the player. Fresh native replay evidence can come from the [cartridge playtest](../mine/README.md).
