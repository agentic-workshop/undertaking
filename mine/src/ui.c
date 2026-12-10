#include "ui.h"
#include "sim.h"

#define SCROLL_MAX (WORLD_H - UI_VIEW_ROWS)

enum {
    CONTEXT_INSPECT, CONTEXT_BUILD, CONTEXT_RESEARCH, CONTEXT_REPAIR,
    CONTEXT_STATUS, CONTEXT_SURFACE, CONTEXT_PAUSE, CONTEXT_BACK,
    CONTEXT_COUNT
};

static const char *const context_labels[CONTEXT_COUNT] = {
    "INSPECT SITE", "BUILD / UPGRADE", "RESEARCH", "REPAIR",
    "MINE STATUS", "RETURN TO SURFACE", "PAUSE", "BACK TO FIELD"
};

static const char *const building_labels[B_COUNT] = {
    "CLEAR", "DRILL", "RAIL", "BOILER", "TURRET", "CRANE",
    "HEAVY DRILL", "ARC TURRET", "FAST CART", "ARMOURED LIFT"
};

static const char *const research_labels[SIM_RESEARCH_COUNT] = {
    "HAULAGE", "EXTRACTION", "ARMOUR", "GUNNERY"
};

static const char *const terrain_labels[TERRAIN_COUNT] = {
    "AIR", "ROCK", "ORE GRADE 1", "ORE GRADE 2", "ORE GRADE 3",
    "SHAFT", "SURFACE"
};

MineUi ui;
static const char *notice;
static char text[UI_MENU_WIDTH + 1u];
static uint8_t text_length;
static uint8_t pause_selection, seed_digit, repair_quote;
static uint16_t draft_seed;

static void interaction(uint8_t event)
{
    ui.interaction = mine_fsm_next(MINE_FSM_INTERACTION, ui.interaction, event);
}

static void mode(uint8_t event)
{
    ui.mode = mine_fsm_next(MINE_FSM_MODE, ui.mode, event);
}

static void update_scroll(uint8_t scroll)
{
    uint8_t event;

    if (scroll == ui.scroll) return;
    if (!scroll) event = MINE_VIEWPORT_SCROLL_TOP;
    else if (scroll == SCROLL_MAX) event = MINE_VIEWPORT_SCROLL_BOTTOM;
    else event = MINE_VIEWPORT_SCROLL_MIDDLE;
    ui.viewport = mine_fsm_next(MINE_FSM_VIEWPORT, ui.viewport, event);
    ui.scroll = scroll;
}

static void focus_surface(void)
{
    ui.x = SHAFT_X;
    ui.y = WORLD_SURFACE_Y;
    update_scroll(0);
}

void ui_init(void)
{
    ui.mode = mine_fsm_initial(MINE_FSM_MODE);
    ui.interaction = mine_fsm_initial(MINE_FSM_INTERACTION);
    ui.viewport = mine_fsm_initial(MINE_FSM_VIEWPORT);
    ui.scroll = 0;
    ui.selection = 0;
    ui.last_reason = P_OK;
    ++ui.session;
    notice = "";
    focus_surface();
    mode(MINE_MODE_START);
}

bool ui_paused(void)
{
    return ui.mode != MINE_MODE_ACTIVE || ui.interaction != MINE_INTERACTION_FIELD;
}

const char *ui_notice(void)
{
    return notice;
}

static void move_cursor(uint8_t pressed)
{
    if (pressed & UI_RIGHT) {
        if (ui.x < WORLD_W - 1u) ++ui.x;
    } else if (pressed & UI_LEFT) {
        if (ui.x) --ui.x;
    }
    if (pressed & UI_UP) {
        if (ui.y) --ui.y;
    } else if (pressed & UI_DOWN) {
        if (ui.y < WORLD_H - 1u) ++ui.y;
    }

    if (ui.y < ui.scroll) update_scroll(ui.y);
    else if (ui.y - ui.scroll >= UI_VIEW_ROWS)
        update_scroll(ui.y - (UI_VIEW_ROWS - 1u));
}

static void move_selection(uint8_t pressed, uint8_t count)
{
    if (pressed & UI_UP) {
        ui.selection = ui.selection ? ui.selection - 1u : count - 1u;
    } else if (pressed & UI_DOWN) {
        ++ui.selection;
        if (ui.selection == count) ui.selection = 0;
    }
}

static void pause_shift(void)
{
    pause_selection = 0;
    mode(MINE_MODE_PAUSE);
}

static void pause_input(uint8_t pressed)
{
    if (pressed & (UI_START | UI_B)) {
        mode(MINE_MODE_RESUME);
    } else if (pressed & UI_A) {
        if (pause_selection) {
            draft_seed = sim_state()->seed;
            seed_digit = 0;
            mode(MINE_MODE_EDIT_SEED);
        } else {
            mode(MINE_MODE_RESUME);
        }
    } else if (pressed & (UI_UP | UI_DOWN)) {
        pause_selection ^= 1u;
    }
}

static void edit_seed(uint8_t pressed)
{
    if (pressed & UI_B) {
        mode(MINE_MODE_BACK_SEED);
    } else if (pressed & UI_A) {
        mode(MINE_MODE_REVIEW_SEED);
    } else if (pressed & UI_LEFT) {
        seed_digit = (seed_digit + 3u) & 3u;
    } else if (pressed & UI_RIGHT) {
        seed_digit = (seed_digit + 1u) & 3u;
    } else if (pressed & (UI_UP | UI_DOWN)) {
        uint8_t shift = (3u - seed_digit) * 4u;
        uint16_t mask = (uint16_t)15u << shift;
        uint16_t digit = (draft_seed & mask) >> shift;
        digit = (digit + ((pressed & UI_UP) ? 1u : 15u)) & 15u;
        draft_seed = (draft_seed & ~mask) | (digit << shift);
    }
}

static void confirm_restart(uint8_t pressed)
{
    if (pressed & UI_B) {
        mode(MINE_MODE_BACK_SEED);
    } else if (pressed & UI_A) {
        mode(MINE_MODE_RESTART);
        sim_init(draft_seed);
        ui_init();
        notice = "NEW SHIFT";
    }
}

static void request_confirmation(uint8_t event, uint8_t reason)
{
    ui.last_reason = reason;
    interaction(reason == P_OK ? event : MINE_INTERACTION_REFUSE);
}

static void activate_context(void)
{
    switch (ui.selection) {
    case CONTEXT_INSPECT:
        interaction(MINE_INTERACTION_OPEN_INSPECT);
        break;
    case CONTEXT_BUILD:
        interaction(MINE_INTERACTION_OPEN_BUILD);
        ui.selection = 0;
        break;
    case CONTEXT_RESEARCH:
        interaction(MINE_INTERACTION_OPEN_RESEARCH);
        ui.selection = 0;
        break;
    case CONTEXT_REPAIR:
        request_confirmation(MINE_INTERACTION_OPEN_REPAIR, sim_repair_reason(ui.x, ui.y));
        if (ui.last_reason == P_OK) repair_quote = sim_repair_cost(ui.x, ui.y);
        break;
    case CONTEXT_STATUS:
        interaction(MINE_INTERACTION_OPEN_STATUS);
        break;
    case CONTEXT_SURFACE:
        interaction(MINE_INTERACTION_RETURN_SURFACE);
        focus_surface();
        notice = "AT SURFACE";
        break;
    case CONTEXT_PAUSE:
        pause_shift();
        break;
    case CONTEXT_BACK:
        interaction(MINE_INTERACTION_BACK);
        break;
    }
}

static void back(void)
{
    if (ui.interaction == MINE_INTERACTION_FIELD) return;
    if (ui.interaction == MINE_INTERACTION_BUILD) ui.selection = CONTEXT_BUILD;
    if (ui.interaction == MINE_INTERACTION_RESEARCH) ui.selection = CONTEXT_RESEARCH;
    interaction(MINE_INTERACTION_BACK);
}

static void commit(void)
{
    const char *success;
    uint8_t reason;

    if (ui.interaction == MINE_INTERACTION_CONFIRM_BUILD) {
        reason = sim_build(ui.x, ui.y, ui.selection + 1u);
        success = "BUILT";
    } else if (ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH) {
        reason = sim_research(ui.selection);
        success = "RESEARCH COMPLETE";
    } else {
        reason = sim_repair(ui.x, ui.y);
        success = "REPAIRED";
    }
    ui.last_reason = reason;
    if (reason == P_OK) {
        interaction(MINE_INTERACTION_SUCCESS);
        notice = success;
    } else {
        interaction(MINE_INTERACTION_REFUSE);
    }
}

static void choose_project(uint8_t pressed, uint8_t count, uint8_t reason)
{
    if (pressed & UI_A)
        request_confirmation(MINE_INTERACTION_OPEN_CONFIRM, reason);
    else
        move_selection(pressed, count);
}

void ui_input(uint8_t pressed)
{
    if (!pressed) return;
    notice = "";
    if (ui.mode == MINE_MODE_PAUSED) {
        pause_input(pressed);
        return;
    }
    if (ui.mode == MINE_MODE_SEED_EDITOR) {
        edit_seed(pressed);
        return;
    }
    if (ui.mode == MINE_MODE_RESTART_CONFIRM) {
        confirm_restart(pressed);
        return;
    }
    if (pressed & UI_START) {
        pause_shift();
        return;
    }
    if (pressed & UI_B) {
        ui.last_reason = P_OK;
        back();
        return;
    }

    switch (ui.interaction) {
    case MINE_INTERACTION_FIELD:
        if (pressed & (UI_A | UI_SELECT)) {
            ui.selection = (pressed & UI_A) ? CONTEXT_INSPECT : CONTEXT_STATUS;
            interaction(MINE_INTERACTION_OPEN_CONTEXT);
        } else {
            move_cursor(pressed);
        }
        break;
    case MINE_INTERACTION_CONTEXT:
        ui.last_reason = P_OK;
        if (pressed & UI_A) activate_context();
        else move_selection(pressed, CONTEXT_COUNT);
        break;
    case MINE_INTERACTION_BUILD:
        ui.last_reason = P_OK;
        choose_project(pressed, B_COUNT - 1u, sim_build_reason(ui.x, ui.y, ui.selection + 1u));
        break;
    case MINE_INTERACTION_RESEARCH:
        ui.last_reason = P_OK;
        choose_project(pressed, SIM_RESEARCH_COUNT, sim_research_reason(ui.selection));
        break;
    case MINE_INTERACTION_CONFIRM_BUILD:
    case MINE_INTERACTION_CONFIRM_RESEARCH:
    case MINE_INTERACTION_CONFIRM_REPAIR:
        if (pressed & UI_A) commit();
        break;
    default:
        break;
    }
}

static void put(const char *value)
{
    while (*value && text_length < UI_MENU_WIDTH) {
        text[text_length++] = *value++;
    }
    text[text_length] = '\0';
}

static void number(uint16_t value)
{
    char digits[6];
    uint8_t index = sizeof digits - 1u;

    digits[index] = '\0';
    do {
        digits[--index] = '0' + value % 10u;
        value /= 10u;
    } while (value);
    put(&digits[index]);
}

static void metric(const char *label, uint16_t value)
{
    put(label);
    number(value);
}

static void coordinates(void)
{
    metric("X ", ui.x);
    metric("  DEPTH ", ui.y);
}

static void seed_line(uint16_t seed)
{
    static const char digits[] = "0123456789ABCDEF";
    char label[] = "SEED 0000";
    uint8_t i;

    for (i = 8u; i != 4u; --i) {
        label[i] = digits[seed & 15u];
        seed >>= 4;
    }
    put(label);
}

static void pause_line(uint8_t row)
{
    switch (row) {
    case 0: put("SHIFT PAUSED"); break;
    case 1: seed_line(sim_state()->seed); break;
    case 3: put(pause_selection ? "  RESUME SHIFT" : "> RESUME SHIFT"); break;
    case 4: put(pause_selection ? "> NEW SHIFT" : "  NEW SHIFT"); break;
    case 6: put("A SELECT   B RESUME"); break;
    }
}

static void editor_line(uint8_t row)
{
    switch (row) {
    case 0: put("SET MINE SEED"); break;
    case 1: seed_line(draft_seed); break;
    case 2:
        while (text_length < 5u + seed_digit) put(" ");
        put("+");
        break;
    case 3: put("L/R DIGIT  U/D VALUE"); break;
    case 5: put("A REVIEW   B BACK"); break;
    }
}

static void restart_line(uint8_t row)
{
    switch (row) {
    case 0: put("START NEW SHIFT?"); break;
    case 1: seed_line(draft_seed); break;
    case 3: put("LOSE CURRENT MINE"); break;
    case 5: put("A START   B CANCEL"); break;
    }
}

static void option(uint8_t index, uint8_t reason, const char *name)
{
    put(ui.selection == index ? ">" : " ");
    put(reason == P_OK ? " " : "X");
    put(name);
}

static void priced_option(uint8_t index, uint8_t reason, const char *name, uint8_t cost)
{
    option(index, reason, name);
    while (text_length < 17u) put(" ");
    number(cost);
}

static const char *build_reason_text(uint8_t kind, uint8_t reason)
{
    static const char *const requirements[B_COUNT] = {
        "RESEARCH FIRST", "RESEARCH FIRST", "RESEARCH FIRST", "RESEARCH FIRST",
        "RESEARCH FIRST", "RESEARCH FIRST",
        "NEEDS EXTRACTION", "NEEDS GUNNERY", "NEEDS HAULAGE", "NEEDS ARMOUR"
    };
    if (reason == P_OK) return "SITE READY";
    if (reason == P_LOCKED) return requirements[kind];
    return world_reason_text(reason);
}

static const char *research_reason_text(uint8_t index, uint8_t reason)
{
    if (reason == P_OK) return "AVAILABLE";
    if (reason == P_OCCUPIED) return "ALREADY KNOWN";
    if (reason == P_LOCKED)
        return index == SIM_ARMOUR ? "NEEDS HAULAGE" : "NEEDS EXTRACTION";
    return world_reason_text(reason);
}

static const char *repair_reason_text(uint8_t reason)
{
    if (reason == P_KIND) return "NO EQUIPMENT";
    if (reason == P_OCCUPIED) return "NO DAMAGE";
    return world_reason_text(reason);
}

static void context_line(uint8_t row)
{
    uint8_t reason;

    if (row == 0) {
        put("SITE ORDERS");
    } else if (row <= CONTEXT_COUNT) {
        uint8_t index = row - 1u;
        reason = index == CONTEXT_REPAIR ? sim_repair_reason(ui.x, ui.y) : P_OK;
        option(index, reason, context_labels[index]);
        if (index == CONTEXT_REPAIR && reason == P_OK)
            metric("  ", sim_repair_cost(ui.x, ui.y));
    } else if (row == CONTEXT_COUNT + 1u) {
        if (ui.selection == CONTEXT_REPAIR) {
            reason = sim_repair_reason(ui.x, ui.y);
            put(reason == P_OK ? "REPAIR AVAILABLE" : repair_reason_text(reason));
        } else {
            coordinates();
        }
    } else if (row == CONTEXT_COUNT + 2u) {
        put("A SELECT   B BACK");
    }
}

static void build_line(uint8_t row)
{
    if (!row) {
        put("BUILD          PRICE");
    } else if (row < B_COUNT) {
        priced_option(row - 1u, sim_build_reason(ui.x, ui.y, row),
                      building_labels[row], sim_build_cost(row));
    } else if (row == B_COUNT) {
        uint8_t kind = ui.selection + 1u;
        put(build_reason_text(kind, sim_build_reason(ui.x, ui.y, kind)));
    } else {
        put("A SELECT   B BACK");
    }
}

static void research_line(uint8_t row)
{
    if (!row) {
        put("RESEARCH       PRICE");
    } else if (row <= SIM_RESEARCH_COUNT) {
        uint8_t index = row - 1u;
        priced_option(index, sim_research_reason(index), research_labels[index],
                      sim_research_cost(index));
    } else if (row == SIM_RESEARCH_COUNT + 1u) {
        put(research_reason_text(ui.selection, sim_research_reason(ui.selection)));
    } else {
        put("A SELECT   B BACK");
    }
}

static void confirm_line(uint8_t row)
{
    const char *label;
    const char *reason = "";
    uint8_t cost;

    if (ui.interaction == MINE_INTERACTION_CONFIRM_BUILD) {
        uint8_t kind = ui.selection + 1u;
        label = building_labels[kind];
        cost = sim_build_cost(kind);
        if (ui.last_reason != P_OK) reason = build_reason_text(kind, ui.last_reason);
    } else if (ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH) {
        label = research_labels[ui.selection];
        cost = sim_research_cost(ui.selection);
        if (ui.last_reason != P_OK) reason = research_reason_text(ui.selection, ui.last_reason);
    } else {
        label = "REPAIR EQUIPMENT";
        cost = repair_quote;
        if (ui.last_reason != P_OK) reason = repair_reason_text(ui.last_reason);
    }

    switch (row) {
    case 0: put("CONFIRM ORDER"); break;
    case 1: put(label); break;
    case 2: metric("PRICE ", cost); break;
    case 3:
        if (ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH)
            metric("CASH ", sim_state()->cash);
        else
            coordinates();
        break;
    case 4: put(reason); break;
    case 5: put("A CONFIRM   B CANCEL"); break;
    }
}

static const char *site_label(BuildingKind kind)
{
    if (kind == B_ARC_CAPACITOR) return "ARC CAPACITOR";
    if (kind != B_NONE) return building_labels[kind];
    if (ui.y == WORLD_SURFACE_Y) {
        if (ui.x == SHAFT_X) return "LIFT";
        if (ui.x == WORLD_TRUCK_X) return "TRUCK";
    }
    return building_labels[B_NONE];
}

static void health(uint8_t hp, uint8_t maximum)
{
    metric("CONDITION ", hp);
    metric("/", maximum);
}

static void inspect_line(uint8_t row)
{
    const SimState *mine = sim_state();
    const SimMachine *machine = sim_machine_at(ui.x, ui.y);
    BuildingKind kind = world_building(ui.x, ui.y);
    bool lift = ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y;

    switch (row) {
    case 0: put("SITE INSPECTION"); break;
    case 1: coordinates(); break;
    case 2: put(terrain_labels[world_terrain(ui.x, ui.y)]); break;
    case 3: put(site_label(kind)); break;
    case 4: metric("ORE GRADE ", world_ore_tier(ui.x, ui.y)); break;
    case 5: metric("ORE LEFT ", world_ore_remaining(ui.x, ui.y)); break;
    case 6:
        if (machine) health(machine->hp, machine->max_hp);
        else if (lift) health(mine->lift.hp, mine->lift.max_hp);
        break;
    case 7:
        if (machine) metric("ORE HELD ", machine->ore);
        else if (lift) metric("LIFT LOAD ", mine->lift.load);
        else if (ui.y == WORLD_SURFACE_Y && ui.x == WORLD_TRUCK_X)
            metric("TRUCK LOAD ", mine->truck_load);
        break;
    case 8:
        if (machine) put(machine->powered ? "STEAM AVAILABLE" : "NO STEAM");
        else if (kind == B_ARC_CAPACITOR) put("PART OF ARC TURRET");
        break;
    case 9: put("B BACK"); break;
    }
}

static uint8_t hostile_count(const SimState *mine)
{
    uint8_t live = 0;
    uint8_t i;

    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i) {
        if (mine->enemies[i].kind != SIM_THREAT_NONE) ++live;
    }
    return live;
}

static void status_line(uint8_t row)
{
    const SimState *mine = sim_state();

    switch (row) {
    case 0: put("MINE STATUS"); break;
    case 1: metric("CASH ", mine->cash); break;
    case 2: metric("ORE MINED ", mine->extracted); break;
    case 3: metric("ORE SOLD ", mine->sold); break;
    case 4: metric("SALES ", mine->revenue); break;
    case 5: metric("WAGES PAID ", mine->wages_paid); break;
    case 6:
        metric("DEBT ", mine->debt);
        put(mine->crew ? " CREW ON" : " CREW OFF");
        break;
    case 7: metric("COAL SPEND ", mine->fuel_paid); break;
    case 8: metric("BUILD / TECH ", mine->spent); break;
    case 9:
        metric("STEAM ", mine->power);
        metric("/", mine->demand);
        break;
    case 10: metric("BOILER FUEL ", mine->fuel); break;
    case 11: metric("DEEP WAVE ", mine->wave); break;
    case 12: metric("HOSTILES ", hostile_count(mine)); break;
    case 13: metric("LIFT LOAD ", mine->lift.load); break;
    case 14: metric("TRUCK LOAD ", mine->truck_load); break;
    case 15: put("B BACK"); break;
    }
}

uint8_t ui_menu_rows(void)
{
    if (ui.mode == MINE_MODE_PAUSED) return 7;
    if (ui.mode == MINE_MODE_SEED_EDITOR || ui.mode == MINE_MODE_RESTART_CONFIRM) return 6;
    switch (ui.interaction) {
    case MINE_INTERACTION_CONTEXT: return CONTEXT_COUNT + 3u;
    case MINE_INTERACTION_BUILD: return B_COUNT + 2u;
    case MINE_INTERACTION_RESEARCH: return SIM_RESEARCH_COUNT + 3u;
    case MINE_INTERACTION_INSPECT: return 10;
    case MINE_INTERACTION_STATUS: return 16;
    case MINE_INTERACTION_CONFIRM_BUILD:
    case MINE_INTERACTION_CONFIRM_RESEARCH:
    case MINE_INTERACTION_CONFIRM_REPAIR:
        return 6;
    default:
        return 0;
    }
}

const char *ui_menu_line(uint8_t row)
{
    if (row >= ui_menu_rows()) return "";
    text_length = 0;
    text[0] = '\0';
    if (ui.mode == MINE_MODE_PAUSED) {
        pause_line(row);
    } else if (ui.mode == MINE_MODE_SEED_EDITOR) {
        editor_line(row);
    } else if (ui.mode == MINE_MODE_RESTART_CONFIRM) {
        restart_line(row);
    } else {
        switch (ui.interaction) {
        case MINE_INTERACTION_CONTEXT: context_line(row); break;
        case MINE_INTERACTION_BUILD: build_line(row); break;
        case MINE_INTERACTION_RESEARCH: research_line(row); break;
        case MINE_INTERACTION_INSPECT: inspect_line(row); break;
        case MINE_INTERACTION_STATUS: status_line(row); break;
        default: confirm_line(row); break;
        }
    }
    return text;
}
