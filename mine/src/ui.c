#include "ui.h"

#include <string.h>

#include "book.h"
#include "game.h"
#include "minerals.h"
#include "sim.h"
#include "zoom_controls.h"
#ifdef MINE_CAMPAIGN
#include "controls.h"
#endif
#ifdef MINE_HOURS
#include "hours/field.h"
#include "hours/fuel.h"
#include "menu/cash.h"
#include "menu/warning.h"
#include "sim_internal.h"
#include "title.h"
#endif
#ifdef MINE_HOUSE
#include "house.h"
#ifdef MINE_CAMPAIGN
#include "campaign.h"
#endif
#endif

#define SCROLL_MAX (WORLD_H - UI_VIEW_ROWS)
#define RECOVERY_ROWS 3u
#define VISIBLE_OPTIONS (UI_MENU_MAX_ROWS - 2u)
#define DETAIL_COLUMN 17u

enum {
    ORDER_INFO = 32, ORDER_BUILD, ORDER_REPAIR, ORDER_SELL_DRILL, ORDER_HOUSE,
#ifdef MINE_HOURS
    ORDER_STAFF, ORDER_RELIEVE, ORDER_COAL, ORDER_INSPECT, ORDER_STUDY
#endif
};
enum { DISPATCH_STATUS, DISPATCH_TECH,
#ifdef MINE_HOURS
       DISPATCH_CREWS, DISPATCH_COSTS, DISPATCH_BUNKER, DISPATCH_KEYS,
#endif
       DISPATCH_SURFACE, DISPATCH_ZOOM,
#ifdef MINE_HOUSE
       DISPATCH_HOUSE,
#endif
       DISPATCH_COUNT };
enum { NUMBER_PLAIN, NUMBER_PRICE, NUMBER_CREDIT };
enum { CASH_ORDINARY, CASH_REOPENING, CASH_ESSENTIAL };
enum { PAUSE_RESUME, PAUSE_NEW_SHIFT, PAUSE_CODEX, PAUSE_COUNT };

typedef struct {
    uint8_t id, cost, reason;
} Order;

static const char *const building_labels[B_COUNT] = {
    "CLEAR PAD", "DRILL", "RAIL", "BOILER", "TURRET", "CRANE", "HEAVY DRILL",
    "ARC TURRET", "FAST CART", "ARMOUR LIFT", "SINK", "TUNNEL", "LAMP"
};
#ifndef MINE_HOURS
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
#endif
static const char *const terrain_labels[TERRAIN_COUNT] = {
    "AIR", "ROCK", "IRONSTONE", "COPPER ORE", "VIOLET ORE", "SHAFT", "SURFACE",
    "CLEAVABLE COPPER", "FOXFIRE"
#ifdef MINE_HOURS
    , "HARD ROCK", "AQUIFER", "CAVERN", "COAL SEAM"
#endif
};
#ifdef MINE_HOURS
static const char *const dispatch_labels[] = {
    "MINE STATUS", "PATENT BOOK", "CREW REGISTER", "[i] ORDER COSTS",
    "BUNKER REGISTER", "[i] FIELD CONTROLS", "RETURN TO LIFT"
};
static const uint8_t opening_dispatch[] = {
    DISPATCH_STATUS, DISPATCH_SURFACE, DISPATCH_ZOOM, DISPATCH_HOUSE
};
enum { OPENING_ZOOM = 2u, STATUS_PAGES = 3u, BUILD_NOTICE_TICKS = 6u, SALE_GLINT_TICKS = 8u };
enum { INSPECT_GROUND = 0xffu };
static const char vacant_build[] = "BUILT    NEEDS A HAND";
uint8_t ui_cash_warning;
static struct {
    uint16_t tick;
    uint8_t units, gross, paid, glint;
} first_load;
static uint16_t field_notice_tick;
#else
static const char *const dispatch_labels[] = { "ECONOMY", "RESEARCH", "SURFACE" };
#endif

MineUi ui;
static const char *notice;
static char text[UI_MENU_WIDTH + 1u];
static uint8_t text_length;
static uint8_t context_selection, pause_selection, seed_digit, recovery_notice;
static uint16_t draft_seed, seed_sequence;
#ifdef MINE_HOURS
/* Keep only identities until the player reviews an order. No field tick
 * runs under the palette, and the quote rechecks the price when signed. */
static uint8_t site_orders[10];
static Order site_quote;
#define site_id(index) site_orders[index]
#define site_review(index) (&site_quote)
#else
static Order site_orders[6];
#define site_id(index) site_orders[index].id
#define site_review(index) (&site_orders[index])
#endif
static Order build_orders[6];
static uint8_t site_count, build_count;

static void interaction(uint8_t event)
{
    ui.interaction = mine_fsm_next(MINE_FSM_INTERACTION, ui.interaction, event);
}

static void mode(uint8_t event)
{
    ui.mode = mine_fsm_next(MINE_FSM_MODE, ui.mode, event);
}

#ifdef MINE_HOURS
void ui_live_return(void) MINE_BANKED
{
    if (ui.mode == MINE_MODE_PAUSED) mode(MINE_MODE_RESUME);
    if (ui.mode != MINE_MODE_ACTIVE) return;
    ui.interaction = mine_fsm_initial(MINE_FSM_INTERACTION);
    ui.selection = ui_cash_warning = 0u;
    ui.last_reason = P_OK;
    notice = "";
}

void ui_mine_command(void) MINE_BANKED
{
    ui_live_return();
    if (ui.mode == MINE_MODE_ACTIVE) interaction(MINE_INTERACTION_OPEN_DISPATCH);
}
#endif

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
    zoom_focus_surface(ui.x, ui.y);
}

#ifdef MINE_CAMPAIGN
void ui_find_lift(void) MINE_BANKED
{
#ifdef MINE_HOURS
    ui_cash_warning = PIT_WARNING_NONE;
    ui.interaction = mine_fsm_initial(MINE_FSM_INTERACTION);
    ui.selection = 0;
    ui.last_reason = P_OK;
    recovery_notice = 0;
    notice = "";
    first_load.glint = 0;
#endif
    focus_surface();
}
#ifdef MINE_HOURS
/* A link from a live inspection names the installed machine. The books
 * have already excluded travelling or remote orders. */
void ui_find_station(uint8_t station) MINE_BANKED
{
    ui_find_lift();
    if (station>=mine_sim.machine_count) return;
    const SimMachine *m=&mine_sim.machines[station];
    ui.x=m->x;
    ui.y=m->y;
    if (mine_zoom_request.scale==MINE_ZOOM_3X) zoom_focus_surface(ui.x,ui.y);
    else {
        update_scroll(zoom_overview_row(ui.y,0));
        zoom_follow(ui.x,ui.y,ui.scroll);
    }
}
#endif
#endif

void ui_title_init(void) MINE_BANKED
{
    memset(&ui, 0, sizeof ui);
#ifdef MINE_CAMPAIGN
    /* This absolute record is outside the C startup zero-fill. */
    house.page = H_FIELD;
#endif
    ui.mode = mine_fsm_initial(MINE_FSM_MODE);
    notice = "";
    recovery_notice = 0;
#ifdef MINE_HOURS
    ui_cash_warning = PIT_WARNING_NONE;
    first_load.units = first_load.glint = 0;
#endif
    zoom_title();
    mode(MINE_MODE_SHOW_TITLE);
}

static void start_shift(void)
{
    ui.interaction = mine_fsm_initial(MINE_FSM_INTERACTION);
    ui.viewport = mine_fsm_initial(MINE_FSM_VIEWPORT);
    ui.scroll = 0;
    ui.selection = 0;
    ui.last_reason = P_OK;
    if (!ui.session) seed_sequence = sim_state()->seed;
    ++ui.session;
    notice = "";
    recovery_notice = 0;
#ifdef MINE_HOURS
    ui_cash_warning = PIT_WARNING_NONE;
    first_load.units = first_load.glint = 0;
#endif
    zoom_reset();
    focus_surface();
#ifdef MINE_HOUSE
    house_reset();
#endif
    mode(MINE_MODE_START);
}

void ui_init(void) MINE_BANKED
{
    ui.mode = mine_fsm_initial(MINE_FSM_MODE);
    start_shift();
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

    if (mine_zoom_request.scale == MINE_ZOOM_1X)
        update_scroll(zoom_overview_row(ui.y, ui.scroll));
    zoom_follow(ui.x, ui.y, ui.scroll);
}

static uint8_t move_selection(uint8_t selection, uint8_t pressed, uint8_t count)
{
    if (pressed & UI_UP) return selection ? selection - 1u : count - 1u;
    if ((pressed & UI_DOWN) && ++selection >= count) return 0;
    return selection;
}

#ifdef MINE_HOURS
static uint8_t menu_selection(uint8_t selection, uint8_t pressed, uint8_t count)
{
    if (pressed == UI_UP && selection) return selection - 1u;
    if (pressed == UI_DOWN && selection + 1u < count) return selection + 1u;
    return selection;
}
#else
#define menu_selection move_selection
#endif

static void title_input(uint8_t pressed)
{
    if (!(pressed & (UI_A | UI_START))) {
        ui.title_selection = move_selection(ui.title_selection, pressed, UI_TITLE_OPTIONS);
    } else if (ui.title_selection == UI_TITLE_NEW_GAME) {
#if defined(MINE_HOURS) && defined(MINE_BANKED_ROM)
        title_acknowledge();
#endif
        sim_init(MINE_DEFAULT_SEED);
        start_shift();
    } else {
#ifndef MINE_CAMPAIGN
        book_open();
#endif
        mode(MINE_MODE_OPEN_CODEX);
    }
}

static void pause_shift(void)
{
    pause_selection = PAUSE_RESUME;
#ifdef MINE_CAMPAIGN
    draft_seed = campaign_seed();
#endif
    mode(MINE_MODE_PAUSE);
}

static void pause_input(uint8_t pressed)
{
    if ((pressed & (UI_START | UI_B)) || ((pressed & UI_A) && pause_selection == PAUSE_RESUME)) {
        mode(MINE_MODE_RESUME);
    } else if ((pressed & UI_A) && pause_selection == PAUSE_NEW_SHIFT) {
#ifdef MINE_CAMPAIGN
        if (house.condition == WORKING) {
#ifdef MINE_HOURS
            if (hours_field_open(FIELD_GUIDE)) return;
#endif
            mode(MINE_MODE_RESUME);
            ui.interaction = mine_fsm_initial(MINE_FSM_INTERACTION);
            focus_surface();
            house_enter();
            house.return_page = H_CAMPAIGN;
            return;
        }
#endif
        uint16_t previous = seed_sequence;
        seed_sequence ^= sim_state()->tick;
        do {
            seed_sequence = (uint16_t)(seed_sequence * 25173u + 13849u);
        } while (seed_sequence == previous || seed_sequence == sim_state()->seed);
        draft_seed = seed_sequence;
        seed_digit = 0;
        mode(MINE_MODE_EDIT_SEED);
    } else if (pressed & UI_A) {
#ifdef MINE_HOURS
        if (hours_field_open(FIELD_LIBRARY)) return;
#endif
#ifndef MINE_CAMPAIGN
        book_open();
#endif
        mode(MINE_MODE_OPEN_CODEX);
    } else {
        pause_selection = move_selection(pause_selection, pressed, PAUSE_COUNT);
    }
}

static void codex_input(uint8_t pressed)
{
    if ((pressed & UI_START) && ui.mode == MINE_MODE_CODEX) mode(MINE_MODE_RESUME);
    else if (pressed & (UI_B | UI_START)) mode(MINE_MODE_BACK_CODEX);
#ifndef MINE_CAMPAIGN
    else book_input(pressed);
#endif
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
        start_shift();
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

static const Order *site_option(uint8_t index)
{
#ifdef MINE_HOURS
    add_order(&site_quote, site_orders[index]);
#endif
    return site_review(index);
}

static void append_site_order(uint8_t kind)
{
#ifdef MINE_HOURS
    site_orders[site_count++] = kind;
#else
    add_order(&site_orders[site_count++], kind);
#endif
}

static void site_order(uint8_t kind)
{
    /* Reserve the last slot for Info even if a site gains another action. */
    if (site_count < sizeof site_orders / sizeof site_orders[0] - 1u)
        append_site_order(kind);
}

#ifdef MINE_HOURS
static const SimMachine *selected_station(void)
{
    if (world_building(ui.x, ui.y) == B_ARC_CAPACITOR)
        return sim_machine_at(ui.x < SHAFT_X ? ui.x + 1u : ui.x - 1u, ui.y);
    return sim_machine_at(ui.x, ui.y);
}

static void site_services(const SimMachine *machine, bool plant)
{
    uint8_t staff = hours_field_station(machine);
    if (staff) site_order(staff == FIELD_STAFFED ? ORDER_RELIEVE : ORDER_STAFF);

    uint8_t kind = machine ? machine->kind : B_NONE;
    if (is_lift() || kind == B_BOILER || kind == B_DRILL || kind == B_HEAVY_DRILL ||
        world_terrain(ui.x, ui.y) == TERRAIN_ORE_COAL ||
        world_ore_kind(ui.x, ui.y) == TERRAIN_ORE_COAL)
        site_order(ORDER_COAL);
    if (plant) site_order(ORDER_INSPECT);
    if (is_lift()) site_order(ORDER_HOUSE);
}

static void site_studies(BuildingKind kind, BuildingKind rail)
{
    uint8_t link = FIELD_LINK_COUNT;
    if (is_lift()) link = FIELD_ARMOUR;
    else if (kind == B_DRILL || kind == B_HEAVY_DRILL) link = FIELD_EXTRACTION;
    else if (kind == B_TURRET || kind == B_ARC || kind == B_ARC_CAPACITOR) link = FIELD_GUNNERY;
    else if (kind == B_BOILER) link = FIELD_BOILERS;
    if (link != FIELD_LINK_COUNT) site_order(ORDER_STUDY + link - FIELD_HAULAGE);
    if (rail) site_order(ORDER_STUDY);
}
#endif

static void site_palette(void)
{
    BuildingKind kind = world_building(ui.x, ui.y);
    BuildingKind rail = world_rail_kind(ui.x, ui.y);
    const SimMachine *machine = sim_machine_at(ui.x, ui.y);
    bool gallery = world_is_gallery_pad(ui.x, ui.y);
    bool unlit = gallery && !world_is_lit(ui.x, ui.y);

    site_count = 0;
    build_count = 0;
#ifdef MINE_HOURS
    bool working = house.condition == WORKING;
    bool plant = machine || is_lift() || kind == B_ARC_CAPACITOR;
    if (working) site_services(kind == B_ARC_CAPACITOR ? selected_station() : machine, plant);
#endif
    if (world_shaft_frontier(ui.x, ui.y)) {
        site_order(B_SINK);
    } else if (world_tunnel_face(ui.x, ui.y)) {
        site_order(B_TUNNEL);
    } else {
        if ((machine && machine->hp < machine->max_hp) ||
            (is_lift() && sim_state()->lift.hp < sim_state()->lift.max_hp))
            site_order(ORDER_REPAIR);
#ifdef MINE_HOURS
        if (working) site_studies(kind, rail);
#endif
#ifdef MINE_HOUSE
#ifdef MINE_HOURS
        if (is_lift() && !working) site_order(ORDER_HOUSE);
#else
        if (is_lift()) site_order(ORDER_HOUSE);
#endif
#endif
        if (unlit)
            site_order(B_LAMP);
        switch (kind) {
        case B_DRILL:
#ifdef MINE_HOURS
            if (working && !world_ore_remaining(ui.x, ui.y)) break;
#endif
            site_order(B_HEAVY_DRILL); break;
        case B_TURRET: site_order(B_ARC); break;
        case B_RAIL:
        case B_FAST_CART:
        case B_NONE:
            if (is_lift()) {
                site_order(B_ARMOURED_LIFT);
            } else {
                build_palette(gallery, unlit, rail);
            }
            break;
        default: break;
        }
        if (gallery && (rail == B_RAIL || (!rail && kind != B_NONE)))
            site_order(rail == B_RAIL ? B_FAST_CART : B_RAIL);
        if (gallery && kind != B_NONE && !unlit && !world_has_lamp(ui.x, ui.y))
            site_order(B_LAMP);
        if ((kind == B_DRILL || kind == B_HEAVY_DRILL) && !world_ore_remaining(ui.x, ui.y))
            site_order(ORDER_SELL_DRILL);
        if (build_count) site_order(ORDER_BUILD);
    }
#ifdef MINE_HOURS
    if (working && plant && !hours_creatures_at(ui.x, ui.y)) return;
#endif
    append_site_order(ORDER_INFO);
}

#ifdef MINE_HOURS
void ui_refresh_context(void) MINE_BANKED
{
    bool building = ui.interaction == MINE_INTERACTION_BUILD;
    if (ui.mode != MINE_MODE_ACTIVE || (!building && ui.interaction != MINE_INTERACTION_CONTEXT)) {
        ui_live_return();
        return;
    }

    uint8_t kind = building ? build_orders[ui.selection].id : B_NONE;
    uint8_t target = building ? context_selection : ui.selection;
    uint8_t before = site_id(target);
    if (before == ORDER_RELIEVE) before = ORDER_STAFF;
    site_palette();
    for (uint8_t i = 0u; i < site_count; ++i) {
        uint8_t id = site_id(i);
        if (id == before || (before == ORDER_STAFF && id == ORDER_RELIEVE)) {
            target = i;
            break;
        }
    }
    if (target >= site_count) target = site_count - 1u;
    if (building && build_count) {
        context_selection = target;
        for (uint8_t i = 0u; i < build_count; ++i) {
            if (build_orders[i].id == kind) {
                ui.selection = i;
                break;
            }
        }
        if (ui.selection >= build_count) ui.selection = build_count - 1u;
    } else {
        if (building) interaction(MINE_INTERACTION_BACK);
        ui.selection = target;
    }
    ui.last_reason = P_OK;
}
#endif

static void request_confirmation(uint8_t event, uint8_t reason)
{
    ui.last_reason = reason;
    interaction(reason == P_OK ? event : MINE_INTERACTION_REFUSE);
}

#ifdef MINE_HOURS
static void open_field_register(uint8_t link);

static bool locked_fitting(const Order *order)
{
    return order->reason == P_LOCKED && house.condition == WORKING &&
           order->id >= B_HEAVY_DRILL && order->id <= B_ARMOURED_LIFT;
}

static bool denied_order(const Order *order)
{
    return order->reason != P_OK && !locked_fitting(order);
}

static void review_order(uint8_t event, Order *order)
{
    add_order(order,order->id);
    if (locked_fitting(order)) {
        open_field_register(hours_field_study_link(order->id));
        return;
    }
    request_confirmation(event,order->reason);
    ui_cash_warning = order->reason == P_OK && order->id != ORDER_SELL_DRILL &&
        pit_warning_needed(order->cost) ? PIT_WARNING_CANCEL : PIT_WARNING_NONE;
}

static uint8_t target_at(uint8_t targets, uint8_t target)
{
    for (uint8_t slot = 0u; slot < SIM_ENEMY_CAPACITY; ++slot) {
        if ((targets & (1u << slot)) && --target == 0u) return slot;
    }
    return NONE;
}

static uint8_t picker_size(uint8_t targets)
{
    uint8_t count = 1u;
    while (targets) {
        ++count;
        targets &= targets - 1u;
    }
    return count;
}

static uint8_t inspect_targets(void)
{
    return house.condition == WORKING ? hours_creatures_at(ui.x, ui.y) : 0u;
}

static uint8_t open_creature(uint8_t slot)
{
    if (mine_zoom_switching) return 0u;
    if (hours_field_creature(slot)) return 1u;
    ui.last_reason = P_LOCKED;
    return 0u;
}

static bool single_creature(uint8_t targets)
{
    return picker_size(targets) == 2u && !sim_machine_at(ui.x, ui.y) &&
        !is_lift() && !is_truck() && world_building(ui.x, ui.y) == B_NONE;
}

static void open_inspection(void)
{
    uint8_t targets = inspect_targets();
    if (targets && single_creature(targets) && open_creature(target_at(targets, 1u))) return;
    interaction(MINE_INTERACTION_OPEN_INSPECT);
    if (house.condition != WORKING) return;
    ui.selection = targets ? 0u : INSPECT_GROUND;
}

#else
#define denied_order(order) ((order)->reason != P_OK)

static void review_order(uint8_t event, Order *order)
{
    request_confirmation(event,order->reason);
}
#endif

static void activate_context(void)
{
    Order *order = site_review(ui.selection);
#ifdef MINE_HOURS
    order->id = site_id(ui.selection);
#endif
    context_selection = ui.selection;
#ifdef MINE_HOURS
    if (order->id >= ORDER_STUDY) {
        open_field_register(FIELD_HAULAGE + order->id - ORDER_STUDY);
        return;
    }
#endif
    switch (order->id) {
#ifdef MINE_HOUSE
    case ORDER_HOUSE:
#ifdef MINE_HOURS
        if (house.condition == WORKING) {
            open_field_register(FIELD_CITY);
            break;
        }
#endif
        interaction(MINE_INTERACTION_BACK);
        house_enter();
        break;
#endif
#ifdef MINE_HOURS
    case ORDER_STAFF:
    case ORDER_RELIEVE:
        if (mine_zoom_switching || hours_field_post(selected_station())) break;
        ui.last_reason = P_LOCKED;
        break;
    case ORDER_COAL:
        open_field_register(FIELD_BUNKER);
        break;
    case ORDER_INSPECT:
        interaction(MINE_INTERACTION_OPEN_INSPECT);
        ui.selection = INSPECT_GROUND;
        break;
#endif
    case ORDER_INFO:
#ifdef MINE_HOURS
        open_inspection();
#else
        interaction(MINE_INTERACTION_OPEN_INSPECT);
#endif
        break;
    case ORDER_BUILD:
        interaction(MINE_INTERACTION_OPEN_BUILD);
        ui.selection = 0;
        break;
    case ORDER_REPAIR:
        review_order(MINE_INTERACTION_OPEN_REPAIR, order);
        break;
    default:
        review_order(MINE_INTERACTION_OPEN_SITE_ORDER, order);
        break;
    }
}

static uint8_t destination_scale(void)
{
    return mine_zoom_request.scale == MINE_ZOOM_3X ? MINE_ZOOM_1X : MINE_ZOOM_3X;
}

bool ui_zoom_fallback(uint8_t reason) MINE_BANKED
{
    if (!zoom_fallback(reason, ui.y)) return false;
    update_scroll(mine_zoom_request.y_tiles);
    recovery_notice = 1;
    return true;
}

static bool showing_zoom_recovery(void)
{
    return recovery_notice && ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_FIELD;
}

#ifdef MINE_CAMPAIGN
static uint8_t switch_lens(void)
{
    if (!zoom_request_scale(destination_scale(), ui.x, ui.y)) return 0;
    if (mine_zoom_request.scale == MINE_ZOOM_1X)
        update_scroll(mine_zoom_request.y_tiles);
    return 1;
}

#endif

#ifdef MINE_HOURS
static uint8_t dispatch_count(void)
{
    return house.condition == WORKING ? DISPATCH_COUNT : sizeof opening_dispatch;
}

static uint8_t dispatch_item(uint8_t selection)
{
    if (house.condition == WORKING) return selection;
    return selection < sizeof opening_dispatch ? opening_dispatch[selection] : DISPATCH_STATUS;
}

static void open_field_register(uint8_t link)
{
    if (mine_zoom_switching) return;
    if (!hours_field_open(link)) ui.last_reason = P_LOCKED;
}

void ui_first_load(uint8_t units, uint8_t gross, uint8_t paid) MINE_BANKED
{
    if (!hours_field_home()) return;
    first_load.units = units;
    first_load.gross = gross;
    first_load.paid = paid;
    first_load.tick = mine_sim.tick;
    first_load.glint = 1;
}

uint8_t ui_first_load_recent(void) MINE_BANKED
{
    if (first_load.glint && (uint16_t)(mine_sim.tick - first_load.tick) >= SALE_GLINT_TICKS)
        first_load.glint = 0;
    return first_load.glint;
}

static uint8_t has_first_load(void)
{
    return first_load.units && mine_sim.sold >= first_load.units && hours_field_home();
}

static uint8_t field_notice(void)
{
    if (ui.mode != MINE_MODE_ACTIVE || ui.interaction != MINE_INTERACTION_FIELD) return 0;
    return notice == vacant_build &&
           (uint16_t)(mine_sim.tick - field_notice_tick) < BUILD_NOTICE_TICKS;
}

static uint8_t field_note(const SimMachine *machine)
{
    if (machine && machine->kind == B_BOILER) return FIELD_FUEL_INFO;
    if (hours_field_station(machine) != FIELD_NO_STATION) return FIELD_STAFFER;
    if (!machine && (world_terrain(ui.x, ui.y) == TERRAIN_ORE_COAL ||
                     world_ore_kind(ui.x, ui.y) == TERRAIN_ORE_COAL))
        return FIELD_FUEL_INFO;
    return FIELD_LINK_COUNT;
}
#else
#define dispatch_count() DISPATCH_COUNT
#define dispatch_item(selection) (selection)
#endif

static void activate_dispatch(void)
{
    switch (dispatch_item(ui.selection)) {
#ifdef MINE_HOUSE
    case DISPATCH_HOUSE:
        interaction(MINE_INTERACTION_EXIT);
        house_enter();
        focus_surface();
        break;
#endif
    case DISPATCH_STATUS:
        interaction(MINE_INTERACTION_OPEN_STATUS);
        break;
    case DISPATCH_TECH:
#ifdef MINE_HOURS
        open_field_register(FIELD_PATENTS);
        break;
    case DISPATCH_CREWS:
        open_field_register(FIELD_CREWS);
        break;
    case DISPATCH_COSTS:
        open_field_register(FIELD_ORDER_COST);
        break;
    case DISPATCH_BUNKER:
        open_field_register(FIELD_BUNKER);
        break;
    case DISPATCH_KEYS:
        open_field_register(FIELD_KEYS);
#else
        interaction(MINE_INTERACTION_OPEN_RESEARCH);
        ui.selection = 0;
#endif
        break;
    case DISPATCH_SURFACE:
        if (mine_zoom_state == MINE_ZOOM_PENDING_FALLBACK) {
            zoom_reject();
            return;
        }
        interaction(MINE_INTERACTION_RETURN_SURFACE);
        focus_surface();
        notice = "AT SURFACE";
        break;
    case DISPATCH_ZOOM:
#ifdef MINE_CAMPAIGN
        if (switch_lens()) interaction(MINE_INTERACTION_SET_ZOOM);
#else
        if (zoom_request_scale(destination_scale(), ui.x, ui.y)) {
            if (mine_zoom_request.scale == MINE_ZOOM_1X)
                update_scroll(mine_zoom_request.y_tiles);
            interaction(MINE_INTERACTION_SET_ZOOM);
        }
#endif
        break;
    }
}

static void back(void)
{
    switch (ui.interaction) {
    case MINE_INTERACTION_FIELD: return;
    case MINE_INTERACTION_INSPECT:
#ifdef MINE_HOURS
        if (ui.selection == INSPECT_GROUND &&
            site_id(context_selection) == ORDER_INFO && inspect_targets()) {
            ui.selection = 0u;
            return;
        }
#endif
        /* Return focus to the Info choice in the site palette. */
    case MINE_INTERACTION_BUILD:
        ui.selection = context_selection;
        break;
    case MINE_INTERACTION_STATUS:
        ui.selection = DISPATCH_STATUS;
        break;
#ifndef MINE_HOURS
    case MINE_INTERACTION_RESEARCH:
        ui.selection = DISPATCH_TECH;
        break;
#endif
    default: break;
    }
    interaction(MINE_INTERACTION_BACK);
}

uint8_t ui_build_kind(void) MINE_BANKED
{
    if (ui.interaction == MINE_INTERACTION_BUILD || ui.interaction == MINE_INTERACTION_CONFIRM_BUILD)
        return build_orders[ui.selection].id;
    if ((ui.interaction == MINE_INTERACTION_CONTEXT || ui.interaction == MINE_INTERACTION_CONFIRM_SITE) &&
        site_id(ui.selection) < B_COUNT)
        return site_id(ui.selection);
    return B_NONE;
}

static void commit(void)
{
    const char *success;
    uint8_t reason, kind;

#ifdef MINE_HOURS
    Order *order = ui.interaction == MINE_INTERACTION_CONFIRM_BUILD ?
        &build_orders[ui.selection] : site_review(ui.selection);
    if (order->id != ORDER_SELL_DRILL) {
        uint8_t price = order->cost;
        add_order(order,order->id);
        if (order->reason != P_OK) {
            ui_cash_warning = PIT_WARNING_NONE;
            ui.last_reason = order->reason;
            interaction(MINE_INTERACTION_REFUSE);
            return;
        }
        uint8_t risk = pit_warning_needed(order->cost);
        if (price != order->cost || (risk && ui_cash_warning != PIT_WARNING_SPEND)) {
            ui_cash_warning = risk ? PIT_WARNING_CANCEL : PIT_WARNING_NONE;
            return;
        }
    }
    ui_cash_warning = PIT_WARNING_NONE;
#endif

    switch (ui.interaction) {
    case MINE_INTERACTION_CONFIRM_SITE:
        if (site_id(ui.selection) == ORDER_SELL_DRILL) {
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
#ifdef MINE_HOURS
        if (reason == P_OK && house.condition == WORKING &&
            (kind == B_DRILL || kind == B_HEAVY_DRILL || kind == B_TURRET || kind == B_ARC) &&
            hours_field_station(sim_machine_at(ui.x, ui.y)) == FIELD_MISSING) {
            success = vacant_build;
            field_notice_tick = mine_sim.tick;
        }
#endif
        break;
#ifndef MINE_HOURS
    case MINE_INTERACTION_CONFIRM_RESEARCH:
        reason = sim_research(ui.selection);
        success = "RESEARCH COMPLETE";
        break;
#endif
    default:
        reason = sim_repair(ui.x, ui.y);
#ifdef MINE_CAMPAIGN
        success = "FIXED  B HOUSE";
#else
        success = "REPAIRED";
#endif
        break;
    }
    ui.last_reason = reason;
    interaction(reason == P_OK ? MINE_INTERACTION_SUCCESS : MINE_INTERACTION_REFUSE);
    if (reason == P_OK) notice = success;
}

#ifdef MINE_HOURS
static uint8_t single_order_button(uint8_t pressed)
{
#ifdef MINE_BANKED_ROM
    return pressed == mine_pad_sample ? pressed : 0u;
#else
    return pressed;
#endif
}

static uint8_t warning_input(uint8_t pressed)
{
    if (pressed & (UI_B | UI_START | UI_SELECT)) {
        ui_cash_warning = PIT_WARNING_NONE;
        back();
        return pressed & UI_B;
    }
    switch (single_order_button(pressed)) {
    case UI_UP:
        ui_cash_warning = PIT_WARNING_CANCEL;
        break;
    case UI_DOWN:
        ui_cash_warning = PIT_WARNING_SPEND;
        break;
    case UI_A:
        if (ui_cash_warning == PIT_WARNING_SPEND) commit();
        else {
            ui_cash_warning = PIT_WARNING_NONE;
            back();
        }
        break;
    }
    return 1u;
}
#endif

static void active_input(uint8_t pressed)
{
    if (pressed & UI_START) {
        pause_shift();
        return;
    }
    ui.last_reason = P_OK;
    if (pressed & UI_B) {
#ifdef MINE_CAMPAIGN
        if (ui.interaction == MINE_INTERACTION_FIELD && !mine_zoom_switching) {
#ifdef MINE_HOURS
            if (hours_field_open(FIELD_BOOKS)) return;
#endif
            focus_surface();
            house_enter();
            return;
        }
#endif
        back();
        return;
    }
    if (pressed & UI_SELECT) {
        if (ui.interaction == MINE_INTERACTION_DISPATCH) {
            interaction(MINE_INTERACTION_EXIT);
        } else {
            if (ui.interaction == MINE_INTERACTION_STATUS) ui.selection = DISPATCH_STATUS;
#ifdef MINE_HOURS
            else ui.selection = house.condition == WORKING ? DISPATCH_STATUS : OPENING_ZOOM;
#else
            else if (ui.interaction == MINE_INTERACTION_RESEARCH ||
                     ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH) ui.selection = DISPATCH_TECH;
#ifdef MINE_CAMPAIGN
            else ui.selection = DISPATCH_ZOOM;
#else
            else ui.selection = DISPATCH_STATUS;
#endif
#endif
            interaction(MINE_INTERACTION_OPEN_DISPATCH);
        }
        return;
    }

    switch (ui.interaction) {
    case MINE_INTERACTION_FIELD:
        if (pressed & UI_A) {
            if (mine_zoom_switching) {
                zoom_reject();
                break;
            }
            site_palette();
            ui.selection = 0;
            interaction(MINE_INTERACTION_OPEN_CONTEXT);
        } else if (mine_zoom_state == MINE_ZOOM_PENDING_FALLBACK) {
            zoom_reject();
        } else {
            move_cursor(pressed);
        }
        break;
    case MINE_INTERACTION_CONTEXT:
        if (pressed & UI_A) activate_context();
        else ui.selection = menu_selection(ui.selection, pressed, site_count);
        break;
    case MINE_INTERACTION_DISPATCH:
        if (pressed & UI_A) activate_dispatch();
        /* Preserve the existing one-press route from Economy to Surface. */
#ifndef MINE_CAMPAIGN
        else if (ui.selection == DISPATCH_STATUS && (pressed & UI_UP)) ui.selection = DISPATCH_SURFACE;
#endif
        else ui.selection = menu_selection(ui.selection, pressed, dispatch_count());
        break;
    case MINE_INTERACTION_BUILD:
        if (pressed & UI_A)
            review_order(MINE_INTERACTION_OPEN_CONFIRM, &build_orders[ui.selection]);
        else ui.selection = menu_selection(ui.selection, pressed, build_count);
        break;
#ifndef MINE_HOURS
    case MINE_INTERACTION_RESEARCH:
        if (pressed & UI_A)
            request_confirmation(MINE_INTERACTION_OPEN_CONFIRM, sim_research_reason(ui.selection));
        else ui.selection = move_selection(ui.selection, pressed, SIM_RESEARCH_COUNT);
        break;
#else
    case MINE_INTERACTION_INSPECT:
    {
        uint8_t targets = ui.selection == INSPECT_GROUND ? 0u : inspect_targets();
        if (targets) {
            if (!(pressed & UI_A))
                ui.selection = menu_selection(ui.selection, pressed, picker_size(targets));
            else if (ui.selection)
                open_creature(target_at(targets, ui.selection));
            else ui.selection = INSPECT_GROUND;
        } else if (house.condition == WORKING && (pressed & UI_A)) {
            const SimMachine *machine = sim_machine_at(ui.x, ui.y);
            if (hours_field_station(machine) == FIELD_MISSING) {
                if (!mine_zoom_switching && !hours_field_post(machine))
                    ui.last_reason = P_LOCKED;
            } else {
                uint8_t link = field_note(machine);
                if (link < FIELD_LINK_COUNT) open_field_register(link);
            }
        }
        break;
    }
#endif
    case MINE_INTERACTION_STATUS:
#ifdef MINE_HOURS
        if ((pressed & UI_A) && house.condition == WORKING) {
            static const uint8_t notes[] = {FIELD_STAFFER, FIELD_ORDER_COST, FIELD_FUEL_INFO};
            if (ui.selection < STATUS_PAGES) open_field_register(notes[ui.selection]);
        } else if ((pressed & UI_LEFT) && ui.selection) {
            --ui.selection;
        } else if ((pressed & UI_RIGHT) && ui.selection + 1u < STATUS_PAGES + has_first_load()) {
            ++ui.selection;
        }
#else
        if (pressed & UI_LEFT) ui.selection ^= 1u;
        if (pressed & UI_RIGHT) ui.selection ^= 1u;
#endif
        break;
    case MINE_INTERACTION_CONFIRM_SITE:
    case MINE_INTERACTION_CONFIRM_BUILD:
#ifndef MINE_HOURS
    case MINE_INTERACTION_CONFIRM_RESEARCH:
#endif
    case MINE_INTERACTION_CONFIRM_REPAIR:
#ifdef MINE_HOURS
        if (single_order_button(pressed) == UI_A) commit();
#else
        if (pressed & UI_A) commit();
#endif
        break;
    default:
        break;
    }
}

void ui_input(uint8_t pressed) MINE_BANKED
{
    if (!pressed) return;
#ifdef MINE_CAMPAIGN
    if ((pressed & LENS_KEYS) == LENS_KEYS && ui.mode < MINE_MODE_CODEX) {
#ifdef MINE_HOURS
        if (ui_cash_warning) ui_cash_warning = PIT_WARNING_CANCEL;
#endif
        /* Keep any open quote, cursor or pause choice. Only the lens
         * changes. In particular neither face button reaches commit(). */
        if (!mine_zoom_switching && switch_lens()) recovery_notice = 0;
        return;
    }
#endif
    if (showing_zoom_recovery() && mine_zoom_state == MINE_ZOOM_OVERVIEW)
        recovery_notice = 0;
    notice = "";
#ifdef MINE_HOURS
    if ((pressed & (UI_SELECT | UI_START)) &&
        (ui.mode == MINE_MODE_ACTIVE || ui.mode == MINE_MODE_PAUSED)) {
        if (mine_zoom_switching) return;
        uint8_t key = single_order_button(pressed);
        if (key != UI_SELECT && key != UI_START) return;
        if (house.condition == WORKING) {
            if (hours_field_open(key == UI_SELECT ? FIELD_CORE : FIELD_GUIDE)) {
                if (ui_cash_warning) ui_cash_warning = PIT_WARNING_CANCEL;
                return;
            }
        } else if (house.page == H_FIELD) {
            uint8_t opened = hours_opening_shortcut(key);
            if (opened) {
                if (ui_cash_warning) ui_cash_warning = PIT_WARNING_CANCEL;
                if (opened == 2u) {
                    house_enter();
                    house.page = H_BOOK;
                }
                return;
            }
        }
    }
    if (ui.mode == MINE_MODE_ACTIVE && ui_cash_warning && warning_input(pressed)) return;
#endif
    if (ui.mode == MINE_MODE_TITLE) title_input(pressed);
    else if (ui.mode == MINE_MODE_PAUSED) pause_input(pressed);
    else if (ui.mode == MINE_MODE_CODEX || ui.mode == MINE_MODE_TITLE_CODEX) codex_input(pressed);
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

static void session_line(uint8_t row)
{
    if (ui.mode == MINE_MODE_PAUSED) {
        switch (row) {
        case 0: put("SHIFT PAUSED"); break;
        case 1: put("RESUME"); break;
#ifdef MINE_CAMPAIGN
        case 2: put(house.condition == WORKING ? "HOUSE JOURNAL" : "NEW DEED"); break;
#else
        case 2: put("NEW SHIFT"); break;
#endif
        case 3:
#ifdef MINE_HOURS
            if (house.condition == WORKING) { put("ILLUSTRATED CODEX"); break; }
#endif
            put("INFO / CODEX"); break;
#ifdef MINE_CAMPAIGN
        case 4: seed_line(house.condition == WORKING ? draft_seed : sim_state()->seed); break;
#else
        case 4: seed_line(sim_state()->seed); break;
#endif
        case 5:
#ifdef MINE_HOURS
            if (house.condition == WORKING) { put("A CHOOSE B RESUME SELECT CORE"); break; }
#endif
            put("A CHOOSE    B RESUME"); break;
        }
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
#ifdef MINE_CAMPAIGN
        case 2: put("UNSAVED HOUSE WILL BE LOST"); break;
#else
        case 2: put("CURRENT MINE WILL BE LOST"); break;
#endif
        case 3: put("A START    B BACK"); break;
        }
    }
}

static const char *denial(uint8_t id, uint8_t reason)
{
    if (reason == P_LOCKED) {
#ifdef MINE_HOURS
        switch (id) {
        case B_HEAVY_DRILL: return "EXTRACTION IN PATENT BOOK";
        case B_ARC: return "GUNNERY IN PATENT BOOK";
        case B_FAST_CART: return "HAULAGE IN PATENT BOOK";
        case B_ARMOURED_LIFT: return "ARMOUR IN PATENT BOOK";
        default: return "GRANT IN PATENT BOOK";
        }
#else
        switch (id) {
        case B_HEAVY_DRILL: case SIM_GUNNERY: return "NEEDS EXTRACTION RESEARCH";
        case B_ARC: return "NEEDS GUNNERY RESEARCH";
        case B_FAST_CART: case SIM_ARMOUR: return "NEEDS HAULAGE RESEARCH";
        case B_ARMOURED_LIFT: return "NEEDS ARMOUR RESEARCH";
        default: return "RESEARCH FIRST";
        }
#endif
    }
    if (id >= ORDER_INFO) {
        if (reason == P_OCCUPIED) return "NO DAMAGE";
        if (reason == P_KIND) return "NO EQUIPMENT";
    }
#ifndef MINE_HOURS
    else if (id < SIM_RESEARCH_COUNT && reason == P_OCCUPIED &&
               (ui.interaction == MINE_INTERACTION_RESEARCH ||
                ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH)) {
        return "ALREADY KNOWN";
    }
#endif
    if (reason == P_TIER) return "NEEDS HEAVY DRILL";
    if (reason == P_ROUTE) return "NEEDS ROUTE TO SHAFT";
    return world_reason_text(reason);
}

#ifdef MINE_HOURS
static void cash_denial(uint8_t id, bool research, uint8_t cost)
{
    uint8_t flags = PIT_ORDER_DENIED;
    if (id == ORDER_REPAIR && sim_repair_uses_credit(ui.x, ui.y))
        flags |= PIT_ORDER_CREDIT;
    if (house.drum && (id == B_ARMOURED_LIFT || (id == ORDER_REPAIR && is_lift())))
        flags |= PIT_ORDER_DRUM;
    pit_order_cash_line(text,cost,flags);
    (void)research;
}

static void cash_review(uint8_t id, bool research, uint8_t cost)
{
    put("A REVIEW PRICE    B BACK");
    (void)id;
    (void)research;
    (void)cost;
}

static void cash_quote(uint8_t id, uint8_t cost)
{
    pit_order_cash_line(text,cost,0u);
    (void)id;
}
#else
static uint8_t cash_rule(uint8_t id, bool research, uint8_t cost)
{
    if (!research) {
        if (id == ORDER_REPAIR && sim_repair_uses_credit(ui.x, ui.y)) return CASH_ESSENTIAL;
#ifdef MINE_HOUSE
        if (id == ORDER_REPAIR && is_lift()) return CASH_REOPENING;
#endif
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
#ifdef MINE_CAMPAIGN
        if (house.drum && id == ORDER_REPAIR) {
            put("RIDE FOR CREDIT  B BACK");
            return;
        }
#endif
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
#endif

static const char *order_label(uint8_t id)
{
#ifdef MINE_HOURS
    static const char *const services[] = {
        "STAFF THIS POST", "RELIEVE THIS POST", "MINE COAL ORDERS", "INSPECT",
        "STUDY HAULAGE", "STUDY EXTRACTION", "STUDY ARMOUR", "STUDY GUNNERY",
        "STUDY BOILERS"
    };
    if (id >= ORDER_STAFF) return services[id - ORDER_STAFF];
#endif
    switch (id) {
    case ORDER_INFO: return "INFO";
    case ORDER_BUILD: return "BUILD";
    case ORDER_REPAIR: return "REPAIR";
    case ORDER_SELL_DRILL: return "SELL DRILL";
#ifdef MINE_HOUSE
    case ORDER_HOUSE:
#ifdef MINE_HOURS
        if (house.condition == WORKING) return "CITY MAP";
#endif
        return "HOUSE AND TOWN";
#endif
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
    case MINE_INTERACTION_DISPATCH: return dispatch_count();
#ifdef MINE_HOURS
    case MINE_INTERACTION_INSPECT:
        if (ui.selection != INSPECT_GROUND) {
            uint8_t targets = inspect_targets();
            if (targets) return picker_size(targets);
        }
        return 0u;
#endif
#ifndef MINE_HOURS
    case MINE_INTERACTION_RESEARCH: return SIM_RESEARCH_COUNT;
#endif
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
    if (ui.interaction == MINE_INTERACTION_CONTEXT) return site_option(index);
    if (ui.interaction == MINE_INTERACTION_BUILD) return &build_orders[index];
#ifndef MINE_HOURS
    if (ui.interaction == MINE_INTERACTION_RESEARCH) {
        static Order research;
        research.id = index;
        research.cost = sim_research_cost(index);
        research.reason = sim_research_reason(index);
        return &research;
    }
#endif
    return &dispatch;
}

#ifdef MINE_HOURS
static const char *station_work(const SimMachine *machine);
#endif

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
#ifdef MINE_HOURS
        case MINE_INTERACTION_INSPECT: put("INSPECT TARGET"); break;
        default: put("MINE COMMAND"); break;
#else
        case MINE_INTERACTION_DISPATCH: put("MINE OFFICE"); break;
        default: put("RESEARCH"); break;
#endif
        }
    } else if (row == ui_menu_rows() - 1u) {
        order = option_order(ui.selection);
#ifdef MINE_HOURS
        if (ui.interaction == MINE_INTERACTION_DISPATCH) {
            if (ui.last_reason != P_OK) put("AVAILABLE AT A WORKING MINE");
            else if (house.condition == WORKING)
                put(dispatch_item(ui.selection) == DISPATCH_ZOOM ?
                    "A SWITCH B BACK SELECT CORE" : "A OPEN B BACK SELECT CORE");
            else if (dispatch_item(ui.selection) == DISPATCH_ZOOM) put("U/D PICK  A SWITCH  B BACK");
            else put("U/D PICK  A OPEN  B BACK");
        } else if (ui.interaction == MINE_INTERACTION_INSPECT) {
            put(ui.selection ? "A READ CARD  B BACK" : "A OPEN B BACK SELECT CORE");
        } else if (locked_fitting(order)) {
            metric("A PATENT  FIT +$", order->cost);
            put("  B BACK");
        } else if (ui.interaction == MINE_INTERACTION_CONTEXT && order->id == ORDER_INFO) {
            uint8_t targets = inspect_targets();
            put(!targets ? "A INSPECT  B BACK" : single_creature(targets) ?
                "A READ CARD  B BACK" : "A CHOOSE SUBJECT  B BACK");
        }
#else
        if (ui.interaction == MINE_INTERACTION_DISPATCH && dispatch_item(ui.selection) == DISPATCH_ZOOM)
            put("A SWITCH    B BACK");
#endif
        else if (order->reason == P_FUNDS)
            cash_denial(order->id, ui.interaction == MINE_INTERACTION_RESEARCH, order->cost);
        else if (order->reason != P_OK) put(denial(order->id, order->reason));
        else if (order->cost && order->id != ORDER_SELL_DRILL)
            cash_review(order->id, ui.interaction == MINE_INTERACTION_RESEARCH, order->cost);
        else put(order->cost ? "A REVIEW ORDER    B BACK" : "A OPEN    B BACK");
    } else {
        index = option_index(row, count);
#ifdef MINE_HOURS
        if (ui.interaction == MINE_INTERACTION_INSPECT) {
            if (!index) put("GROUND AND PLANT");
            else {
                uint8_t targets = inspect_targets();
                uint8_t slot = target_at(targets, index);
                if (slot < SIM_ENEMY_CAPACITY) {
                    hours_creature_name(slot, targets, text);
                    text_length = strlen(text);
                    metric("  HP ", mine_sim.enemies[slot].hp);
                }
            }
            return;
        }
#endif
        order = option_order(index);
        if (ui.interaction == MINE_INTERACTION_DISPATCH) {
            index = dispatch_item(index);
            if (index == DISPATCH_ZOOM)
                label = destination_scale() == MINE_ZOOM_3X ? "ZOOM TO 3X" : "ZOOM TO 1X";
#ifdef MINE_HOUSE
            else if (index == DISPATCH_HOUSE) label = "HOUSE AND TOWN";
#endif
            else label = dispatch_labels[index];
        }
#ifndef MINE_HOURS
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
#endif
#ifdef MINE_HOURS
        else if (order->id == ORDER_INSPECT) {
            const SimMachine *machine = selected_station();
            put("INSPECT");
            if (hours_field_station(machine)) {
                put("  ");
                put(station_work(machine));
            }
            return;
        }
        else if (order->id == ORDER_INFO) {
            uint8_t targets = inspect_targets();
            put("INFO");
            if (targets) {
                if (single_creature(targets)) {
                    put("  ");
                    hours_creature_name(target_at(targets, 1u), targets, text + text_length);
                    text_length = strlen(text);
                } else put("  GROUND OR CREATURE");
            }
            return;
        }
#endif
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
#ifdef MINE_HOURS
    const bool research = false;
#else
    bool research = ui.interaction == MINE_INTERACTION_CONFIRM_RESEARCH;

    if (research) {
        id = ui.selection;
        cost = sim_research_cost(ui.selection);
        label = research_labels[ui.selection];
    } else
#endif
    {
        const Order *order = ui.interaction == MINE_INTERACTION_CONFIRM_BUILD ?
                             &build_orders[ui.selection] : site_review(ui.selection);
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
#ifndef MINE_HOURS
        } else if (research) {
            metric("A CONFIRM B BACK $", sim_investment_cash());
            put(" TO USE");
#endif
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
#ifdef MINE_CAMPAIGN
    if (!row && id == ORDER_REPAIR && is_lift() && house.condition == NEWS_RECEIVED) {
#ifdef MINE_HOURS
        put("FIX LIFT? A FIT   B CANCEL");
#else
        put("FIX LIFT? THEN B OPENS HOUSE");
#endif
        return;
    }
#endif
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
#ifndef MINE_HOURS
        if (research) put(equipment_effects[id]);
        else
#endif
            cash_quote(id, cost);
        break;
    case 3:
#ifndef MINE_HOURS
        if (research) {
            put(research_effects[id]);
        } else
#endif
            metric("TWO HIGH / DEPTH ", ui.y);
        break;
#ifndef MINE_HOURS
    case 4:
        id = research_unlocks[id];
        put(building_labels[id]);
        price_line(" BASE", sim_build_cost(id));
        break;
#endif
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
#ifdef MINE_HOURS
        else if (!machine->timer && mine->demand > mine->power && !hours_fuel_stock()) put("NO COAL");
#else
        else if (!machine->timer && mine->demand > mine->power) put("NO COAL");
#endif
        else put("STANDBY");
    }
}

static uint8_t survey_floor(void)
{
    /* A visible ore tile is surveyed before looking for stock beneath the reticle. */
    return world_ore_remaining(ui.x, ui.y - 1u) ? ui.y - 1u : ui.y;
}

#ifdef MINE_HOURS
static void staff_label(const SimMachine *machine)
{
    uint8_t station = hours_field_station(machine);
    if (station == FIELD_STAFFED) put(" STAFFED");
    else if (station == FIELD_MISSING) put(" MISSING");
}

static const char *station_work(const SimMachine *machine)
{
    const SimState *mine = sim_state();
    if (!machine->hp) return "NEEDS REPAIR";
    if (hours_field_station(machine) == FIELD_MISSING) return "NEEDS A HAND";
    if (!mine->labour_service) return "LABOUR STOPPED";
    if (machine->kind == B_TURRET || machine->kind == B_ARC) {
        if (machine->phase == MINE_DEFENCE_FIRING || machine->phase == MINE_DEFENCE_IMPACT)
            return "SHOT AWAY";
        if (!sim_defence_wants_power(machine)) return "ON WATCH";
        if (machine->powered) return "READY ON WATCH";
    } else {
        if (!mine->lift.hp) return "LIFT STOPPED";
        if (machine->phase == MINE_DRILL_RUNNING && machine->powered) return "CUTTING";
        if (machine->phase == MINE_DRILL_BLOCKED && machine->ore) return "WAITING FOR HAULAGE";
        if (!machine->connected) return "NEEDS A RAIL ROUTE";
    }
    if (!mine->steam_service) return "STEAM CUT";
    if (mine->demand > mine->power) return "STEAM SHORT";
    return "WAITING FOR WORK";
}

static void first_load_line(uint8_t row)
{
    switch (row) {
    case 1:
        metric("ORE ", first_load.units);
        metric("   GROSS $", first_load.gross);
        break;
    case 2:
        metric("LENDER $", first_load.paid);
        metric("   TO PIT $", first_load.gross - first_load.paid);
        break;
    case 3:
        metric("PIT TILL NOW $", mine_sim.cash);
        break;
    case 4: put("SITE ORDERS USE PIT TILL"); break;
    }
}

#endif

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
#ifdef MINE_HOURS
            staff_label(machine);
#else
            put(machine->powered ? " STEAM ON" : " STEAM OFF");
#endif
        }
        break;
    case 2: put(terrain_labels[kind]); break;
    case 3: {
#ifdef MINE_HOURS
        if (kind == TERRAIN_ORE_COAL) {
            metric("COAL LEFT ", world_ore_remaining(ui.x, floor));
            break;
        }
#endif
        uint8_t tier = world_ore_tier(ui.x, floor);
        metric("GRADE ", tier);
        metric(" ", world_ore_remaining(ui.x, floor));
        metric(" LEFT $", sim_ore_price(tier));
        put("/ORE");
        break;
    }
    case 4:
#ifdef MINE_HOURS
        if (machine) {
            put(station_work(machine));
            break;
        }
#endif
        if (kind == TERRAIN_ORE_CLEAVABLE) {
            metric("HEAVY: ", MINE_CLEAVABLE_HEAVY_QUANTITY);
            put(" ORE PER CUT");
        } else if (kind == TERRAIN_ORE_FOXFIRE) {
            metric("+", MINE_FOXFIRE_STOCK_BONUS);
            metric(" STOCK / +", MINE_FOXFIRE_EXTRA_TICKS);
            put(" TICKS");
#ifdef MINE_HOURS
        } else if (kind == TERRAIN_ORE_COAL) {
            put("DRILL COAL FOR THE BUNKER");
#endif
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
#ifdef MINE_HOURS
        if (house.condition == WORKING) {
            uint8_t link = field_note(machine);
            if (link == FIELD_FUEL_INFO) {
                put("A [i] FUEL    B BACK");
                return;
            }
            if (link == FIELD_STAFFER) {
                put(hours_field_station(machine) == FIELD_MISSING ?
                    "A CREW BOOK   B BACK" : "A [i] CREWS   B BACK");
                return;
            }
        }
#endif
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
    case 1:
        site_position();
#ifdef MINE_HOURS
        pad_to(DETAIL_COLUMN);
        staff_label(machine);
#endif
        break;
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
#ifdef MINE_HOURS
            if (hours_field_station(machine) != FIELD_NO_STATION) {
                put(station_work(machine));
                break;
            }
#endif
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
#ifdef MINE_HOURS
        if (mine->enemies[i].hp) ++live;
#else
        if (mine->enemies[i].kind != SIM_THREAT_NONE) ++live;
#endif
    return live;
}

static void status_line(uint8_t row)
{
    const SimState *mine = sim_state();
    if (!row) {
#ifdef MINE_HOURS
        static const char *const titles[] = {"MINE STATUS", "ACCOUNTS", "MINE READINGS", "FIRST LOAD"};
        put(titles[ui.selection]);
        pad_to(UI_MENU_WIDTH - 3u);
        metric("", ui.selection + 1u);
        put(has_first_load() ? "/4" : "/3");
#else
        put(ui.selection ? "ACCOUNTS" : "MINE STATUS");
        if (ui.selection) metric("  TILL $", mine->cash);
        pad_to(UI_MENU_WIDTH - 3u);
        put(ui.selection ? "2/2" : "1/2");
#endif
    } else if (row == 5u) {
#ifdef MINE_HOURS
        static const char *const notes[] = {
            "L/R PAGE A [i] CREWS B BACK", "L/R PAGE A [i] COST B BACK",
            "L/R PAGE A [i] FUEL B BACK"
        };
        put(house.condition == WORKING && ui.selection < STATUS_PAGES ?
            notes[ui.selection] : "L/R PAGE    B BACK");
    } else if (ui.selection == 3u) {
        first_load_line(row);
    } else if (ui.selection == 2u) {
        switch (row) {
        case 1:
            metric("FIRE TICKS ", mine->fuel);
            pad_to(DETAIL_COLUMN);
            metric("BUNKER ", hours_fuel_stock());
            break;
        case 2: {
            uint8_t live = hostile_count(mine);
            if (!mine->wave) put("WATCH  NO WAVES YET");
            else {
                metric("WAVE ", mine->wave);
                if (mine->wave == UINT8_MAX) put("+");
                if (live) metric("   HOSTILES ", live);
                else put("   PASSED");
            }
            break;
        }
        case 3:
            metric("LIFT LOAD ", mine->lift.load);
            pad_to(DETAIL_COLUMN);
            metric("TRUCK LOAD ", mine->truck_load);
            break;
        case 4:
            if (!mine->freight_service) put("FREIGHT STOPPED");
            else if (mine->truck_away == MINE_TRUCK_AWAY) put("TRUCK OUT ON DELIVERY");
            else if (mine->truck_load) put("TRUCK LOADING");
            else put("TRUCK WAITING FOR ORE");
            break;
        }
#else
        put("L/R PAGE    B BACK");
#endif
    } else if (!ui.selection) {
        switch (row) {
        case 1:
            metric("CASH $", mine->cash);
            pad_to(DETAIL_COLUMN);
#ifdef MINE_HOURS
            metric("BUNKER ", hours_fuel_stock());
#else
            metric("FUEL ", mine->fuel);
#endif
            break;
        case 2:
            metric("STEAM ", mine->power);
            metric("/", mine->demand);
            pad_to(DETAIL_COLUMN);
#ifdef MINE_HOURS
            put(mine->labour_service ? "LABOUR ON" : "LABOUR OFF");
            break;
        case 3: {
            uint8_t staffed, missing;
            hours_field_crews(&staffed, &missing);
            metric("STAFFED ", staffed);
            pad_to(DETAIL_COLUMN);
            metric("MISSING ", missing);
            break;
        }
        case 4:
            metric("ORE CUT ", mine->extracted);
            pad_to(DETAIL_COLUMN);
            metric("SOLD ", mine->sold);
            break;
#else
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
#endif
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
#ifdef MINE_HOURS
            metric("BILLS $", mine->debt);
            metric(" PAYROLL $", hours_field_pay);
            metric(" DUE $", pit_expense());
#else
            metric("DEBT $", mine->debt);
            metric(" KEEP $", SIM_CASH_RESERVE);
            metric(" SPEND $", sim_investment_cash());
#endif
            break;
        }
    }
}

uint8_t ui_menu_rows(void) MINE_BANKED
{
    uint8_t count;

    if (ui.mode == MINE_MODE_TITLE || ui.mode == MINE_MODE_TITLE_CODEX ||
        ui.mode == MINE_MODE_CODEX) return 0;
    if (ui.mode == MINE_MODE_PAUSED) return UI_MENU_MAX_ROWS;
    if (ui.mode == MINE_MODE_SEED_EDITOR) return UI_MENU_MAX_ROWS;
    if (ui.mode == MINE_MODE_RESTART_CONFIRM) return 4u;
    if (showing_zoom_recovery()) return RECOVERY_ROWS;
#ifdef MINE_HOURS
    if (ui_cash_warning) return UI_MENU_MAX_ROWS;
    if (field_notice()) return 2u;
#endif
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
#ifndef MINE_HOURS
    case MINE_INTERACTION_CONFIRM_RESEARCH:
        return UI_MENU_MAX_ROWS;
#endif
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
            (ui.last_reason != P_OK || (count && denied_order(option_order(ui.selection)))))
            return UI_ROW_GUIDE | UI_ROW_DENIED;
        return UI_ROW_GUIDE;
    }
    if (ui.mode == MINE_MODE_PAUSED)
        return row == pause_selection + 1u ? UI_ROW_FOCUS : 0;
    if (ui.mode == MINE_MODE_SEED_EDITOR) return row == 1u ? UI_ROW_FOCUS : 0;
    if (ui.mode != MINE_MODE_ACTIVE) return 0;

#ifdef MINE_HOURS
    if (ui_cash_warning)
        return row == (ui_cash_warning == PIT_WARNING_CANCEL ? 3u : 4u) ? UI_ROW_FOCUS : 0u;
#endif
    count = option_count();
    if (count) {
        uint8_t index = option_index(row, count);
        if (ui.selection == index) style |= UI_ROW_FOCUS;
        if (denied_order(option_order(index))) style |= UI_ROW_DENIED;
        if (count > VISIBLE_OPTIONS) {
            style |= UI_ROW_SCROLL;
            if (row == 1u + ui.selection * (VISIBLE_OPTIONS - 1u) / (count - 1u))
                style |= UI_ROW_THUMB;
        }
    }
    return style;
}

const char *ui_menu_line(uint8_t row) MINE_BANKED
{
    uint8_t count;
    text_length = 0;
    text[0] = '\0';
    if (row >= ui_menu_rows()) return text;
    count = option_count();

    if (ui.mode != MINE_MODE_ACTIVE) session_line(row);
    else if (showing_zoom_recovery()) {
        if (!row) put("OVERVIEW RESTORED");
        else if (row == 1u) put(mine_zoom_failure == MINE_ZOOM_FAILURE_TIMEOUT ?
                               "DETAIL STREAM TIMED OUT" : "DETAIL UNAVAILABLE");
        else put("1X AT THE SAME SITE");
    }
#ifdef MINE_HOURS
    else if (ui_cash_warning) {
        const Order *order = ui.interaction == MINE_INTERACTION_CONFIRM_BUILD ?
            &build_orders[ui.selection] : site_review(ui.selection);
        pit_warning_line(text,row,order->cost);
    }
    else if (field_notice()) put(row ? "A AT THE POST TO STAFF" : vacant_build);
#endif
    else if (count) option_line(row, count);
    else if (ui.interaction == MINE_INTERACTION_STATUS) status_line(row);
    else if (ui.interaction == MINE_INTERACTION_INSPECT) inspect_line(row);
    else confirm_line(row);
    return text;
}
