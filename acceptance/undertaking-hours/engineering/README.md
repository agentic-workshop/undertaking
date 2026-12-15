# ONO-213 · Field patents

The House of Hours simulation fixture loads six units at the end of the same six-edge railway for each patent rank. Each loop advances the production freight stage, including cart dispatch, loading, return travel and transfer to the lift. The tables count the return travel from a full cart at the drill to its arrival at the shaft. Travel excludes the fixed three-tick load and two-tick transfer waits.

| Haulage rank | Ordinary, 6 edges | All fast, 6 edges | Mixed, 6 edges | All fast, 7 edges | All fast, six-edge round trip |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 24 | 12 | 18 | 14 | 24 |
| I | 22 | 11 | 17 | 13 | 22 |
| II | 20 | 10 | 15 | 12 | 20 |
| III | 18 | 9 | 14 | 11 | 19 |
| IV | 17 | 9 | 13 | 10 | 18 |
| V | 16 | 8 | 12 | 9 | 16 |

The six-edge return at rank V is 1.5 times as fast on ordinary track and three times as fast on fitted track as rank 0 on ordinary track. The six-edge fast return rounds to nine ticks at both ranks III and IV. The complete motion and the seven-edge loaded return distinguish those ranks. One set of mixed tracks fits the three edges closest to the shaft. The rank-zero fast control leaves the fitted rail in place and clears the patent after construction to hold the route constant.

| Rank | Standard drill cut | Mature drill cut | Ooze strike interval | Ordinary turret damage |
| --- | ---: | ---: | ---: | ---: |
| 0 | 18 ticks | 27 ticks | 16 ticks | 2 HP |
| I | 17 ticks | 26 ticks | 18 ticks | 3 HP |
| II | 16 ticks | 25 ticks | 20 ticks | 4 HP |
| III | 15 ticks | 24 ticks | 22 ticks | 5 HP |
| IV | 14 ticks | 23 ticks | 24 ticks | 6 HP |
| V | 13 ticks | 22 ticks | 26 ticks | 7 HP |

Both the first strike and the next attack used the recorded interval. A fitted lift lost three HP per ooze strike versus four on the plain lift, and collected six units from the same cart in nine ticks versus thirteen. The boiler fired with 32 to 72 ticks per unit of coal across the six ranks. Travel retained its partial progress at loading, applied a new rank to a cart in motion, resumed after a creature's 12-tick brake, and accepted an imported one-byte countdown for the current edge.

The rank-zero and deliberately pre-trained opening fixtures both snapped the cable at tick 32 with $42 in the till, two units extracted, zero units sold and a $52 drum quote. The opening coal reserve remained intact. The standard purchase path synchronized the hot field and another claim, and synchronization restored the caller's bank in the host fixture.

## Cartridge controller replay

The PyBoy 2.9 replay used deed `51A7` and the linked Hours build `9487d05719bdc4507b28d5454038946b17f1530cd2d9bacd1de8292b1ff398a4`. It took command of the repaired starter pit, timed a cart carrying six units over ordinary rail from column 8 to the shaft at column 10, then bought Haulage I from the Patent Book for $18. The voyage took eight field ticks at rank 0 and seven at rank I. All state changes used the pad. The host fixtures cover the longer paths and five-rank comparisons. [Native observations](native.json) · [Rank I patent page](haulage-I.png)

## Reproduction

```sh
sh acceptance/undertaking-hours/engineering/run.sh
python3 -B acceptance/undertaking-hours/engineering/replay.py --rom "$HOURS_ROM" --out "$HOURS_EVIDENCE"
```

Use the linked cartridge with its matching `.noi` symbols for the replay. The host run builds the cartridge's simulation, story, staffing, coal and research C sources with a small campaign fixture. The assembled cartridge placed the eight cached ranks in fixed WRAM and used 103 bytes of ROM for the engineering module. The cart reuses its saved timer byte. The legacy freight, research and combat host suites passed with strict C99 warnings. Physical handheld and browser validation were outside these runs.
