# Mine Enrichment measurement

The baseline was frozen from `main` at `af2912f3931a821c7ce82aa651e1c552c748591e` before running Mine Enrichment coverage. The archived Mine Panels gate measured **2,835 of 2,863 executable lines (99.02%)** and **1,954 of 2,086 branch outcomes (93.67%)** across 15 passing instrumented host tests. [Baseline](baseline.json) · [Mine Panels gate](../../mine-panels/coverage/gate.json)

The baseline lists every production and test input hash, the inventory and exclusions, the instrument and flags, the 15 local executable hashes, and the predecessor model hashes. All archived files verified against the Mine Panels manifest. The local run matched the archived input manifest, merged profile, gate, and test logs byte for byte. Its individual raw profile bytes differ from those in the archive, and the local hashes identify the executables present at the freeze. [Archive manifest](../../mine-panels/coverage/archive.json)

After the freeze, a fresh isolated build of the baseline returned the same gate file with SHA-256 `8822b8994adda13b0291ed1d3bf3e62fc68ff008cc4c4b1d44cd37457a050bb9`. Run `make -C mine coverage` in a clean export of the recorded baseline revision to repeat it.

Use the same Clang and LLVM source-based coverage procedure across the cohort. Sum measured counts over the complete production inventory and check each ratio independently with `100 * covered >= 90 * total`. Round only the displayed percentage to two decimal places. LLVM's empty-profile report verifies the executable-line and branch-outcome denominators. Record any inventory additions with the source revision that introduces them, and include them in both the expected and observed measurements. [Coverage instrument](../../../mine/tools/coverage/README.md)

Each node report records the exact input revision, its changed inputs relative to the baseline, the executed fixtures, and the aggregate and changed-file counts. A single integrated run can serve several node reports when its input revision covers each node and the reports link to the node-specific scenario evidence. Preserve the original gate, profile, and model archives under Mine Panels.

The lane checkpoint captured all 22 passing executables at 3,276 of 3,309 lines (99.00%) and 2,296 of 2,454 branch outcomes (93.56%) before the final settlement integration. It also reproduced all 131 model edges in the table fixture and 119 in production replay, including every expected panel, defence and drill retirement edge. The production trace contains 189,564 records and zero undefined events. The source package is the exact tested content. The JSON with the same name records SHA-256 for every archived source file. [Lane coverage](../coverage-lanes/README.md) · [Lane model replay](../model-lanes/summary.json) · [Lane source manifest](source-443c95f4d571988af4b8cca88a24f91e5b770996fd866973d2388b35da970031.json)

| Design | Implementation measurement |
| --- | --- |
| [ONO-021](ONO-021.json) Visual vocabulary | [ONO-022](ONO-022.json) Living strata and creatures |
| [ONO-023](ONO-023.json) Mineral catalogue | [ONO-024](ONO-024.json) Rare deposits |
| [ONO-025](ONO-025.json) Investment baseline | [ONO-026](ONO-026.json) Pricing, research and drill retirement |
| [ONO-027](ONO-027.json) Tactical layouts | [ONO-028](ONO-028.json) Shared rail · [ONO-029](ONO-029.json) Defence firing · [ONO-034](ONO-034.json) Free-depth tunnels |
| [ONO-030](ONO-030.json) Boiler design | [ONO-031](ONO-031.json) Steam plant and recovery |

The final ONO-032 revision is source snapshot `916367dfc381e838870a32624e91d3e6764a15c994f2b7c946e952dd2f50dff7`, paired with ROM `bfeb1caedf37601e3855d4db62092af8ff1e78289eb5defa3eab485c84f8d308` and linker symbols `ab89d7207ae95e1cd2b23456c6bb8ba019ec1527c2086842ba9c6582a9b87073`. Its 23 host executables covered **3,468 of 3,503 lines (99.00%)** and **2,412 of 2,592 branch outcomes (93.06%)**. The final lane supplements use the final runtime with the relevant focused profiles. [Final gate](../coverage/gate.json) · [Integrated measurement](ONO-032.json) · [Final source manifest](source-916367dfc381e838870a32624e91d3e6764a15c994f2b7c946e952dd2f50dff7.json)

Extract the final source package and the ROM qualifier supplement into one directory. The production sources and Makefile in the coverage source package reproduce the exact ROM and symbols when built with the recorded SDK. They left 288 bytes free in fixed WRAM. [ROM qualifier supplement](rom-build-tool.tar.gz) · [ROM identity](../integration/rom-identity.json)

[Art](ONO-022-final.json) · [Minerals](ONO-024-final.json) · [Economy](ONO-026-final.json) · [Rail](ONO-028-final.json) · [Defence](ONO-029-final.json) · [Steam](ONO-031-final.json) · [Tunnels](ONO-034-final.json)
