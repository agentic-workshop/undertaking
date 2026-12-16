# Combined field replay

From the repository root, run with PyBoy and Pillow installed. Keep the linked
`undertaking.noi` beside the Hours ROM.

```sh
python3 -B acceptance/undertaking-navigation/combined/replay.py \
  --rom /path/to/undertaking.gbc --out /path/to/evidence
```

The replay cold-boots Nine Bells in overview and detail. It takes command with
the pad, waits until after the second ore sale, then stages an imminent fungus
strike against the starter Drill. The fixture gives the Drill 2 HP, sets the
attacker's three-tick windup, and stages the repair price plus one payroll in
the mine till, with $1 of earlier repair debt and payroll 18 simulation ticks
away. All subsequent state changes come from the cartridge.

In each lens, the actual living attacker opens as an illustrated Fungus card
with its current HP. While the card is open, the simulation and account are
frozen. Back restores the same reticle, camera, and pixel-identical impact
frame. The fragment pulse resolves to the offline marker, which remains
visible through a reticle move in overview and a camera scroll in detail.

The repair quote opens on Cancel Purchase and warns of a $1 shortage against
old debt plus the next payroll. A on Cancel and B from Spend Anyway both
preserve the account and HP. Signing spends $8 once, restores the Drill's HP
and original cell artwork, and leaves $4 for the ordinary live payroll. The
following wage payment consumes those $4, resets the payroll timer, and the
Drill is powered again. The prior $1 of repair debt stays outstanding.

`report.json` records both ROM and symbols hashes, the state and controller
timeline, and field, camera, and card timings in LCD frames. The native PNGs
are grouped by lens. The plant cell check uses the previously captured marker
patterns and validates the live VRAM and OAM composition against LCD pixels.
