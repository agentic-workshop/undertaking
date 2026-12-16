# Mine encounter replay

Run with PyBoy and Pillow available in the test environment. Supply the linked Hours cartridge and its adjacent `.noi` symbol file.

```sh
python -B acceptance/undertaking-navigation/response/integration/replay.py \
  --rom mine/build/campaign-hours/undertaking.gbc \
  --out /tmp/undertaking-encounter
```

The report includes the ROM and journal hashes, recorded controller input, per-tick combat and production ledgers, native LCD captures, evidence of displayed speech and the stack and sprite checks. The annotated sheets collect frames from quiet watches and sparse and crowded encounters at both scales. The existing 24-frame field budget applies to active tick intervals. Time spent in the pause menu or a book is excluded. `--baseline` measures the earlier cartridge with the same controls and adversary. Use `--case` for focused diagnosis.

The replay buys a turret, hires a second hand and saves a Nine Bells journal through the cartridge UI. It restores that journal before each case and sets assignments from the crew register. Both hands draw the same payroll in the paid cases, including when one or both are idle. Discipline is staged in its House ledger slot before field entry to isolate combat effects. The [research replay](../research/replay.py) exercises purchase prerequisites, rank quotes, payment, Back and restore through the controller.

Each controlled encounter starts from the same attacking fungus, a stocked and fueled starter drill, a known pay date and a deferred unrelated wave. The replay stages those starting values, pit till and a small hiring float in emulator memory. The native simulation then resolves damage, firing, extraction and payroll. The separate quiet trial measures the production the threatened drill could have achieved over the same period. The crowded trials add 20 static stations and two live creatures to probe the field budget and journal suspension. The Cavern Watch journey reopens the project’s v7 checkpoint without editing it.
