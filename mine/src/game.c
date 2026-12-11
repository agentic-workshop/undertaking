#include "game.h"
#include "hal.h"
#include "sim.h"
#include "ui.h"
#include "render.h"

static uint8_t previous_pad, repeat_timer, simulation_timer;
/* UI and simulation memory describe a complete state while this is set. */
volatile uint8_t mine_frame_settled;

void game_boot(void) {
    hal_boot();
    previous_pad = repeat_timer = simulation_timer = 0;
    mine_frame_settled = 0;
    ui_title_init();
    render_init();
    render_frame();
    hal_enable();
    mine_frame_settled = 1;
}

void game_frame(void) {
    uint8_t pad, pressed, direction, redraw;
    uint8_t prior_session = ui.session;
    uint8_t was_paused = ui_paused();
    hal_vsync();
    mine_frame_settled = 0;
    pad = hal_pad();
    pressed = pad & (uint8_t)~previous_pad;
    direction = pad & 0x0fu;
    if (direction != (previous_pad & 0x0fu)) {
        repeat_timer = 14;
    } else if (direction && --repeat_timer == 0) {
        pressed |= direction;
        repeat_timer = 5;
    }
    previous_pad = pad;
    redraw = pressed;
    if (pressed) ui_input(pressed);
    if (ui.session != prior_session) {
        simulation_timer = 0;
    } else if (!was_paused && !ui_paused() && ++simulation_timer == MINE_FRAMES_PER_TICK) {
        simulation_timer = 0;
        sim_tick();
        redraw = 1;
    }
    if (redraw) {
        render_set_ambient_time(simulation_timer);
        render_frame();
    } else if (render_animating()) {
        render_set_ambient_time(simulation_timer);
        render_animate();
    } else if (!ui_paused()) {
        mine_frame_settled = 1;
        render_ambient(simulation_timer);
        return;
    }
    mine_frame_settled = 1;
}
