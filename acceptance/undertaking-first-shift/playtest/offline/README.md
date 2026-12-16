# Offline browser controls and saves

The [verified controls receipt](verified-controls.json) records a headless test of the extracted House of Hours browser kit. Use the directory containing `Undertaking.html`, `LESSONS.html`, `PLAY.html`, `JOURNAL.html` and the sixteen starter saves under `journals/`. The checker compares each of these files against [the release digests](KIT-SHA256SUMS) before and after the browser run.

- **Undertaking** saves the signed journal across reloads and exports it as an 8 KiB `.sav`. **Import .sav** and **Open copy & restart** open a trial. Signing that trial replaces the browser journal and preserves one prior save. **Reopen previous save** also opens a trial. Restarting loses unsaved play.
- **Lessons** opens *The widow’s claim* in an isolated copy. **Export lesson .sav** captures the signed journal. **Reset lesson** and reopening after **Close lesson** restore the starter byte for byte.
- **Field Book** opens *First steam*. **Download .sav** matches the bundled starter. **Export visit .sav** captures the newly signed visit. Closing and reopening restores the original.
- **Playtest journal** opens *Shaw takes the works* at *Restored* through **Play this screen**. At **Screen matched · Game paused**, all live LCD pixels match the recorded RGB555 values. **Take over** opens the controls. Signing and exporting changes the visit copy. Closing and reopening restores the replay’s original journal.
- The newly signed exports from all three disposable sessions open as campaign trials and round-trip byte for byte. The saved campaign and its previous journal remain intact through import and reload.

## Rerun after extracting the archive

The [entry page check](check_start.py) tests all six local destinations at four widths and compares both book downloads with the files beside the game. The [example check](check_examples.py) tests all 36 packaged saves through Import .sav, including the optional coal route and the alternate verdict. Each exported copy and each resumed screen must match its reference. [Example results](verified-examples.json)

Run from the Ono Sendai checkout root. The recorded run used CPython 3.13.3, Playwright 1.66.0, Pillow 13.0.0, and Chromium 151.0.7922.34. Use the executable supplied by the installed Playwright Chromium or Chromium headless shell. Assign `kit` to the extracted directory and `chromium` to that executable.

```sh
offline=acceptance/undertaking-first-shift/playtest/offline
out=$(mktemp -d)
python3 -B "$offline/check_start.py" --kit "$kit" --chromium "$chromium" --out "$out/start"
cmp "$offline/verified-start.json" "$out/start/checks.json"
python3 -B "$offline/check_examples.py" --kit "$kit" --chromium "$chromium" --out "$out/examples"
cmp "$offline/verified-examples.json" "$out/examples/verified-examples.json"
python3 -B "$offline/verify_saves.py" --kit "$kit" --chromium "$chromium" --out "$out/saves"
cmp "$offline/verified-controls.json" "$out/saves/verified-controls.json"
```

Use a new or empty output directory outside the extracted kit. The checker opens only local pages in a new temporary Chromium profile with networking disabled. It removes the profile and test downloads when the run ends. The receipt contains the four HTML digests, the tested control labels, the save and LCD digests, and arrays for page errors and external requests. The receipt is written after all checks pass. Physical cartridge or controller tests, audio, and other browsers are outside this check.
