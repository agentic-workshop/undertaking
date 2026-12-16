# Posted-hand animation replay

Build the Hours cartridge, then run the replay with the PyBoy environment used for the other mine checks.

```sh
python3 -B acceptance/undertaking-navigation/response/animation/replay.py \
  --mine mine --out /tmp/undertaking-response-animation
```

The replay stages an attacker next to the posted starter drill from either side at 1× and 3×. It captures the drill at work, the crew member stepping clear, the flash on the tick that removes the creature's last hit point, the return pose, and the drill back at work. It checks the tile selection and flip against the generated art, compares the decoded VRAM and OAM pixels to the LCD, and checks that drill health and the permanent posting stay the same. The drill's progress timer holds while the hand is away. A second encounter with the lift offline checks that the pause bars remain visible beside the hand.

Both lenses draw the response in the background. The overview shares one tile between the drill, painted track, pause bars and the hand. Detail replaces the two tiles in the attendant's recess. Plant damage keeps its strike, chips and broken marks. The rendered response adds zero OAM entries.
