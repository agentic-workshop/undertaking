# ONO-187 · Caverns, aquifers and hard strata

The House of Hours deed seeds one natural chamber in each of three depth bands. Sinking opens two to four working pads. Each chamber still needs a cut to the shaft, lighting and haulage. On the other side, a wet drift needs Drainage I. Hard rock at the band's alternate elevation blocks the cut at every rank. The opening ironstone, eastern recovery ironstone and shaft stay clear. Three coal pockets use ordinary drills, beginning two cuts west of the shaft at depth 12. The first and last chambers reward heavy drills with Cleavable Copper and Foxfire.

## World and journal model

[check.sh](check.sh) runs the [host checks](verify.c) and assembles a separate [GBDK probe](native.c) in temporary storage. Set `PYTHON` to a Python installation with PyBoy. Override `GBDK_HOME` if the toolchain is installed elsewhere.

- All 65,536 deeds preserved the starter route, the three ordinary eastern reserve deposits and access to the first coal pocket. Every deed exposed three cavern routes with workable lamps and rails. All combinations of side, upper or lower elevation, and width two through four occurred in each band.
- Hard rock and water refusals preserved the till, recorded spending, terrain and render revision. Drainage I enabled a paid water cut. Removing the test patent after construction left the drained gallery open. Drainage V still left hard rock impassable. All deeds could sink to depth 56.
- The largest initial map contained 150 ore cells against the journal bound of 182. 256 disturbed claims passed the actual v7 pack and unpack routines with identical claim bytes and rendered terrain kinds. The largest tested packed claim was 700 bytes. These tests include coal depletion, partially worked rare deposits and drained galleries.
- The legacy world and placement suites passed. The native SM83 probe passed deeds `51A7`, `0000` and `FFFF` with geology and the test patent provider in separate ROM banks. The integrated geology module consumes 835 ROM bytes in its own bank and zero additional WRAM. Hours compacts the existing seam labels by 19 fixed WRAM bytes, including its active seed.

## Linked cartridge replay

[replay.py](replay.py) follows the pad from the title on deed `51A7`. Run it with an output directory outside the source tree. Select v6 with `UNDERTAKING_TRIAL=1` or v7 with `UNDERTAKING_HOURS=1`. The v6 control uses the four economic rules retained by Hours.

All three linked editions sold 3 starter ore for $15 on the first shift. The v7 replay then funded and sank the shaft to depth 24 for $38. At `(9,24)` the panel reported **NEEDS DRAINAGE**. At `(11,20)` it reported **HARD ROCK**. Confirming each refused order left recorded expenditure and its tile unchanged. The native LCD captures show the [cavern](cavern.png), [water](water.png) and [hard rock](hard-rock.png). [ROM hashes, pad tape and observed panel text](replay.json)

The [mandate integration checks](../mandates/check.sh) also passed. The fuel contract finished at Red Pit's new coal face for $27 and the yield contract finished at Deep Pit's cavern ore for $61.

When Hours loads a v4–v6 claim, it keeps its stored ore stock and excavations and derives mineral labels from the Hours deed rules. A matching legacy ore coordinate can therefore acquire a new mineral label. The controller replay covers the opening and obstacle refusals. The host model verifies the drainage debit and v7 journal round trips. The separate native probe verifies the drainage gate across ROM banks.
