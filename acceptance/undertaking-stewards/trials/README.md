# ONO-320 steward work-order trials

The host matrix exercises the production mine and campaign model across deeds `51A7`, `1629` and `C31D`. The native replay drives the linked Game Boy Color ROM with controller buttons. It reads mine terrain, machines and accounts through the matching NOI symbols without writing emulator memory.

## Run the model

Run from the repository root. The host build requires a C99 compiler and Node. It builds and generates assets in a temporary directory. The baseline option runs only the control and project arms against the checked-out production source. For a historical host baseline, run it against the Build 001 source. The native baseline always uses the bundled Build 001 ROM.

```sh
trial=acceptance/undertaking-stewards/trials
out=/tmp/undertaking-steward-trials
mkdir -p "$out"
sh "$trial/model.sh" candidate > "$out/model.tsv"
python3 -B "$trial/metrics.py" "$out/model-summary.json" --model "$out/model.tsv"
```

Each branch runs 90 shifts. The 405 branches cover three deeds, three pits, four priorities in both kinds of order, a no-order control and five funding setups. The profiles compare one hand, two hands with and without a standing coal bid, four hands with a bid, and a paid-work branch from lower starting cash. Every instruction uses its actual game cap. The model uses ordinary campaign shifts and paid jobs. Secondary mines are built in the dormant archive while Nine Bells remains the active field.

## Run the native replay

Install PyBoy and Pillow, then point the replay at the candidate cartridge. Give the matching symbol file the same stem with a `.noi` extension beside the ROM. With `--baseline`, the replay omits standing-order branches and verifies the ROM matches the bundled release.

```sh
python3 -B "$trial/replay.py" "$out/build001" --baseline
python3 -B "$trial/replay.py" "$out/candidate" --rom /path/to/candidate.gbc
python3 -B "$trial/replay.py" "$out/candidate-long" --rom /path/to/candidate.gbc \
  --case nine-standing-bid --horizon 130
python3 -B "$trial/check.py" "$out/candidate" --long "$out/candidate-long" \
  --rom /path/to/candidate.gbc
sh "$trial/evidence.sh" "$out/model.tsv" "$out/candidate" "$out/candidate-long" \
  "$out/build001" "$out/candidate-summary.json" "$out/evidence.json"
```

The evidence script regenerates the ZIP checksum index and matched Build 001 comparisons from the replay folders. Keep those folder names when staging files for the index. To compare a revision against an earlier candidate, run `check.py` with `--reference` for its matrix and `--reference-long` for its cap run.

Select a route with `--case`. The replay records all button events, the LCD at signature and shift milestones, and the before/after mine state at every away shift. Nine Bells and Red Abbey use the retail lesson journals. The two additional deeds start from a cold boot and acquire funds, a steward and any spare hand through signed player actions. The `red-*-dormant` routes buy Orphan Hill so Red Abbey works in a different RAM bank from the active mine. They return to Red Abbey through the normal travel route. The lifecycle case signs a standing mandate, saves and reloads a battery file, and withdraws the instruction before running further shifts. The recall case removes the steward from office with the mandate still active. The cold Red Abbey comparison tests whether a steward can hand-cut coal with a cold boiler after the coal rig is staffed. The extended Nine Bells case follows its signed mandate to the exact lifetime limit. The output includes personal paid-work income separately from each pit’s gross ore sales and crew wages. House cash also includes account transfers and any other owned operations.

## Review the evidence

[Final cartridge findings](NATIVE-RESULTS.md) · [Production-model comparisons](MODEL-RESULTS.md) · [Replay checksum index](NATIVE-EVIDENCE.json)

A larger House balance can coexist with a failed mine. Use physical cells, ore, lift, bunker, sales and the type of fault alongside House receipts and wages. Each `trace.json` includes the packed 20×64 terrain, including current ore stock. The condensed summary lists physical construction cell changes separately from ore stock changes. Host summaries compare each same-deed, same-pit setup and report changes in end balances, sales, wages and spending. A terminal fault can represent a long profitable run ending with exhausted seams, a cold pit, an irreparable break, or arrears. The recorded timeline distinguishes when each occurred.

The trial horizons provide evidence of continuation under the tested budgets. Results apply to these three deeds, setups and measured shift horizons.
