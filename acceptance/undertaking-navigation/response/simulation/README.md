# Posted-hand response checks

The host check runs the field engine with the real crew assignments, patent cache, gallery geometry, freight, and combat. The fixture supplies the outside House and bunker interfaces.

Run the check from the project root on macOS.

```sh
work_dir=$(mktemp -d)
cc -std=c99 -Wall -Wextra -Werror -pedantic \
  -ffunction-sections -fdata-sections -Wl,-dead_strip \
  -DMINE_CAMPAIGN -DMINE_HOUSE -DMINE_HOURS -DMINE_HOST \
  -I mine/src -I mine/campaign -I mine/house -I mine/campaign/hours \
  mine/src/{fsm,world,world_ore,world_sites,placement,sim,sim_combat,sim_freight}.c \
  mine/campaign/hours/{beasts,crews,engineering,geology}.c \
  acceptance/undertaking-navigation/response/simulation/response.c \
  -o "$work_dir/response"
"$work_dir/response"
```

With GNU-compatible linkers, use `-Wl,--gc-sections` in place of `-Wl,-dead_strip`.

The fixed encounter starts a six-health fungus at the next square on the starter level with a twelve-tick attack windup and the drill one tick from cutting ore. Every rank pauses that ore cycle and pays one payroll.

| Defence | Kill tick | Drill health | Cutting resumes |
| --- | ---: | ---: | ---: |
| Rank 0 hand | 63 | 2 | 66 |
| Rank 1 hand | 58 | 4 | 61 |
| Rank 2 hand | 53 | 4 | 56 |
| Rank 3 hand | 48 | 4 | 51 |
| Rank 4 hand | 43 | 6 | 46 |
| Rank 5 hand | 38 | 6 | 41 |
| Powered turret alone | 28 | | |

Other cases exercise a vacant drill, arrears at the credit limit, suspended labour service, a steam outage, a different or disconnected gallery, and a threat out of reach. Removing and restoring a post during an encounter cannot accelerate the strike cadence. A broken drill cancels its hand's same-tick strike. An existing turret strike takes priority on a contested kill, and a hand's kill releases pending turret locks before the creature slot can be reused. Two hands resolve a shared kill once. Retiring one of their drills retains the pose at the surviving post after the slot moves.

The cooldown and hand pose live in the active field's transient WRAM. Their reset leaves the journal layout intact. Machine progress, target state, and health use the existing fields.

## Linked cartridge

With PyBoy installed, give the replay an Hours cartridge and its matching `.noi` file in the same directory.

```sh
UNDERTAKING_HOURS=1 PYTHONDONTWRITEBYTECODE=1 \
  PYTHONPATH="$PWD/mine/campaign:$PWD/mine/tools/replay" \
  python3 acceptance/undertaking-navigation/response/simulation/cartridge.py \
  --rom /path/to/undertaking.gbc --out /path/to/replay-output
```

The controller reaches the starter mine through the original opening. The replay seeds a wounded fungus on the neighbouring pad and places the working drill a single tick from a cut. It then compares 33 simulation ticks in both lenses, including two incoming strikes, three hand impacts, normal payroll, two return poses, and resumed extraction.

The isolated Hours link `59c17db7c66d` passed in PyBoy 2.9.0. The two lenses matched every simulation result. The hand hit on ticks 3, 15, and 27. The next cut added two ore on tick 30. The slowest observed step took 17 LCD frames at 1× and 20 at 3×. The existing combined strike, creature card, repair, and payroll replay also passed against this link.
