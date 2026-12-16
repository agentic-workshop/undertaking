# Guided opening on the Hours cartridge

This replay covers the opening path for ONO-263, ONO-267 and ONO-271. It boots two fresh cartridges with zeroed battery RAM, operates each through the Game Boy pad and reads memory for assertions. The ROM and save files stay untouched.

From the repository root, use a Python environment with PyBoy and Pillow. Keep the linked `.noi` file beside the ROM.

```sh
python acceptance/undertaking-navigation/opening/replay.py \
  --rom path/to/undertaking.gbc --out path/to/opening-proof
```

- **Guided deed.** Turn the tutorial on and sign seed `51A7`. Check Quill's illustration and animation. Ride to Saint Orra and read both leaves of the rider lesson. Follow Ledger to Mail and back, then follow Mail directly from the second leaf. Back restores the same leaf, word, scroll and marker. The clock and accounts stay fixed while the cards are open.
- **First repair.** Wait for the rider, choose the Exchange Bank's Repair note and sign it. Follow the repair lesson to the lift. Cancel the fitting quote once, then confirm it. The order adds $12 to expenses, fits the lift at 20/20 condition and leaves the note at $76. The freight lesson begins after the repair.
- **First Core and Mine.** From the repaired pit, open Core with Select before visiting Inez. Read the Work tab and return to the pit with B. Open the first Inez visit, read Quill's Holdings link and return. Open the Mine books and Core again. Check that reading and changing tabs leave the accounts and shift unchanged.
- **Tutorial opt-out.** In a separate fresh game, press Start while Quill's deed lesson is open. The game returns to the signed deed at the same clock value, and the street opens without another Quill prompt.

The script writes `opening.json` with the ROM digest, pad events, account readings and screenshot digests. The two run folders contain the native 160 × 144 captures.
