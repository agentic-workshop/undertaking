# ONO-296 Qualify and commit Undertaking Build 001

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_build_release
Satisfies Gates:
Owner Surface: hours-build-release
Delegation Class: worker

## Summary

Produce a reproducible, identified release and its branch commit, keeping unrelated files and main intact.

## Why This Exists

The physical game, source and answered build must agree.

## Dependency Notes

Depends on: ONO-294, ONO-295, ONO-311

## Read Scope

- mine/campaign/
- mine/src/
- acceptance/undertaking-navigation/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-edition/release/
- acceptance/undertaking-edition/README.md
- acceptance/undertaking-edition/verify.py
- acceptance/undertaking-edition/qualification/
- README.md
- FEATURE_DECOMPOSITION.md

## Acceptance Criteria

- Compare ROM hashes from clean extraction and local build. Bind all checks to the release. Commit the actual game and its required uncommitted predecessors on the current branch.
- Verify link budget, ROM header, release manifest, source inputs, title frame, exact commit and clean branch scope.

## Validation Notes

Verify link budget, ROM header, release manifest, source inputs, title frame, exact commit and clean branch scope.

## Execution Evidence

- acceptance/undertaking-edition/qualification/commit.json
- acceptance/undertaking-edition/release/build-proof.json
- acceptance/undertaking-edition/release/bundle.json
- acceptance/undertaking-edition/qualification/match.py
