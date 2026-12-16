# Publishing Undertaking Build 002

The [campaign](https://undertaking.johnbernardcosgrove.chatgpt.site/play) uses the [qualified release](../release/) and an existing Cloudflare Worker. The release identifier is `07faf1b9`. [Build details](https://undertaking.johnbernardcosgrove.chatgpt.site/build.json) identify the full cartridge checksum and GitHub source. The Sites source has a separate commit.

## What the player sees

| Route | Expected result |
| --- | --- |
| `/` and `/play` | Both the browser and cartridge title show Build 002. |
| `/guide.pdf` | Illustrated guide with the matching Shift report on page 22. |
| `/journeys` | A choice of 19 goals with starting saves, notes and tested routes. |
| `/atlas` | The controller map and the comparison with Build 001. |
| `/playtests/undertaking-7ff2f4da.html` | Build 001 on the original browser origin. Export the save here. |
| `/mine` | Standalone mine with its versioned assets and a local fallback. |

## Verification

Use [stage.py](stage.py) in the game checkout with the existing Sites source open. It checks the project identifier, original players, guide, current player and embedded cartridge. It copies the approved files and preserves the hosting manifests, audience and source history. The reviewed copy uses the same build script as the GitHub campaign target. The Sites default build also places the finished Worker at its source root.

```sh
release=acceptance/undertaking-stewards/publication
python3 -B "$release/stage.py" --project-id "$project" --checkout "$checkout" --preview
```

After building the campaign, start the local Worker from its `site` folder. Use a fresh output folder for [verify_site.py](verify_site.py). Supply the local Worker origin and the same Python, Playwright and Chromium tools as the cartridge tests.

```sh
python3 -B "$release/verify_site.py" --origin "$origin" --out "$out" --chromium "$chromium"
```

The [local Worker replay](verification.json) checks the title inside the cartridge as well as the surrounding page. It opens a Shift 16 practice save in Build 001, downloads the battery, imports it in Build 002, verifies the original storage, saves under the new key and resumes after reloading. Finally, it reopens Build 001 and checks the exported save byte for byte. Both games run on one disposable browser origin. The check also compares the four older players, campaign, guide, atlas and journey book with the reviewed files.

After integration, repeat staging with `--source "$commit"` in place of `--preview`. Copy only the matching GitHub revision. Repeat the Worker build and browser check with `--source "$commit"` and a separate output folder. Use the Sites source workflow to package, save and deploy the checked output to the existing Site.

The GitHub job publishes versioned assets for the standalone mine. The campaign and its hosting code use the separate Sites release above.
