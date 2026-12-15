#include <assert.h>
#include <stdio.h>
#include <string.h>

#include "album.h"
#include "controls.h"
#include "hal.h"
#include "hours/field.h"
#include "hours/fuel.h"
#include "hours/workers.h"
#include "zoom_controls.h"

Realm realm;
House house;
static unsigned visits;
static uint8_t ram_bank = FIELD_BANK;
static uint8_t physical[LENS_GRACE_FRAMES + 1u], sample, previous;

/* The cartridge provides real accounting and LCD/WRAM switching. These
 * boundaries record requests, and expose the same pad sampling interface. */
uint8_t campaign_bank(uint8_t bank, uint8_t mirror)
{
    uint8_t old = ram_bank;
    assert(!mirror);
    ram_bank = bank;
    return old;
}

uint16_t campaign_seed(void) { return R.seed; }

void house_reset(void) { memset(&house, 0, sizeof house); }

void house_enter(void)
{
    assert(ram_bank == FIELD_BANK);
    ++visits;
    house.page = house.condition == WORKING ? H_CAMPAIGN : H_DEED;
}

void house_repaired(void) {}

uint8_t hal_pad(void) { return physical[sample]; }

void hal_vsync(void)
{
    assert(sample < LENS_GRACE_FRAMES);
    ++sample;
}

static void tap(uint8_t key)
{
    ui_input(key);
    ui_input(0);
}

static void expect_line(uint8_t row, const char *part)
{
    const char *line = ui_menu_line(row);
    if (!strstr(line, part)) fprintf(stderr, "expected %s in %s\n", part, line);
    assert(strstr(line, part));
}

static uint8_t focused_row(void)
{
    for (uint8_t row = 1; row + 1u < ui_menu_rows(); ++row)
        if (ui_menu_style(row) & UI_ROW_FOCUS) return row;
    assert(!"no focused choice");
    return 0;
}

static void focus(const char *label)
{
    for (uint8_t index = 0; index < 10u; ++index) {
        if (strstr(ui_menu_line(focused_row()), label)) return;
        tap(UI_DOWN);
    }
    fprintf(stderr, "missing choice %s\n", label);
    assert(0);
}

static void returned_route(uint8_t page, uint8_t ref)
{
    assert(house.page == H_CAMPAIGN);
    assert(ram_bank == FIELD_BANK);
    uint8_t received = NONE;
    campaign_bank(BOOK_BANK, 0);
    assert(hours_field_route(&received) == page && received == ref);
    assert(hours_field_route(&received) == PG_NONE && house.return_page == H_FIELD);
    campaign_bank(FIELD_BANK, 0);
    /* The navigation replay separately verifies root B calls campaign_detail. */
    house.page = H_FIELD;
}

static void route(const char *label, uint8_t page, uint8_t ref)
{
    focus(label);
    MineUi before = ui;
    MineZoomRequest view = mine_zoom_request;
    SimState mine = mine_sim;
    uint16_t cash = R.cash, turn = R.turn;
    tap(UI_A);
    returned_route(page, ref);
    assert(!memcmp(&before, &ui, sizeof ui));
    assert(!memcmp(&view, &mine_zoom_request, sizeof view));
    assert(!memcmp(&mine, &mine_sim, sizeof mine_sim));
    assert(R.cash == cash && R.turn == turn && R.active == RED_PIT);
}

static void signed_mine(void)
{
    house.condition = WORKING;
    R.ready = 1;
    R.where = R.active = RED_PIT;
    R.site[RED_PIT].owned = 1;
    R.cash = 199;
    R.turn = 23;
    hours_crew_init(RED_PIT, 0);
    hours_fuel_init(RED_PIT);
    hours_fuel_fetch(RED_PIT);
    mine_sim.cash = 150;
    assert(sim_build(4, WORLD_SURFACE_Y, B_TURRET) == P_OK);
}

static void dispatch(void)
{
    tap(UI_SELECT);
    expect_line(0, "MINE COMMAND");
    assert(ui_menu_rows() == 6u && !(ui_menu_style(focused_row()) & UI_ROW_SCROLL));
    expect_line(focused_row(), "ZOOM TO 3X");
    assert(!hours_field_open(FIELD_PATENTS));
    tap(UI_SELECT);
    assert(!ui_paused());

    signed_mine();
    tap(UI_DOWN);
    tap(UI_DOWN);
    tap(UI_SELECT);
    expect_line(focused_row(), "MINE STATUS");
    assert(ui_menu_style(focused_row()) & UI_ROW_SCROLL);
    route("PATENT BOOK", PG_SCIENCE, 0);
    route("CREW REGISTER", PG_CREWS, RED_PIT);
    route("[i] ORDER COSTS", PG_MANUAL, HI_COST);
    route("BUNKER REGISTER", PG_SUPPLY, RED_PIT);
    route("[i] FIELD CONTROLS", PG_MANUAL, HI_ORDERS);
    assert(ui_menu_style(focused_row()) & UI_ROW_SCROLL);
    tap(UI_UP);
    expect_line(focused_row(), "BUNKER REGISTER");
    tap(UI_DOWN);
    expect_line(focused_row(), "[i] FIELD CONTROLS");
    assert(visits == 5u);

    R.where = HOME_PIT;
    tap(UI_A);
    assert(house.page == H_FIELD && visits == 5u);
    expect_line(5, "AVAILABLE AT A WORKING MINE");
    R.where = RED_PIT;

    focus("MINE STATUS");
    tap(UI_A);
    expect_line(1, "BUNKER 16");
    expect_line(3, "STAFFED 1");
    expect_line(3, "MISSING 1");
    tap(UI_A);
    returned_route(PG_MANUAL, HI_STAFFED);
    tap(UI_RIGHT);
    expect_line(0, "ACCOUNTS");
    tap(UI_A);
    returned_route(PG_MANUAL, HI_COST);
    tap(UI_RIGHT);
    expect_line(1, "FIRE TICKS 0");
    tap(UI_A);
    returned_route(PG_MANUAL, HI_FUEL);
    tap(UI_LEFT);
    expect_line(0, "ACCOUNTS");
    tap(UI_B);
    expect_line(focused_row(), "MINE STATUS");
    tap(UI_B);
    assert(!ui_paused() && ui.y == WORLD_SURFACE_Y + 2u);

    uint16_t till = mine_sim.cash;
    assert(sim_research(SIM_HAULAGE) == P_LOCKED && mine_sim.cash == till);
}

static void inspect(void)
{
    ui.x = WORLD_START_DRILL_X;
    ui.y = WORLD_FIRST_LEVEL_Y;
    tap(UI_A);
    focus("INFO");
    tap(UI_A);
    expect_line(1, "STAFFED");
    expect_line(ui_menu_rows() - 1u, "A [i] CREWS");
    tap(UI_A);
    returned_route(PG_MANUAL, HI_STAFFED);
    assert(ui.interaction == MINE_INTERACTION_INSPECT);
    tap(UI_B);
    tap(UI_B);

    ui.x = 4;
    ui.y = WORLD_SURFACE_Y;
    tap(UI_A);
    focus("INFO");
    tap(UI_A);
    expect_line(1, "MISSING");
    tap(UI_B);
    tap(UI_B);

    ui.x = WORLD_START_BOILER_X;
    ui.y = WORLD_SURFACE_Y;
    tap(UI_A);
    focus("INFO");
    tap(UI_A);
    expect_line(4, "COAL TICKS 0");
    expect_line(ui_menu_rows() - 1u, "A [i] FUEL");
    tap(UI_A);
    returned_route(PG_MANUAL, HI_FUEL);
    /* A fresh take-command entry discards the last mine's site palette. */
    ui_find_lift();
    assert(!ui_paused() && ui.x == SHAFT_X && ui.y == WORLD_SURFACE_Y);
}

static void chord(uint8_t first, uint8_t second, uint8_t skew)
{
    for (uint8_t frame = 0; frame <= LENS_GRACE_FRAMES; ++frame)
        physical[frame] = frame < skew ? first : first | second;
    sample = 0;
    uint8_t pad = lens_buttons(physical[0], previous);
    ui_input(pad & (uint8_t)~previous);
    previous = pad;
}

static void chords(void)
{
    ui_find_lift();
    zoom_present(mine_zoom_request.serial);
    --mine_sim.lift.hp;
    tap(UI_A);
    focus("REPAIR");
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_REPAIR);

    SimState before = mine_sim;
    unsigned opened = visits;
    for (uint8_t skew = 0; skew <= LENS_GRACE_FRAMES; ++skew) {
        for (uint8_t first = UI_A; first <= UI_B; first <<= 1) {
            uint8_t original_scale = mine_zoom_request.scale;
            chord(first, LENS_KEYS ^ first, skew);
            assert(previous == LENS_KEYS);
            zoom_present(mine_zoom_request.serial);
            assert(mine_zoom_request.scale != original_scale);
            assert(ui.interaction == MINE_INTERACTION_CONFIRM_REPAIR);
            assert(!memcmp(&before, &mine_sim, sizeof before) && opened == visits);
            assert(lens_buttons(first, previous) == LENS_KEYS);
            /* With both switches released, the next chord is a fresh edge. */
            previous = 0;
        }
    }
    tap(UI_B);
    assert(ui.interaction == MINE_INTERACTION_CONTEXT);
    tap(UI_A);
    assert(ui.interaction == MINE_INTERACTION_CONFIRM_REPAIR);
    tap(UI_A);
    assert(mine_sim.lift.hp == mine_sim.lift.max_hp && !ui_paused());
    tap(UI_START);
    assert(ui.mode == MINE_MODE_PAUSED);
    tap(UI_START);
    assert(!ui_paused());
    tap(UI_B);
    assert(house.page == H_CAMPAIGN && visits == opened + 1u);
}

int main(void)
{
    sim_init(0x1234u);
    ui_init();
    zoom_present(mine_zoom_request.serial);
    dispatch();
    inspect();
    chords();
    puts("Hours field host replay passed: staff, bunker, registers, controls and lens grace.");
    return 0;
}
