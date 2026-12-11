# Mine runtime state machines

Generated from [fsm.def](../mine/src/fsm.def) and [zoom_fsm.def](../mine/src/zoom_fsm.def).
The cartridge compiles the same transition tables.
Regenerate with `python3 mine/tools/fsm_graph.py --write`.

Callers evaluate the guard before emitting its event. The current state and event select
one transition. An undefined pair preserves the current state. A self-edge can record
a valid event that leaves the discrete state unchanged. Construction creates a fresh
attempt for each request, and a new mine initializes every machine instance.

## Tick order

The main loop steps the simulation while the session is active and the field is open.
The simulation increments its tick before these stages. The definition supplies the call order.

1. `allocate_power`. Allocate labour and steam against the tick's starting snapshot.
2. `tick_drills`. Classify drill availability and extract ore.
3. `sim_freight_tick`. Move carts and lift, transfer to crane, then dispatch truck.
4. `tick_wages`. Apply periodic payroll.
5. `tick_defence`. Advance turret deployment and shot travel, apply impacts or cancel an interrupted shot.
6. `sim_threat_tick`. Advance surviving threats and then admit any due wave.

## Cross-machine events

| Emitted event | Follow-on event | Condition |
| --- | --- | --- |
| Freight · `MINE_FREIGHT_UNLOAD` | Freight · `MINE_FREIGHT_LOAD` | A lift picks up a cart batch, unloading the cart and then setting the lift to return |
| Defence emplacement · `MINE_DEFENCE_HIT` | Threat slot · `MINE_THREAT_KILLED` | Defence impact reduces the locked threat's HP to zero |
| Drill retirement attempt · `MINE_RETIREMENT_COMMIT` | Player interaction · `MINE_INTERACTION_SUCCESS` | Drill retirement was requested from UI confirmation |
| Drill retirement attempt · `MINE_RETIREMENT_REFUSE` | Player interaction · `MINE_INTERACTION_REFUSE` | Drill retirement was requested from UI confirmation |
| Construction attempt · `MINE_CONSTRUCTION_COMMIT` | Player interaction · `MINE_INTERACTION_SUCCESS` | Construction was requested from UI confirmation |
| Construction attempt · `MINE_CONSTRUCTION_REFUSE` | Player interaction · `MINE_INTERACTION_REFUSE` | Construction was requested from UI confirmation |
| Player interaction · `MINE_INTERACTION_RETURN_SURFACE` | Viewport · `MINE_VIEWPORT_SCROLL_TOP` | Current scroll offset is above zero |
| Research · `MINE_RESEARCH_HAULAGE` | Player interaction · `MINE_INTERACTION_SUCCESS` | Haulage purchase was requested from UI confirmation |
| Research · `MINE_RESEARCH_EXTRACTION` | Player interaction · `MINE_INTERACTION_SUCCESS` | Extraction purchase was requested from UI confirmation |
| Research · `MINE_RESEARCH_ARMOUR` | Player interaction · `MINE_INTERACTION_SUCCESS` | Armour purchase was requested from UI confirmation |
| Research · `MINE_RESEARCH_GUNNERY` | Player interaction · `MINE_INTERACTION_SUCCESS` | Gunnery purchase was requested from UI confirmation |
| Player interaction · `MINE_INTERACTION_OPEN_CONTEXT` | Menu panel presentation · `MINE_PANEL_BEGIN` | A opens the first menu from the field |
| Player interaction · `MINE_INTERACTION_OPEN_DISPATCH` | Menu panel presentation · `MINE_PANEL_BEGIN` | Select opens Mine Office from the field |
| Session mode · `MINE_MODE_PAUSE` | Menu panel presentation · `MINE_PANEL_BEGIN` | Start pauses from the field |
| Session mode · `MINE_MODE_RESUME` | Menu panel presentation · `MINE_PANEL_CLOSE` | The resumed interaction is the field |
| Session mode · `MINE_MODE_OPEN_CODEX` | Menu panel presentation · `MINE_PANEL_CLOSE` | The full-screen reader opens from the pause menu |
| Session mode · `MINE_MODE_BACK_CODEX` | Menu panel presentation · `MINE_PANEL_BEGIN` | The reader returns to the pause menu |
| Session mode · `MINE_MODE_RESTART` | Menu panel presentation · `MINE_PANEL_CLOSE` | Confirmed restart returns to a new field |
| Player interaction · `MINE_INTERACTION_BACK` | Menu panel presentation · `MINE_PANEL_CLOSE` | B returns to the field from a menu |
| Player interaction · `MINE_INTERACTION_EXIT` | Menu panel presentation · `MINE_PANEL_CLOSE` | Select closes Mine Office and returns to the field |
| Player interaction · `MINE_INTERACTION_RETURN_SURFACE` | Menu panel presentation · `MINE_PANEL_CLOSE` | Mine Office returns to the surface field |
| Player interaction · `MINE_INTERACTION_SET_ZOOM` | Menu panel presentation · `MINE_PANEL_CLOSE` | A scale change closes the Mine Office |
| Field projection · `MINE_ZOOM_REQUEST_DETAIL` | Player interaction · `MINE_INTERACTION_SET_ZOOM` | The accepted detail request dismisses the Mine Office |
| Field projection · `MINE_ZOOM_REQUEST_OVERVIEW` | Player interaction · `MINE_INTERACTION_SET_ZOOM` | The accepted overview request dismisses the Mine Office |
| Player interaction · `MINE_INTERACTION_SUCCESS` | Menu panel presentation · `MINE_PANEL_CLOSE` | A successful order returns to the field |

## Freight

Runtime source `sim_freight.c`.

One machine instance per cart and one for the lift. Freight service gates all freight updates. Labour gates cart updates and lift pickup. Allocated lift power gates lift travel and timers.

Each service tick advances active carts in slot order, assigns available slots to eligible drills on unreserved rows, and then visits the lift, crane and truck. A cart keeps its assigned gallery until handoff. Phase can stay the same during movement, waiting or interruptions.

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
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `freight_dispatch` | `MINE_FREIGHT_DISPATCH` | Cart can serve a connected drill on an unreserved row, with a full load or buffer ore after disablement or depletion. Lift finds a loaded cart with an elapsed unload timer | Assign the cart to the least recently dispatched eligible drill, or select the lift destination in cart slot order |
| `freight_pickup` | `MINE_FREIGHT_ARRIVE` | Movement timer elapsed and position reaches pickup | Start load timer |
| `freight_depart` | `MINE_FREIGHT_LOAD` | Load timer elapsed and labour available | Cart collects up to cart capacity from drill buffer. Lift takes the selected cart batch |
| `freight_dock` | `MINE_FREIGHT_ARRIVE` | Movement timer elapsed and position reaches transfer point | Start unload timer |
| `freight_transfer` | `MINE_FREIGHT_UNLOAD` | Lift collects waiting cart, or lift unload timer expires and powered crane has compatible tier and sufficient capacity | Transfer the full batch. Release the gallery reservation when the cart hands over its load |

## Surface truck

Runtime source `sim_freight.c`.

While docked, powered cranes move ore in batches into the truck, limited by room and matching grade. While away, cranes retain their buffers and the return timer advances when freight service runs.

```mermaid
stateDiagram-v2
    state "Docked" as S0
    state "Away" as S1
    [*] --> S0
    S0 --> S1: truck_depart
    S1 --> S0: truck_return
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `truck_depart` | `MINE_TRUCK_DEPART` | Truck carries ore and reaches capacity or loading deadline | Sell load, credit cash and start return timer |
| `truck_return` | `MINE_TRUCK_RETURN` | Return timer expires | Receive ore from crane again |

## Threat slot

Runtime source `sim_combat.c`.

Turret damage resolves before threat movement. For a new target or upon entering a new gallery row, a surviving threat favours a live boiler firing on that row within six horizontal tiles when steam service is available. The closest boiler wins, then installation order. An acquired boiler is pursued while it survives.

Without a nearby firing boiler for initial acquisition or retargeting, follow the deepest live drill or turret, preferring the nearest shaft offset at the same depth, or the surface lift when neither exists.

The wave timer starts at FIRST_WAVE_TICKS. Active slots update first. At zero, the first free slot is admitted and resets the timer to the current gap plus seeded jitter. A full pool leaves the timer due and retries next tick.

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
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `threat_spawn` | `MINE_THREAT_SPAWN` | Wave due and slot unoccupied | Create a threat at the deep entrance |
| `threat_activate` | `MINE_THREAT_ACTIVATE` | Alive and activation timer expires | Choose an operational target |
| `threat_engage` | `MINE_THREAT_REACHED_TARGET` | Alive and adjacent to operational target | Start attack wind-up |
| `threat_retarget` | `MINE_THREAT_LOST_TARGET` | Alive and target goes offline or out of reach | Seek another target |
| `threat_destroy_entering` | `MINE_THREAT_KILLED` | Turret damage reduces HP to zero | Start retirement timer |
| `threat_destroy_advancing` | `MINE_THREAT_KILLED` | Turret damage reduces HP to zero | Start retirement timer |
| `threat_destroy_attacking` | `MINE_THREAT_KILLED` | Turret damage reduces HP to zero | Start retirement timer |
| `threat_destroy_retreating` | `MINE_THREAT_KILLED` | Turret damage reduces HP to zero | Start retirement timer |
| `threat_recycle` | `MINE_THREAT_RETIRE` | Six-tick retirement timer expires | Release threat slot |
| `threat_disable` | `MINE_THREAT_DISABLED_TARGET` | Own attack reduces target HP to zero | Return to deep entrance |
| `threat_abandon` | `MINE_THREAT_NO_TARGET` | Alive with no nearby firing boiler or surviving drill, turret or lift available | Return to deep entrance |
| `threat_exit` | `MINE_THREAT_EXITED` | Alive and position reaches deep entrance | Release threat slot |

## Drill availability

Runtime source `sim.c`.

Classify in the order disabled, blocked, idle, no power, running. The first applicable classification wins. Resource counters form extended state and update at their normal service stages.

Construction guarantees a connected rail route. Cart dispatch checks connectivity. A freight interruption can leave the drill running until its buffer fills. Crane power and capacity gate lift unloading.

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
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `drill_idle` | `MINE_DRILL_TO_IDLE` | Live drill and lift, labour available, buffer has room and deposit is depleted | Hold extraction |
| `drill_start` | `MINE_DRILL_TO_RUNNING` | Live drill and lift, labour and allocated steam available, with ore and buffer room | Advance drill timer and extract ore when due |
| `drill_block` | `MINE_DRILL_TO_BLOCKED` | Live drill with labour unavailable, buffer full or lift disabled | Hold extraction |
| `drill_starve` | `MINE_DRILL_TO_NO_POWER` | Other work guards pass and no power allocated | Hold extraction |
| `drill_disable` | `MINE_DRILL_TO_DISABLED` | HP zero | Hold extraction until repair |

## Session mode

Runtime source `game.c and ui.c`.

Simulation ticks require both Active mode and Field interaction. New Shift advances a seed sequence mixed with elapsed shift ticks. Select during seed editing copies the running seed. Only confirmed restart changes the current mine.

Cold boot opens the title without initializing the mine. Up and Down cycle its two choices. New Game is the only title choice that initializes a session.

Left and Right select adjacent Codex pages within the guide. The full-screen reader preserves the title selection or the in-shift interaction and simulation state.

```mermaid
stateDiagram-v2
    state "Boot" as S0
    state "Active" as S1
    state "Paused" as S2
    state "Seed editor" as S3
    state "Confirm restart" as S4
    state "Info / Codex" as S5
    state "Title" as S6
    state "Title Codex" as S7
    [*] --> S0
    S0 --> S6: session_title
    S6 --> S1: session_new_game
    S0 --> S1: session_start
    S1 --> S2: session_pause
    S2 --> S1: session_resume
    S2 --> S3: session_enter_seed
    S3 --> S4: session_review_seed
    S3 --> S2: session_cancel_seed
    S4 --> S3: session_cancel_restart
    S4 --> S0: session_restart
    S2 --> S5: session_open_codex
    S5 --> S2: session_back_codex
    S5 --> S1: session_resume_codex
    S6 --> S7: session_open_title_codex
    S7 --> S6: session_back_title_codex
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `session_title` | `MINE_MODE_SHOW_TITLE` | Cartridge cold boots | Show New Game and Read Codex with New Game selected |
| `session_new_game` | `MINE_MODE_START` | A or Start confirms New Game | Initialize and start the default seeded mine at tick zero |
| `session_start` | `MINE_MODE_START` | World, simulation and interface initialized after a confirmed restart or for a host fixture | Start operating the seeded mine |
| `session_pause` | `MINE_MODE_PAUSE` | Start pressed | Hold simulation and remember menu |
| `session_resume` | `MINE_MODE_RESUME` | B or Start pressed, or Resume Shift confirmed | Restore active mode at the prior interaction |
| `session_enter_seed` | `MINE_MODE_EDIT_SEED` | New Shift selected | Offer a fresh draft seed and hold simulation |
| `session_review_seed` | `MINE_MODE_REVIEW_SEED` | Draft seed accepted for review | Ask for restart confirmation |
| `session_cancel_seed` | `MINE_MODE_BACK_SEED` | Back pressed | Discard draft and keep current mine |
| `session_cancel_restart` | `MINE_MODE_BACK_SEED` | Back pressed | Return to draft without restarting |
| `session_restart` | `MINE_MODE_RESTART` | Restart confirmed with draft seed | Initialize a new mine, resetting other machine instances |
| `session_open_codex` | `MINE_MODE_OPEN_CODEX` | Info / Codex confirmed | Open the first guide page and hold simulation |
| `session_back_codex` | `MINE_MODE_BACK_CODEX` | B pressed | Show the pause menu with Info / Codex selected |
| `session_resume_codex` | `MINE_MODE_RESUME` | Start pressed | Restore active mode at the prior interaction |
| `session_open_title_codex` | `MINE_MODE_OPEN_CODEX` | A or Start confirms Read Codex | Open the first guide page before initializing a mine |
| `session_back_title_codex` | `MINE_MODE_BACK_CODEX` | B or Start pressed | Return to the title with Read Codex selected |

## Player interaction

Runtime source `ui.c`.

An open palette holds the simulation. Site and build choices read the selected coordinate and current map. Each option retains its price and denial until the player leaves the palette. Pressing A on a denied choice keeps focus. Paid orders recheck guards at confirmation. A four-row window tracks the selection of longer lists.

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
    S9 --> S0: menu_zoom
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `menu_open` | `MINE_INTERACTION_OPEN_CONTEXT` | A pressed | Offer orders for the site under the reticle |
| `menu_office` | `MINE_INTERACTION_OPEN_DISPATCH` | Select pressed in the field or an active palette other than Mine Office | Discard pending order and show mine-wide economy, research and surface navigation |
| `menu_open_build` | `MINE_INTERACTION_OPEN_BUILD` | Build selected | Show construction choices |
| `menu_open_research` | `MINE_INTERACTION_OPEN_RESEARCH` | Research selected | Show research choices |
| `menu_open_inspect` | `MINE_INTERACTION_OPEN_INSPECT` | Inspect selected | Show focused tile and machine |
| `menu_open_status` | `MINE_INTERACTION_OPEN_STATUS` | Status selected | Show mine status |
| `menu_build_confirm` | `MINE_INTERACTION_OPEN_CONFIRM` | Build selected and placement reason is P_OK | Show cost and request confirmation |
| `menu_research_confirm` | `MINE_INTERACTION_OPEN_CONFIRM` | Research selected and research reason is P_OK | Show cost and request confirmation |
| `menu_repair_confirm` | `MINE_INTERACTION_OPEN_REPAIR` | Repair selected and repair permitted | Show cost and request confirmation |
| `menu_build_commit` | `MINE_INTERACTION_SUCCESS` | Confirmed construction succeeds | Resume field interaction |
| `menu_repair_commit` | `MINE_INTERACTION_SUCCESS` | Confirmed repair succeeds | Resume field interaction |
| `menu_research_commit` | `MINE_INTERACTION_SUCCESS` | Confirmed research succeeds | Show updated research choices |
| `menu_build_refused` | `MINE_INTERACTION_REFUSE` | Confirmed construction fails its current guard | Show rejection |
| `menu_repair_refused` | `MINE_INTERACTION_REFUSE` | Confirmed repair fails its current guard | Show rejection |
| `menu_research_refused` | `MINE_INTERACTION_REFUSE` | Confirmed research fails its current guard | Show rejection |
| `menu_build_unavailable` | `MINE_INTERACTION_REFUSE` | Selected build fails its current guard | Show rejection |
| `menu_research_unavailable` | `MINE_INTERACTION_REFUSE` | Selected research fails its current guard | Show rejection |
| `menu_site_unavailable` | `MINE_INTERACTION_REFUSE` | Selected site order or repair fails its current guard | Show rejection |
| `menu_back_build_confirm` | `MINE_INTERACTION_BACK` | Back pressed | Cancel build confirmation |
| `menu_back_research_confirm` | `MINE_INTERACTION_BACK` | Back pressed | Cancel research confirmation |
| `menu_back_repair_confirm` | `MINE_INTERACTION_BACK` | Back pressed | Cancel repair confirmation |
| `menu_back_build` | `MINE_INTERACTION_BACK` | Back pressed | Return to context actions |
| `menu_back_research` | `MINE_INTERACTION_BACK` | Back pressed | Restore focus to Research in the mine office |
| `menu_back_inspect` | `MINE_INTERACTION_BACK` | Back pressed | Return to context actions |
| `menu_back_status` | `MINE_INTERACTION_BACK` | Back pressed | Restore focus to Economy in the mine office |
| `menu_close` | `MINE_INTERACTION_BACK` | Back pressed | Resume field interaction |
| `menu_surface` | `MINE_INTERACTION_RETURN_SURFACE` | Return to surface selected | Move cursor and viewport to surface |
| `menu_office_close` | `MINE_INTERACTION_BACK` | Back pressed | Resume field interaction |
| `menu_site_confirm` | `MINE_INTERACTION_OPEN_SITE_ORDER` | Site order selected and its construction guard permits it | Show price and request confirmation |
| `menu_site_commit` | `MINE_INTERACTION_SUCCESS` | Confirmed site order succeeds | Refresh field map and resume |
| `menu_site_refused` | `MINE_INTERACTION_REFUSE` | Confirmed site order fails its current guard | Show rejection |
| `menu_back_site_confirm` | `MINE_INTERACTION_BACK` | Back pressed | Cancel order and restore site focus |
| `menu_quick_exit` | `MINE_INTERACTION_EXIT` | Select pressed in Mine Office | Close Mine Office and restore the field |
| `menu_zoom` | `MINE_INTERACTION_SET_ZOOM` | A confirms the named scale in Mine Office and a zoom request is accepted | Close the office and retain the exact selected world cell |

## Viewport

Runtime source `ui.c`.

The overview offset spans 0 through 48 and retains the cursor within sixteen world rows. Detail retains the saved overview offset until a return or surface jump. A floating menu overlays the field without moving the displayed camera or fixed HUD.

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
    S0 --> S2: viewport_refocus_bottom
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `viewport_scroll_down` | `MINE_VIEWPORT_SCROLL_MIDDLE` | Cursor drives offset from 0 into 1 through 47 | Scroll into mine |
| `viewport_scroll_middle` | `MINE_VIEWPORT_SCROLL_MIDDLE` | Cursor changes offset within 1 through 47 | Advance scrolling window |
| `viewport_scroll_top` | `MINE_VIEWPORT_SCROLL_TOP` | Offset reaches 0 by cursor or return to surface | Show surface edge |
| `viewport_scroll_bottom` | `MINE_VIEWPORT_SCROLL_BOTTOM` | Offset reaches 48 | Show deepest edge |
| `viewport_scroll_up` | `MINE_VIEWPORT_SCROLL_MIDDLE` | Cursor drives offset from 48 into 1 through 47 | Scroll toward surface |
| `viewport_surface_from_bottom` | `MINE_VIEWPORT_SCROLL_TOP` | Return to surface selected | Show surface edge |
| `viewport_refocus_bottom` | `MINE_VIEWPORT_SCROLL_BOTTOM` | Returning from detail refocuses directly on the bottom row | Recover the deepest overview offset |

## Construction attempt

Runtime source `sim.c`.

Normal spending requires zero debt and enough cash to retain SIM_CASH_RESERVE. At depletion of the starting seam, tunnel, lamp, rail and drill orders on the designated recovery route may use that reserve when cash covers the price.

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
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `construction_commit` | `MINE_CONSTRUCTION_COMMIT` | Placement P_OK, equipment slot available and cash requirement satisfied | Commit map, equipment and cash changes once |
| `construction_refuse` | `MINE_CONSTRUCTION_REFUSE` | Placement, equipment slot or cash guard fails | Return reason without map, equipment or cash changes |

## Research

Runtime source `sim_research.c`.

The state number equals the technology bit mask. A purchase requires a valid, available technology, zero debt and enough cash for the price plus SIM_CASH_RESERVE. Success debits cash and records the unlocked bit.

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
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `research_haulage_first` | `MINE_RESEARCH_HAULAGE` | Research purchase guards pass | Unlock fast cart |
| `research_extraction_first` | `MINE_RESEARCH_EXTRACTION` | Research purchase guards pass | Unlock heavy drill |
| `research_haulage_after_extraction` | `MINE_RESEARCH_HAULAGE` | Research purchase guards pass | Unlock fast cart |
| `research_haulage_after_gunnery` | `MINE_RESEARCH_HAULAGE` | Research purchase guards pass | Unlock fast cart |
| `research_extraction_after_haulage` | `MINE_RESEARCH_EXTRACTION` | Research purchase guards pass | Unlock heavy drill |
| `research_extraction_after_armour` | `MINE_RESEARCH_EXTRACTION` | Research purchase guards pass | Unlock heavy drill |
| `research_armour_after_haulage` | `MINE_RESEARCH_ARMOUR` | Haulage researched and purchase guards pass | Unlock armoured lift |
| `research_armour_after_extraction` | `MINE_RESEARCH_ARMOUR` | Haulage researched and purchase guards pass | Unlock armoured lift |
| `research_armour_final` | `MINE_RESEARCH_ARMOUR` | Haulage researched and purchase guards pass | Unlock armoured lift |
| `research_gunnery_after_extraction` | `MINE_RESEARCH_GUNNERY` | Extraction researched and purchase guards pass | Unlock arc turret |
| `research_gunnery_after_haulage` | `MINE_RESEARCH_GUNNERY` | Extraction researched and purchase guards pass | Unlock arc turret |
| `research_gunnery_final` | `MINE_RESEARCH_GUNNERY` | Extraction researched and purchase guards pass | Unlock arc turret |

## Menu panel presentation

Runtime source `render.c`.

Presentation follows the current session and interaction. Input handlers keep their normal guards. Opening a submenu or replacing a visible menu continues the current reveal or uses the settled frame. The renderer publishes the staged phase at VBlank.

The Codex dismisses the pause panel while the full-screen window is drawn. On return the current session and interaction determine which menu unfolds over the mine.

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
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `panel_begin` | `MINE_PANEL_BEGIN` | Session or interaction starts displaying a menu | Stage the centred seed frame |
| `panel_unfold` | `MINE_PANEL_ADVANCE` | The seed frame was presented and the menu remains visible | Stage the wider unfolding frame |
| `panel_expand` | `MINE_PANEL_ADVANCE` | The unfolding frame was presented and the menu remains visible | Stage the expanded frame |
| `panel_open` | `MINE_PANEL_ADVANCE` | The expanded frame was presented and the menu remains visible | Stage the settled frame and current menu text |
| `panel_abort_seed` | `MINE_PANEL_CLOSE` | Session no longer displays a field menu | Clear the seed frame and restore the terrain behind it |
| `panel_abort_unfold` | `MINE_PANEL_CLOSE` | Session no longer displays a field menu | Clear the unfolding frame and restore the terrain behind it |
| `panel_abort_expand` | `MINE_PANEL_CLOSE` | Session no longer displays a field menu | Clear the expanded frame and restore the terrain behind it |
| `panel_close` | `MINE_PANEL_CLOSE` | Session no longer displays a field menu | Clear the settled frame and menu text and restore the terrain behind it |

## Defence emplacement

Runtime source `sim_combat.c`.

One instance per turret or Arc emplacement. Lock the nearest live threat in the current Manhattan range, breaking ties by threat slot. Retain that threat through travel. Round travel positions to two-pixel steps and hold the contact cell for the impact tick.

Hit cadence remains twelve powered ticks for a standard turret and eight for Arc. The first impact follows acquisition by three ticks. Pausing holds the simulation and every live shot.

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
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `defence_acquire` | `MINE_DEFENCE_ACQUIRE` | Emplacement has steam and HP, cooldown elapsed, and a live threat is in range | Lock the nearest eligible threat and start raising the barrel |
| `defence_fire` | `MINE_DEFENCE_FIRE` | Next tick with the same live target, steam and HP | Launch the shot for two ticks of travel |
| `defence_hit` | `MINE_DEFENCE_HIT` | Flight timer expires with the locked target live and the emplacement intact and powered | Record contact and apply damage once, then start the remaining cooldown |
| `defence_settle` | `MINE_DEFENCE_SETTLE` | Next tick or emplacement is replaced | Lower the barrel and clear the contact |
| `defence_abort_raise` | `MINE_DEFENCE_ABORT` | Steam or HP lost, emplacement replaced, or locked threat dies or exits | Cancel the pending shot and release the lock |
| `defence_abort_flight` | `MINE_DEFENCE_ABORT` | Steam or HP lost, emplacement replaced, or locked threat dies or exits | Clear the unspent shot and release the lock |

## Drill retirement attempt

Runtime source `sim.c`.

Ore already handed to the lift remains in downstream custody. The salvage ledger is separate from ore revenue.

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

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `retirement_commit` | `MINE_RETIREMENT_COMMIT` | Installed drill stands over a depleted seam, its ore buffer is empty, and no active cart targets it | Credit half the installed cost and remove the drill while retaining rail and lamps |
| `retirement_refuse` | `MINE_RETIREMENT_REFUSE` | No drill exists or its deposit, buffer or cart dependency is active | Return the reason and preserve cash, equipment, paths and ore |

## Field projection

Runtime source `zoom_controls.c and game.c`.

Origins use hardware tiles on both axes. Detail fits the entire selected cell with the smallest motion. Overview restores its latest presented offset subject to keeping the reticle visible. Resets and mode changes use new serials. A stale or offscreen serial cannot settle the current request.

While a scale change is pending, Start, contextual B and Select retain their priority. D-pad may replace the pending camera target. A in the field waits for presentation and must be pressed again after a refusal.

Return to Surface chooses the canonical shaft site before refocusing. Recovery retains the selected site and blocks a competing site move until the overview latches. The zoom machine has no simulation fields or tick authority.

```mermaid
stateDiagram-v2
    state "Overview" as S0
    state "Detail" as S1
    state "Await overview" as S2
    state "Await detail" as S3
    state "Await recovery" as S4
    [*] --> S0
    S0 --> S2: zoom_reset
    S1 --> S2: zoom_reset
    S2 --> S2: zoom_reset
    S3 --> S2: zoom_reset
    S4 --> S2: zoom_reset
    S0 --> S3: zoom_request_detail
    S1 --> S2: zoom_request_overview
    S2 --> S3: zoom_reverse_to_detail
    S3 --> S2: zoom_reverse_to_overview
    S0 --> S2: zoom_pan_overview
    S2 --> S2: zoom_repan_overview
    S1 --> S3: zoom_pan_x
    S1 --> S3: zoom_pan_y
    S1 --> S3: zoom_pan_xy
    S3 --> S3: zoom_repan_x
    S3 --> S3: zoom_repan_y
    S3 --> S3: zoom_repan_xy
    S2 --> S0: zoom_present_overview
    S3 --> S1: zoom_present_detail
    S4 --> S0: zoom_present_fallback
    S0 --> S0: zoom_reject_overview
    S1 --> S1: zoom_reject_detail
    S2 --> S2: zoom_reject_pending_overview
    S3 --> S3: zoom_reject_pending_detail
    S4 --> S4: zoom_reject_pending_fallback
    S1 --> S4: zoom_fallback_detail
    S3 --> S4: zoom_fallback_pending
```

| Transition ID | Event | Guard | Outcome |
| --- | --- | --- | --- |
| `zoom_reset` | `MINE_ZOOM_RESET` | New or restarted shift | Discard the prior shift's presentation and stage its surface in overview |
| `zoom_request_detail` | `MINE_ZOOM_REQUEST_DETAIL` | A confirms detail in Mine Office | Refocus detail on the selected world cell |
| `zoom_request_overview` | `MINE_ZOOM_REQUEST_OVERVIEW` | A confirms overview in Mine Office | Restore the nearest overview offset containing the selected site |
| `zoom_reverse_to_detail` | `MINE_ZOOM_REQUEST_DETAIL` | Detail chosen before the pending overview has latched | Supersede the pending serial and refocus detail |
| `zoom_reverse_to_overview` | `MINE_ZOOM_REQUEST_OVERVIEW` | Overview chosen before the pending detail has latched | Supersede the pending serial and recover the overview offset |
| `zoom_pan_overview` | `MINE_ZOOM_PAN_Y` | Reticle needs a new overview scroll offset | Stage the minimum vertical move or Return to Surface offset |
| `zoom_repan_overview` | `MINE_ZOOM_PAN_Y` | Another vertical origin is needed before overview presentation | Stage only the latest overview camera request |
| `zoom_pan_x` | `MINE_ZOOM_PAN_X` | The detail camera needs horizontal movement only | Stage the new horizontal origin |
| `zoom_pan_y` | `MINE_ZOOM_PAN_Y` | The detail camera needs vertical movement only | Stage the new vertical origin |
| `zoom_pan_xy` | `MINE_ZOOM_PAN_XY` | The detail camera needs movement on both axes | Stage the new origins together |
| `zoom_repan_x` | `MINE_ZOOM_PAN_X` | A horizontal request supersedes an unfinished detail plan | Stage the latest detail camera request |
| `zoom_repan_y` | `MINE_ZOOM_PAN_Y` | A vertical request supersedes an unfinished detail plan | Stage the latest detail camera request |
| `zoom_repan_xy` | `MINE_ZOOM_PAN_XY` | A two-axis request supersedes an unfinished detail plan | Stage the latest detail camera request |
| `zoom_present_overview` | `MINE_ZOOM_PRESENT` | VBlank latched the pending overview serial | Expose the settled view to input and observers |
| `zoom_present_detail` | `MINE_ZOOM_PRESENT` | VBlank latched the pending detail serial | Expose the settled view to input and observers |
| `zoom_present_fallback` | `MINE_ZOOM_PRESENT` | VBlank latched the fallback overview serial | Acknowledge the restored overview and its reason |
| `zoom_reject_overview` | `MINE_ZOOM_REJECT` | A duplicate or unsupported overview request is refused | Preserve the selected site and request serial |
| `zoom_reject_detail` | `MINE_ZOOM_REJECT` | A duplicate or unsupported detail request is refused | Preserve the selected site and request serial |
| `zoom_reject_pending_overview` | `MINE_ZOOM_REJECT` | Duplicate request or field A before confirmed overview is presented | Keep the existing request and selection |
| `zoom_reject_pending_detail` | `MINE_ZOOM_REJECT` | Duplicate request or field A before confirmed detail is presented | Keep the existing request and selection |
| `zoom_reject_pending_fallback` | `MINE_ZOOM_REJECT` | Field A, D-pad, surface jump or scale change would supersede recovery | Finish presenting overview at the same site |
| `zoom_fallback_detail` | `MINE_ZOOM_FALLBACK` | Renderer reports detail cannot continue coherently | Stage overview at the current site and retain the failure reason |
| `zoom_fallback_pending` | `MINE_ZOOM_FALLBACK` | Renderer refuses the pending detail plan | Stage overview at the current site and retain the failure reason |

## Surface settlement

The renderer derives this stage from shipped revenue, acquired research and installed boilers.
It updates when the surface is visible. The current shift retains Town once built.
The stage and cutoffs come from [settlement.h](../mine/src/settlement.h).

```mermaid
stateDiagram-v2
    [*] --> Camp
    Camp --> Workshop: $30 in ore sales and one research
    Camp --> Town: First surface view after the town conditions are met
    Workshop --> Town: $120 in ore sales, two research advances and 2 boilers
    Workshop --> Camp: New shift
    Town --> Camp: New shift
```

Surface daylight cycles through four phases every 64 simulation ticks. A menu freezes the cycle. Deep views restore the underground rock palette.
