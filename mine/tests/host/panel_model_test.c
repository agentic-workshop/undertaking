#include <assert.h>
#include <stdio.h>

#include "fake_gbdk.h"
#include "game.h"
#include "hal.h"
#include "sim.h"
#include "ui.h"

static const uint8_t reveal[] = {
    MINE_PANEL_SEED, MINE_PANEL_UNFOLD, MINE_PANEL_EXPAND, MINE_PANEL_OPEN
};

static void frame(uint8_t pad) {
    fake_gbdk.pad = pad;
    game_frame();
}

static void await_change(uint8_t pad, uint8_t prior, uint8_t expected) {
    for (unsigned i = 0; i < 30u && mine_panel_phase == prior; ++i) frame(pad);
    assert(mine_panel_phase == expected);
}

static const SimState *boot_with_loaded_lift(void) {
    fake_gbdk_reset();
    game_boot();
    frame(UI_START);
    assert(ui.mode == MINE_MODE_ACTIVE && ui.session == 1u);
    const SimState *state = sim_state();
    for (unsigned i = 0; i < 250u && !state->lift.load; ++i) sim_tick();
    assert(state->lift.load == SIM_CART_CAPACITY);
    assert(mine_panel_phase == MINE_PANEL_HIDDEN);
    return state;
}

static void check_cancel(uint8_t button, uint8_t interaction, unsigned stop, uint8_t before_first_view) {
    const SimState *state = boot_with_loaded_lift();
    const SimLift lift = state->lift;
    const uint16_t tick = state->tick, cash = state->cash, spent = state->spent;
    const uint8_t revision = world_render_revision();
    const uint8_t x = ui.x, y = ui.y, scroll = ui.scroll;
    uint8_t phase = MINE_PANEL_HIDDEN;

    frame(button);
    assert(mine_panel_phase == MINE_PANEL_HIDDEN);
    assert(ui.interaction == interaction && state->tick == tick);
    assert(ui.x == x && ui.y == y && ui.scroll == scroll);
    if (!before_first_view) {
        for (unsigned i = 0; i <= stop; ++i) {
            await_change(button, phase, reveal[i]);
            phase = reveal[i];
            assert(ui.interaction == interaction);
            assert(state->tick == tick);
            assert(ui.x == x && ui.y == y && ui.scroll == scroll);
        }
    }
    frame(UI_B);
    assert(ui.interaction == MINE_INTERACTION_FIELD);
    /* VBlank can publish one already staged phase before the pad samples B. */
    uint8_t published = mine_panel_phase;
    if (before_first_view) assert(published == MINE_PANEL_SEED);
    else assert(published == phase || (stop + 1u < sizeof reveal && published == reveal[stop + 1u]));
    frame(UI_B);
    assert(mine_panel_phase == MINE_PANEL_HIDDEN);
    assert(ui.x == x && ui.y == y && ui.scroll == scroll);
    assert(state->tick == tick && state->cash == cash && state->spent == spent);
    assert(world_render_revision() == revision);
    assert(state->lift.load == lift.load && state->lift.tier == lift.tier);
    assert(state->lift.y == lift.y && state->lift.target == lift.target);
    assert(state->lift.phase == lift.phase && state->lift.timer == lift.timer);
    printf("entry=%u phase=%u cancelled=1 tick=%u held_ore=%u cash=%u\n",
           (unsigned)button, (unsigned)phase, (unsigned)tick,
           (unsigned)lift.load, (unsigned)cash);
}

static void check_tick_after_close(void) {
    const SimState *state = boot_with_loaded_lift();
    const uint16_t tick = state->tick;
    uint8_t phase = MINE_PANEL_HIDDEN;

    for (unsigned i = 1; i < MINE_FRAMES_PER_TICK; ++i) frame(0);
    for (unsigned i = 0; i < sizeof(reveal) / sizeof(reveal[0]); ++i) {
        await_change(UI_A, phase, reveal[i]);
        phase = reveal[i];
    }

    frame(UI_B);
    assert(ui.interaction == MINE_INTERACTION_FIELD && state->tick == tick);
    frame(0);
    assert(mine_panel_phase == MINE_PANEL_HIDDEN && state->tick == tick + 1u);
}

int main(void) {
    check_cancel(UI_A, MINE_INTERACTION_CONTEXT, 0u, 1u);
    for (unsigned stop = 0; stop < sizeof(reveal) / sizeof(reveal[0]); ++stop) {
        check_cancel(UI_A, MINE_INTERACTION_CONTEXT, stop, 0u);
        check_cancel(UI_SELECT, MINE_INTERACTION_DISPATCH, stop, 0u);
    }
    check_tick_after_close();
    return 0;
}
