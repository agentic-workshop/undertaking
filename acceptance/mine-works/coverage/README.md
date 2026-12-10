# Mine Works production coverage

All 14 host executables passed. LLVM measured 2,595 of 2,619 executable lines (99.08%) and 1,831 of 1,950 branch outcomes (93.90%) across the complete production inventory. Both exceed the 90% gate. [Coverage summary](summary.txt) · [Gate result](gate.json) · [Source and compiler hashes](inputs.json) · [Archive hashes](archive.json)

The five scenario programs cover actual production operations. The development replay verifies two funded routes in the same geology, atomic quotes and refusals, and grade-specific sales through each freight handoff. It also verifies that a repeated route produces the same result and another seed produces different geology. The other scenarios cover overlapping service loss, financial recovery, threats, repair and changing power or crew availability. [Development replay](test-output/07_development_test.log) · [Fixture descriptions](../../../mine/tools/coverage/README.md)

The public gate independently rejected low line coverage, low branch coverage, a missing runtime source and an unlisted runtime source. The interruption scenario detected a disabled steam cutoff. The development scenario detected a missing shaft debit on the first accepted extension. [Negative checks](gate-verification/results.json) · [Steam mutation](gate-verification/steam-distribution-mutation.log) · [Shaft debit mutation](gate-verification/shaft-debit-mutation.log)

```sh
make -C mine coverage
python3 mine/tools/coverage/run.py --self-test
python3 mine/tools/coverage/verify.py
```
