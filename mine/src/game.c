#include "game.h"

#include <gb/gb.h>
#include "hal.h"
#include "sim.h"
#include "ui.h"
#include "render.h"
#include "zoom_controls.h"
#ifdef MINE_CAMPAIGN
#include "title.h"
#include "score.h"
#include "controls.h"
#endif
#ifdef MINE_HOUSE
#include "house.h"
#endif
#ifdef MINE_HOURS
#include "hours/field.h"
#ifndef MINE_HOST
#include "menu/speech.h"
#endif
#endif

/* Calls inside the controller stay near when Hours puts it in bank 127. */
#ifdef MINE_HOURS
#define GAME_LOCAL static
#else
#define GAME_LOCAL
#define observe_view game_observe_view
#define read_late_pad game_detail_late_pad
#endif

static uint8_t repeat_timer, simulation_timer, observed_serial;
static uint8_t detail_tick_render_pending, detail_direction_wait, detail_tick_holds;
static uint8_t detail_allow_late_pad, detail_pending_pad;
#ifdef MINE_HOURS
enum { FIELD_BACK_HOLD = 30u, FIELD_BACK_USED = 0xffu };
static uint8_t field_back;
#endif
volatile uint8_t mine_pad_sample;
/* The display, UI and simulation memory describe one frame while this is set. */
volatile uint8_t mine_frame_settled;
volatile uint8_t mine_zoom_telemetry[MINE_ZOOM_READ_SIZE];

static void observe_word(uint8_t offset, uint16_t value)
{
    mine_zoom_telemetry[offset] = (uint8_t)value;
    mine_zoom_telemetry[offset + 1u] = (uint8_t)(value >> 8);
}

GAME_LOCAL void observe_view(void)
{
    uint8_t serial = mine_view_serial;
    uint8_t scale = MINE_ZOOM_OFFSCREEN;
    uint16_t x = 0, y = 0;

    mine_frame_settled = 0;
    if (mine_view_pending) return;

    if (ui.mode < MINE_MODE_CODEX) {
        if (!serial || serial != mine_zoom_request.serial) return;
        if (mine_zoom_state >= MINE_ZOOM_PENDING_OVERVIEW) zoom_present(serial);
        scale = mine_zoom_request.scale;
        x = (uint16_t)mine_zoom_request.x_tiles << 3;
        y = (uint16_t)mine_zoom_request.y_tiles << 3;
    } else if (serial) {
        return;
    }

    uint8_t scx = SCX_REG, scy = SCY_REG;
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    /* The dial uses WY in the field before the meters start at line 128. */
    uint8_t hud_y = mine_window_y;
#else
    uint8_t hud_y = WY_REG;
#endif
    if (scx != (uint8_t)x || scy != (uint8_t)y || hud_y != (scale ? UI_VIEW_ROWS * 8u : 0u)) return;

    if (observed_serial != serial || mine_zoom_telemetry[MINE_ZOOM_READ_SCALE] != scale) {
        ++mine_zoom_telemetry[MINE_ZOOM_READ_GENERATION];
        observed_serial = serial;
    }
    mine_zoom_telemetry[MINE_ZOOM_READ_VERSION] = MINE_ZOOM_TELEMETRY_VERSION;
    mine_zoom_telemetry[MINE_ZOOM_READ_SCALE] = scale;
    observe_word(MINE_ZOOM_READ_CAMERA_X, x);
    observe_word(MINE_ZOOM_READ_CAMERA_Y, y);
    mine_zoom_telemetry[MINE_ZOOM_READ_SCX] = scx;
    mine_zoom_telemetry[MINE_ZOOM_READ_SCY] = scy;
    mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_X] = ui.x;
    mine_zoom_telemetry[MINE_ZOOM_READ_CURSOR_Y] = ui.y;
    mine_zoom_telemetry[MINE_ZOOM_READ_HUD_Y] = hud_y;
    mine_zoom_telemetry[MINE_ZOOM_READ_PANEL] = mine_panel_phase;
    observe_word(MINE_ZOOM_READ_TICK, sim_state()->tick);
    mine_zoom_telemetry[MINE_ZOOM_READ_FAILURE] = mine_zoom_failure;
    mine_zoom_telemetry[MINE_ZOOM_READ_STATE] = mine_zoom_state;
    mine_frame_settled = 1;
}

void game_boot(void) MINE_GAME_BANKED {
    hal_boot();
    mine_pad_sample = repeat_timer = simulation_timer = observed_serial = 0;
    detail_tick_render_pending = detail_direction_wait = detail_tick_holds = 0u;
    detail_allow_late_pad = detail_pending_pad = 0u;
#ifdef MINE_HOURS
    field_back = 0u;
#endif
    mine_zoom_telemetry[MINE_ZOOM_READ_SCALE] = MINE_ZOOM_OFFSCREEN;
    mine_zoom_telemetry[MINE_ZOOM_READ_GENERATION] = 0;
    mine_frame_settled = 0;
    ui_title_init();
    render_init();
    render_frame();
    hal_enable();
    observe_view();
}

static void show_pan_intent(uint8_t old_x, uint8_t old_y)
{
    uint8_t x = mine_zoom_request.x_tiles, y = mine_zoom_request.y_tiles;
    if (x == old_x && y == old_y) return;
    int8_t dx = x > old_x ? 4 : x < old_x ? -4 : 0;
    int8_t dy = y > old_y ? 4 : y < old_y ? -4 : 0;
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    /* The preview pans by half a tile. Hide the old caption until its
     * speaker has a new projected position in the committed view. */
    speech_draw(0u, 0u, 0u);
#endif
    hal_zoom_pan_intent(old_x * 8u, old_y * 8u, dx, dy);
}

GAME_LOCAL uint8_t read_late_pad(void)
{
    if (!detail_allow_late_pad || mine_view_pending ||
        ui.mode != MINE_MODE_ACTIVE || ui.interaction != MINE_INTERACTION_FIELD)
        return 0u;
    detail_allow_late_pad = 0u;
    uint8_t pad = hal_pad();
    if (!pad || mine_pad_sample) return 0u;
    if (pad & 0xf0u) {
        /* Keep menu and mixed-button edges for the normal UI pass. */
        detail_pending_pad = pad;
        return 0u;
    }
    mine_pad_sample = pad;
    repeat_timer = 14u;
    uint8_t old_x = ui.x, old_y = ui.y;
    uint8_t camera_x = mine_zoom_request.x_tiles, camera_y = mine_zoom_request.y_tiles;
    ui_input(pad);
    if (ui.x != old_x || ui.y != old_y) {
        detail_direction_wait = 2u;
        show_pan_intent(camera_x, camera_y);
    }
    return 1u;
}

void game_frame(void) MINE_GAME_BANKED {
    uint8_t pad, pressed, direction, redraw = detail_tick_render_pending;
    uint8_t prior_session = ui.session;
    uint8_t was_paused = ui_paused();
    hal_vsync();
    /* Publish the new latch before input or the next simulation tick. */
    if (!detail_tick_render_pending && !mine_frame_settled && !mine_view_pending) observe_view();
    /* Idle polling leaves the previous observation valid. Invalidate it
     * immediately before changing any state that a frame reader can see. */
    if (mine_zoom_request.scale == MINE_ZOOM_3X) {
        uint8_t reason = render_zoom_failure();
        if (reason) {
            mine_frame_settled = 0;
            redraw |= ui_zoom_fallback(reason);
            detail_allow_late_pad = detail_direction_wait = detail_tick_holds = 0u;
        }
    }
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    uint8_t previous_pad = mine_pad_sample;
    previous_pad &= hal_overview_hold_mask();
#endif
    pad = hal_pad();
    if (detail_pending_pad) {
        /* Consume the recorded edge first while retaining a later press. */
        uint8_t recorded = detail_pending_pad;
        detail_pending_pad = pad & (uint8_t)~recorded ? pad : 0u;
        pad = recorded;
    }
#if !defined(MINE_HOURS) || defined(MINE_HOST)
    uint8_t previous_pad = mine_pad_sample;
#endif
#ifdef MINE_CAMPAIGN
    if ((pad & LENS_KEYS) && ui.mode < MINE_MODE_CODEX) {
        pad = lens_buttons(pad, previous_pad);
        if ((pad & LENS_KEYS) == LENS_KEYS) detail_pending_pad &= (uint8_t)~LENS_KEYS;
    }
#endif
    pressed = pad & (uint8_t)~previous_pad;
    direction = pad & 0x0fu;
    if (direction != (previous_pad & 0x0fu)) {
        repeat_timer = 14;
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    } else if (direction && !(--repeat_timer & 0x7fu)) {
        if (!ui_cash_warning) pressed |= direction;
        if (mine_zoom_request.scale == MINE_ZOOM_1X && ui.mode == MINE_MODE_ACTIVE &&
            ui.interaction == MINE_INTERACTION_FIELD) {
            /* Keep the first step immediate and the initial hold at 14 polls.
             * Alternate six and five polls between overview repeats. The
             * high bit stores the phase until release or a direction change. */
            repeat_timer = repeat_timer ? 5u : (0x80u | 6u);
        } else repeat_timer = 5u;
    }
#else
    } else if (direction && --repeat_timer == 0) {
        pressed |= direction;
        repeat_timer = 5;
    }
#endif
#ifdef MINE_HOURS
    if (house.condition == WORKING &&
        (ui.mode == MINE_MODE_ACTIVE || ui.mode == MINE_MODE_PAUSED)) {
        if ((pad & LENS_KEYS) == LENS_KEYS) {
            field_back = FIELD_BACK_USED;
        } else if (pad & UI_B) {
            /* Delay a single-level Back until release. Holding B also owns
             * direction and order input until it releases or forms a chord. */
            pressed = 0u;
            if (field_back != FIELD_BACK_USED && ++field_back == FIELD_BACK_HOLD) {
                field_back = FIELD_BACK_USED;
                if (was_paused) {
                    mine_frame_settled = 0u;
                    ui_live_return();
                    redraw = 1u;
                }
            }
        } else if (field_back) {
            if (field_back != FIELD_BACK_USED) pressed = UI_B;
            field_back = 0u;
        }
    }
#endif
    uint8_t protect_ticks = detail_direction_wait && mine_frame_settled;
    if (protect_ticks) --detail_direction_wait;
    if (pressed) mine_frame_settled = 0;
    mine_pad_sample = pad;
    if (pressed) {
        uint8_t old_x = ui.x, old_y = ui.y;
        uint8_t field = mine_zoom_request.scale == MINE_ZOOM_3X &&
                        ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_FIELD;
        uint8_t camera_x = mine_zoom_request.x_tiles;
        uint8_t camera_y = mine_zoom_request.y_tiles;
        ui_input(pressed);
#ifdef MINE_HOUSE
        if (house.page) {
#ifdef MINE_CAMPAIGN
        visit_house:
#endif
#if defined(MINE_HOURS) && !defined(MINE_HOST)
            hal_watch_overview_hold(0u);
#endif
#ifdef MINE_HOURS
            uint8_t departing_pit = hours_field_departure();
            uint16_t departing_tick = sim_state()->tick;
#endif
            house_play();
#ifdef MINE_HOURS
            /* A book excursion stops the field between ticks. A different
             * pit or an order that advances the field starts a new interval. */
            if (departing_pit == 0xffu || departing_tick != sim_state()->tick ||
                departing_pit != hours_field_active()) simulation_timer = 0u;
#else
            simulation_timer = 0u;
#endif
            detail_tick_render_pending = detail_direction_wait = detail_tick_holds = 0u;
            detail_allow_late_pad = detail_pending_pad = 0u;
            mine_pad_sample = hal_pad();
#ifdef MINE_HOURS
            field_back = mine_pad_sample & UI_B ? FIELD_BACK_USED : 0u;
#endif
            repeat_timer = 14u;
            observe_view();
            return;
        }
#endif
        if (field && !(pressed & 0xf0u) && (ui.x != old_x || ui.y != old_y)) {
            detail_direction_wait = 2u;
            show_pan_intent(camera_x, camera_y);
        } else {
            detail_direction_wait = 0u;
        }
        redraw = 1;
    }
#if defined(MINE_HOURS) && !defined(MINE_HOST)
    if (direction && mine_zoom_request.scale == MINE_ZOOM_1X && !mine_zoom_switching &&
        ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_FIELD) {
        hal_watch_overview_hold(direction);
    }
#endif
    if (ui.session != prior_session) {
        simulation_timer = 0;
        detail_tick_render_pending = detail_direction_wait = detail_tick_holds = 0u;
        detail_allow_late_pad = detail_pending_pad = 0u;
    } else if (!was_paused && !ui_paused() &&
#ifdef MINE_CAMPAIGN
               !mine_zoom_switching &&
#endif
               ++simulation_timer == MINE_FRAMES_PER_TICK) {
        /* A new reticle or camera gets a full rendered observation before the
         * next tick invalidates it. Continued input cannot starve the clock. */
        if (detail_tick_holds < 3u && (protect_ticks || detail_direction_wait)) {
            ++detail_tick_holds;
            --simulation_timer;
            if (!redraw) return;
            render_set_ambient_time(simulation_timer);
            render_frame();
            detail_tick_render_pending = 0u;
            if (!mine_frame_settled) observe_view();
            return;
        }
        uint8_t defer_view = !redraw && !pad && mine_frame_settled && !mine_view_pending &&
                             mine_zoom_request.scale == MINE_ZOOM_3X &&
                             ui.mode == MINE_MODE_ACTIVE && ui.interaction == MINE_INTERACTION_FIELD;
        simulation_timer = 0;
        detail_tick_holds = 0u;
        mine_frame_settled = 0;
        sim_tick();
#ifdef MINE_CAMPAIGN
        score_field();
        if (house.page) goto visit_house;
#endif
        if (defer_view) {
            detail_allow_late_pad = 1u;
            if (!read_late_pad()) {
                detail_tick_render_pending = 1u;
                return;
            }
        }
        redraw = 1;
    }
    detail_allow_late_pad = detail_tick_render_pending && !pad;
    detail_tick_render_pending = 0u;
    if (redraw) {
        render_set_ambient_time(simulation_timer);
        render_frame();
        detail_allow_late_pad = 0u;
    } else if (render_animating()) {
        mine_frame_settled = 0;
        render_set_ambient_time(simulation_timer);
        render_animate();
#ifdef MINE_CAMPAIGN
    } else if (ui.mode == MINE_MODE_TITLE) {
        title_render(0u);
#endif
    } else if (!ui_paused()) {
        if (!mine_frame_settled) observe_view();
        render_ambient(simulation_timer);
        return;
    }
    if (!mine_frame_settled) observe_view();
}

#ifdef MINE_HOURS
void game_observe_view(void) MINE_GAME_BANKED
{
    observe_view();
}

uint8_t game_detail_late_pad(void) MINE_GAME_BANKED
{
    return read_late_pad();
}
#endif
