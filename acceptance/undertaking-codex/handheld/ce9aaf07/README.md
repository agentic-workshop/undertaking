# Chromatic field test · The Surveyors

[Download the field page](Chromatic-Check-ce9aaf07.zip?raw=1) · [Get the battery-backed ROM](../../../undertaking-survey/release/ce9aaf07/undertaking.gbc?raw=1) · [Play the visits in a browser](../../../undertaking-survey/release/ce9aaf07/Undertaking-Saved-Shifts-ce9aaf07.zip?raw=1)

Unzip and open the HTML locally. Keep an independent backup of your game and save. The field page identifies either R8 image by SHA-256 and reads a copy of a journal with the offline player's header and checksum code. A passing checksum alone cannot establish that the House loads or survives a power cycle.

Use a disposable copy of **The missing link** for railways, **Council by gaslight** for the growing estate or **Nine Bells** for a working mine. All seven saves are inside the page. The images show emulator reference frames. Save field notes as text before closing. Entries stay on the page until it closes and the form sends nothing.

This is a blank aid for [ONO-097](../../../../FEATURES/ONO-097-read-the-codex-on-a-physical-chromatic.md). A hardware observation needs an identified image, test conditions, results and a tester verdict. Keep results for different editions separate. The hardware check remains open.

## Reproduce the page and test it

Run from the repository root with Python, Playwright and Chromium.

```sh
d=acceptance/undertaking-codex/handheld/ce9aaf07
python3 -B "$d/make.py"
python3 -B "$d/test.py"
```

The test compares the ZIP to the generated page. It checks three viewport widths, both images, all seven downloads and journal reads, unknown and incomplete files, blank RAM, damage to one or both records, note export and absence of network calls. The HTML is generated from the R8 player, reference pictures and actual 8 KiB sample files.
