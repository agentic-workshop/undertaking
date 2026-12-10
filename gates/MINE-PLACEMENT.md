# MINE-PLACEMENT

**Applies to** [ONO-005](../FEATURES/ONO-005-validate-construction-and-placement-atomically.md).

Verify legal installations and each rejected footprint, using the same decision rules for preview and commit. Check every occupied cell, terrain, support, access and unlock conditions, including near edges and the protected shaft. Assert all-or-nothing world updates. The integrated replay exercises the complete paid transaction and checks that rejected operations leave both world and cash intact.

Record the observed result, evidence references and actual reviewer in `acceptance/mine-v1/ONO-005.json`.
