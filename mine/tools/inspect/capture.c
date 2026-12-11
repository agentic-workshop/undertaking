#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "fake_gbdk.h"
#include "game.h"
#include "hal.h"
#include "minerals.h"
#include "render.h"
#include "settlement.h"
#include "sim.h"
#include "ui.h"
#include "zoom_controls.h"

enum { TILE_PIXELS = 8 };

typedef struct {
    uint32_t first, last;
    uint8_t pad;
} Input;

typedef struct {
    uint32_t ordinal, frame;
    uint16_t tick, cash_before, spent_before, salvage_before;
    uint8_t x, y, kind, from, event, to;
    uint8_t price, shaft_bottom_before;
    const char *transition;
} Attempt;

static Attempt construction, retirement;

void mine_fsm_trace(uint8_t machine, uint8_t current, uint8_t event,
                    uint8_t result, const char *transition)
{
    Attempt *attempt;
    const SimState *sim;
    if (machine == MINE_FSM_CONSTRUCTION) attempt = &construction;
    else if (machine == MINE_FSM_RETIREMENT) attempt = &retirement;
    else return;
    sim = sim_state();
    ++attempt->ordinal;
    attempt->frame = fake_gbdk.frames;
    attempt->tick = sim->tick;
    attempt->cash_before = sim->cash;
    attempt->spent_before = sim->spent;
    attempt->salvage_before = sim->salvage;
    attempt->x = ui.x;
    attempt->y = ui.y;
    if (attempt == &construction) {
        attempt->kind = ui_build_kind();
        attempt->price = sim_build_price(ui.x, ui.y, attempt->kind);
    } else {
        attempt->kind = world_building(ui.x, ui.y);
        attempt->price = sim_retire_drill_value(ui.x, ui.y);
    }
    attempt->shaft_bottom_before = world_shaft_bottom();
    attempt->from = current;
    attempt->event = event;
    attempt->to = result;
    attempt->transition = transition;
}

static void value(const char *key, uint32_t number)
{
    printf("\t%s=%" PRIu32, key, number);
}

#define FIELD(object, member) value(#member, (object)->member)

static void instance(const char *key, uint8_t machine, uint8_t state)
{
    printf("instance\t%s", key);
    value("machine", machine);
    value("state", state);
}

static uint16_t displayed_word(uint8_t offset)
{
    return (uint16_t)mine_zoom_telemetry[offset] |
           ((uint16_t)mine_zoom_telemetry[offset + 1u] << 8);
}

static void snapshot_zoom(void)
{
    instance("zoom", MINE_FSM_ZOOM, mine_zoom_state);
    value("settled", mine_frame_settled);
    value("last_displayed_state", mine_zoom_telemetry[MINE_ZOOM_READ_STATE]);
    value("schema", mine_zoom_telemetry[MINE_ZOOM_READ_VERSION]);
    value("scale", mine_zoom_telemetry[MINE_ZOOM_READ_SCALE]);
    value("camera_x_pixels", displayed_word(MINE_ZOOM_READ_CAMERA_X));
    value("camera_y_pixels", displayed_word(MINE_ZOOM_READ_CAMERA_Y));
    value("scx", mine_zoom_telemetry[MINE_ZOOM_READ_SCX]);
    value("scy", mine_zoom_telemetry[MINE_ZOOM_READ_SCY]);
    value("reticle_x", mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X]);
    value("reticle_y", mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y]);
    value("hud_y", mine_zoom_telemetry[MINE_ZOOM_READ_HUD_Y]);
    value("panel_phase", mine_zoom_telemetry[MINE_ZOOM_READ_PANEL]);
    value("tick", displayed_word(MINE_ZOOM_READ_TICK));
    value("generation", mine_zoom_telemetry[MINE_ZOOM_READ_GENERATION]);
    value("failure", mine_zoom_telemetry[MINE_ZOOM_READ_FAILURE]);
    value("requested_scale", mine_zoom_request.scale);
    value("requested_x_tiles", mine_zoom_request.x_tiles);
    value("requested_y_tiles", mine_zoom_request.y_tiles);
    value("request_serial", mine_zoom_request.serial);
    putchar('\n');
}

static void snapshot_world(const SimState *sim, uint32_t session)
{
    fputs("snapshot", stdout);
    value("frame", fake_gbdk.frames);
    FIELD(sim, seed);
    FIELD(sim, tick);
    value("session", session);
    value("session_counter", ui.session);
    putchar('\n');

    fputs("world", stdout);
    FIELD(sim, cash);
    FIELD(sim, debt);
    FIELD(sim, extracted);
    FIELD(sim, sold);
    FIELD(sim, revenue);
    FIELD(sim, fuel_paid);
    FIELD(sim, wages_paid);
    FIELD(sim, spent);
    FIELD(sim, salvage);
    value("available_cash", sim_investment_cash());
    FIELD(sim, power);
    FIELD(sim, demand);
    FIELD(sim, powered);
    FIELD(sim, fuel);
    FIELD(sim, wave);
    FIELD(sim, crew);
    FIELD(sim, machine_count);
    FIELD(sim, steam_service);
    FIELD(sim, freight_service);
    FIELD(sim, labour_service);
    FIELD(sim, crane_load);
    FIELD(sim, crane_tier);
    FIELD(sim, truck_load);
    FIELD(sim, truck_tier);
    value("shaft_bottom", world_shaft_bottom());
    value("settlement_stage", settlement_stage);
    {
        uint8_t scale = mine_zoom_telemetry[MINE_ZOOM_READ_SCALE];
        value("surface_visible", scale &&
              displayed_word(MINE_ZOOM_READ_CAMERA_Y) < (WORLD_SURFACE_Y + 1u) * TILE_PIXELS * scale);
    }
    putchar('\n');
}

static void snapshot_ui(const SimState *sim)
{
    const uint8_t order = ui_build_kind();
    instance("session", MINE_FSM_MODE, ui.mode);
    value("simulation_held", ui_paused());
    putchar('\n');

    instance("ui", MINE_FSM_INTERACTION, ui.interaction);
    value("x", ui.x);
    value("y", ui.y);
    value("selection", ui.selection);
    value("order_kind", order);
    value("order_price", sim_build_price(ui.x, ui.y, order));
    value("last_reason", ui.last_reason);
    value("terrain", world_terrain(ui.x, ui.y));
    value("building", world_building(ui.x, ui.y));
    value("ore_kind", world_ore_kind(ui.x, ui.y));
    value("ore_tier", world_ore_tier(ui.x, ui.y));
    value("ore_remaining", world_ore_remaining(ui.x, ui.y));
    value("gallery_pad", world_is_gallery_pad(ui.x, ui.y));
    value("rail", world_rail_kind(ui.x, ui.y));
    value("lit", world_is_lit(ui.x, ui.y));
    value("lamp", world_has_lamp(ui.x, ui.y));
    value("shaft_frontier", world_shaft_frontier(ui.x, ui.y));
    value("tunnel_frontier", world_tunnel_frontier(ui.x, ui.y));
    putchar('\n');

    instance("viewport", MINE_FSM_VIEWPORT, ui.viewport);
    value("scroll", ui.scroll);
    value("presented_scroll", mine_view_scroll);
    value("rows", UI_VIEW_ROWS);
    putchar('\n');

    instance("research", MINE_FSM_RESEARCH, sim->tech);
    putchar('\n');

    const uint8_t menu_rows = ui_menu_rows();
    for (uint8_t row = 0; row < menu_rows; ++row) {
        printf("menu_line\t%s\n", ui_menu_line(row));
    }
}

static void snapshot_panel(void)
{
    const uint8_t phase = mine_panel_phase;
    instance("panel", MINE_FSM_PANEL, phase);
    if (phase <= MINE_PANEL_OPEN) {
        const PanelBounds *bounds = &mine_panel_bounds[phase];
        value("x_pixels", bounds->x * TILE_PIXELS);
        value("y_pixels", bounds->y * TILE_PIXELS);
        value("width_pixels", bounds->width * TILE_PIXELS);
        value("height_pixels", bounds->height * TILE_PIXELS);
    }
    value("requested_menu_rows", ui_menu_rows());
    value("hud_wx_register", fake_gbdk.window_x);
    value("hud_wy_register", fake_gbdk.window_y);
    putchar('\n');
}

static void snapshot_freight(const SimState *sim)
{
    const SimLift *lift = &sim->lift;
    char key[20];

    for (unsigned i = 0; i < SIM_CART_COUNT; ++i) {
        const SimCart *cart = &sim->carts[i];
        snprintf(key, sizeof key, "cart:%u", i);
        instance(key, MINE_FSM_FREIGHT, cart->phase);
        value("slot", i);
        value("assigned", cart->y != SIM_CART_UNASSIGNED_Y);
        value("landing_open", world_gallery_open(cart->y));
        FIELD(cart, x);
        FIELD(cart, y);
        FIELD(cart, load);
        FIELD(cart, tier);
        FIELD(cart, timer);
        FIELD(cart, target);
        putchar('\n');
    }

    instance("lift", MINE_FSM_FREIGHT, lift->phase);
    value("x", SHAFT_X);
    FIELD(lift, y);
    FIELD(lift, load);
    FIELD(lift, tier);
    FIELD(lift, timer);
    FIELD(lift, target);
    FIELD(lift, hp);
    FIELD(lift, max_hp);
    putchar('\n');

    instance("truck", MINE_FSM_TRUCK, sim->truck_away);
    value("load", sim->truck_load);
    value("tier", sim->truck_tier);
    value("timer", sim->truck_timer);
    putchar('\n');
}

static void snapshot_equipment(const SimState *sim)
{
    char key[20];

    for (unsigned slot = 0; slot < sim->machine_count; ++slot) {
        const SimMachine *machine = &sim->machines[slot];
        if (machine->kind == B_DRILL || machine->kind == B_HEAVY_DRILL) {
            snprintf(key, sizeof key, "drill:%u,%u", (unsigned)machine->x, (unsigned)machine->y);
            instance(key, MINE_FSM_DRILL, machine->phase);
            FIELD(machine, connected);
            value("book_cost", sim->drill_basis[slot]);
            value("salvage_quote", sim_retire_drill_value(machine->x, machine->y));
            value("ore_kind", world_ore_kind(machine->x, machine->y));
            value("ore_remaining", world_ore_remaining(machine->x, machine->y));
        } else if (machine->kind == B_TURRET || machine->kind == B_ARC) {
            snprintf(key, sizeof key, "defence:%u,%u", (unsigned)machine->x, (unsigned)machine->y);
            instance(key, MINE_FSM_DEFENCE, machine->phase);
            value("lock_slot_plus_one", machine->connected & SIM_DEFENCE_LOCK_MASK);
            if (machine->phase == MINE_DEFENCE_IMPACT) {
                value("impact_x", machine->connected >> SIM_DEFENCE_CONTACT_SHIFT);
                value("impact_y", machine->tier);
            }
        } else {
            printf("equipment\t%u,%u", (unsigned)machine->x, (unsigned)machine->y);
        }
        value("slot", slot);
        FIELD(machine, x);
        FIELD(machine, y);
        FIELD(machine, kind);
        FIELD(machine, hp);
        FIELD(machine, max_hp);
        FIELD(machine, timer);
        FIELD(machine, ore);
        FIELD(machine, powered);
        if (machine->kind != B_TURRET && machine->kind != B_ARC) FIELD(machine, tier);
        if (machine->kind == B_BOILER) {
            value("steam_rating", sim_boiler_rating(machine->y));
            value("steam_output", machine->powered && sim->steam_service ? sim_boiler_rating(machine->y) : 0);
            value("repair_cost", sim_repair_cost(machine->x, machine->y));
        }
        putchar('\n');
    }
}

static void snapshot_threats(const SimState *sim)
{
    char key[20];
    for (unsigned slot = 0; slot < SIM_ENEMY_CAPACITY; ++slot) {
        const SimEnemy *enemy = &sim->enemies[slot];
        snprintf(key, sizeof key, "threat:%u", slot);
        instance(key, MINE_FSM_THREAT, enemy->phase);
        FIELD(enemy, x);
        FIELD(enemy, y);
        FIELD(enemy, kind);
        FIELD(enemy, hp);
        FIELD(enemy, timer);
        FIELD(enemy, target);
        putchar('\n');
    }
}

static void snapshot_attempt(const char *name, uint8_t machine, const Attempt *attempt)
{
    if (!attempt->ordinal) return;
    printf("%s\t%s:%" PRIu32, name, name, attempt->ordinal);
    value("machine", machine);
    value("state", attempt->to);
    FIELD(attempt, from);
    FIELD(attempt, event);
    FIELD(attempt, frame);
    FIELD(attempt, tick);
    FIELD(attempt, x);
    FIELD(attempt, y);
    FIELD(attempt, kind);
    value(machine == MINE_FSM_RETIREMENT ? "salvage_quote" : "price", attempt->price);
    FIELD(attempt, cash_before);
    FIELD(attempt, spent_before);
    FIELD(attempt, salvage_before);
    FIELD(attempt, shaft_bottom_before);
    printf("\ttransition=%s\n", attempt->transition ? attempt->transition : "-");
}

int main(int argc, char **argv)
{
    /* The Python wrapper validates numeric limits and input interval order. */
    if (argc < 4 || (argc - 4) % 3) return EXIT_FAILURE;
    const uint16_t seed = (uint16_t)strtoul(argv[1], NULL, 10);
    const uint8_t by_tick = !strcmp(argv[2], "tick");
    const uint32_t stop = (uint32_t)strtoul(argv[3], NULL, 10);
    const size_t input_count = (size_t)(argc - 4) / 3u;
    Input *inputs = input_count ? calloc(input_count, sizeof *inputs) : NULL;
    if (input_count && !inputs) {
        fputs("Cannot allocate input script\n", stderr);
        return EXIT_FAILURE;
    }
    for (size_t i = 0; i < input_count; ++i) {
        inputs[i].first = (uint32_t)strtoul(argv[4 + i * 3], NULL, 10);
        inputs[i].last = (uint32_t)strtoul(argv[5 + i * 3], NULL, 10);
        inputs[i].pad = (uint8_t)strtoul(argv[6 + i * 3], NULL, 10);
    }

    fake_gbdk_reset();
    /* The inspector's frame zero is the first field frame for the requested seed. */
    hal_boot();
    sim_init(seed);
    ui_init();
    render_init();
    render_frame();
    hal_enable();
    game_observe_view();
    const SimState *sim = sim_state();
    size_t next_input = 0;
    uint32_t session = 1;
    while ((by_tick ? sim->tick : fake_gbdk.frames) < stop ||
           (by_tick && !mine_frame_settled)) {
        if (fake_gbdk.frames == UINT32_MAX) {
            fputs("Reached the host frame counter limit\n", stderr);
            free(inputs);
            return EXIT_FAILURE;
        }
        const uint32_t frame = fake_gbdk.frames + 1u;
        while (next_input < input_count && inputs[next_input].last < frame) ++next_input;
        if (by_tick && sim->tick < stop && next_input == input_count && ui_paused()) {
            fprintf(stderr, "Simulation held at tick %u after the last scripted input. "
                    "Capture a frame or supply an input that resumes the field.\n", (unsigned)sim->tick);
            free(inputs);
            return EXIT_FAILURE;
        }
        fake_gbdk.pad = next_input < input_count && inputs[next_input].first <= frame
                        ? inputs[next_input].pad : 0;
        const uint8_t previous_session = ui.session;
        game_frame();
        if (by_tick && sim->tick > stop) {
            fprintf(stderr, "No settled observation for tick %" PRIu32 "\n", stop);
            free(inputs);
            return EXIT_FAILURE;
        }
        if (previous_session != ui.session) {
            ++session;
            memset(&construction, 0, sizeof construction);
            memset(&retirement, 0, sizeof retirement);
        }
    }
    free(inputs);

    snapshot_world(sim, session);
    snapshot_ui(sim);
    snapshot_zoom();
    snapshot_panel();
    snapshot_freight(sim);
    snapshot_equipment(sim);
    snapshot_threats(sim);
    snapshot_attempt("construction", MINE_FSM_CONSTRUCTION, &construction);
    snapshot_attempt("retirement", MINE_FSM_RETIREMENT, &retirement);
    return fflush(stdout) == EOF ? EXIT_FAILURE : EXIT_SUCCESS;
}
