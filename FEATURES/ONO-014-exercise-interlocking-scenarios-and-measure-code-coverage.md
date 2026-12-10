# ONO-014 Exercise interlocking scenarios and measure code coverage

Status: completed
Priority: P1
Program: project-ono-sendai
Pillar: 
Lane: 
Satisfies Gates: MINE-COVERAGE-HARNESS
Owner Surface: test
Delegation Class: worker

## Summary

Build a repeatable host coverage check and scenario suite that drives real runtime transitions with mocked boundary inputs.

## Why This Exists

Catch failures that arise only when construction, freight, steam, research, waves and pad input change the same mine.

## Dependency Notes

Depends on: ONO-003

## Read Scope

- PRD.md
- ARCHITECTURE.md
- mine/src/

## Write Scope

- mine/tests/scenarios/
- mine/tests/host/
- mine/tools/coverage/
- mine/build/coverage/
- acceptance/mine-v1/ONO-014.json
- mine/build/coverage-checks/

## Acceptance Criteria

- Provide a documented, repeatable coverage command for continuous integration. It returns nonzero below 90 percent of executable lines or below 90 percent of branches taken, when a scenario fails, or when a first-party runtime file is absent from the inventory.
- Configure LLVM instrumentation to compile all first-party runtime code, including world, placement, simulation, combat, research, session, UI and render code, with target-dependent calls exercised via a host HAL. Freeze the inventory, hashes, compiler and tool options, counting rules and non-runtime inputs. Prove raw profiles and report exports against a representative runtime source inventory assembled for this packet.
- Mock clock, pad input and hardware I/O, and inject freight and steam interruptions through declared boundaries. Write replays that call production transition logic and assert observed state, including cargo ownership and amount, account balances, installed footprints, resources, wave and entity state, research flags, menu focus and viewport. Use fixture adapters during authoring and bind each scenario to its production systems at integration.
- Interlocking fixtures include an invalid build during active traffic with no charge or footprint mutation, a stopped lift with a load and running costs, resumed freight sold once, capped waves damaging or threatening a route, and a research-driven recovery or documented failure. Capture the exact event sequence and state checks for seeded replay.
- Show that changing a known transition outcome breaks the corresponding scenario, and that below-threshold or missing-inventory fixtures fail the coverage command. The executable suite and failure checks qualify the harness. The complete integrated production source and actual 90 percent verdict belong to ONO-011.

## Validation Notes

Build the harness and test the measurement command against frozen interfaces and available subsystem runtime. Preserve fixture and scenario output, report artifacts, known failures and actual reviewer in `acceptance/mine-v1/ONO-014.json`. ONO-011 binds all scenarios to the assembled implementation and records total lines and branches.

## Execution Evidence

- acceptance/mine-v1/ONO-014.json
