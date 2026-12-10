#include "ui.h"
#include "minerals.h"
#include "sim.h"

#define SCROLL_MAX (WORLD_H - UI_VIEW_ROWS)
#define VISIBLE_OPTIONS (UI_MENU_MAX_ROWS - 2u)
#define DETAIL_COLUMN 17u

enum { ORDER_INFO = 32, ORDER_BUILD, ORDER_REPAIR, ORDER_SELL_DRILL };
enum { DISPATCH_STATUS, DISPATCH_TECH, DISPATCH_SURFACE };
enum { NUMBER_PLAIN, NUMBER_PRICE, NUMBER_CREDIT };
enum { CASH_ORDINARY, CASH_REOPENING, CASH_ESSENTIAL };
enum { PAUSE_RESUME, PAUSE_NEW_SHIFT, PAUSE_CODEX, PAUSE_COUNT };

typedef struct {
    uint8_t id, cost, reason;
} Order;

typedef struct {
    const char *title;
    const char *lines[4];
    uint8_t upper_icon, lower_icon;
} CodexPage;

static const CodexPage codex_pages[] = {
    { "CODEX / CASH AND ORE", {
        "TILL  CASH ON HAND", "! WARNS OF OPERATING DEBT",
        "EXTRACTED  TOTAL ORE MINED", "SELECT ECONOMY SHOWS ORE SOLD"
    }, UI_ICON_CASH, UI_ICON_ORE },
    { "CODEX / CREW AND THREATS", {
        "CREW  1 WORKING / 0 IDLE", "DIGS AND HANDLES FREIGHT",
        "THREATS  ACTIVE HOSTILES", "! WARNS OF ACTIVE HOSTILES"
    }, UI_ICON_CREW, UI_ICON_THREAT },
    { "CODEX / STEAM AND FUEL", {
        "STEAM  SUPPLY / DEMAND", "8/2 = 8 SUPPLIED, 2 NEEDED",
        "FUEL  COAL TICKS LEFT", "LONGEST BURN OF FIRING BOILERS"
    }, UI_ICON_STEAM, UI_ICON_FUEL },
    { "CODEX / DEPTH AND TRUCK", {
        "DEPTH  SELECTED CURSOR ROW", "0 AT TOP OF MINE MAP",
        "TRUCK LOAD  ORE / CAPACITY", "SELLS AT 8 ORE OR TIMEOUT"
    }, UI_ICON_DEPTH, UI_ICON_TRUCK },
    { "CODEX / RESERVE", {
        "NORMAL ORDERS KEEP $24 BACK", "TILL $44 - $24 = $20 TO SPEND",
        "DEBT BLOCKS NORMAL ORDERS", "SEE FUNDS IN SELECT ECONOMY"
    }, UI_ICON_NONE, UI_ICON_NONE },
    { "CODEX / CREDIT", {
        "WAGES, FIRST ESSENTIAL COAL", "AND NON-TURRET REPAIRS CAN",
        "USE RESERVE OR BORROW TO $48", "SALES AND SALVAGE PAY DEBT"
    }, UI_ICON_NONE, UI_ICON_NONE },
    { "CODEX / RECOVERY", {
        "STARTER SEAM EMPTY?", "BACKUP ROUTE CAN USE RESERVE",
        "TUNNEL, LAMP, RAIL AND DRILL", "CASH MUST COVER EACH ORDER"
    }, UI_ICON_NONE, UI_ICON_NONE },
    { "CODEX / PLACEMENT", {
        "A OPENS ORDERS FOR THAT TILE", "SINK AT SHAFT. TUNNEL FROM",
        "SHAFT OR SAME ROW. 2 HIGH", "WITH ROCK ABOVE AND BELOW"
    }, UI_ICON_NONE, UI_ICON_NONE },
    { "CODEX / FREIGHT", {
        "LAMP SITES. LINK RAIL TO SHAFT", "DRILL > CART > LIFT > CRANE",
        "THEN TRUCK. ONE GRADE PER LOAD", "NEXT LOAD WAITS FOR RETURN"
    }, UI_ICON_NONE, UI_ICON_NONE }
};

#define CODEX_PAGE_COUNT (sizeof codex_pages / sizeof codex_pages[0])

static const char *const building_labels[B_COUNT] = {
    "CLEAR PAD", "DRILL", "RAIL", "BOILER", "TURRET", "CRANE", "HEAVY DRILL",
    "ARC TURRET", "FAST CART", "ARMOUR LIFT", "SINK", "TUNNEL", "LAMP"
};
static const char *const research_labels[SIM_RESEARCH_COUNT] = {
    "HAULAGE", "EXTRACTION", "ARMOUR", "GUNNERY"
};
static const uint8_t research_unlocks[SIM_RESEARCH_COUNT] = {
    B_FAST_CART, B_HEAVY_DRILL, B_ARMOURED_LIFT, B_ARC
};
static const char *const research_effects[SIM_RESEARCH_COUNT] = {
    "CART TICKS/CELL 4 TO 3", "DRILL CYCLE 18 TO 14T",
    "1 LESS DAMAGE IF ABOVE 1", "TURRET SHOTS ADD 1 DAMAGE"
};
static const char *const equipment_effects[SIM_RESEARCH_COUNT] = {
    "FAST CART 2 TICKS/CELL", "HEAVY DRILL GRADES 1-3",
    "LIFT 32 HP / 1 TICK/ROW", "ARC RANGE 8 / 3 STEAM"
};
static const char *const terrain_labels[TERRAIN_COUNT] = {
    "AIR", "ROCK", "IRONSTONE", "COPPER ORE", "VIOLET ORE", "SHAFT", "SURFACE",
    "CLEAVABLE COPPER", "FOXFIRE"
};
static const char *const dispatch_labels[] = { "ECONOMY", "RESEARCH", "SURFACE" };

MineUi ui;
static const char *notice;
static char text[UI_MENU_WIDTH + 1u];
static uint8_t text_length;
static uint8_t context_selection, pause_selection, seed_digit, codex_page;
static uint16_t draft_seed, seed_sequence;
static Order site_orders[6], build_orders[6];
static uint8_t site_count, build_count;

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
    else if (scroll >= SCROLL_MAX) event = MINE_VIEWPORT_SCROLL_BOTTOM;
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

void ui_init(void) MINE_BANKED
{
    ui.mode = mine_fsm_initial(MINE_FSM_MODE);
    ui.interaction = mine_fsm_initial(MINE_FSM_INTERACTION);
    ui.viewport = mine_fsm_initial(MINE_FSM_VIEWPORT);
    ui.scroll = 0;
    ui.selection = 0;
    ui.last_reason = P_OK;
    if (!ui.session) seed_sequence = sim_state()->seed;
    ++ui.session;
    notice = "";
    focus_surface();
    mode(MINE_MODE_START);
}

bool ui_paused(void) MINE_BANKED
{
    return ui.mode != MINE_MODE_ACTIVE || ui.interaction != MINE_INTERACTION_FIELD;
}

#ifndef MINE_BANKED_ROM
const char *ui_notice(void)
{
    return notice;
}
#endif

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
        update_scroll(ui.y + 1u - UI_VIEW_ROWS);
}

static uint8_t move_selection(uint8_t selection, uint8_t pressed, uint8_t count)
{
    if (pressed & UI_UP) return selection ? selection - 1u : count - 1u;
    if ((pressed & UI_DOWN) && ++selection >= count) return 0;
    return selection;
}

static void pause_shift(void)
{
    pause_selection = PAUSE_RESUME;
    mode(MINE_MODE_PAUSE);
}

static void pause_input(uint8_t pressed)
{
    if ((pressed & (UI_START | UI_B)) || ((pressed & UI_A) && pause_selection == PAUSE_RESUME)) {
        mode(MINE_MODE_RESUME);
    } else if ((pressed & UI_A) && pause_selection == PAUSE_NEW_SHIFT) {
        uint16_t previous = seed_sequence;
        seed_sequence ^= sim_state()->tick;
        do {
            seed_sequence = (uint16_t)(seed_sequence * 25173u + 13849u);
        } while (seed_sequence == previous || seed_sequence == sim_state()->seed);
        draft_seed = seed_sequence;
        seed_digit = 0;
        mode(MINE_MODE_EDIT_SEED);
    } else if (pressed & UI_A) {
        codex_page = 0;
        mode(MINE_MODE_OPEN_CODEX);
    } else {
        pause_selection = move_selection(pause_selection, pressed, PAUSE_COUNT);
    }
}

static void codex_input(uint8_t pressed)
{
    if (pressed & UI_START) mode(MINE_MODE_RESUME);
    else if (pressed & UI_B) mode(MINE_MODE_BACK_CODEX);
    else if ((pressed & UI_LEFT) && codex_page) --codex_page;
    else if ((pressed & UI_RIGHT) && codex_page + 1u < CODEX_PAGE_COUNT) ++codex_page;
}

static void edit_seed(uint8_t pressed)
{
    if (pressed & UI_B) {
        mode(MINE_MODE_BACK_SEED);
    } else if (pressed & UI_A) {
        mode(MINE_MODE_REVIEW_SEED);
    } else if (pressed & UI_SELECT) {
        draft_seed = sim_state()->seed;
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

static void add_order(Order *order, uint8_t kind)
{
    order->id = kind;
    order->cost = 0;
    order->reason = P_OK;
    if (kind < B_COUNT) {
        order->cost = sim_build_price(ui.x, ui.y, kind);
        order->reason = sim_build_reason(ui.x, ui.y, kind);
    } else if (kind == ORDER_REPAIR) {
        order->cost = sim_repair_cost(ui.x, ui.y);
        order->reason = sim_repair_reason(ui.x, ui.y);
    } else if (kind == ORDER_SELL_DRILL) {
        order->cost = sim_retire_drill_value(ui.x, ui.y);
        order->reason = sim_retire_drill_reason(ui.x, ui.y);
    }
}

static bool is_lift(void)
{
    return ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y;
}

static bool is_truck(void)
{
    return ui.x == WORLD_TRUCK_X && ui.y == WORLD_SURFACE_Y;
}

static void build_palette(bool gallery, bool unlit, BuildingKind rail)
{
    bool shaft_neighbor = ui.x == SHAFT_X - 1u || ui.x == SHAFT_X + 1u;
    if (ui.y == WORLD_SURFACE_Y) {
        if (is_truck()) return;
        add_order(&build_orders[build_count++], B_BOILER);
        if (shaft_neighbor) add_order(&build_orders[build_count++], B_CRANE);
        add_order(&build_orders[build_count++], B_TURRET);
    } else if (gallery) {
        uint8_t tier = world_ore_tier(ui.x, ui.y);
        bool recovery_drill = ui.x == WORLD_BACKUP_DRILL_X && ui.y == world_recovery_y();
        bool recovery_route = recovery_drill || (ui.x == SHAFT_X + 1u && ui.y == world_recovery_y());
        if (!rail && !recovery_drill) add_order(&build_orders[build_count++], B_RAIL);
        if (tier == 1u) add_order(&build_orders[build_count++], B_DRILL);
        if (!recovery_route) add_order(&build_orders[build_count++], B_TURRET);
        if (!rail && !unlit && !world_has_lamp(ui.x, ui.y))
            add_order(&build_orders[build_count++], B_LAMP);
        if (tier) add_order(&build_orders[build_count++], B_HEAVY_DRILL);
        if (!recovery_route) add_order(&build_orders[build_count++], B_BOILER);
        if (!rail && recovery_drill) add_order(&build_orders[build_count++], B_RAIL);
    }
}

static void site_palette(void)
{
    BuildingKind kind = world_building(ui.x, ui.y);
    BuildingKind rail = world_rail_kind(ui.x, ui.y);
    const SimMachine *machine = sim_machine_at(ui.x, ui.y);
    bool gallery = world_is_gallery_pad(ui.x, ui.y);
    bool unlit = gallery && !world_is_lit(ui.x, ui.y);

    site_count = 0;
    build_count = 0;
    if (world_shaft_frontier(ui.x, ui.y)) {
        add_order(&site_orders[site_count++], B_SINK);
    } else if (world_tunnel_face(ui.x, ui.y)) {
        add_order(&site_orders[site_count++], B_TUNNEL);
    } else {
        if ((machine && machine->hp < machine->max_hp) ||
            (is_lift() && sim_state()->lift.hp < sim_state()->lift.max_hp))
            add_order(&site_orders[site_count++], ORDER_REPAIR);
        if (unlit)
            add_order(&site_orders[site_count++], B_LAMP);
        switch (kind) {
        case B_DRILL: add_order(&site_orders[site_count++], B_HEAVY_DRILL); break;
        case B_TURRET: add_order(&site_orders[site_count++], B_ARC); break;
        case B_RAIL:
        case B_FAST_CART:
        case B_NONE:
            if (is_lift()) {
                add_order(&site_orders[site_count++], B_ARMOURED_LIFT);
            } else {
                build_palette(gallery, unlit, rail);
            }
            break;
        default: break;
        }
        if (gallery && (rail == B_RAIL || (!rail && kind != B_NONE)))
            add_order(&site_orders[site_count++], rail == B_RAIL ? B_FAST_CART : B_RAIL);
        if (gallery && kind != B_NONE && !unlit && !world_has_lamp(ui.x, ui.y))
            add_order(&site_orders[site_count++], B_LAMP);
        if ((kind == B_DRILL || kind == B_HEAVY_DRILL) && !world_ore_remaining(ui.x, ui.y))
            add_order(&site_orders[site_count++], ORDER_SELL_DRILL);
        if (build_count) add_order(&site_orders[site_count++], ORDER_BUILD);
    }
    add_order(&site_orders[site_count++], ORDER_INFO);
}

static void request_confirmation(uint8_t event, uint8_t reason)
{
    ui.last_reason = reason;
    interaction(reason == P_OK ? event : MINE_INTERACTION_REFUSE);
}

static void activate_context(void)
{
    const Order *order = &site_orders[ui.selection];
    context_selection = ui.selection;
    switch (order->id) {
    case ORDER_INFO:
        interaction(MINE_INTERACTION_OPEN_INSPECT);
        break;
    case ORDER_BUILD:
        interaction(MINE_INTERACTION_OPEN_BUILD);
        ui.selection = 0;
        break;
    case ORDER_REPAIR:
        request_confirmation(MINE_INTERACTION_OPEN_REPAIR, order->reason);
        break;
    default:
        request_confirmation(MINE_INTERACTION_OPEN_SITE_ORDER, order->reason);
        break;
    }
}

static void activate_dispatch(void)
{
    switch (ui.selection) {
    case DISPATCH_STATUS:
        interaction(MINE_INTERACTION_OPEN_STATUS);
        break;
    case DISPATCH_TECH:
        interaction(MINE_INTERACTION_OPEN_RESEARCH);
        ui.selection = 0;
        break;
    case DISPATCH_SURFACE:
        interaction(MINE_INTERACTION_RETURN_SURFACE);
        focus_surface();
        notice = "AT SURFACE";
        break;
    }
}

static void back(void)
{
    switch (ui.interaction) {
    case MINE_INTERACTION_FIELD: return;
    case MINE_INTERACTION_BUILD:
    case MINE_INTERACTION_INSPECT:
        ui.selection = context_selection;
        break;
    case MINE_INTERACTION_STATUS:
        ui.selection = DISPATCH_STATUS;
        break;
    case MINE_INTERACTION_RESEARCH:
        ui.selection = DISPATCH_TECH;
        break;
    default: break;
    }
    interaction(MINE_INTERACTION_BACK);
}

uint8_t ui_build_kind(void) MINE_BANKED
{
    if (ui.interaction == MINE_INTERACTION_BUILD || ui.interaction == MINE_INTERACTION_CONFIRM_BUILD)
        return build_orders[ui.selection].id;
    if ((ui.interaction == MINE_INTERACTION_CONTEXT || ui.interaction == MINE_INTERACTION_CONFIRM_SITE) &&
        site_orders[ui.selection].id < B_COUNT)
        return site_orders[ui.selection].id;
    return B_NONE;
}

static void commit(void)
{
    const char *success;
    uint8_t reason, kind;

    switch (ui.interaction) {
    case MINE_INTERACTION_CONFIRM_SITE:
        if (site_orders[ui.selection].id == ORDER_SELL_DRILL) {
            reason = sim_retire_drill(ui.x, ui.y);
            success = "DRILL SOLD";
            break;
        }
        /* Fall through for site construction orders. */
    case MINE_INTERACTION_CONFIRM_BUILD:
        kind = ui_build_kind();
        reason = sim_build(ui.x, ui.y, kind);
        if (kind == B_SINK) success = "SHAFT DEEPER";
        else if (kind == B_TUNNEL) success = "TUNNEL OPEN";
        else if (kind == B_LAMP) success = "LAMP LIT";
        else success = "BUILT";
        break;
    case MINE_INTERACTION_CONFIRM_RESEARCH:
        reason = sim_research(ui.selection);
        success = "RESEARCH COMPLETE";
        break;
    default:
        reason = sim_repair(ui.x, ui.y);
        success = "REPAIRED";
        break;
    }
    ui.last_reason = reason;
    interaction(reason == P_OK ? MINE_INTERACTION_SUCCESS : MINE_INTERACTION_REFUSE);
    if (reason == P_OK) notice = success;
}

static void active_input(uint8_t pressed)
{
    if (pressed & UI_START) {
        pause_shift();
        return;
    }
    ui.last_reason = P_OK;
    if (pressed & UI_B) {
        back();
        return;
    }
    if (pressed & UI_SELECT) {
        if (ui.interaction == MINE_INTERACTION_DISPATCH) {
            interaction(MINE_INTERACTION_EXIT);
        } else {
            if (ui.interaction == MINE_INTERACTION_STATUS) ui.selection = DISPATCH_STATUS;
            else if (ui.interaction == MINE_INTERACTION_RESEARCH ||
                     ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH) ui.selection = DISPATCH_TECH;
            else ui.selection = DISPATCH_STATUS;
            interaction(MINE_INTERACTION_OPEN_DISPATCH);
        }
        return;
    }

    switch (ui.interaction) {
    case MINE_INTERACTION_FIELD:
        if (pressed & UI_A) {
            site_palette();
            ui.selection = 0;
            interaction(MINE_INTERACTION_OPEN_CONTEXT);
        } else {
            move_cursor(pressed);
        }
        break;
    case MINE_INTERACTION_CONTEXT:
        if (pressed & UI_A) activate_context();
        else ui.selection = move_selection(ui.selection, pressed, site_count);
        break;
    case MINE_INTERACTION_DISPATCH:
        if (pressed & UI_A) activate_dispatch();
        else ui.selection = move_selection(ui.selection, pressed, 3u);
        break;
    case MINE_INTERACTION_BUILD:
        if (pressed & UI_A)
            request_confirmation(MINE_INTERACTION_OPEN_CONFIRM, build_orders[ui.selection].reason);
        else ui.selection = move_selection(ui.selection, pressed, build_count);
        break;
    case MINE_INTERACTION_RESEARCH:
        if (pressed & UI_A)
            request_confirmation(MINE_INTERACTION_OPEN_CONFIRM, sim_research_reason(ui.selection));
        else ui.selection = move_selection(ui.selection, pressed, SIM_RESEARCH_COUNT);
        break;
    case MINE_INTERACTION_STATUS:
        if (pressed & UI_LEFT) ui.selection ^= 1u;
        if (pressed & UI_RIGHT) ui.selection ^= 1u;
        break;
    case MINE_INTERACTION_CONFIRM_SITE:
    case MINE_INTERACTION_CONFIRM_BUILD:
    case MINE_INTERACTION_CONFIRM_RESEARCH:
    case MINE_INTERACTION_CONFIRM_REPAIR:
        if (pressed & UI_A) commit();
        break;
    default:
        break;
    }
}

void ui_input(uint8_t pressed) MINE_BANKED
{
    if (!pressed) return;
    notice = "";
    if (ui.mode == MINE_MODE_PAUSED) pause_input(pressed);
    else if (ui.mode == MINE_MODE_CODEX) codex_input(pressed);
    else if (ui.mode == MINE_MODE_SEED_EDITOR) edit_seed(pressed);
    else if (ui.mode == MINE_MODE_RESTART_CONFIRM) confirm_restart(pressed);
    else active_input(pressed);
}

static void put(const char *value)
{
    while (*value && text_length < UI_MENU_WIDTH)
        text[text_length++] = *value++;
    text[text_length] = '\0';
}

static void pad_to(uint8_t column)
{
    while (text_length < column) put(" ");
}

static void number(uint16_t value, uint8_t format)
{
    char digits[6];
    uint8_t index = sizeof digits - 1u;

    digits[index] = '\0';
    do {
        digits[--index] = '0' + value % 10u;
        value /= 10u;
    } while (value);
    if (format != NUMBER_PLAIN) {
        pad_to(UI_MENU_WIDTH - (sizeof digits - index) - (format == NUMBER_CREDIT));
        put(format == NUMBER_CREDIT ? "+$" : "$");
    }
    put(&digits[index]);
}

static void metric(const char *label, uint16_t value)
{
    put(label);
    number(value, NUMBER_PLAIN);
}

static void price_line(const char *label, uint16_t cost)
{
    put(label);
    number(cost, NUMBER_PRICE);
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

static void codex_line(uint8_t row)
{
    const CodexPage *page = &codex_pages[codex_page];
    if (!row) {
        put(page->title);
        pad_to(UI_MENU_WIDTH - 3u);
        number(codex_page + 1u, NUMBER_PLAIN);
        metric("/", CODEX_PAGE_COUNT);
    } else if (row == UI_MENU_MAX_ROWS - 1u) {
        put("L/R PAGE   B BACK   START EXIT");
    } else {
        put(page->lines[row - 1u]);
    }
}

static void session_line(uint8_t row)
{
    if (ui.mode == MINE_MODE_PAUSED) {
        switch (row) {
        case 0: put("SHIFT PAUSED"); break;
        case 1: put("RESUME"); break;
        case 2: put("NEW SHIFT"); break;
        case 3: put("INFO / CODEX"); break;
        case 4: seed_line(sim_state()->seed); break;
        case 5: put("A CHOOSE    B RESUME"); break;
        }
    } else if (ui.mode == MINE_MODE_CODEX) {
        codex_line(row);
    } else if (ui.mode == MINE_MODE_SEED_EDITOR) {
        switch (row) {
        case 0: put("NEW SHIFT"); break;
        case 1: seed_line(draft_seed); break;
        case 2: pad_to(5u + seed_digit); put("+"); break;
        case 3: put("L/R MOVE    U/D CHANGE DIGIT"); break;
        case 4: put("SELECT COPY CURRENT SEED"); break;
        case 5: put("A REVIEW    B BACK"); break;
        }
    } else {
        switch (row) {
        case 0: put("RESTART SHIFT?"); break;
        case 1: seed_line(draft_seed); break;
        case 2: put("CURRENT MINE WILL BE LOST"); break;
        case 3: put("A START    B BACK"); break;
        }
    }
}

static const char *denial(uint8_t id, uint8_t reason)
{
    if (reason == P_LOCKED) {
        switch (id) {
        case B_HEAVY_DRILL: case SIM_GUNNERY: return "NEEDS EXTRACTION RESEARCH";
        case B_ARC: return "NEEDS GUNNERY RESEARCH";
        case B_FAST_CART: case SIM_ARMOUR: return "NEEDS HAULAGE RESEARCH";
        case B_ARMOURED_LIFT: return "NEEDS ARMOUR RESEARCH";
        default: return "RESEARCH FIRST";
        }
    }
    if (id >= ORDER_INFO) {
        if (reason == P_OCCUPIED) return "NO DAMAGE";
        if (reason == P_KIND) return "NO EQUIPMENT";
    } else if (id < SIM_RESEARCH_COUNT && reason == P_OCCUPIED &&
               (ui.interaction == MINE_INTERACTION_RESEARCH ||
                ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH)) {
        return "ALREADY KNOWN";
    }
    if (reason == P_TIER) return "NEEDS HEAVY DRILL";
    if (reason == P_ROUTE) return "NEEDS ROUTE TO SHAFT";
    return world_reason_text(reason);
}

static uint8_t cash_rule(uint8_t id, bool research, uint8_t cost)
{
    if (!research) {
        if (id == ORDER_REPAIR && sim_repair_uses_credit(ui.x, ui.y)) return CASH_ESSENTIAL;
        if (id < B_COUNT && sim_investment_cash() < cost &&
            sim_build_uses_recovery_cash(ui.x, ui.y, id)) return CASH_REOPENING;
    }
    return CASH_ORDINARY;
}

static void cash_denial(uint8_t id, bool research, uint8_t cost)
{
    const SimState *mine = sim_state();
    uint8_t rule = cash_rule(id, research, cost);
    uint16_t needed = cost;
    const char *need_label = " NEED $";

    if (rule == CASH_ESSENTIAL) {
        uint8_t credit = sim_credit_available();
        metric("TILL $", mine->cash);
        metric(" CREDIT $", credit);
        needed = needed > credit ? needed - credit : 0;
    } else if (rule == CASH_REOPENING) {
        metric("REOPEN TILL $", mine->cash);
    } else {
        needed += SIM_CASH_RESERVE + mine->debt;
        metric("TILL ", mine->cash);
        if (mine->debt) {
            metric(" PAY DEBT ", mine->debt);
        } else {
            metric(" KEEP ", SIM_CASH_RESERVE);
            metric(" USE ", sim_investment_cash());
        }
        need_label = " NEED ";
    }
    if (needed > mine->cash) metric(need_label, needed - mine->cash);
}

static void cash_review(uint8_t id, bool research, uint8_t cost)
{
    uint8_t rule = cash_rule(id, research, cost);

    put("A REVIEW B BACK ");
    if (rule == CASH_ESSENTIAL) metric("CREDIT $", sim_credit_available());
    else if (rule == CASH_REOPENING) metric("REOPEN $", sim_state()->cash);
    else {
        metric("$", sim_investment_cash());
        put(" TO USE");
    }
}

static void cash_quote(uint8_t id, uint8_t cost)
{
    const SimState *mine = sim_state();
    uint8_t rule = cash_rule(id, false, cost);

    if (rule == CASH_REOPENING) {
        metric("REOPENING / TILL $", mine->cash);
    } else {
        metric("TILL $", mine->cash);
        if (rule == CASH_ORDINARY) {
            pad_to(14u);
            metric("SPENDABLE $", sim_investment_cash());
        } else if (mine->cash < cost) {
            metric(" + $", cost - mine->cash);
            put(" ON CREDIT");
        } else {
            metric(" / CREDIT LEFT $", sim_credit_available());
        }
    }
}

static const char *order_label(uint8_t id)
{
    switch (id) {
    case ORDER_INFO: return "INFO";
    case ORDER_BUILD: return "BUILD";
    case ORDER_REPAIR: return "REPAIR";
    case ORDER_SELL_DRILL: return "SELL DRILL";
    default: return building_labels[id];
    }
}

static const char *site_label(void)
{
    BuildingKind kind = world_building(ui.x, ui.y);
    if (kind == B_ARC_CAPACITOR) return "CAPACITOR";
    if (kind != B_NONE) return building_labels[kind];
    if (is_lift()) return "LIFT";
    if (is_truck()) return "TRUCK";
    if (world_shaft_frontier(ui.x, ui.y)) return "SHAFT TIP";
    if (world_tunnel_face(ui.x, ui.y)) return "DIG FACE";
    if (world_is_gallery_pad(ui.x, ui.y)) return world_is_lit(ui.x, ui.y) ? "GALLERY" : "DARK GALLERY";
    if (ui.y == WORLD_SURFACE_Y) return "SURFACE";
    return terrain_labels[world_terrain(ui.x, ui.y)];
}

static void site_position(void)
{
    metric("X ", ui.x);
    metric(" DEPTH ", ui.y);
}

static uint8_t option_count(void)
{
    switch (ui.interaction) {
    case MINE_INTERACTION_CONTEXT: return site_count;
    case MINE_INTERACTION_BUILD: return build_count;
    case MINE_INTERACTION_DISPATCH: return 3u;
    case MINE_INTERACTION_RESEARCH: return SIM_RESEARCH_COUNT;
    default: return 0;
    }
}

static uint8_t option_index(uint8_t row, uint8_t count)
{
    uint8_t first = 0;
    if (count > VISIBLE_OPTIONS && ui.selection >= VISIBLE_OPTIONS)
        first = ui.selection + 1u - VISIBLE_OPTIONS;
    return first + row - 1u;
}

static const Order *option_order(uint8_t index)
{
    static const Order dispatch = {0, 0, P_OK};
    static Order research;
    if (ui.interaction == MINE_INTERACTION_CONTEXT) return &site_orders[index];
    if (ui.interaction == MINE_INTERACTION_BUILD) return &build_orders[index];
    if (ui.interaction == MINE_INTERACTION_RESEARCH) {
        research.id = index;
        research.cost = sim_research_cost(index);
        research.reason = sim_research_reason(index);
        return &research;
    }
    return &dispatch;
}

static void option_line(uint8_t row, uint8_t count)
{
    const Order *order;
    const char *label;
    uint8_t index;

    if (!row) {
        switch (ui.interaction) {
        case MINE_INTERACTION_CONTEXT:
        case MINE_INTERACTION_BUILD:
            put(ui.interaction == MINE_INTERACTION_CONTEXT ? site_label() : "BUILD");
            pad_to(DETAIL_COLUMN);
            site_position();
            break;
        case MINE_INTERACTION_DISPATCH: put("MINE OFFICE"); break;
        default: put("RESEARCH"); break;
        }
    } else if (row == ui_menu_rows() - 1u) {
        order = option_order(ui.selection);
        if (order->reason == P_FUNDS)
            cash_denial(order->id, ui.interaction == MINE_INTERACTION_RESEARCH, order->cost);
        else if (order->reason != P_OK) put(denial(order->id, order->reason));
        else if (order->cost && order->id != ORDER_SELL_DRILL)
            cash_review(order->id, ui.interaction == MINE_INTERACTION_RESEARCH, order->cost);
        else put(order->cost ? "A REVIEW ORDER    B BACK" : "A OPEN    B BACK");
    } else {
        index = option_index(row, count);
        order = option_order(index);
        if (ui.interaction == MINE_INTERACTION_DISPATCH) label = dispatch_labels[index];
        else if (ui.interaction == MINE_INTERACTION_RESEARCH) {
            put(research_labels[index]);
            pad_to(12u);
            label = building_labels[research_unlocks[index]];
            if (order->reason == P_OCCUPIED) {
                put(label);
                pad_to(UI_MENU_WIDTH - 4u);
                put("DONE");
                return;
            }
        }
        else label = order_label(order->id);
        if (order->id == ORDER_SELL_DRILL && ui.interaction == MINE_INTERACTION_CONTEXT) {
            put(label);
            number(order->cost, NUMBER_CREDIT);
        } else if (order->cost) price_line(label, order->cost);
        else put(label);
    }
}

static void confirm_line(uint8_t row)
{
    uint8_t id, cost;
    const char *label;
    bool research = ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH;

    if (research) {
        id = ui.selection;
        cost = sim_research_cost(ui.selection);
        label = research_labels[ui.selection];
    } else {
        const Order *order = ui.interaction == MINE_INTERACTION_CONFIRM_BUILD ?
                             &build_orders[ui.selection] : &site_orders[ui.selection];
        id = order->id;
        cost = order->cost;
        label = order_label(id);
    }

    if (row == ui_menu_rows() - 1u) {
        if (ui.last_reason == P_FUNDS) {
            if (id == ORDER_REPAIR) cost = sim_repair_cost(ui.x, ui.y);
            cash_denial(id, research, cost);
        } else if (ui.last_reason != P_OK) {
            put(denial(id, ui.last_reason));
        } else if (research) {
            metric("A CONFIRM B BACK $", sim_investment_cash());
            put(" TO USE");
        } else {
            put("A CONFIRM    B CANCEL");
        }
        return;
    }
    if (id == ORDER_SELL_DRILL) {
        switch (row) {
        case 0: put("SELL DRILL?"); break;
        case 1: metric("PROCEEDS +$", cost); break;
        case 2: put("HALF INSTALLED VALUE"); break;
        }
        return;
    }
    switch (row) {
    case 0: put("PLACE ORDER?"); break;
    case 1:
        if (id == B_BOILER && ui.interaction == MINE_INTERACTION_CONFIRM_BUILD) {
            put(ui.y == WORLD_SURFACE_Y ? "SHELTERED BOILER " : "EXPOSED BOILER ");
            number(sim_boiler_rating(ui.y), NUMBER_PLAIN);
            put(" STEAM");
            number(cost, NUMBER_PRICE);
        } else {
            price_line(label, cost);
        }
        break;
    case 2:
        if (research) put(equipment_effects[id]);
        else cash_quote(id, cost);
        break;
    case 3:
        if (research) {
            put(research_effects[id]);
        } else {
            metric("TWO HIGH / DEPTH ", ui.y);
        }
        break;
    case 4:
        id = research_unlocks[id];
        put(building_labels[id]);
        price_line(" BASE", sim_build_cost(id));
        break;
    }
}

static void health(uint8_t hp, uint8_t maximum)
{
    metric("HP ", hp);
    metric("/", maximum);
}

static void boiler_info(const SimMachine *machine, uint8_t row)
{
    if (row == 2u) {
        put(machine->y == WORLD_SURFACE_Y ? "SURFACE / SHELTERED" : "GALLERY / EXPOSED");
    } else if (row == 3u) {
        health(machine->hp, machine->max_hp);
        pad_to(DETAIL_COLUMN);
        metric("STEAM ", sim_boiler_rating(machine->y));
    } else {
        const SimState *mine = sim_state();

        metric("COAL TICKS ", machine->timer);
        pad_to(DETAIL_COLUMN);
        if (!machine->hp) put("DISABLED");
        else if (!mine->steam_service) put("STEAM CUT");
        else if (machine->powered) put("FIRING");
        else if (!machine->timer && mine->demand > mine->power) put("NO COAL");
        else put("STANDBY");
    }
}

static uint8_t survey_floor(void)
{
    /* A visible ore tile is surveyed before looking for stock beneath the reticle. */
    return world_ore_remaining(ui.x, ui.y - 1u) ? ui.y - 1u : ui.y;
}

static void mineral_line(uint8_t row, uint8_t floor, Terrain kind, const SimMachine *machine)
{
    switch (row) {
    case 0: put(machine ? site_label() : "ORE SURVEY"); break;
    case 1:
        metric("X ", ui.x);
        metric(machine ? " D" : "  DRILL ROW ", floor);
        if (machine) {
            put(" ");
            health(machine->hp, machine->max_hp);
            metric(" L", machine->ore);
            put(machine->powered ? " STEAM ON" : " STEAM OFF");
        }
        break;
    case 2: put(terrain_labels[kind]); break;
    case 3: {
        uint8_t tier = world_ore_tier(ui.x, floor);
        metric("GRADE ", tier);
        metric(" ", world_ore_remaining(ui.x, floor));
        metric(" LEFT $", sim_ore_price(tier));
        put("/ORE");
        break;
    }
    case 4:
        if (kind == TERRAIN_ORE_CLEAVABLE) {
            metric("HEAVY: ", MINE_CLEAVABLE_HEAVY_QUANTITY);
            put(" ORE PER CUT");
        } else if (kind == TERRAIN_ORE_FOXFIRE) {
            metric("+", MINE_FOXFIRE_STOCK_BONUS);
            metric(" STOCK / +", MINE_FOXFIRE_EXTRA_TICKS);
            put(" TICKS");
        } else {
            put(kind == TERRAIN_ORE1 ? "DRILL OR HEAVY DRILL" : "NEEDS HEAVY DRILL");
        }
        break;
    }
}

static void inspect_line(uint8_t row)
{
    const SimState *mine = sim_state();
    const SimMachine *machine = sim_machine_at(ui.x, ui.y);
    uint8_t floor = survey_floor();
    Terrain kind = world_ore_kind(ui.x, floor);

    if (row == ui_menu_rows() - 1u) {
        put("B BACK");
        return;
    }
    if (machine && (machine->kind == B_DRILL || machine->kind == B_HEAVY_DRILL) &&
        !world_ore_remaining(ui.x, ui.y)) {
        if (row == 2u) {
            put("SEAM DEPLETED");
            return;
        }
        if (row == 4u) {
            put(sim_retire_drill_reason(ui.x, ui.y) == P_FREIGHT_PENDING ?
                "WAIT FOR ORE HAULAGE" : "SELL DRILL IN SITE ORDERS");
            return;
        }
    }
    if (kind != TERRAIN_ROCK &&
        (!machine || machine->kind == B_DRILL || machine->kind == B_HEAVY_DRILL)) {
        mineral_line(row, floor, kind, machine);
        return;
    }
    if (machine && machine->kind == B_BOILER && row >= 2u) {
        boiler_info(machine, row);
        return;
    }
    switch (row) {
    case 0: put(site_label()); break;
    case 1: site_position(); break;
    case 2: put(terrain_labels[world_terrain(ui.x, ui.y)]); break;
    case 3:
        if (machine) health(machine->hp, machine->max_hp);
        else if (is_lift()) health(mine->lift.hp, mine->lift.max_hp);
        else if (is_truck()) metric("ORE LOAD ", mine->truck_load);
        else if (world_building(ui.x, ui.y) == B_ARC_CAPACITOR) put("PART OF ARC TURRET");
        else if (world_is_gallery_pad(ui.x, ui.y)) put(world_is_lit(ui.x, ui.y) ? "LIT GALLERY" : "NEEDS A LAMP");
        break;
    case 4:
        if (machine) {
            metric("LOAD ", machine->ore);
            pad_to(DETAIL_COLUMN);
            put(machine->powered ? "STEAM ON" : "STEAM OFF");
        } else {
            metric("ORE LOAD ", mine->lift.load);
        }
        break;
    }
}

static uint8_t hostile_count(const SimState *mine)
{
    uint8_t live = 0;
    uint8_t i;
    for (i = 0; i < SIM_ENEMY_CAPACITY; ++i)
        if (mine->enemies[i].kind != SIM_THREAT_NONE) ++live;
    return live;
}

static void status_line(uint8_t row)
{
    const SimState *mine = sim_state();
    if (!row) {
        put(ui.selection ? "ACCOUNTS" : "MINE STATUS");
        if (ui.selection) metric("  TILL $", mine->cash);
        pad_to(UI_MENU_WIDTH - 3u);
        put(ui.selection ? "2/2" : "1/2");
    } else if (row == 5u) {
        put("L/R PAGE    B BACK");
    } else if (!ui.selection) {
        switch (row) {
        case 1:
            metric("CASH $", mine->cash);
            pad_to(DETAIL_COLUMN);
            metric("FUEL ", mine->fuel);
            break;
        case 2:
            metric("STEAM ", mine->power);
            metric("/", mine->demand);
            pad_to(DETAIL_COLUMN);
            put(mine->crew ? "CREW ON" : "CREW OFF");
            break;
        case 3:
            metric("WAVE ", mine->wave);
            pad_to(DETAIL_COLUMN);
            metric("HOSTILES ", hostile_count(mine));
            break;
        case 4:
            metric("LIFT LOAD ", mine->lift.load);
            pad_to(DETAIL_COLUMN);
            metric("TRUCK LOAD ", mine->truck_load);
            break;
        }
    } else {
        switch (row) {
        case 1:
            metric("ORE SOLD ", mine->sold);
            pad_to(DETAIL_COLUMN - 1u);
            metric("SALVAGE $", mine->salvage);
            break;
        case 2:
            metric("ORE SALES $", mine->revenue);
            pad_to(DETAIL_COLUMN);
            metric("WAGES $", mine->wages_paid);
            break;
        case 3:
            metric("COAL PAID $", mine->fuel_paid);
            pad_to(DETAIL_COLUMN);
            metric("ORDERS $", mine->spent);
            break;
        case 4:
            metric("DEBT $", mine->debt);
            metric(" KEEP $", SIM_CASH_RESERVE);
            metric(" SPEND $", sim_investment_cash());
            break;
        }
    }
}

uint8_t ui_menu_rows(void) MINE_BANKED
{
    uint8_t count;

    if (ui.mode == MINE_MODE_PAUSED || ui.mode == MINE_MODE_CODEX) return UI_MENU_MAX_ROWS;
    if (ui.mode == MINE_MODE_SEED_EDITOR) return UI_MENU_MAX_ROWS;
    if (ui.mode == MINE_MODE_RESTART_CONFIRM) return 4u;
    count = option_count();
    if (count) return count > VISIBLE_OPTIONS ? UI_MENU_MAX_ROWS : count + 2u;
    switch (ui.interaction) {
    case MINE_INTERACTION_INSPECT:
        if (is_lift() || sim_machine_at(ui.x, ui.y)) return UI_MENU_MAX_ROWS;
        if (world_ore_remaining(ui.x, survey_floor())) return UI_MENU_MAX_ROWS;
        if (is_truck() || world_building(ui.x, ui.y) == B_ARC_CAPACITOR || world_is_gallery_pad(ui.x, ui.y)) return 5u;
        return 4u;
    case MINE_INTERACTION_STATUS:
        return UI_MENU_MAX_ROWS;
    case MINE_INTERACTION_CONFIRM_SITE:
        return ui_build_kind() == B_TUNNEL ? 5u : 4u;
    case MINE_INTERACTION_CONFIRM_RESEARCH:
        return UI_MENU_MAX_ROWS;
    case MINE_INTERACTION_CONFIRM_BUILD:
    case MINE_INTERACTION_CONFIRM_REPAIR:
        return 4u;
    default: return 0;
    }
}

uint8_t ui_menu_style(uint8_t row) MINE_BANKED
{
    uint8_t rows = ui_menu_rows();
    uint8_t count, style = 0;

    if (row >= rows) return 0;
    if (!row) return UI_ROW_TITLE;
    if (row == rows - 1u) {
        count = option_count();
        if (ui.mode == MINE_MODE_ACTIVE &&
            (ui.last_reason != P_OK || (count && option_order(ui.selection)->reason != P_OK)))
            return UI_ROW_GUIDE | UI_ROW_DENIED;
        return UI_ROW_GUIDE;
    }
    if (ui.mode == MINE_MODE_PAUSED)
        return row == pause_selection + 1u ? UI_ROW_FOCUS : 0;
    if (ui.mode == MINE_MODE_SEED_EDITOR) return row == 1u ? UI_ROW_FOCUS : 0;
    if (ui.mode != MINE_MODE_ACTIVE) return 0;

    count = option_count();
    if (count) {
        uint8_t index = option_index(row, count);
        if (ui.selection == index) style |= UI_ROW_FOCUS;
        if (option_order(index)->reason != P_OK) style |= UI_ROW_DENIED;
        if (count > VISIBLE_OPTIONS) {
            style |= UI_ROW_SCROLL;
            if (row == 1u + ui.selection * (VISIBLE_OPTIONS - 1u) / (count - 1u))
                style |= UI_ROW_THUMB;
        }
    }
    return style;
}

uint8_t ui_menu_icon(uint8_t row) MINE_BANKED
{
    if (ui.mode != MINE_MODE_CODEX) return UI_ICON_NONE;
    if (row == 1u) return codex_pages[codex_page].upper_icon;
    if (row == 3u) return codex_pages[codex_page].lower_icon;
    return UI_ICON_NONE;
}

const char *ui_menu_line(uint8_t row) MINE_BANKED
{
    uint8_t count;
    text_length = 0;
    text[0] = '\0';
    if (row >= ui_menu_rows()) return text;
    count = option_count();

    if (ui.mode != MINE_MODE_ACTIVE) session_line(row);
    else if (count) option_line(row, count);
    else if (ui.interaction == MINE_INTERACTION_STATUS) status_line(row);
    else if (ui.interaction == MINE_INTERACTION_INSPECT) inspect_line(row);
    else confirm_line(row);
    return text;
}
