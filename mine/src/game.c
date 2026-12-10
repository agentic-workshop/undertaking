#include "game.h"
#include "hal.h"
#include "sim.h"
#include "ui.h"
#include "render.h"

static uint8_t previous_pad, repeat_timer, simulation_timer;

void game_boot(void) {
    hal_boot();
    previous_pad = repeat_timer = simulation_timer = 0;
    sim_init(MINE_DEFAULT_SEED);
    ui_init();
    render_init();
    render_frame();
    hal_enable();
}

void game_frame(void) {
    uint8_t pad, pressed, direction, redraw;
    uint8_t prior_session = ui.session;
    uint8_t was_paused = ui_paused();
    hal_vsync();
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
    if (redraw) render_frame();
    else if (render_animating()) render_animate();
}
