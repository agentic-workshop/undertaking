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

enum { ORDER_INFO = 32, ORDER_BUILD, ORDER_REPAIR, ORDER_SELL_DRILL, ORDER_HOUSE };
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
enum { OPENING_ZOOM = 2u, STATUS_PAGES = 3u };
#else
static const char *const dispatch_labels[] = { "ECONOMY", "RESEARCH", "SURFACE" };
#endif

MineUi ui;
static const char *notice;
static char text[UI_MENU_WIDTH + 1u];
static uint8_t text_length;
static uint8_t context_selection, pause_selection, seed_digit, recovery_notice;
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
    zoom_focus_surface(ui.x, ui.y);
}

#ifdef MINE_CAMPAIGN
void ui_find_lift(void) MINE_BANKED
{
#ifdef MINE_HOURS
    ui.interaction = mine_fsm_initial(MINE_FSM_INTERACTION);
    ui.selection = 0;
    ui.last_reason = P_OK;
    recovery_notice = 0;
    notice = "";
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

static void title_input(uint8_t pressed)
{
    if (!(pressed & (UI_A | UI_START))) {
        ui.title_selection = move_selection(ui.title_selection, pressed, UI_TITLE_OPTIONS);
    } else if (ui.title_selection == UI_TITLE_NEW_GAME) {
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
#ifdef MINE_HOUSE
        if (is_lift()) add_order(&site_orders[site_count++], ORDER_HOUSE);
#endif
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
#ifdef MINE_HOUSE
    case ORDER_HOUSE:
        interaction(MINE_INTERACTION_BACK);
        house_enter();
        break;
#endif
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
    case MINE_INTERACTION_BUILD:
    case MINE_INTERACTION_INSPECT:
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
        else ui.selection = move_selection(ui.selection, pressed, site_count);
        break;
    case MINE_INTERACTION_DISPATCH:
        if (pressed & UI_A) activate_dispatch();
        /* Preserve the existing one-press route from Economy to Surface. */
#ifndef MINE_CAMPAIGN
        else if (ui.selection == DISPATCH_STATUS && (pressed & UI_UP)) ui.selection = DISPATCH_SURFACE;
#endif
        else ui.selection = move_selection(ui.selection, pressed, dispatch_count());
        break;
    case MINE_INTERACTION_BUILD:
        if (pressed & UI_A)
            request_confirmation(MINE_INTERACTION_OPEN_CONFIRM, build_orders[ui.selection].reason);
        else ui.selection = move_selection(ui.selection, pressed, build_count);
        break;
#ifndef MINE_HOURS
    case MINE_INTERACTION_RESEARCH:
        if (pressed & UI_A)
            request_confirmation(MINE_INTERACTION_OPEN_CONFIRM, sim_research_reason(ui.selection));
        else ui.selection = move_selection(ui.selection, pressed, SIM_RESEARCH_COUNT);
        break;
#else
    case MINE_INTERACTION_INSPECT:
        if (house.condition == WORKING && (pressed & UI_A)) {
            uint8_t link = field_note(sim_machine_at(ui.x, ui.y));
            if (link < FIELD_LINK_COUNT) open_field_register(link);
        }
        break;
#endif
    case MINE_INTERACTION_STATUS:
#ifdef MINE_HOURS
        if ((pressed & UI_A) && house.condition == WORKING) {
            static const uint8_t notes[] = {FIELD_STAFFER, FIELD_ORDER_COST, FIELD_FUEL_INFO};
            open_field_register(notes[ui.selection]);
        } else if ((pressed & UI_LEFT) && ui.selection) {
            --ui.selection;
        } else if ((pressed & UI_RIGHT) && ui.selection + 1u < STATUS_PAGES) {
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
        if (pressed & UI_A) commit();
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
        /* Keep any open quote, cursor or pause choice. Only the lens
         * changes. In particular neither face button reaches commit(). */
        if (!mine_zoom_switching && switch_lens()) recovery_notice = 0;
        return;
    }
#endif
    if (showing_zoom_recovery() && mine_zoom_state == MINE_ZOOM_OVERVIEW)
        recovery_notice = 0;
    notice = "";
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
        case 3: put("INFO / CODEX"); break;
#ifdef MINE_CAMPAIGN
        case 4: seed_line(house.condition == WORKING ? draft_seed : sim_state()->seed); break;
#else
        case 4: seed_line(sim_state()->seed); break;
#endif
        case 5: put("A CHOOSE    B RESUME"); break;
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

static const char *order_label(uint8_t id)
{
    switch (id) {
    case ORDER_INFO: return "INFO";
    case ORDER_BUILD: return "BUILD";
    case ORDER_REPAIR: return "REPAIR";
    case ORDER_SELL_DRILL: return "SELL DRILL";
#ifdef MINE_HOUSE
    case ORDER_HOUSE: return "HOUSE AND TOWN";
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
    if (ui.interaction == MINE_INTERACTION_CONTEXT) return &site_orders[index];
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
            else if (dispatch_item(ui.selection) == DISPATCH_ZOOM)
                put("U/D PICK  A SWITCH  B BACK");
            else put("U/D PICK  A OPEN  B BACK");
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
        put("FIX LIFT? THEN B OPENS HOUSE");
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
        else if (!machine->timer && !hours_fuel_stock()) put("NO COAL");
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
                put("A [i] CREWS   B BACK");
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
#ifdef MINE_HOURS
        static const char *const titles[] = {"MINE STATUS", "ACCOUNTS", "MINE READINGS"};
        put(titles[ui.selection]);
        pad_to(UI_MENU_WIDTH - 3u);
        metric("", ui.selection + 1u);
        put("/3");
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
        put(house.condition == WORKING ? notes[ui.selection] : "L/R PAGE    B BACK");
    } else if (ui.selection == 2u) {
        switch (row) {
        case 1:
            metric("FIRE TICKS ", mine->fuel);
            pad_to(DETAIL_COLUMN);
            metric("BUNKER ", hours_fuel_stock());
            break;
        case 2:
            metric("WAVE ", mine->wave);
            pad_to(DETAIL_COLUMN);
            metric("HOSTILES ", hostile_count(mine));
            break;
        case 3:
            metric("LIFT LOAD ", mine->lift.load);
            pad_to(DETAIL_COLUMN);
            metric("TRUCK LOAD ", mine->truck_load);
            break;
        case 4:
            put("A+B LENS  START PAUSE");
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
            put("AT FACE  A ORDERS  B HOUSE");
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

    if (ui.mode == MINE_MODE_TITLE || ui.mode == MINE_MODE_TITLE_CODEX ||
        ui.mode == MINE_MODE_CODEX) return 0;
    if (ui.mode == MINE_MODE_PAUSED) return UI_MENU_MAX_ROWS;
    if (ui.mode == MINE_MODE_SEED_EDITOR) return UI_MENU_MAX_ROWS;
    if (ui.mode == MINE_MODE_RESTART_CONFIRM) return 4u;
    if (showing_zoom_recovery()) return RECOVERY_ROWS;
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
    } else if (count) option_line(row, count);
    else if (ui.interaction == MINE_INTERACTION_STATUS) status_line(row);
    else if (ui.interaction == MINE_INTERACTION_INSPECT) inspect_line(row);
    else confirm_line(row);
    return text;
}
