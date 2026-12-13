# UNDERTAKING

**[Download the Chromatic campaign · f942cd2e](acceptance/undertaking-bell/release/f942cd2e/undertaking.gbc?raw=1)** · **[Offline game, cartridge and illustrated guides](acceptance/undertaking-bell/release/f942cd2e/Undertaking-Chromatic-f942cd2e.zip?raw=1)** · [Checksums](acceptance/undertaking-bell/release/f942cd2e/SHA256SUMS) · [Controls](mine/campaign/README.md)

Ten years' wages bought a mine above Saint Orra. The first lift fails before the first sale. Ride into town for credit, sign a costly agreement and bring the pit back to life. By the time a messenger catches you at the Exchange, the pit may have been silent for days.

Choose whether to extend a railway to the salt flats or buy two streets around the Council. A train brings the salt to your glassworks. A pair of gas lamps can buy you a cheaper election.

[Watch the earlier Salt Line playthrough](acceptance/undertaking-exchange/release/1d7fb4c5/the-salt-line.mp4?raw=1) · [City and railway guide](mine/campaign/README.md#walk-the-city) · [Playtest report](acceptance/undertaking-bell/README.md)

| Mr Quill | Train survey | Frontage on two sides | A working pit |
| --- | --- | --- | --- |
| ![Drill lesson](acceptance/undertaking-bell/release/f942cd2e/checks/screens/tutorial/pit/note-drill.png) | ![New line](acceptance/undertaking-bell/release/f942cd2e/checks/screens/rail/first/branch-detail.png) | ![Council privilege](acceptance/undertaking-bell/release/f942cd2e/checks/screens/streets/privilege/earned-street.png) | ![Haulage at 3×](acceptance/undertaking-bell/release/f942cd2e/checks/screens/sprites/busy-3x.png) |

**[Play seven saved shifts](acceptance/undertaking-bell/release/f942cd2e/Undertaking-Saved-Shifts-f942cd2e.zip?raw=1)** and try the new freight book in minutes. At White Stair, Eberl offers $36 for Glass. Take $12 instead and the Glassworks may send you a Council vote. The next train is due at Vein Abbey. The [route card](acceptance/undertaking-bell/README.md#the-sixth-bell) walks through both choices. The other six visits cover the city, the railways, a two-level mine, the Exchange and the election. The visits keep your regular House separate.

## Play the campaign

Unzip the kit and open **Undertaking.html**. The desktop player embeds the same 1 MiB Game Boy Color cartridge. Use arrows, **Z** for A, **X** for B, **Shift** for Select and **Enter** for Start. Back up your existing cartridge and save before writing. The [temporary edition](acceptance/undertaking-bell/release/f942cd2e/undertaking-volatile.gbc?raw=1) loses its bookmark at power-off. Physical testing and battery retention remain open.

Choose **Enter** on the title screen. On **A new deed**, press **B** for Tutorial On, **Select** for seed 51A7 and **A** to sign. Try staying in the mine through the first accident. After fitting the drum, press B to return to the House and visit Saint Orra. Press **A+B** to change mine magnification or fold either map. Start in the House opens the Journal, including all forty lessons.

Try **Street directory** at the Exchange in F7. On deed 51A7, lease the Glassworks at C4, take C5 and B4 and light the lamps at B4 to reduce the cost of a Council vote. For a railway, press **Select** and open the Regional map. At Saint Orra G09, use **Plot a line** to survey the White Stair station at K14. Back at the counter, press **Left** on Sell one to quote a whole trainload. The order only goes through when you sign.

To build the player, run `make -C mine campaign-player` and open `mine/build/campaign/Undertaking.html`. See the [build instructions](mine/campaign/README.md#build-and-check) and [replay checks](acceptance/undertaking-bell/README.md#reproduce-the-checks).

For a local [ChatGPT Sites build](site/README.md#house-campaign-and-field-codex), run `npm ci` and `npm run build:campaign` in `site/`. It uses the reviewed cartridge from this checkout and works without a Game Boy compiler. The output goes to `site/dist/`.

## Earlier builds

[Exchange playtest · 1d7fb4c5](acceptance/undertaking-exchange/README.md) · [First Reach playtest · 69e50c3b](acceptance/undertaking-reach/README.md) · [Illustrated Field Codex · 49da9ceb](acceptance/undertaking-codex/README.md) · [First drum and workshops · d000a433](acceptance/undertaking-campaign/editions/d000a433/README.md) · [First complete campaign · 0e8d9167](acceptance/undertaking-campaign/README.md#first-checkpoint-0e8d9167) · [First journey](mine/house/README.md)

The [standalone mine](mine/README.md) uses its own [ROM](mine/build/ono-sendai-mine.gbc?raw=1) and [qualification](acceptance/undertaking-zoom-fix/README.md). Run `python3 mine/tools/preview/serve.py` and open `http://127.0.0.1:8773/` to follow a load of ore through its freight graph. The [ChatGPT Sites build](site/README.md) defaults to this single-mine player.

[Game design](PRD.md) · [Architecture](ARCHITECTURE.md) · [Notespike backlog](FEATURE_DECOMPOSITION.md)
