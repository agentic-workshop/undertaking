# ONO-179 Cabinet cards and House seal

*Undertaking, House of Hours* shows a five-row cabinet card for each of the 48 hiring identities and a seal for the House cabinet. The seven established sitters keep the face, outline and signature props of their illustrated interviews. The other sitters have identity-seeded hair, facial details, complexion, tailoring and headgear. The hiring register supplies the vocation for each card's scenery, clothing and engraved shield.

The hiring interview selects its card by candidate ID. The personnel record selects the same card by the hired officer's stored identity. Promotion changes the rank on the record while the art still takes its identity from the officer. The artwork occupies pixels 0–39. The menu lays out the title, tabs where present, fees and options from row 5 onward.

[Native capture sheet](native-cards.png) · [Machine-readable results](native-report.json)

## Evidence

- The source check rendered the 48 portraits and House seal twice and verified 49 unique RGB hashes, five rows, 100 map cells and palette zero matching the letterpress. Source cards used at most 88 distinct patterns. The actual renderer stages 100 patterns in VRAM bank 0, below the first text tile on a five-row art page.
- The two GBDK objects compiled in scratch banks 70 and 71. Their code and data occupy 15,457 and 15,433 bytes respectively. Both objects have zero data bytes in WRAM and use the existing letterpress scratch buffer.
- PyBoy 2.9 ran an isolated CGB cartridge with the production portrait banks. Directional inputs cycled all 49 IDs. All 313,600 pixels above row 5 matched the source images. The test verified that rows 5–17 retained the probe's blank tiles and captured the seal and Shaw again after wrapping around the register.
- The final native contact sheet was reviewed at 160×40 per card. It shows the three vocation shields, a distinct House monogram and the inherited interview faces beside newly drawn staff.

The controller test covers the portrait probe. Game navigation, hiring and promotion require the integrated campaign pass. Browser and physical-device observations are pending.

## Reproduce

Run from the repository root with GBDK, Node.js and a Python interpreter with PyBoy 2.9 and Pillow.

```sh
LCC=/path/to/gbdk/bin/lcc PYTHON=/path/to/venv/bin/python3 \
  sh acceptance/undertaking-hours/portraits/run.sh /tmp/undertaking-hours-portraits
```
