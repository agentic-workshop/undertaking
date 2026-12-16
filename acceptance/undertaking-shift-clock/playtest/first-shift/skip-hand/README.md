# Save before hiring the spare hand

This check starts a fresh Deed 51A7 House with Tutorial On, reaches the first hire quote and cancels it with **B**. Crew still reads **Hands 1, Idle 0**. The House has $29 at Shift 1 with 3/4 used. The original drill has its worker.

Press **Start**, choose **Save to cartridge**, and wait for **SIGNED AND SEALED**. After a cold boot, choose **Enter** and check **Last entry Shift 1** on **A RETURN TICKET**. Choose **Resume the House**. At Nine Bells, choose **Hands, rigs and coal → Hire a hand $3 → Sign**. If the quote still shows **Used 3/4** on Shift 1, signing closes the shift. Press **B** on the [hire receipt](hire-signed.png). Crew shows **Hands 2, Idle 1**. The walkthrough now has $27 in the House and $28 in the pit at Shift 2. Save here to follow the second-drill example.

The [observed readings](observed.json) identify the exact cartridge and show the on-screen cues. The hire receipt, crew roster and final save screen match the corresponding frames from the primary 51A7 route byte for byte.

Run from the repository root with PyBoy 2.9.0 and the ROM’s linked `.noi` alongside it. The check exports native LCD frames, controller traces and both signed 8 KiB journals to a fresh output directory.

```sh
python3 -B acceptance/undertaking-shift-clock/playtest/first-shift/skip-hand/check.py \
  --rom /path/to/undertaking.gbc --out /path/to/new-directory
```
