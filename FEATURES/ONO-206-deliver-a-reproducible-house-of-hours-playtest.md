# ONO-206 Deliver a reproducible House of Hours playtest

Status: completed
Priority: P1
Program:
Pillar: undertaking-campaign
Lane: hours_release
Satisfies Gates:
Owner Surface: hours-release
Delegation Class: worker

## Summary

Deliver the local cartridge, offline player, guide, reproducible evidence and bounded test saves. Recheck legacy controls and leave main, hardware and hosted release separate.

## Why This Exists

JC requested a full native expansion across House, city, frontier and mines. Deliver a reproducible House of Hours playtest.

## Dependency Notes

Depends on: ONO-170, ONO-171, ONO-172, ONO-173, ONO-174, ONO-175, ONO-176, ONO-177, ONO-178, ONO-179, ONO-180, ONO-181, ONO-182, ONO-183, ONO-184, ONO-185, ONO-186, ONO-187, ONO-188, ONO-189, ONO-190, ONO-191, ONO-192, ONO-193, ONO-194, ONO-195, ONO-196, ONO-197, ONO-198, ONO-199, ONO-200, ONO-201, ONO-202, ONO-203, ONO-204, ONO-205, ONO-207, ONO-208, ONO-209, ONO-210, ONO-211, ONO-212, ONO-213, ONO-214, ONO-215, ONO-216, ONO-217, ONO-218, ONO-219, ONO-220, ONO-221, ONO-222, ONO-223, ONO-224, ONO-225, ONO-226, ONO-227, ONO-228, ONO-229, ONO-230, ONO-231, ONO-232, ONO-233, ONO-234, ONO-235, ONO-236, ONO-237, ONO-238

## Read Scope

- mine/
- acceptance/undertaking-trials/
- PRD.md
- ARCHITECTURE.md

## Write Scope

- acceptance/undertaking-hours/README.md
- .gitattributes
- README.md
- acceptance/undertaking-hours/PLAN.md
- mine/campaign/README.md
- mine/campaign/hours/coal.inc
- mine/campaign/hours/hours.c
- acceptance/undertaking-hours/release/

## Acceptance Criteria

- Deliver the local cartridge, offline player, guide, reproducible evidence and bounded test saves. Recheck legacy controls and leave main, hardware and hosted release separate.

## Play and integration

Package only tested native contents. Give testers one entry point, labelled saves, a verdict, release notes and reproducible evidence. Stage the same bytes as tested. Keep the two old editions separate.

Related work includes [ONO-230](ONO-230-make-the-edition-inspectable-without-a-development-environment.md), [ONO-231](ONO-231-close-the-loop-on-scope-evidence-and-unresolved-hardware-questions.md).

## Validation Notes

Check hashes from an extracted copy, follow the main links and repeat a cold replay. Confirm the signed branch status and qualification scope.

Retain inputs and outcomes under `acceptance/undertaking-hours/release/`. Label the edition and separate model evidence from controller, browser and hardware observations. [Campaign checks](../acceptance/undertaking-hours/PLAN.md)

## Execution Evidence

- acceptance/undertaking-hours/release/README.md
- acceptance/undertaking-hours/README.md
- acceptance/undertaking-hours/release/SHA256SUMS
- acceptance/undertaking-hours/release/Undertaking-Hours-86c5c497.zip
- acceptance/undertaking-hours/release/undertaking.gbc
- acceptance/undertaking-hours/release/Undertaking.html
- acceptance/undertaking-hours/release/START-HERE.html
- acceptance/undertaking-hours/release/START-HERE.txt
- acceptance/undertaking-hours/release/kit.py
