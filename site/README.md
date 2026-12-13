# Undertaking for ChatGPT Sites

Choose the player before building. Both targets run an actual Game Boy Color ROM in Binjgb. Use the full checkout, Node.js 22.13 or later and Python 3. Each command below produces a local build only.

## House campaign and Field Codex

To run the [Reach campaign](../acceptance/undertaking-survey/release/ce9aaf07/) on a local worker, start in the project root.

```sh
cd site
npm ci
npm run build:campaign
npm start -- --local --ip 127.0.0.1 --persist-to "$PWD/.wrangler/state"
```

Open the local URL Wrangler prints. Use the arrow keys to move, **Z** for A, **X** for B, **Shift** for Select and **Enter** for Start. Press **Z + X** together to change mine zoom or switch between the detailed and overview maps.

Choose **Enter** at the title with **Z**. On a fresh deed press **X** to enable Quill’s tutorial, then **Z** to sign. With a saved House choose **New deed with tutorial**. The title screen and House Journal both offer **Read Codex**.

After the first repair, press **X** in the mine and choose **Visit Saint Orra**. The Exchange’s **Street directory** helps you find a ward. To commission a railway, open the House desk with **Shift**, go to the regional map, select a station, choose **Plot a line** and select a second station. Press **Right** on the petition to compare prices and follow a route. On an outlying city lot, choose **Plan approach** to see the next lease on the way to that address.

**Moving an existing House.** Browser journals belong to one browser and origin. Reach has its own version 5 journal. To bring in a version 4 save, use **Export .sav** in the illustrated Codex edition first. Keep that backup. In Reach choose **Import .sav**, confirm **Load & restart** and resume the House. In the House books, press **Enter** for the Journal and choose **Save to cartridge**. Import alone leaves your saved House untouched.

The [release pin](scripts/campaign_release.py) selects the committed cartridge. The build runs the offline [packer](../mine/house/pack.mjs) and checks both cartridge and finished HTML against [the reviewed kit](../acceptance/undertaking-survey/release/ce9aaf07/checks/kit.json) before replacing the staged player. It needs no GBDK installation. A new pin requires matching release evidence.

This worker opens its own `/play.html` even when the shell normally tracks main. Wrangler may shorten that path to `/play`. The [local worker test](../acceptance/undertaking-campaign/site/browser.py) checks routing, Codex navigation and save transfers.

The `--persist-to` flag keeps Wrangler’s local cache outside `site/dist/`. For Sites, package the contents of that directory, including `.openai/hosting.json` and other hidden files. Building locally leaves publication and audience settings unchanged.

To keep a local copy after `npm run build:campaign`, run `python3 -B scripts/archive-campaign.py /tmp/undertaking-sites` in `site/`. It includes the worker, browser files and hidden hosting manifest, checks that the embedded game matches the reviewed HTML and leaves the connected Site untouched.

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
