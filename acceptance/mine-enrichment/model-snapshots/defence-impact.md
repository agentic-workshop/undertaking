# Mine state snapshot

Seed `0x51a7` · Tick 466 · Frame 7145 · Session 1

Cash 184 · Project spending 26 · Revenue 210 · Salvage 0 · Shaft bottom 8
Surface settlement Camp · Daylight phase 3

Blue nodes hold one or more runtime instances at capture. Gold marks the last observed
construction or retirement result in this session. The JSON export lists each instance and its counters.

All states and transitions come from [fsm.def](<../../../mine/src/fsm.def>).

## Freight

| Instance | State |
| --- | --- |
| `cart:0` | Idle |
| `cart:1` | Idle |
| `cart:2` | Idle |
| `cart:3` | Idle |
| `lift` | Returning |

```mermaid
stateDiagram-v2
    state "Idle" as S0
    state "Outbound" as S1
    state "Loading" as S2
    state "Returning" as S3
    state "Unloading" as S4
    [*] --> S0
    S0 --> S1: freight_dispatch
    S1 --> S2: freight_pickup
    S2 --> S3: freight_depart
    S3 --> S4: freight_dock
    S4 --> S0: freight_transfer
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S0 observed
    class S3 observed
```

## Surface truck

| Instance | State |
| --- | --- |
| `truck` | Docked |

```mermaid
stateDiagram-v2
    state "Docked" as S0
    state "Away" as S1
    [*] --> S0
    S0 --> S1: truck_depart
    S1 --> S0: truck_return
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S0 observed
```

## Threat slot

| Instance | State |
| --- | --- |
| `threat:0` | Attacking |
| `threat:1` | Idle |
| `threat:2` | Idle |

```mermaid
stateDiagram-v2
    state "Idle" as S0
    state "Entering" as S1
    state "Advancing" as S2
    state "Attacking" as S3
    state "Destroyed" as S4
    state "Retreating" as S5
    [*] --> S0
    S0 --> S1: threat_spawn
    S1 --> S2: threat_activate
    S2 --> S3: threat_engage
    S3 --> S2: threat_retarget
    S1 --> S4: threat_destroy_entering
    S2 --> S4: threat_destroy_advancing
    S3 --> S4: threat_destroy_attacking
    S5 --> S4: threat_destroy_retreating
    S4 --> S0: threat_recycle
    S3 --> S5: threat_disable
    S2 --> S5: threat_abandon
    S5 --> S0: threat_exit
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S0 observed
    class S3 observed
```

## Drill availability

| Instance | State |
| --- | --- |
| `drill:7,8` | Idle |

```mermaid
stateDiagram-v2
    state "Idle" as S0
    state "Running" as S1
    state "Blocked" as S2
    state "No power" as S3
    state "Disabled" as S4
    [*] --> S0
    S0 --> S0: drill_idle
    S1 --> S0: drill_idle
    S2 --> S0: drill_idle
    S3 --> S0: drill_idle
    S4 --> S0: drill_idle
    S0 --> S1: drill_start
    S1 --> S1: drill_start
    S2 --> S1: drill_start
    S3 --> S1: drill_start
    S4 --> S1: drill_start
    S0 --> S2: drill_block
    S1 --> S2: drill_block
    S2 --> S2: drill_block
    S3 --> S2: drill_block
    S4 --> S2: drill_block
    S0 --> S3: drill_starve
    S1 --> S3: drill_starve
    S2 --> S3: drill_starve
    S3 --> S3: drill_starve
    S4 --> S3: drill_starve
    S0 --> S4: drill_disable
    S1 --> S4: drill_disable
    S2 --> S4: drill_disable
    S3 --> S4: drill_disable
    S4 --> S4: drill_disable
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S0 observed
```

## Session mode

| Instance | State |
| --- | --- |
| `session` | Active |

```mermaid
stateDiagram-v2
    state "Boot" as S0
    state "Active" as S1
    state "Paused" as S2
    state "Seed editor" as S3
    state "Confirm restart" as S4
    [*] --> S0
    S0 --> S1: session_start
    S1 --> S2: session_pause
    S2 --> S1: session_resume
    S2 --> S3: session_enter_seed
    S3 --> S4: session_review_seed
    S3 --> S2: session_cancel_seed
    S4 --> S3: session_cancel_restart
    S4 --> S0: session_restart
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S1 observed
```

## Player interaction

| Instance | State |
| --- | --- |
| `ui` | Field |

```mermaid
stateDiagram-v2
    state "Field" as S0
    state "Context" as S1
    state "Build" as S2
    state "Research" as S3
    state "Inspect" as S4
    state "Status" as S5
    state "Confirm build" as S6
    state "Confirm research" as S7
    state "Confirm repair" as S8
    state "Mine office" as S9
    state "Confirm site order" as S10
    [*] --> S0
    S0 --> S1: menu_open
    S0 --> S9: menu_office
    S1 --> S9: menu_office
    S2 --> S9: menu_office
    S3 --> S9: menu_office
    S4 --> S9: menu_office
    S5 --> S9: menu_office
    S6 --> S9: menu_office
    S7 --> S9: menu_office
    S8 --> S9: menu_office
    S9 --> S9: menu_office
    S10 --> S9: menu_office
    S1 --> S2: menu_open_build
    S9 --> S3: menu_open_research
    S1 --> S4: menu_open_inspect
    S9 --> S5: menu_open_status
    S2 --> S6: menu_build_confirm
    S3 --> S7: menu_research_confirm
    S1 --> S8: menu_repair_confirm
    S6 --> S0: menu_build_commit
    S8 --> S0: menu_repair_commit
    S7 --> S3: menu_research_commit
    S6 --> S6: menu_build_refused
    S8 --> S8: menu_repair_refused
    S7 --> S7: menu_research_refused
    S2 --> S2: menu_build_unavailable
    S3 --> S3: menu_research_unavailable
    S1 --> S1: menu_site_unavailable
    S6 --> S2: menu_back_build_confirm
    S7 --> S3: menu_back_research_confirm
    S8 --> S1: menu_back_repair_confirm
    S2 --> S1: menu_back_build
    S3 --> S9: menu_back_research
    S4 --> S1: menu_back_inspect
    S5 --> S9: menu_back_status
    S1 --> S0: menu_close
    S9 --> S0: menu_surface
    S9 --> S0: menu_office_close
    S1 --> S10: menu_site_confirm
    S10 --> S0: menu_site_commit
    S10 --> S10: menu_site_refused
    S10 --> S1: menu_back_site_confirm
    S9 --> S0: menu_quick_exit
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S0 observed
```

## Viewport

| Instance | State |
| --- | --- |
| `viewport` | Top |

```mermaid
stateDiagram-v2
    state "Top" as S0
    state "Middle" as S1
    state "Bottom" as S2
    [*] --> S0
    S0 --> S1: viewport_scroll_down
    S1 --> S1: viewport_scroll_middle
    S1 --> S0: viewport_scroll_top
    S1 --> S2: viewport_scroll_bottom
    S2 --> S1: viewport_scroll_up
    S2 --> S0: viewport_surface_from_bottom
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S0 observed
```

## Construction attempt

| Instance | State |
| --- | --- |
| `construction:5` | Committed |

Observed on frame 3340 at simulation tick 212 via `construction_commit`.

Quote 16 · Spending before order 10 · Cash before order 72 · Shaft bottom before order 8

```mermaid
stateDiagram-v2
    state "Pending validation" as S0
    state "Committed" as S1
    state "Rejected" as S2
    [*] --> S0
    S0 --> S1: construction_commit
    S0 --> S2: construction_refuse
    S1 --> [*]
    S2 --> [*]
    classDef observed fill:#ffdc94,stroke:#9c5200,color:#151515
    class S1 observed
```

## Research

| Instance | State |
| --- | --- |
| `research` | None |

```mermaid
stateDiagram-v2
    state "None" as S0
    state "Extraction" as S1
    state "Extraction + Gunnery" as S3
    state "Haulage" as S4
    state "Haulage + Extraction" as S5
    state "Haulage + Extraction + Gunnery" as S7
    state "Haulage + Armour" as S12
    state "Haulage + Extraction + Armour" as S13
    state "All researched" as S15
    [*] --> S0
    S0 --> S4: research_haulage_first
    S0 --> S1: research_extraction_first
    S1 --> S5: research_haulage_after_extraction
    S3 --> S7: research_haulage_after_gunnery
    S4 --> S5: research_extraction_after_haulage
    S12 --> S13: research_extraction_after_armour
    S4 --> S12: research_armour_after_haulage
    S5 --> S13: research_armour_after_extraction
    S7 --> S15: research_armour_final
    S1 --> S3: research_gunnery_after_extraction
    S5 --> S7: research_gunnery_after_haulage
    S13 --> S15: research_gunnery_final
    S15 --> [*]
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S0 observed
```

## Menu panel presentation

| Instance | State |
| --- | --- |
| `panel` | Hidden |

Committed bounds in pixels `0, 0, 0, 0` (left, top, width, height).

Requested menu rows 0 · HUD window registers WX 7 · WY 128

```mermaid
stateDiagram-v2
    state "Hidden" as S0
    state "Seed" as S1
    state "Unfold" as S2
    state "Expand" as S3
    state "Open" as S4
    [*] --> S0
    S0 --> S1: panel_begin
    S1 --> S2: panel_unfold
    S2 --> S3: panel_expand
    S3 --> S4: panel_open
    S1 --> S0: panel_abort_seed
    S2 --> S0: panel_abort_unfold
    S3 --> S0: panel_abort_expand
    S4 --> S0: panel_close
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S0 observed
```

## Defence emplacement

| Instance | State |
| --- | --- |
| `defence:13,8` | Impact |

```mermaid
stateDiagram-v2
    state "Lowered" as S0
    state "Raising" as S1
    state "Shot travelling" as S2
    state "Impact" as S3
    [*] --> S0
    S0 --> S1: defence_acquire
    S1 --> S2: defence_fire
    S2 --> S3: defence_hit
    S3 --> S0: defence_settle
    S1 --> S0: defence_abort_raise
    S2 --> S0: defence_abort_flight
    classDef observed fill:#b6e0ff,stroke:#075985,color:#151515
    class S3 observed
```

## Drill retirement attempt

No attempt has run in this session.

```mermaid
stateDiagram-v2
    state "Pending validation" as S0
    state "Retired" as S1
    state "Rejected" as S2
    [*] --> S0
    S0 --> S1: retirement_commit
    S0 --> S2: retirement_refuse
    S1 --> [*]
    S2 --> [*]
```
