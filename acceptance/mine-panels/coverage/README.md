# Mine Panels production coverage

All 15 instrumented host tests passed. LLVM measured 2,835 of 2,863 executable lines (99.02%) and 1,954 of 2,086 branch outcomes (93.67%). Both exceed the 90% gate. [Summary](summary.txt) · [Gate](gate.json) · [Inputs](inputs.json) · [Archive hashes](archive.json)

The negative checks rejected low coverage, missing and unlisted sources, disabled steam distribution, a missing shaft debit, and a skipped panel unfold phase. [Negative checks](gate-verification/results.json) · [Panel mutation](gate-verification/panel-skipped-phase-mutation.log) · [Harness documentation](../../../mine/tools/coverage/README.md)
